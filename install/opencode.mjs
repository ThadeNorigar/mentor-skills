#!/usr/bin/env node
// mentor-skills for OpenCode: installs all skills globally and denies the model the three
// entry points (setup, assistant, coach), so only the user starts them with @setup etc.
// Run from a clone: node install/opencode.mjs   (again after git pull to update)
import { execFileSync } from "node:child_process";
import { copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const repo = join(dirname(fileURLToPath(import.meta.url)), "..");
const ENTRIES = ["setup", "assistant", "coach"];

execFileSync("npx", ["-y", "skills@1.10.1", "add", repo, "-g", "-a", "opencode", "-s", "*", "-y"],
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
console.log(`mentor-skills: entry points denied to the model in ${file}`);
