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

# Nicht mitkopiert: Bytecode und die Beispiel-Regelwerke samt erwarteter Pakete (nur für Tests und
# check.py, kein Skill liest sie).
UNBEACHTET = ("__pycache__", "*.pyc", "beispiele")


def _dateien(ordner: Path, *ohne: str) -> set[Path]:
    """Dateien unter ordner ohne Bytecode und ohne Teile namens `ohne`."""
    alle = {p.relative_to(ordner) for p in ordner.rglob("*") if p.is_file()}
    return {p for p in alle if not ({"__pycache__", *ohne} & set(p.parts)) and p.suffix != ".pyc"}


def ziel(skill: str, quelle: str) -> str:
    return f"{skill}/scripts/{Path(quelle).name}"


def kopie_von(skill_ordner: Path, name: str, root: Path = ROOT) -> str | None:
    """Quelle der Kopie scripts/<name> im Skill, None ohne Eintrag in SPIEGEL."""
    skill = Path(skill_ordner).resolve().relative_to(Path(root).resolve()).as_posix()
    return next((q for q in SPIEGEL.get(skill, ()) if Path(q).name == name), None)


def abweichungen(root: Path = ROOT) -> list[str]:
    """Jeder Symlink unter skills/ und jede Kopie, die fehlt oder nicht ihrer Quelle gleicht."""
    root = Path(root)
    errs = [f"{p.relative_to(root)}: symlink, copy the file instead (scripts/skripte_spiegeln.py)"
            for p in sorted((root / "skills").rglob("*")) if p.is_symlink()] if (root / "skills").is_dir() else []
    for skill, quellen in SPIEGEL.items():
        if not (root / skill).is_dir():
            continue
        for quelle in quellen:
            rel, src, dst = ziel(skill, quelle), root / quelle, root / ziel(skill, quelle)
            if dst.is_symlink():
                continue  # oben schon gemeldet
            if not src.exists():
                if src.parent != root and not src.parent.is_dir():
                    continue  # Gerüst ohne diesen Quellordner (Probe-Repos in tests/test_check.py)
                errs.append(f"{rel}: source {quelle} missing, fix SPIEGEL in scripts/skripte_spiegeln.py")
                continue
            if src.is_dir():
                if not dst.is_dir():
                    errs.append(f"{rel}: copy of {quelle} missing")
                    continue
                soll, ist = _dateien(src, "beispiele"), _dateien(dst)
                errs += [f"{rel}/{p}: copy of {quelle}/{p} missing" for p in sorted(soll - ist)]
                errs += [f"{rel}/{p}: not in {quelle}, remove it" for p in sorted(ist - soll)]
                errs += [f"{rel}/{p}: differs from {quelle}/{p}" for p in sorted(soll & ist)
                         if not filecmp.cmp(src / p, dst / p, shallow=False)]
            elif not dst.is_file():
                errs.append(f"{rel}: copy of {quelle} missing")
            elif not filecmp.cmp(src, dst, shallow=False):
                errs.append(f"{rel}: differs from {quelle}")
    return errs


def spiegeln(root: Path = ROOT) -> list[str]:
    """Schreibt jede Kopie neu aus ihrer Quelle; meldet, was sich geändert hat."""
    root = Path(root)
    vorher = set(abweichungen(root))
    for skill, quellen in SPIEGEL.items():
        if not (root / skill).is_dir():
            continue
        for quelle in quellen:
            src, dst = root / quelle, root / ziel(skill, quelle)
            if not src.exists():
                continue  # meldet abweichungen
            if dst.is_symlink() or dst.is_file():
                dst.unlink()
            elif dst.is_dir():
                shutil.rmtree(dst)
            dst.parent.mkdir(parents=True, exist_ok=True)
            if src.is_dir():
                shutil.copytree(src, dst, ignore=shutil.ignore_patterns(*UNBEACHTET))
            else:
                shutil.copy2(src, dst)
    return sorted(vorher)


def main(argv: list[str]) -> int:
    if "--pruefen" in argv:
        errs = abweichungen(ROOT)
        print("\n".join(errs) if errs else "Kopien gleich ihrer Quelle.")
        return 1 if errs else 0
    geaendert = spiegeln(ROOT)
    print("\n".join(geaendert) if geaendert else "Nichts zu tun.")
    rest = abweichungen(ROOT)
    print("\n".join(rest))
    return 1 if rest else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
