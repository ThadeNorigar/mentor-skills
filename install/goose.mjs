#!/usr/bin/env node
// mentor-skills for Goose: installs the chosen skillset except its entry points (Goose cannot stop
// the model from starting a skill). The entry points (setup plus one per chosen set) become
// recipes, wired as /setup, /coach, /backoffice etc., in a folder Goose never searches on its own.
// Run from a clone that stays in place: node install/goose.mjs [coach] [assistant] [guardrails]
// [backoffice] (none: coach and assistant)
// (again after git pull to update)
import { execFileSync } from "node:child_process";
import { existsSync, globSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { basename, dirname, join } from "node:path";
import { chosenSets, repo } from "./sets.mjs";

const { skills: chosen, entries: ENTRIES } = chosenSets();
const skills = globSync("skills/*/*/SKILL.md", { cwd: repo }).map((p) => join(repo, dirname(p)));
const others = chosen.filter((n) => !ENTRIES.includes(n));

execFileSync("npx", ["-y", "skills@1.10.1", "add", repo, "-g", "-a", "goose", "-s", ...others, "-y"],
  { stdio: "inherit", shell: process.platform === "win32" });

const recipeDir = join(homedir(), ".local", "share", "mentor-skills", "goose");
mkdirSync(recipeDir, { recursive: true });
const ours = ENTRIES.map((name) => {
  const folder = skills.find((p) => basename(p) === name);
  const head = readFileSync(join(folder, "SKILL.md"), "utf8").split("---")[1];
  const description = head.match(/description:\s*>-?\s*\n\s+(.+)/)[1].trim();
  const path = join(recipeDir, `${name}.yaml`);
  writeFileSync(path, [
    "version: 1.0.0",
    `title: ${JSON.stringify(name)}`,
    `description: ${JSON.stringify(description)}`,
    `instructions: ${JSON.stringify(`Read ${join(folder, "SKILL.md")} and follow it exactly. ` +
      `Files it links to lie in ${folder}.`)}`,
    `prompt: ${JSON.stringify(`Start ${name}.`)}`,
    "",
  ].join("\n"));
  return { command: name, recipe_path: path };
});

const configDir = process.platform === "win32"
  ? join(process.env.APPDATA, "Block", "goose", "config")
  : join(process.env.XDG_CONFIG_HOME || join(homedir(), ".config"), "goose");
const configFile = join(configDir, "config.yaml");
const lines = existsSync(configFile) ? readFileSync(configFile, "utf8").split("\n") : [];

// Take out the top-level slash_commands block, keep entries that are not ours.
const start = lines.findIndex((l) => /^slash_commands:/.test(l));
let kept = [];
if (start >= 0) {
  let end = start + 1;
  while (end < lines.length && /^(\s|-|$)/.test(lines[end])) end++;
  const block = lines.slice(start, end).join("\n");
  const inline = block.replace(/^slash_commands:/, "").trim();
  if (inline.startsWith("[")) kept = JSON.parse(inline);
  else {
    const value = (key) => [...block.matchAll(new RegExp(`${key}:\\s*(.+)`, "g"))]
      .map((m) => m[1].trim().replace(/^(["'])(.*)\1$/, "$2"));
    const paths = value("recipe_path");
    kept = value("command").map((command, i) => ({ command, recipe_path: paths[i] }));
  }
  lines.splice(start, end - start);
}
kept = kept.filter((c) => !ours.some((o) => o.command === c.command || o.recipe_path === c.recipe_path));

while (lines.length && lines.at(-1) === "") lines.pop();
lines.push(`slash_commands: ${JSON.stringify([...kept, ...ours])}`, "");
mkdirSync(configDir, { recursive: true });
writeFileSync(configFile, lines.join("\n"));
console.log(`mentor-skills: ${ENTRIES.map((e) => `/${e}`).join(", ")} set up in ${configFile}`);
