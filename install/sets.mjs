// Which skillset the user asked for: node install/<agent>.mjs [assistant|coach], none means both.
// A set's skills are the entries in plugins/mentor-skills-<set>/skills (base plus its own area),
// the same folders the Claude plugins ship. Only their names count: a Windows clone without
// symlink support checks the links out as plain files.
import { globSync, readdirSync } from "node:fs";
import { basename, dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

export const repo = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const SETS = ["assistant", "coach"];

export function chosenSet(argv = process.argv.slice(2)) {
  const wrong = argv.length > 1 || (argv.length === 1 && !SETS.includes(argv[0]));
  if (wrong) {
    console.error(`mentor-skills: unknown skillset "${argv.join(" ")}". ` +
      `Use assistant, coach, or nothing for both.`);
    process.exit(2);
  }
  const sets = argv.length ? argv : SETS;
  const real = globSync("skills/*/*/SKILL.md", { cwd: repo }).map((p) => basename(dirname(p)));
  const skills = [...new Set(sets.flatMap((s) =>
    readdirSync(join(repo, "plugins", `mentor-skills-${s}`, "skills"))))]
    .filter((name) => real.includes(name)).sort();
  // Entry points only the user starts: setup plus the entry of each chosen set.
  const entries = ["setup", ...sets];
  return { skills, entries };
}
