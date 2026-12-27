#!/usr/bin/env node
// mentor-skills for OpenCode: installs the chosen skillset globally and denies the model its
// entry points (setup plus one per chosen set), so only the user starts them with @setup etc.
// Run from a clone: node install/opencode.mjs [coach] [assistant] [guardrails] [backoffice]
// (none: coach and assistant; again after git pull to update)
import { execFileSync } from "node:child_process";
import { copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { chosenSets, repo } from "./sets.mjs";

const { skills, entries: ENTRIES } = chosenSets();

execFileSync("npx", ["-y", "skills@1.10.1", "add", repo, "-g", "-a", "opencode", "-s", ...skills, "-y"],
  { stdio: "inherit", shell: process.platform === "win32" });

const dir = join(process.env.XDG_CONFIG_HOME || join(homedir(), ".config"), "opencode");
const jsonc = join(dir, "opencode.jsonc");
const file = existsSync(jsonc) ? jsonc : join(dir, "opencode.json");

// JSONC: drop comments and trailing commas outside strings. Comments are lost on write, so keep a backup.
const parse = (text) => JSON.parse(text
  .replace(/("(?:[^"\\]|\\.)*")|\/\/[^\n]*|\/\*[\s\S]*?\*\//g, (m, str) => str ?? "")
  .replace(/("(?:[^"\\]|\\.)*")|,(\s*[}\]])/g, (m, str, end) => str ?? end));

let config = { $schema: "https://opencode.ai/config.json" };
if (existsSync(file)) {
  config = parse(readFileSync(file, "utf8"));
  copyFileSync(file, `${file}.bak`);
}
const rules = (config.permissions ?? []).filter(
  (r) => !(r.action === "skill" && ENTRIES.includes(r.resource)));
for (const name of ENTRIES) rules.push({ action: "skill", resource: name, effect: "deny" });
config.permissions = rules;

mkdirSync(dir, { recursive: true });
writeFileSync(file, JSON.stringify(config, null, 2) + "\n");
console.log(`mentor-skills: entry points blocked for the model in ${file}`);
