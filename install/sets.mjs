// Which skillsets the user asked for: node install/<agent>.mjs [coach] [assistant] [guardrails]
// [backoffice], any combination; none means coach and assistant (as older guides say).
// A set's skills are the entries in plugins/mentor-skills-<set>/skills plus plugins/mentor-skills-base/skills,
// which every set needs (the Claude plugins declare it as a dependency, 5zh). Only their names count; the
// entries are copies of skills/<area>/<name> (scripts/skripte_spiegeln.py, 1fu).
import { globSync, readdirSync } from "node:fs";
import { basename, dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

export const repo = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const SETS = ["coach", "assistant", "guardrails", "backoffice"];
const DEFAULT = ["coach", "assistant"];

export function chosenSets(argv = process.argv.slice(2)) {
  const wrong = argv.filter((a) => !SETS.includes(a));
  if (wrong.length) {
    console.error(`mentor-skills: unknown skillset "${wrong.join(" ")}". ` +
      `Use any of ${SETS.join(", ")}, or nothing for coach and assistant.`);
    process.exit(2);
  }
  const sets = argv.length ? SETS.filter((s) => argv.includes(s)) : DEFAULT;
  const real = globSync("skills/*/*/SKILL.md", { cwd: repo }).map((p) => basename(dirname(p)));
  const skills = [...new Set(["base", ...sets].flatMap((s) =>
    readdirSync(join(repo, "plugins", `mentor-skills-${s}`, "skills"))))]
    .filter((name) => real.includes(name)).sort();
  // Entry points only the user starts (ADR 0011): setup plus the entry of each chosen set.
  const entries = ["setup", ...sets];
  return { skills, entries };
}
