"""Skripte der Skills als Kopien ihrer Quelle (mentor-skills-ydk).

npx skills@1.10.1 übernimmt keine Symlinks; Codex, OpenCode, Goose, Mistral Vibe und Kiro bekämen
die Skills sonst ohne ihre Skripte. Darum liegen unter skills/<bereich>/<skill>/scripts/ Kopien.
Die Quelle bleibt backoffice/ und guardrails/ (bzw. das eigene Skript eines anderen Skills).
Ändern nur an der Quelle, dann spiegeln:

    uv run python scripts/skripte_spiegeln.py            # Kopien schreiben
    uv run python scripts/skripte_spiegeln.py --pruefen  # nur melden, Exit 1 bei Abweichung

check.py ruft `abweichungen` auf. Neuer Skill mit fremdem Skript: Eintrag in SPIEGEL.
"""

from __future__ import annotations

import filecmp
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

BO = "skills/backoffice"
GR = "skills/guardrails"
EINRICHTUNG = ("backoffice/einrichtung.py", "backoffice/vorgang.py", "backoffice/beispielfirma")
CHECK_RULES = f"{GR}/team-rules/scripts/check_rules.py"

# Skill-Ordner -> Quellen; jede Quelle landet unter <skill>/scripts/<ihr Name>.
SPIEGEL: dict[str, tuple[str, ...]] = {
    f"{BO}/backoffice": EINRICHTUNG,
    f"{BO}/backoffice-setup": ("backoffice/einrichtung.py", "backoffice/beispielfirma"),
    f"{BO}/backoffice-request": (*EINRICHTUNG, "backoffice/mailtext.py"),
    f"{BO}/backoffice-follow-up": (*EINRICHTUNG, "backoffice/mailtext.py"),
    f"{BO}/backoffice-order": EINRICHTUNG,
    f"{BO}/backoffice-quote": (*EINRICHTUNG, "backoffice/angebot.py", "backoffice/geld.py"),
    f"{BO}/backoffice-contract": (*EINRICHTUNG, "backoffice/angebot.py", "backoffice/geld.py",
                                  "backoffice/vertrag.py"),
    f"{BO}/backoffice-project": (*EINRICHTUNG, "backoffice/zeiterfassung.py", "backoffice/geld.py"),
    f"{GR}/guardrails": ("guardrails",),
    f"{GR}/team-rules": ("guardrails",),
    f"{GR}/audit": ("guardrails",),
    f"{GR}/rollout": ("guardrails", CHECK_RULES),
    f"{GR}/model-register": ("guardrails", CHECK_RULES),
}

# Nicht mitkopiert: die Beispiel-Regelwerke samt erwarteter Pakete (nur für Tests und check.py, kein
# Skill liest sie). Bytecode zählt auf keiner Seite.
NICHT_KOPIERT = ("beispiele",)
BYTECODE = ("__pycache__", "*.pyc")


def _dateien(ordner: Path, ohne: tuple[str, ...] = ()) -> set[Path]:
    """Dateien unter ordner ohne Bytecode und ohne Teile namens `ohne`."""
    alle = {p.relative_to(ordner) for p in ordner.rglob("*") if p.is_file()}
    return {p for p in alle if not ({"__pycache__", *ohne} & set(p.parts)) and p.suffix != ".pyc"}


def _gleich(a: Path, b: Path) -> bool:
    """Gleicher Inhalt und gleiches Ausführungsrecht."""
    return filecmp.cmp(a, b, shallow=False) and (a.stat().st_mode & 0o111) == (b.stat().st_mode & 0o111)


def ziel(skill: str, quelle: str) -> str:
    return f"{skill}/scripts/{Path(quelle).name}"


def kopie_von(skill_ordner: Path, name: str, root: Path = ROOT) -> str | None:
    """Quelle der Kopie scripts/<name> im Skill, None ohne Eintrag in SPIEGEL."""
    skill = Path(skill_ordner).resolve().relative_to(Path(root).resolve()).as_posix()
    return next((q for q in SPIEGEL.get(skill, ()) if Path(q).name == name), None)


def _eintraege(root: Path):
    """(skill, quelle) je Kopie, deren Skill-Ordner es gibt."""
    return [(skill, quelle) for skill, quellen in SPIEGEL.items() if (root / skill).is_dir() for quelle in quellen]


def _abweichung(root: Path, skill: str, quelle: str) -> list[str]:
    rel, src, dst = ziel(skill, quelle), root / quelle, root / ziel(skill, quelle)
    if dst.is_symlink():
        return [f"{rel}: symlink, copy the file instead (scripts/skripte_spiegeln.py)"]
    if not src.exists():
        return [f"{rel}: source {quelle} missing, fix SPIEGEL in scripts/skripte_spiegeln.py"]
    if src.is_dir():
        if not dst.is_dir():
            return [f"{rel}: copy of {quelle} missing"]
        soll, ist = _dateien(src, NICHT_KOPIERT), _dateien(dst)
        return ([f"{rel}/{p}: copy of {quelle}/{p} missing" for p in sorted(soll - ist)]
                + [f"{rel}/{p}: not in {quelle}, remove it" for p in sorted(ist - soll)]
                + [f"{rel}/{p}: differs from {quelle}/{p}" for p in sorted(soll & ist) if not _gleich(src / p, dst / p)])
    if not dst.is_file():
        return [f"{rel}: copy of {quelle} missing"]
    return [] if _gleich(src, dst) else [f"{rel}: differs from {quelle}"]


def abweichungen(root: Path = ROOT) -> list[str]:
    """Jeder Symlink unter skills/ und jede Kopie, die fehlt oder nicht ihrer Quelle gleicht."""
    root = Path(root)
    eigene = {root / ziel(s, q) for s, q in _eintraege(root)}
    errs = [f"{p.relative_to(root)}: symlink, copy the file instead (scripts/skripte_spiegeln.py)"
            for p in sorted((root / "skills").rglob("*")) if p.is_symlink() and p not in eigene]
    for skill, quelle in _eintraege(root):
        errs += _abweichung(root, skill, quelle)
    return errs


def spiegeln(root: Path = ROOT) -> list[str]:
    """Schreibt jede abweichende Kopie neu aus ihrer Quelle; gibt die neu geschriebenen Ziele zurück."""
    root = Path(root)
    geschrieben = []
    for skill, quelle in _eintraege(root):
        src, dst = root / quelle, root / ziel(skill, quelle)
        if not src.exists() or not _abweichung(root, skill, quelle):
            continue  # fehlende Quelle meldet abweichungen
        if dst.is_symlink() or dst.is_file():
            dst.unlink()
        elif dst.is_dir():
            shutil.rmtree(dst)
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns(*BYTECODE, *NICHT_KOPIERT))
        else:
            shutil.copy2(src, dst)
        geschrieben.append(ziel(skill, quelle))
    return geschrieben


def main(argv: list[str]) -> int:
    if "--pruefen" in argv:
        errs = abweichungen(ROOT)
        print("\n".join(errs) if errs else "Kopien gleich ihrer Quelle.")
        return 1 if errs else 0
    geschrieben = spiegeln(ROOT)
    print("\n".join(f"geschrieben: {z}" for z in geschrieben) if geschrieben else "Nichts zu tun.")
    rest = abweichungen(ROOT)
    if rest:
        print("\n".join(rest))
    return 1 if rest else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
