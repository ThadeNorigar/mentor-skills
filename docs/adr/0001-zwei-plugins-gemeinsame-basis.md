# 0001 Zwei Plugins aus einem Repo, gemeinsame Basis

**Status:** angenommen, 17.11.2026 (Adrian). Ergänzt 22.12.2026: drittes Plugin `mentor-skills-guardrails` mit derselben Basis (ADR 0017, mentor-skills-q62.1). Ergänzt 25.12.2026: viertes Plugin `mentor-skills-backoffice` mit derselben Basis (Spec `docs/specs/2026-12-16-backoffice.md`, mentor-skills-83b.4).

## Kontext

Neben dem Coaching-Kern wünscht Adrian Assistenz-Fähigkeiten: Mails, Datenanalyse,
Präsentationen, KI-Zugang (AWS/Azure), DSGVO-Check, Anonymisierung, Bild/Stimme/Video.
Ein einzelnes Plugin mit rund 35 Skills verwässert den Coach-Kern.

## Entscheidung

Ein Repo `mentor-skills`, drei Skill-Ordner `skills/base/`, `skills/assistant/`,
`skills/coach/`, daraus zwei Plugins: `mentor-skills-assistant` (Basis + Assistent) und
`mentor-skills-coach` (Basis + Coach).

Bauart (27.11.2026, Bead mentor-skills-h9m.1): Jedes Plugin hat einen eigenen Ordner
`plugins/<name>/` mit `.claude-plugin/plugin.json` (nm6.29: `"source": "./"` mit Skill-Liste
scheitert in claude.ai). Sein Ordner `skills/` enthält nur Symlinks auf `skills/base/*` und
den eigenen Bereich (Entscheidung Adrian, 27.11.2026). `scripts/check.py` prüft, dass jeder
Basis-Skill in beiden Plugins liegt und jeder Eintrag ein Symlink ist.

## Folgen

- Basis-Skills werden nur einmal gepflegt.
- Geprüft (nm6.3, 19.11.2026): Sind beide Plugins installiert, zeigt Claude Code einen
  Basis-Skill einmal, mit dem Präfix des ersten Plugins.
- Geprüft (h9m.1, 27.11.2026, Claude Code 2.1.319): Die Installation aus dem lokalen
  Marketplace kopiert den Symlink als echte Datei in den Plugin-Cache; ein Probe-Basis-Skill
  erscheint mit beiden Plugins einmal und springt an.
  **Widerlegt für GitHub (5zh, 27.12.2026, 2.1.319 und 2.1.322):** Das galt nur für den lokalen
  Ordner, aus dem Claude Code direkt liest. Von GitHub installiert, liest es die Kopien im Cache und
  zeigt jeden Basis-Skill einmal je Plugin. Beleg: `docs/research/2026-12-27-basis-skills-doppelt.md`.
- Geprüft (h9m.12, 04.12.2026, Adrian): Der Marketplace-Sync in claude.ai löst Symlinks auf.
  Ein Probe-Skill, der nur über einen Symlink im Plugin-Ordner lag, kam an, wurde geladen und
  antwortete mit Marker, genau wie die Kontrolle mit echter Datei.
- Geprüft (h9m.10, 04.12.2026, skills 1.10.1): `npx skills add` findet trotz Symlinks jeden der
  18 Skills genau einmal, abgesichert in `tests/test_verteilung.py`. Codex dagegen verwirft beim
  Plugin-Install die Symlinks; es installiert deshalb über `npx skills` (ADR 0002).
