// Erzeugt vom Compiler der Leitplanken aus rules.yaml. Nicht von Hand ändern.
// Leitplanken-Plugin für OpenCode 2.x (Plugin V2 in Promise-Form, ohne Import von @opencode/plugin).
// Vorlage des Compilers: Er setzt STAND ein und legt die Datei als index.js nach /etc/opencode/leitplanken/.
// Belegt in docs/research/2026-12-24-adapter-opencode-codex.md, Abschnitt 1.
//
// Vor jedem Werkzeugaufruf, auf den eine Hook-Regel lauscht, fragt das Plugin den Hook-Kern über den
// Adapter opencode.py (JSON auf stdin). Exit 0 lässt durch, alles andere sperrt: Exit 2 mit der Meldung
// der Regel, jeder andere Ausgang, ein fehlendes Python, ein Startfehler und die Zeitüberschreitung mit
// einer Meldung der Leitplanken (fail-closed). Gesperrt wird per throw; OpenCode lässt dann nur diesen
// Aufruf scheitern und gibt dem Modell die Meldung.
//
// Freigabe (ADR 0018, q62.26): Exit 3 heißt, eine Regel will das Ja der Person. Das Plugin fragt über
// ctx.permission.assert mit der eigenen Aktion `leitplanken`, als Pflichtfrage (metadata.required: auch
// `opencode run --auto` lehnt ab) und ohne `save` (kein „immer erlauben“, die Freigabe gilt nur für diesen Aufruf). Der Hook
// `evaluate` setzt dafür die Wirkung auf ask, auch wenn eine Regel der Person alles erlaubt. `opencode run` lehnt die
// Frage ab. Kann diese OpenCode-Version nicht fragen, sperrt das Plugin mit dem Weg ohne Frage.
// Belegt in OpenCode 2.4.4: core/src/permission.ts, cli/src/run/noninteractive.ts.
//
// Regelstand (q62.22): Beim Laden fragt das Plugin einmal regelstand.py (ohne zu warten). Ist der Stand veraltet,
// bekommt die erste Modellanfrage über den Hook `context` einen Satz, damit das Modell es der Person sagt, auch in
// `opencode run`. Den Toast für die Person zeigt der Oberflächen-Teil tui.js. Ein Fehler dabei sperrt nichts und
// darf das Laden des Plugins nicht kippen: Ohne Plugin fehlte auch die Prüfung vor jedem Werkzeugaufruf.
import { spawn } from "node:child_process"

const STAND = {"python": "python3", "adapter": "/etc/claude-code/mentor-skills-guardrails/opencode.py", "werkzeuge": ["edit", "read", "shell", "write"], "frist_ms": 10000, "regelstand": ["/etc/claude-code/mentor-skills-guardrails/regelstand.py", "--agent", "opencode"]}
const AKTION = "leitplanken"
const FRAGE = 3

function frage(eingabe) {
  return new Promise((ok, sperre) => {
    let kind
    try {
      kind = spawn(STAND.python, [STAND.adapter], { stdio: ["pipe", "pipe", "pipe"] })
    } catch (fehler) {
      sperre(new Error(`Leitplanken: Prüfung nicht möglich, Aufruf gesperrt (${fehler.code || fehler.name}). Melde das der IT.`))
      return
    }
    let fehlertext = "", ausgabe = ""
    const uhr = setTimeout(() => {
      kind.kill("SIGKILL")
      kind.stdout.destroy()
      kind.stderr.destroy()
      kind.unref()
      sperre(new Error("Leitplanken: Prüfung hat die Zeit überschritten, Aufruf gesperrt. Melde das der IT."))
    }, STAND.frist_ms)
    kind.stderr.setEncoding("utf8")
    kind.stderr.on("data", (stueck) => { fehlertext += stueck })
    kind.stdout.setEncoding("utf8")
    kind.stdout.on("data", (stueck) => { ausgabe += stueck })
    kind.on("error", (fehler) => {
      clearTimeout(uhr)
      sperre(new Error(`Leitplanken: Prüfung nicht möglich, Aufruf gesperrt (${fehler.code || fehler.name}). Melde das der IT.`))
    })
    kind.on("close", (code) => {
      clearTimeout(uhr)
      if (code === 0) ok(null)
      else if (code === FRAGE) {
        let antwort = null
        try { antwort = JSON.parse(ausgabe) } catch { antwort = null }
        if (typeof antwort?.meldung === "string" && Array.isArray(antwort?.regeln) && antwort.regeln.length) ok(antwort)
        else sperre(new Error("Leitplanken: Prüfung fehlgeschlagen, Aufruf gesperrt (Freigabe unlesbar). Melde das der IT."))
      }
      else if (code === 2 && fehlertext.trim()) sperre(new Error(fehlertext.trim()))
      else sperre(new Error(`Leitplanken: Prüfung fehlgeschlagen, Aufruf gesperrt (Ausgang ${code}). Melde das der IT.`))
    })
    kind.stdin.on("error", () => {})
    kind.stdin.end(JSON.stringify(eingabe))
  })
}

// Ergebnis von regelstand.py als {regelstand, meldung, kontext}; wirft nie, null bei jedem Fehler.
function regelstand() {
  return new Promise((ok) => {
    let kind, aus = ""
    try {
      kind = spawn(STAND.python, STAND.regelstand, { stdio: ["ignore", "pipe", "ignore"] })
    } catch {
      ok(null)
      return
    }
    const uhr = setTimeout(() => { kind.kill("SIGKILL"); ok(null) }, STAND.frist_ms)
    kind.stdout.setEncoding("utf8")
    kind.stdout.on("data", (stueck) => { aus += stueck })
    kind.on("error", () => { clearTimeout(uhr); ok(null) })
    kind.on("close", () => {
      clearTimeout(uhr)
      try { ok(JSON.parse(aus)) } catch { ok(null) }
    })
  })
}

// Fragt die Person für genau diesen Aufruf; wirft bei Nein, wie OpenCode es für eine Sperre erwartet.
async function freigabe(ctx, event, antwort) {
  await ctx.permission.assert({
    sessionID: event.sessionID,
    agent: event.agent,
    source: { type: "tool", messageID: event.messageID, id: event.id },
    action: AKTION,
    resources: antwort.regeln,
    metadata: { required: true, meldung: antwort.meldung },
  })
}

export default {
  id: "mentor-skills-guardrails",
  async setup(ctx) {
    let fragen = false  // erst, wenn der Hook evaluate sitzt: sonst könnte eine Regel der Person die Frage überspringen
    try {
      if (typeof ctx.permission?.assert === "function" && typeof ctx.permission?.hook === "function") {
        await ctx.permission.hook("evaluate", async (event) => {
          if (event.action !== AKTION) return
          event.effect = "ask"
          event.message = event.metadata?.meldung
        })
        fragen = true
      }
    } catch {
      fragen = false
    }
    await ctx.tool.hook("execute.before", async (event) => {
      if (!STAND.werkzeuge.includes(event.tool)) return
      const antwort = await frage({ tool: event.tool, input: event.input ?? {} })
      if (antwort === null) return
      if (!fragen) throw new Error(`${antwort.meldung} ${antwort.ohne_person}`.trim())
      await freigabe(ctx, event, antwort)
    })
    try {
      if (typeof ctx.session?.hook !== "function") return
      const stand = regelstand()
      let gesagt = false  // nur einmal: sonst wiederholt das Modell die Warnung in jeder Antwort
      await ctx.session.hook("context", async (event) => {
        const ergebnis = await stand
        if (gesagt || !ergebnis?.kontext || !Array.isArray(event?.system)) return
        gesagt = true
        event.system.push({ type: "text", text: ergebnis.kontext })
      })
    } catch {
      // nur melden: ohne Hook für den Kontext bleibt die Meldung beim Toast und im Protokoll
    }
  },
}
