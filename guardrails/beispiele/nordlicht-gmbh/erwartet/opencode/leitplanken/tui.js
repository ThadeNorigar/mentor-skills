// Erzeugt vom Compiler der Leitplanken aus rules.yaml. Nicht von Hand ändern.
// Oberflächen-Teil des Leitplanken-Plugins für OpenCode 2.x (mentor-skills-q62.22). Vorlage des Compilers: Er
// setzt STAND ein und legt die Datei als tui.js neben index.js nach /etc/opencode/leitplanken/. Die Oberfläche lädt
// den Teil für jedes Plugin, das ihr Server lädt; eigene id je Teil (docs/research/2026-12-25-sessionstart-regelstand.md).
//
// Beim Start fragt der Teil regelstand.py (mit --still: das Protokoll schreibt der Server-Teil) und zeigt eine
// Meldung als Toast. Meldet nur, sperrt nichts, wirft nie.
import { spawn } from "node:child_process"

const STAND = {"python": "python3", "regelstand": ["/etc/claude-code/mentor-skills-guardrails/regelstand.py", "--agent", "opencode"], "frist_ms": 10000}

function zeige(context, meldung) {
  try {
    context.ui.toast.show({ title: "Leitplanken", message: meldung, variant: "warning", duration: 15000 })
  } catch {
    // ohne Oberfläche keine Meldung
  }
}

export default {
  id: "mentor-skills-guardrails.tui",
  setup(context) {
    let kind, aus = ""
    try {
      kind = spawn(STAND.python, [...STAND.regelstand, "--still"], { stdio: ["ignore", "pipe", "ignore"] })
    } catch (fehler) {
      zeige(context, `Leitplanken: Regelstand nicht prüfbar (${fehler.code || fehler.name}). Melde das der IT.`)
      return
    }
    const uhr = setTimeout(() => kind.kill("SIGKILL"), STAND.frist_ms)
    kind.stdout.setEncoding("utf8")
    kind.stdout.on("data", (stueck) => { aus += stueck })
    kind.on("error", (fehler) => {
      clearTimeout(uhr)
      zeige(context, `Leitplanken: Regelstand nicht prüfbar (${fehler.code || fehler.name}). Melde das der IT.`)
    })
    kind.on("close", () => {
      clearTimeout(uhr)
      try {
        const ergebnis = JSON.parse(aus)
        if (ergebnis.meldung) zeige(context, ergebnis.meldung)
      } catch {
        // kein Ergebnis: Fehler meldet schon error, eine Zeitüberschreitung bleibt still
      }
    })
  },
}
