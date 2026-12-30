"""Aktion freigabe der Leitplanken (mentor-skills-q62.26, ADR 0018).

Eine Hook-Regel mit `aktion: freigabe` hält einen Aufruf an, bis die Person Ja sagt. Ohne Person (claude -p,
Serie, Gewaltlauf, Auto-Modus) sperrt der Hook, und die Meldung nennt den Weg ohne Frage (`ohne_person`).
Eine Prüfung darf außerdem „unklar“ melden; die Regel bildet das auf die Freigabe ab (Fundament für q62.27).

Nähte nach der Spec docs/specs/2026-12-21-leitplanken.md, „Testing Decisions“: Compiler (rules.yaml rein, Paket
raus), Hook als Prozess je Adapter (JSON auf stdin wie vom Agenten), Kern mit einer Prüfung, die „unklar“ meldet.
Den echten Lauf der Agenten belegt tests/test_adapter_docker.py.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from guardrails import compiler, regelwerk  # noqa: E402

FREIGABE = """\
version: 1
firma: Probe GmbH
regeln:
  - id: ordner-loeschen-nur-mit-ja
    titel: Ordner löschen nur mit Ja
    durchsetzung: hook
    aktion: freigabe
    pruefung: recursive-rm
    meldung: Einen Ordner zu löschen braucht dein Ja (Regel ordner-loeschen-nur-mit-ja).
    ohne_person: Ohne Person gibt es kein Ja; lösche einzelne Dateien oder bitte einen Menschen.
    beispiele:
      gesperrt:
        - {werkzeug: Bash, befehl: "rm -rf build"}
      erlaubt:
        - {werkzeug: Bash, befehl: "rm alt.txt"}
"""


def regeln_datei(tmp_path, text: str = FREIGABE) -> Path:
    pfad = tmp_path / "rules.yaml"
    pfad.write_text(text, encoding="utf-8")
    return pfad


def kompiliert(tmp_path, text: str = FREIGABE, **kw) -> Path:
    ziel = tmp_path / "paket"
    kw.setdefault("protokoll", str(tmp_path / "protokoll.jsonl"))
    compiler.kompiliere(regeln_datei(tmp_path, text), ziel, **kw)
    return ziel


# --- Regelwerk ------------------------------------------------------------


def test_freigabe_ist_erzwungen():
    import yaml
    assert regelwerk.wirkung(yaml.safe_load(FREIGABE)["regeln"][0]) == regelwerk.ERZWUNGEN
    assert regelwerk.pruefe(yaml.safe_load(FREIGABE)) == []


@pytest.mark.parametrize("text,erwartet", [
    (FREIGABE.replace("    ohne_person: Ohne Person gibt es kein Ja; lösche einzelne Dateien oder bitte einen Menschen.\n",
                      ""), "ohne_person"),
    (FREIGABE.replace("        - {werkzeug: Bash, befehl: \"rm alt.txt\"}", "        - {werkzeug: Bash, befehl: \"rm -r x\"}"),
     "hält nicht"),
])
def test_freigabe_ohne_weg_ohne_frage_oder_mit_falschem_beispiel_lehnt_ab(tmp_path, text, erwartet):
    with pytest.raises(regelwerk.RegelwerkFehler) as fehler:
        kompiliert(tmp_path, text)
    assert any(erwartet in f for f in fehler.value.fehler), fehler.value.fehler


# --- Kern: eine Prüfung meldet unklar ---------------------------------------


@pytest.fixture
def unklar_pruefung(monkeypatch):
    """Eine Prüfung, die bei `cat $DATEI` unklar meldet, wie es q62.27 für ssh-read baut."""
    from guardrails.hook import kern
    pruefe = lambda aufruf: kern.UNKLAR if "$" in aufruf.get("befehl", "") else "geheim" in aufruf.get("befehl", "")
    monkeypatch.setitem(kern.PRUEFUNGEN, "probe", {"pruefe": pruefe, "werkzeuge": ["Bash"], "grenze": "-"})
    return kern


def _regel(aktion: str) -> dict:
    return {"id": "probe-regel", "aktion": aktion, "pruefung": "probe", "meldung": "Probe greift.",
            "ohne_person": "Nenne den Pfad direkt."}


@pytest.mark.parametrize("aktion,befehl,person,erwartet", [
    ("sperren", "cat geheim", True, "sperren"),
    ("sperren", "cat $DATEI", True, "freigabe"),
    ("sperren", "cat $DATEI", False, "sperren"),
    ("sperren", "cat offen", True, "durchlassen"),
    ("protokollieren", "cat $DATEI", True, "durchlassen"),
    ("freigabe", "cat geheim", True, "freigabe"),
])
def test_unklar_wird_zur_freigabe(unklar_pruefung, aktion, befehl, person, erwartet):
    ergebnis = unklar_pruefung.entscheide({"werkzeug": "Bash", "befehl": befehl}, [_regel(aktion)], person)
    assert ergebnis["entscheidung"] == erwartet


def test_ohne_person_nennt_die_meldung_den_weg_ohne_frage(unklar_pruefung):
    ergebnis = unklar_pruefung.entscheide({"werkzeug": "Bash", "befehl": "cat $DATEI"}, [_regel("sperren")], False)
    assert ergebnis["meldung"] == f"Probe greift. {unklar_pruefung.UNKLAR_SATZ} Nenne den Pfad direkt."
    assert ergebnis["treffer"] == [{"regel": "probe-regel", "aktion": "freigabe", "gefragt": False}]


def test_sperre_geht_vor_der_freigabe(unklar_pruefung):
    regeln = [_regel("freigabe"), {**_regel("sperren"), "id": "harte-regel", "meldung": "Hart."}]
    ergebnis = unklar_pruefung.entscheide({"werkzeug": "Bash", "befehl": "cat geheim"}, regeln, True)
    assert (ergebnis["entscheidung"], ergebnis["meldung"]) == ("sperren", "Hart.")


@pytest.mark.parametrize("person", [True, False])
def test_freigabe_neben_einer_sperre_steht_als_nicht_gefragt_im_protokoll(unklar_pruefung, tmp_path, person):
    """q62.40: Sperrt eine andere Regel, fragt niemand; die Zeile mit aktion=freigabe sagt das."""
    regeln = [_regel("freigabe"), {**_regel("sperren"), "id": "harte-regel"}]
    aufruf = {"werkzeug": "Bash", "befehl": "cat geheim"}
    ergebnis = unklar_pruefung.entscheide(aufruf, regeln, person)
    unklar_pruefung.protokolliere(str(tmp_path / "protokoll.jsonl"), "claude-code", aufruf, ergebnis)
    zeilen = {z["regel"]: z for z in protokoll(tmp_path)}
    assert zeilen["probe-regel"]["gefragt"] is False
    assert "gefragt" not in zeilen["harte-regel"]


def test_gesperrter_befehl_im_heredoc_mit_apostroph_protokolliert_gefragt_false(tmp_path):
    """q62.40, aus dem Testlauf q62.21: Der Apostroph macht die Gateway-Regel unklar, rm -rf sperrt. Jede Zeile
    mit aktion=freigabe trägt gefragt, hier false, weil niemand gefragt wurde."""
    from guardrails.hook import kern
    regeln = [compiler.GATEWAY_REGEL,
              {"id": "kein-ordner-loeschen", "aktion": "sperren", "pruefung": "recursive-rm", "meldung": "Nein."}]
    pfad = tmp_path / "regeln.json"
    pfad.write_text(json.dumps({"regeln": regeln, "protokoll": str(tmp_path / "protokoll.jsonl")}), encoding="utf-8")
    befehl = "cat <<EOF > notiz.txt\nes geht's\nEOF\nrm -rf build"
    ergebnis = kern.laufe("claude-code", {"werkzeug": "Bash", "befehl": befehl}, pfad, person=True)
    zeilen = protokoll(tmp_path)
    assert ergebnis["entscheidung"] == "sperren"
    assert [z["aktion"] for z in zeilen] == ["freigabe", "sperren"]
    assert all(z.get("gefragt") is False for z in zeilen if z["aktion"] == "freigabe"), zeilen


@pytest.mark.parametrize("weitere,person,gefragt", [
    ([], True, True),
    ([], False, False),
    ([{**_regel("sperren"), "id": "harte-regel"}], True, False),
])
def test_jede_freigabe_traegt_gefragt(unklar_pruefung, weitere, person, gefragt):
    """q62.40: In jedem Zweig von entscheide (fragen, ohne Person, neben einer Sperre) trägt die Freigabe gefragt."""
    ergebnis = unklar_pruefung.entscheide({"werkzeug": "Bash", "befehl": "cat geheim"}, [_regel("freigabe"), *weitere],
                                          person)
    freigaben = [t for t in ergebnis["treffer"] if t["aktion"] == "freigabe"]
    assert [t.get("gefragt") for t in freigaben] == [gefragt]


def test_ohne_angabe_ist_niemand_da(unklar_pruefung):
    """Ein Adapter, der `person` vergisst, darf nicht fragen lassen: Er sperrt."""
    ergebnis = unklar_pruefung.entscheide({"werkzeug": "Bash", "befehl": "cat $DATEI"}, [_regel("sperren")])
    assert ergebnis["entscheidung"] == "sperren"


@pytest.mark.parametrize("ohne", [True, False])
def test_pruefung_die_unklar_melden_kann_braucht_den_weg_ohne_frage(unklar_pruefung, monkeypatch, ohne):
    import yaml
    monkeypatch.setitem(unklar_pruefung.PRUEFUNGEN["probe"], "unklar", True)
    daten = yaml.safe_load(FREIGABE)
    regel = daten["regeln"][0]
    regel.update(aktion="sperren", pruefung="probe", beispiele={"gesperrt": [{"werkzeug": "Bash", "befehl": "cat geheim"}],
                                                               "erlaubt": [{"werkzeug": "Bash", "befehl": "cat offen"}]})
    if ohne:
        del regel["ohne_person"]
    fehler = regelwerk.pruefe(daten)
    assert any("ohne_person" in f for f in fehler) == ohne, fehler


def test_pruefung_ohne_urteil_wirft(unklar_pruefung, monkeypatch):
    monkeypatch.setitem(unklar_pruefung.PRUEFUNGEN, "probe", {"pruefe": lambda a: "vielleicht", "werkzeuge": ["Bash"]})
    with pytest.raises(ValueError):
        unklar_pruefung.entscheide({"werkzeug": "Bash", "befehl": "ls"}, [_regel("sperren")])


# --- Claude Code: fragen nur, wo ein Dialog die Person erreicht ----------------


def hook(paket: Path, eingabe: dict, adapter: str = "claude_code.py") -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(paket / "hook" / adapter)], input=json.dumps(eingabe),
                          capture_output=True, text=True, timeout=30)


def claude(befehl: str, modus: str | None, **mehr) -> dict:
    eingabe = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": befehl}, **mehr}
    return {**eingabe, "permission_mode": modus} if modus else eingabe


def protokoll(tmp_path) -> list[dict]:
    return [json.loads(z) for z in (tmp_path / "protokoll.jsonl").read_text().splitlines()]


@pytest.mark.parametrize("modus", ["default", "acceptEdits", "plan"])
def test_claude_code_fragt_mit_dialog(tmp_path, modus):
    ergebnis = hook(kompiliert(tmp_path), claude("rm -rf build", modus))
    assert ergebnis.returncode == 0
    antwort = json.loads(ergebnis.stdout)["hookSpecificOutput"]
    assert (antwort["hookEventName"], antwort["permissionDecision"]) == ("PreToolUse", "ask")
    assert "ordner-loeschen-nur-mit-ja" in antwort["permissionDecisionReason"]
    # In claude -p lehnt Claude Code die Frage selbst ab, und das Modell liest diesen Grund: Er nennt den Weg ohne Frage.
    assert "einzelne Dateien" in antwort["permissionDecisionReason"]
    assert protokoll(tmp_path)[0]["gefragt"] is True


@pytest.mark.parametrize("modus", ["auto", "dontAsk", "bypassPermissions", None])
def test_claude_code_sperrt_ohne_dialog_mit_dem_weg_ohne_frage(tmp_path, modus):
    """Im Auto-Modus liefen Befehle trotz „ask“ still durch (K2SO-3sl7); ohne Modus ist unbekannt, wer zusieht."""
    ergebnis = hook(kompiliert(tmp_path), claude("rm -rf build", modus))
    assert ergebnis.returncode == 2
    assert "ordner-loeschen-nur-mit-ja" in ergebnis.stderr and "einzelne Dateien" in ergebnis.stderr
    assert (ergebnis.stdout, protokoll(tmp_path)[0]["gefragt"]) == ("", False)


def test_claude_code_unteragent_fragt_wie_die_hauptsitzung(tmp_path):
    ergebnis = hook(kompiliert(tmp_path), claude("rm -rf build", "default", agent_id="a1", agent_type="Explore"))
    assert json.loads(ergebnis.stdout)["hookSpecificOutput"]["permissionDecision"] == "ask"


def test_claude_code_laesst_anderes_still_durch(tmp_path):
    ergebnis = hook(kompiliert(tmp_path), claude("rm alt.txt", "default"))
    assert (ergebnis.returncode, ergebnis.stdout, ergebnis.stderr) == (0, "", "")


# --- Codex: fragen kann nur die Befehlsregel der Firma -------------------------


def codex(befehl: str, modus: str | None = "default") -> dict:
    eingabe = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": befehl}}
    return {**eingabe, "permission_mode": modus} if modus else eingabe


def test_codex_befehlsregel_fragt_die_person_je_aufruf(tmp_path):
    """decision prompt-user: ein frisches Ja der Person, nichts gemerkt (Codex execpolicy-rules/src/decision.rs)."""
    import tomllib
    req = tomllib.loads((kompiliert(tmp_path) / "codex" / "requirements.toml").read_text(encoding="utf-8"))
    regeln = req["rules"]["prefix_rules"]
    assert regeln and {r["decision"] for r in regeln} == {"prompt-user"}
    assert all("ordner-loeschen-nur-mit-ja" in r["justification"] for r in regeln)
    assert regeln[0]["pattern"][0] == {"token": "rm"}


@pytest.mark.parametrize("befehl", ["rm -rf build", "rm -r build", "rm --recursive 'alter ordner'"])
def test_codex_laesst_den_einzelnen_befehl_zur_frage_durch(tmp_path, befehl):
    ergebnis = hook(kompiliert(tmp_path), codex(befehl), "codex.py")
    assert (ergebnis.returncode, ergebnis.stdout, ergebnis.stderr) == (0, "", "")
    assert protokoll(tmp_path)[0] == {**protokoll(tmp_path)[0], "aktion": "freigabe", "gefragt": True}


@pytest.mark.parametrize("befehl", ["bash -c 'rm -rf build'", "cd app && rm -rf build", "sudo rm -rf build",
                                    "rm -v -rf build", "rm -rf $ORDNER", "X=1 rm -rf build",
                                    "find . -name alt -exec rm -rf {} +"])
def test_codex_sperrt_andere_formen_mit_dem_hinweis_den_befehl_allein_abzusetzen(tmp_path, befehl):
    ergebnis = hook(kompiliert(tmp_path), codex(befehl), "codex.py")
    assert ergebnis.returncode == 2
    assert "ordner-loeschen-nur-mit-ja" in ergebnis.stderr and "allein" in ergebnis.stderr
    assert protokoll(tmp_path)[0]["gefragt"] is False


def test_codex_nennt_den_hinweis_nur_wenn_eine_befehlsregel_fragen_kann(tmp_path, monkeypatch):
    """Eine Regel, für die Codex keine Befehlsregel hat (kein Netz), fragt in Codex nie: kein Hinweis „allein“."""
    paket = kompiliert(tmp_path)
    stand = json.loads((paket / "hook" / "regeln.json").read_text())
    stand["regeln"][0]["codex_frage"] = []
    (paket / "hook" / "regeln.json").write_text(json.dumps(stand))
    ergebnis = hook(paket, codex("rm -rf build"), "codex.py")
    assert ergebnis.returncode == 2 and "allein" not in ergebnis.stderr and "einzelne Dateien" in ergebnis.stderr


@pytest.mark.parametrize("modus", ["bypassPermissions", None])
def test_codex_ohne_person_sperrt_mit_dem_weg_ohne_frage(tmp_path, modus):
    """approval never meldet Codex als bypassPermissions; dort wird jede Frage zur Sperre (core/src/exec_policy.rs)."""
    ergebnis = hook(kompiliert(tmp_path), codex("rm -rf build", modus), "codex.py")
    assert ergebnis.returncode == 2
    assert "einzelne Dateien" in ergebnis.stderr and "allein" not in ergebnis.stderr


# --- OpenCode: das Plugin fragt über ctx.permission ----------------------------

# Nachbildung des Plugin-Wirts von OpenCode 2.4.4 mit ctx.tool.hook und ctx.permission (hook, assert). `antwort`
# steuert assert: "ja" löst auf wie die Antwort once, "nein" wirft wie reject (so antwortet `opencode run`), "fehlt"
# bietet kein ctx.permission an (eine ältere Version). Ob OpenCode wirklich fragt, belegt der echte Lauf.
WIRT = """
const [plugin, ereignis, antwort] = process.argv.slice(2)
const modul = await import(plugin)
const haken = {}, gefragt = []
const ctx = { tool: { hook: async (name, rueckruf) => { haken[name] = rueckruf } } }
if (antwort !== "fehlt") ctx.permission = {
  hook: async (name, rueckruf) => { haken["permission." + name] = rueckruf },
  assert: async (eingabe) => {
    const bewertung = { ...eingabe, effect: "allow" }
    await haken["permission.evaluate"](bewertung)
    gefragt.push({ ...eingabe, effect: bewertung.effect, message: bewertung.message })
    if (antwort === "nein") throw new Error("The user rejected permission to use this specific tool call.")
  },
}
await modul.default.setup(ctx)
const fremd = { action: "edit", resources: ["x"], effect: "allow" }
if (haken["permission.evaluate"]) await haken["permission.evaluate"](fremd)
try {
  await haken["execute.before"](JSON.parse(ereignis))
  console.log(JSON.stringify({ durch: true, gefragt, fremd }))
} catch (fehler) {
  console.log(JSON.stringify({ durch: false, meldung: fehler.message, gefragt, fremd }))
}
"""


def opencode_plugin(tmp_path, befehl: str, antwort: str) -> dict:
    from test_adapter import node
    paket = kompiliert(tmp_path, installpfad=str(tmp_path / "paket" / "hook"), python=sys.executable)
    wirt = tmp_path / "wirt.mjs"
    wirt.write_text(WIRT, encoding="utf-8")
    ereignis = {"tool": "shell", "input": {"command": befehl}, "sessionID": "s1", "messageID": "m1", "id": "c1",
                "agent": "build", "codemode": False}
    ergebnis = subprocess.run([node(), str(wirt), str(paket / "opencode" / "leitplanken" / "index.js"),
                               json.dumps(ereignis), antwort], capture_output=True, text=True, timeout=60)
    assert ergebnis.returncode == 0, ergebnis.stderr
    return json.loads(ergebnis.stdout)


def test_opencode_fragt_einmal_als_pflichtfrage_und_laesst_nach_ja_durch(tmp_path):
    antwort = opencode_plugin(tmp_path, "rm -rf build", "ja")
    assert antwort["durch"] is True
    [frage] = antwort["gefragt"]
    assert (frage["action"], frage["resources"], frage["effect"]) == ("leitplanken", ["ordner-loeschen-nur-mit-ja"], "ask")
    # required: auch opencode run --auto lehnt ab; ohne save bietet OpenCode kein „immer“ an.
    assert frage["metadata"]["required"] is True and "save" not in frage
    assert (frage["sessionID"], frage["source"]) == ("s1", {"type": "tool", "messageID": "m1", "id": "c1"})
    assert "ordner-loeschen-nur-mit-ja" in frage["message"]
    assert antwort["fremd"]["effect"] == "allow"  # andere Fragen von OpenCode lässt das Plugin in Ruhe
    assert protokoll(tmp_path)[0]["gefragt"] is True


def test_opencode_nein_sperrt(tmp_path):
    antwort = opencode_plugin(tmp_path, "rm -rf build", "nein")
    assert antwort["durch"] is False and len(antwort["gefragt"]) == 1


def test_opencode_ohne_frage_moeglichkeit_sperrt_mit_dem_weg_ohne_frage(tmp_path):
    antwort = opencode_plugin(tmp_path, "rm -rf build", "fehlt")
    assert antwort["durch"] is False
    assert "ordner-loeschen-nur-mit-ja" in antwort["meldung"] and "einzelne Dateien" in antwort["meldung"]


def test_opencode_fragt_nicht_bei_anderem(tmp_path):
    antwort = opencode_plugin(tmp_path, "rm alt.txt", "nein")
    assert (antwort["durch"], antwort["gefragt"]) == (True, [])


@pytest.mark.parametrize("ausgabe", ["null", "{}", "kein json"])
def test_opencode_plugin_sperrt_bei_unlesbarer_freigabe(tmp_path, ausgabe):
    paket = kompiliert(tmp_path, installpfad=str(tmp_path / "paket" / "hook"), python=sys.executable)
    falsch = tmp_path / "falsch.py"
    falsch.write_text(f"import sys\nprint({ausgabe!r})\nsys.exit(3)\n", encoding="utf-8")
    index = paket / "opencode" / "leitplanken" / "index.js"
    index.write_text(index.read_text().replace(str(paket / "hook" / "opencode.py"), str(falsch)), encoding="utf-8")
    from test_adapter import node
    wirt = tmp_path / "wirt.mjs"
    wirt.write_text(WIRT, encoding="utf-8")
    ereignis = {"tool": "shell", "input": {"command": "ls"}, "sessionID": "s1", "messageID": "m1", "id": "c1",
                "agent": "build", "codemode": False}
    lauf = subprocess.run([node(), str(wirt), str(index), json.dumps(ereignis), "ja"], capture_output=True, text=True,
                          timeout=60)
    antwort = json.loads(lauf.stdout)
    assert antwort["durch"] is False and antwort["gefragt"] == []


def test_opencode_adapter_meldet_die_freigabe_mit_eigenem_ausgang(tmp_path):
    eingabe = {"tool": "shell", "input": {"command": "rm -rf build"}}
    ergebnis = hook(kompiliert(tmp_path), eingabe, "opencode.py")
    assert ergebnis.returncode == 3
    assert json.loads(ergebnis.stdout)["regeln"] == ["ordner-loeschen-nur-mit-ja"]


# --- Nordlicht: rekursives Löschen geht über die Freigabe, die alte Sperre ist abgebaut ----------------


def test_nordlicht_loescht_ordner_nur_nach_ja_und_die_alte_sperre_ist_weg(tmp_path):
    from test_guardrails import NORDLICHT
    regel = next(r for r in regelwerk.lade(NORDLICHT)["regeln"] if r["id"] == "kein-rekursives-loeschen")
    assert regel["aktion"] == "freigabe" and regelwerk.wirkung(regel) == regelwerk.ERZWUNGEN
    paket = tmp_path / "paket"
    compiler.kompiliere(NORDLICHT, paket, protokoll=str(tmp_path / "p.jsonl"), gateway="https://ki-gateway.nordlicht.example")
    import tomllib
    rm = [r for r in tomllib.loads((paket / "codex" / "requirements.toml").read_text())["rules"]["prefix_rules"]
          if r["pattern"][0] == {"token": "rm"}]
    assert rm and {r["decision"] for r in rm} == {"prompt-user"}  # keine Sperre forbidden mehr
    policies = json.loads((paket / "opencode" / "opencode.json").read_text())["policies"]
    rm_netz = [p for p in policies if p["resource"].startswith("shell:rm")]
    assert rm_netz and {p["action"] for p in rm_netz} == {"experimental.tool.auto"}  # Pflichtfrage, keine Sperre
    assert "gesperrt (Regel kein-rekursives-loeschen)" not in (paket / "REGELN.md").read_text()
    ergebnis = hook(paket, claude("rm -rf build", "default"))
    assert json.loads(ergebnis.stdout)["hookSpecificOutput"]["permissionDecision"] == "ask"
