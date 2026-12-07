# Basis-Skill `ai-access`

Dieser Anhang ist **ersetzt durch skills/base/ai-access/SKILL.md** (mentor-skills-h9m.4, 30.11.2026). Gültig ist der
Skill-Text. Verweise anderer Anhänge auf Abschnitte dieser Datei gelten für den Skill-Text.

Entschieden in mentor-skills-nm6.30 (26.11.2026)

## Was ein Skill im Agenten prüfen kann

Ein Skill ist nur Anweisungstext. Er prüft nur, was die Werkzeuge des Agenten hergeben (Dateien
lesen, Befehle ausführen).

| Prüfpunkt | Automatisch? | Wie | Grenze |
|---|---|---|---|
| **Agent** | teilweise | Modell kennt meist seinen Agenten aus dem eigenen Systemtext; einzelne Umgebungsvariablen (z. B. in Claude Code) | Selbstauskunft, kein Beleg. Immer vom Nutzer bestätigen lassen. |
| **Modell-Anbieter und Endpunkt** | teilweise, nur volle Agenten | nur benannte Felder lesen: Claude Code `CLAUDE_CODE_USE_BEDROCK`, `AWS_REGION`, `ANTHROPIC_BEDROCK_REGION_PREFIX=eu`; OpenCode `opencode.json` Feld `baseURL`; Vibe CLI `config.toml` Feld `api_base`; Goose Anbieter-Eintrag in seiner Konfiguration | Desktop-Apps lesen oft nur den Arbeitsordner (ADR 0003), die Konfiguration des Agenten liegt außerhalb. Claude Desktop 3P: Konfiguration im App-Profil, Cowork in einer VM, vom Skill aus nicht lesbar. |
| **Region** | teilweise | aus dem Endpunkt: `eu.`-Profil statt `global.` (Bedrock), `eu-central-1`, `api.eu.mistral.ai`, Adresse von Scaleway oder IONOS | Die Adresse zeigt, wohin der Agent schickt, nicht wer dort rechnet (Mistral nutzt Microsoft, Google, CoreWeave; nm6.23). Azure „Data Zone EU“ steht nicht in der Konfiguration des Agenten. |
| **Modellname** | ja, schwach | Konfiguration oder Selbstauskunft | Sagt nichts über Region, AVV oder Training. Nur zur Plausibilität. |
| **Tarif** (Team statt Pro, Firma statt privat) | nein | – | Steht nur im Konto beim Anbieter. Nutzer bestätigt. |
| **AVV** | nein | – | Vertragsfrage, im Agenten nie sichtbar. Nutzer bestätigt über den Kontotyp. |
| **Training aus** | nein | – | Schalter im Admin-Bereich des Anbieters (Mistral: „Privacy“, API- und Vibe-Schalter getrennt). Nutzer bestätigt. Bei IONOS, Bedrock, Scaleway kein Training laut Anbieter: keine Frage. |
| **Selbstauskunft des Modells** („Wo läufst du?“) | wertlos | – | Ein Modell weiß nicht, wo es gehostet wird. Zählt nie als Beleg. |

Folge: Der Skill erkennt bestenfalls das Paket und liest Endpunkt und Region. AVV, Training und
Tarif bestätigt immer der Nutzer. Der Vermerk hält je Punkt fest, ob er **gelesen** oder
**bestätigt** ist. Im leichten Modus ist alles Bestätigung.

## 1. Zweck

- Prüft im laufenden Agenten, ob der KI-Zugang des Nutzers zu einem **geprüften Paket** passt
  (Paket = Agent + Modell-Anbieter + Tarif).
- Drei Mindestpunkte: **Region** (EU oder wie im Paket beschrieben), **AVV vorhanden**,
  **Training aus** (nm6.10, nm6.15).
- Schreibt das Ergebnis als **Paket-Vermerk** nach `setup/preferences.md`. `privacy` liest
  ihn: Einlesen von Dateien still bei geprüftem Paket (nm6.8).
- Hilft beim **Paketwechsel**: verweist auf die Einstiegsberatung und prüft danach neu (ADR 0009).
- Richtet nichts ein. Die Einrichtung steht auf der Einstiegsberatung.

## 2. Ablauf

1. **Vermerk lesen.** Steht in `setup/preferences.md` ein Vermerk: Paket, Datum, Status kurz
   zeigen, fragen: erneut prüfen oder lassen. Ist `plan_list_version` älter als das Datum der
   mitgelieferten `plans.md`, das sagen und erneutes Prüfen empfehlen. Kein Schreibzugriff: weiter
   mit Schritt 8.
2. **Paket erkennen.** Agent und Anbieter vermuten (Selbstauskunft, dann benannte Felder). Als
   Vorschlag zeigen: „Du arbeitest vermutlich mit <Agent> und <Anbieter>, also Paket <Name>. Stimmt
   das?“ Der Nutzer bestätigt oder wählt aus `plans.md`.
3. **Endpunkt und Region lesen**, nur in Agenten mit Datei- und Befehlszugriff. Nur die benannten
   Felder, nie ganze Dateien oder die ganze Umgebung ausgeben, Schlüssel nur als „gesetzt“ oder
   „fehlt“. Treffer: **gelesen**. Nicht lesbar: als Frage an den Nutzer, mit dem Ort, wo er es sieht.
4. **Tarif bestätigen lassen**, wenn das Paket einen verlangt. Verbrauchertarife sind ungeeignet
   (nm6.15): klar sagen, warum.
5. **AVV über den Kontotyp fragen:** „Läuft dein Konto auf eine Firma oder als Geschäftskunde?“ Dazu
   je Anbieter ein Satz, woher der AVV kommt (aus `plans.md`; bei Mistral, AWS, IONOS, Azure Teil
   des Vertrags, kein eigener Schritt).
6. **Training aus bestätigen lassen**, nur bei Anbietern mit Schalter (Mistral), mit Pfad zum Schalter.
7. **Ergebnis und Vermerk.**
   - Alle Punkte erfüllt: `status: checked`, Vermerk schreiben, ein Satz: „Geprüft. Dateien liest der
     Assistent ab jetzt ohne Hinweis ein.“
   - Ein Punkt fehlt: `status: mismatch`, fehlenden Punkt und einen nächsten Schritt nennen (Schalter
     aus, `eu.`-Profil wählen). Weiterarbeiten bleibt erlaubt. Vermerk trotzdem schreiben.
   - Gelesen widerspricht bestätigt (Nutzer sagt EU, Konfiguration zeigt `global.`): die Konfiguration
     gilt, den Widerspruch offen nennen.
   - Zurück an den Aufrufer (`/setup` weist danach auf `/assistant` hin, nm6.28).
8. **Leichter Modus** (Chat-Oberfläche, keine Ablage):
   - Nichts lesbar, alles Bestätigung (Schritte 2, 4 bis 6 als Fragen).
   - Kein Vermerk in der Ablage. Stattdessen eine Zeile für den Kopierblock von `/setup`:
     „Paket geprüft: <Name>, <Datum>“. `privacy` liest sie wie den Vermerk.
   - Fehlt ein Punkt: keine Zeile, dafür der fehlende Punkt und der Link zur Einstiegsberatung.
9. **Unbekanntes Paket** (nicht in `plans.md`, z. B. ein eigenes Modell, das ein Dienstleister für
   die Firma betreibt; ein Gateway der IT vor dem Modell eines anderen Anbieters ist das Paket
   Company gateway):
   - Region, AVV und Training aus als Fragen stellen, mit einem Satz Erklärung je Punkt.
   - Bestätigt der Nutzer alle drei: `status: checked`, `plan: unknown`, `note`: „vom Nutzer bestätigt“.
   - Bekannt ungeeignet (Verbrauchertarife): `status: mismatch`, Grund in einem Satz, Link zur
     Einstiegsberatung. Nicht blockieren.
10. **Paketwechsel** (der Nutzer sagt es oder ruft `/setup` erneut auf): Link zur Einstiegsberatung
    für die Einrichtung, danach Schritte 2 bis 7. Der alte Vermerk wird ersetzt, nicht ergänzt.

## 3. Eingaben

- `setup/preferences.md`: bestehender Vermerk, Nutzersprache (ADR 0008).
- **`plans.md` im Skill-Ordner von `ai-access`:** je Paket Name, Agent, Anbieter, Tarif, erwarteter
  Endpunkt und Region, Herkunft des AVV (ein Satz), Trainingsschalter ja/nein, Prüfdatum. Gepflegt
  zusammen mit der Einstiegsberatung. Sonderfälle:
  - Claude Team: geprüft, Region „USA (SCC)“.
  - Goose + Scaleway: geprüft erst, wenn der AVV belegt ist; bis dahin bestätigt der Nutzer den AVV
    selbst, `note`: „AVV vom Nutzer bestätigt“.
- Benannte Konfigurationsfelder des Agenten, nur lesend, nur in vollen Agenten.
- Antworten des Nutzers auf drei bis fünf Fragen.
- Kein Netzabruf. Die Einstiegsberatung wird nur verlinkt.

## 4. Ablage: Paket-Vermerk in `setup/preferences.md`

Eigener Abschnitt, Feldnamen englisch, Text in Nutzersprache (nm6.7). Beispiele erfunden.

| Feld | Inhalt | Beispiel |
|---|---|---|
| `plan` | Paketname aus `plans.md` oder `unknown` | `Goose + Scaleway` |
| `plan_list_version` | Prüfdatum der `plans.md`, gegen die geprüft wurde | `2026-11-19` |
| `agent` | Agent, wie bestätigt | `Goose Desktop` |
| `model_provider` | Modell-Anbieter | `Scaleway` |
| `endpoint` | Adresse oder Profil ohne Schlüssel, oder `not readable` | `api.eu.mistral.ai` |
| `region` | Ort + `read` / `confirmed` | `Paris (read)` |
| `dpa` | `confirmed` / `missing` | `confirmed` |
| `training_off` | `confirmed` / `not applicable` / `missing` | `not applicable` |
| `status` | `checked` / `mismatch` | `checked` |
| `date` | Datum der Prüfung | `2026-11-26` |
| `note` | ein Satz in doppelten Anführungszeichen (er enthält oft einen Doppelpunkt), z. B. „USA (SCC)“, „vom Nutzer bestätigt“ | „AVV vom Nutzer bestätigt.“ |

- `privacy` liest nur `status` (im leichten Modus die Zeile „Paket geprüft“).
- Der Vermerk verfällt nicht. Neu geprüft wird bei Paketwechsel oder neuerer `plans.md` (Schritt 1).
- Nie Schlüssel, Kontonummern oder Kontonamen im Vermerk.

## 5. Wann aufgerufen

- **Von `/setup`** als letzter Schritt (nm6.28), auch im leichten Modus.
- **Nach dem Hinweis von `privacy`**, wenn Vermerk oder Zeile fehlen oder `status` nicht `checked`
  ist, einmal je Sitzung. Der Hinweis nennt einen Satz in Nutzersprache („Sag ‚prüf meinen
  KI-Zugang‘“), nicht den Befehl `/ai-access` (ADR 0011).
- **Selbst**, wenn der Nutzer nach dem Datenschutz seines KI-Zugangs fragt oder einen Wechsel nennt.
- `privacy` erkennt keinen Paketwechsel von selbst. Nicht bei jeder Sitzung, nicht still im Hintergrund.

## 6. Grenzen

- **Keine Rechtsberatung.** Der Skill prüft gegen `plans.md`, er beurteilt keine Verträge.
  Rechtsfragen gehen an die Eskalationsregel.
- **Kein Beleg über den Betreiber.** Eine EU-Adresse zeigt den Ort, nicht wer nach US-Recht zugreifen
  kann (ADR 0010). Bekannter US-Bezug steht in `note`, ändert den Status nicht.
- **Bestätigt ist nicht geprüft.** Der Skill sagt einmal klar, welche Punkte nur auf der Angabe des
  Nutzers beruhen.
- **Keine Einrichtung.** Kein Schalter, kein Schlüssel, keine Konfigurationsdatei wird geändert.
- **Keine Geheimnisse ausgeben.** Nur benannte Felder, Schlüssel nur „gesetzt“ oder „fehlt“.
- **Keine Werkzeug-, Kosten- oder Paketempfehlung.** Werkzeuge: Skill-Katalog in `/setup`;
  Pakete und Kosten: Einstiegsberatung.
- **Keine Datenschutz-Kurzregel.** Skills mit Datenübergängen tragen drei Zeilen Datenschutz als
  Rückfall. `ai-access` braucht sie nicht: Es liest nur Konfiguration und schreibt nur den eigenen
  Vermerk.
- Setzt nichts voraus, was nur US-Agenten können (ADR 0010): Der Ablauf geht auch ganz ohne lesbare
  Konfiguration, nur über Fragen.

## 7. Frontmatter

```yaml
---
name: ai-access
description: >-
  Check whether the user's AI access (agent, model provider, plan tier) matches a checked plan from plans.md: EU region, data processing agreement, training off. Records the result in setup/preferences.md. Use at the end of /setup, after the privacy skill reports a missing plan check, or when the user says things like "check my AI access", "is my AI GDPR-compliant?", "is my data safe with this AI?" or "I switched to another agent, model or provider".
---
```

- **Selbststart erlaubt:** kein `disable-model-invocation`, kein `allow_implicit_invocation: false`,
  kein `permission.skill … deny`.
- Begründung: Nach ADR 0011 springen alle Skills außer den drei Einstiegen von selbst an, ADR 0002
  sperrt nur Skills, die nie von selbst starten dürfen. `ai-access` ändert nur den eigenen Vermerk und
  fragt vor jeder Bestätigung; ein falscher Start kostet eine Rückfrage. Der Nutzer kennt den Namen
  meist nicht und fragt in eigenen Worten.
- Ob die Beschreibung zuverlässig anspringt, prüft nm6.37.
