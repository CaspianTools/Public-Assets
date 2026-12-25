#!/usr/bin/env node
// Builds .claude-plugin/marketplace.json, the list Claude reads to offer our
// skills, from the folders in caspiantools/plugins/. A skill that lands there
// in the right shape is listed by itself; the rules are in CLAUDE.md.
//
//   node scripts/build-marketplace.mjs              rewrite marketplace.json
//   node scripts/build-marketplace.mjs --validate   only check every skill; writes nothing.
//                                                   Run this before committing a skill.
//
// No dependencies, and no timestamps in the output.

import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(fileURLToPath(new URL('.', import.meta.url)), '..');
const FOLDER = 'caspiantools/plugins';
const OUT = join(ROOT, '.claude-plugin', 'marketplace.json');

const errors = [];
const git = (...args) => {
  try {
    return execFileSync('git', args, { cwd: ROOT, encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] });
  } catch {
    return '';
  }
};

// No folder means no public skills; the list is then empty.
const folders = (existsSync(join(ROOT, FOLDER)) ? readdirSync(join(ROOT, FOLDER), { withFileTypes: true }) : [])
  .filter((entry) => entry.isDirectory())
  .map((entry) => entry.name)
  .sort();

const plugins = [];
for (const folder of folders) {
  const path = `${FOLDER}/${folder}`;
  const fail = (message) => errors.push(`${path}: ${message}`);
  if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(folder)) fail('the folder name must be lowercase words joined by hyphens');

  let manifest;
  try {
    manifest = JSON.parse(readFileSync(join(ROOT, path, '.claude-plugin', 'plugin.json'), 'utf8'));
  } catch (error) {
    fail(`.claude-plugin/plugin.json is missing or not valid JSON (${error.message})`);
    continue;
  }
  if (manifest.name !== folder) fail(`plugin.json is named "${manifest.name}"; it must match the folder`);
  if (!/^\d+\.\d+\.\d+$/.test(manifest.version ?? '')) fail('plugin.json needs a version like 1.0.0');
  if (!manifest.description) fail('plugin.json needs a description');
  if (!existsSync(join(ROOT, path, 'README.md'))) fail('README.md is missing');
  if (existsSync(join(ROOT, path, 'bin'))) fail('a bin/ folder stops Claude from installing the skill');

  const skillsDir = join(ROOT, path, 'skills');
  const skills = existsSync(skillsDir)
    ? readdirSync(skillsDir, { withFileTypes: true }).filter((entry) => entry.isDirectory())
    : [];
  if (!skills.length) fail('there is no skills/<name>/SKILL.md');
  for (const { name } of skills) {
    const file = join(skillsDir, name, 'SKILL.md');
    const head = existsSync(file) ? readFileSync(file, 'utf8').match(/^---\r?\n([\s\S]*?)\r?\n---/)?.[1] : null;
    if (!head) {
      fail(`skills/${name}/SKILL.md is missing or has no frontmatter`);
      continue;
    }
    if (head.match(/^name:\s*(.*?)\s*$/m)?.[1] !== name) fail(`skills/${name}/SKILL.md must have "name: ${name}"`);
    if (!/^description:\s*\S/m.test(head)) fail(`skills/${name}/SKILL.md needs a description`);
  }

  // People only get an update when the version goes up.
  const before = git('show', `HEAD:${path}/.claude-plugin/plugin.json`);
  const changed = git('status', '--porcelain', '--', path);
  if (before && changed && JSON.parse(before).version === manifest.version) {
    fail(`files changed but the version is still ${manifest.version}; raise it in plugin.json`);
  }

  plugins.push({ name: folder, description: manifest.description, source: `./${path}` });
}

if (errors.length) {
  console.error(errors.map((error) => `✗ ${error}`).join('\n'));
  process.exit(1);
}

if (process.argv.includes('--validate')) {
  console.log(`All ${plugins.length} skill(s) are ready for the marketplace: ${folders.join(', ')}`);
} else {
  const marketplace = {
    name: 'caspian-tools',
    owner: { name: 'Caspian Tools', url: 'https://caspiantools.com' },
    metadata: { description: 'Skills for Claude by Caspian Tools.' },
    plugins,
  };
  writeFileSync(OUT, `${JSON.stringify(marketplace, null, 2)}\n`);
  console.log(`Wrote marketplace.json (${plugins.length} skill(s)).`);
}
