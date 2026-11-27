# mentor-skills

Agentenunabhängiges Skillset (offener `SKILL.md`-Standard) für **C-Level-Selbstcoaching**
und einen **persönlichen Assistenten**. Vorbild in Aufbau und Verteilung:
[mattpocock/skills](https://github.com/mattpocock/skills). Zielgruppe: Führungskräfte
mit wenig Zeit, die sich ohne bezahlten Coach selbst entwickeln wollen (Selbstermächtigung).

**Stand:** Spec für Version 1 abgenommen (27.11.2026), Bau im Bead mentor-skills-h9m. Einstieg:
`docs/specs/2026-11-26-mentor-skills-v1.md`, die Skills im Einzelnen in den Anhängen im
gleichnamigen Ordner daneben.

## Aufbau (geplant, siehe ADR 0001)

- `skills/basis/`: in beiden Plugins (Setup mit Vorlagen und Skill-Katalog, KI-Zugang, Datenschutz,
  Eskalationsregel)
- Einstiege: nur `/setup`, `/assistent`, `/coach` ruft der Nutzer auf; alle anderen Skills springen
  von selbst an (ADR 0011)
- `skills/coach/`: Coaching-Kern
- `skills/assistent/`: persönlicher Assistent, bindet vorhandene Skills ein
- `docs/research/`: Recherchen mit Quellen, `docs/adr/`: Entscheidungen, `GLOSSARY.md`: Begriffe

## Harte Regeln

- **Keine fremden Marken als Namen:** nicht „DISG“, „DiSC“, „Insights“, „persolog“, keine
  Insights-Farbnamen (ADR 0004).
- **Kein lizenziertes Material aus Mentor** (`~/SoftwareProjects/Mentor`): keine TTI-/Insights-
  Fragen oder Textbausteine, kein NewWork-Kartenset, keine Personendaten (`ground_truth.json`).
  Methoden nur in eigenen Worten.
- **Keine Personendaten in Beispielen und Tests.** Erfundene Personen.
- Skills schreiben nach `/writing-for-agents`.

## Agent skills

### Issue tracker

Aufgaben liegen in Beads (`bd`), Präfix `mentor-skills-`. See `docs/agents/issue-tracker.md`.

### Triage labels

Die fünf Standard-Rollen, Label = Rollenname. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` und `docs/adr/` im Wurzelverzeichnis. See `docs/agents/domain.md`.

## Git und Beads-Abgleich: Profil Team-maintainer

Dieses Repo wählt ausdrücklich das Profil **Team-maintainer** aus dem Beads-Block oben.
Das Profil „Conservative“ gilt hier nicht. Agenten committen, pushen (`git push`) und
gleichen Beads ab (`bd dolt push`) selbst, sobald die Tests grün sind, ohne eigene
Rückfrage. Dabei nur die eigenen Änderungen committen (`git add -p` oder pfadgenau),
nie Force-Push. Ein Deploy auf Prod braucht weiterhin eine ausdrückliche Freigabe.
