# Recherche: Was aus Mentor taugt als Wissensbasis?

Stand 16.11.2026. Sichtung von `~/SoftwareProjects/Mentor` (Flask-App) durch Hilfsagenten.
`.env` nicht gelesen.

| Pfad in Mentor | Was | Brauchbar |
|---|---|---|
| `uploads/impulses_export.zip` → `impulses.json` | 89 Lernimpulse: GROW, SCARF, Shu-Ha-Ri, Situatives Führen, Psychologische Sicherheit, Feedback, Fragetechniken, Change (Kotter/ADKAR), Teamphasen u. a. (~740.000 Zeichen HTML) | **Ja**, in eigenen Worten neu fassen; Grafiken in `uploads/` sind Fremdmaterial |
| `uploads/self_reflection_questionnaire_*.csv`, `SelbstreflektionPerson.csv` | Reifegrad-Selbsteinschätzung, 5 Stufen (Shu/Ha/Ri), Kategorien Prozesse, Leadership, Methoden, Menschen, Selbstführung … | **Ja**, für Standortbestimmung |
| `models.py` (`PersonalDevelopmentPlan`, `LearningActivity`, `DevelopmentPlanNote`), `blueprints/plans.py` | Felder des Entwicklungsplans: Vorhaben, Nutzen, Ressourcen, Zeitplan, Reflexion, Status | **Ja**, als Schema |
| `templates/coaching_prompt_generator.html` | 8 Personas, 10 Fallkarten (Kündigungswunsch, Burnout, Low Performance …) | **Ja**, für Rollenspiel |
| `static/coaching-tools/dysfunktionen_seismograph.html` | Team-Diagnose nach Lencioni | teilweise |
| `data/disg/*`, `disg_modell.py`, `disg_rad.py`, `data/disg/forschung/` | TTI-DISG-Fragen, Rechenweg, EQ, Motivatoren | **nur als Idee**; Fragentexte lizenziert. `ground_truth.json` enthält echte TTI-Werte von 13 Personen: **nie übernehmen** |
| `insights_*.py` | Import/Auswertung von Insights-PDFs | Struktur als Vorlage für Reports; Bausteine sind TTI-Text |
| `data/newwork/karten.json` | NewWork-Matrix 5×12 | **nein**, lizenziert |
| `question_catalogs/*.json` | nur ID-Listen | nein |

## Lizenz und Marken

„Insights“, „Talent Insights“, TriMetrix EQ und DISG nach TTI sind fremde Marken; Fragen,
Bausteine und Rechenweg stammen aus lizenziertem Material. NewWork-Kartenset ist lizenziert.
Siehe ADR 0004.

## Fazit

Mentor deckt Standortbestimmung, Entwicklungsplan-Schema, Methodenwissen und Rollenspiel-Fälle
ab. Es fehlen: Tagebuch-Methodik, Reports außerhalb Insights, Gesprächsleitfäden je Phase,
jeglicher Inhalt in Markdown (alles JSON/CSV/HTML/DB, muss extrahiert und bereinigt werden).
