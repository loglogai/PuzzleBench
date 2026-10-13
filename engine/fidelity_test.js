#!/usr/bin/env node
'use strict';
/*
 * Replays upstream PuzzleScript's recorded play sessions (src/tests/resources/testdata.js) through the
 * daemon protocol and checks the final level state matches. Proves psd.js does not drift from the engine.
 *
 *   node engine/fidelity_test.js [--limit N] [--filter substring]
 *
 * testdata.js is fetched once from the pinned upstream commit into engine/.cache/.
 */
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const { spawn } = require('child_process');
const readline = require('readline');

const COMMIT = fs.readFileSync(path.join(__dirname, 'vendor', 'VENDOR.md'), 'utf8').match(/Commit: ([0-9a-f]{40})/)[1];
const CACHE = path.join(__dirname, '.cache');
const TESTDATA = path.join(CACHE, `testdata-${COMMIT.slice(0, 12)}.js`);

async function ensureTestdata() {
  if (fs.existsSync(TESTDATA)) return;
  fs.mkdirSync(CACHE, { recursive: true });
  const url = `https://raw.githubusercontent.com/increpare/PuzzleScript/${COMMIT}/src/tests/resources/testdata.js`;
  const res = await fetch(url);
  if (!res.ok) throw new Error(`fetch ${url}: ${res.status}`);
  fs.writeFileSync(TESTDATA, await res.text());
}

function loadTestdata() {
  const ctx = {};
  vm.createContext(ctx);
  vm.runInContext(fs.readFileSync(TESTDATA, 'utf8') + '\n;__out = testdata;', ctx);
  return ctx.__out;
}

class Daemon {
  constructor() {
    this.proc = spawn(process.execPath, [path.join(__dirname, 'psd.js')], { stdio: ['pipe', 'pipe', 'inherit'] });
    this.rl = readline.createInterface({ input: this.proc.stdout });
    this.pending = [];
    this.rl.on('line', (line) => { const r = this.pending.shift(); r(JSON.parse(line)); });
    this.n = 0;
  }
  call(op, params = {}) {
    return new Promise((resolve) => {
      this.pending.push(resolve);
      this.proc.stdin.write(JSON.stringify({ id: ++this.n, op, ...params }) + '\n');
    });
  }
  close() { this.proc.stdin.end(); }
}

(async () => {
  const args = process.argv.slice(2);
  const limit = args.includes('--limit') ? parseInt(args[args.indexOf('--limit') + 1]) : Infinity;
  const filter = args.includes('--filter') ? args[args.indexOf('--filter') + 1].toLowerCase() : null;
  await ensureTestdata();
  const tests = loadTestdata();
  const d = new Daemon();
  let pass = 0, fail = 0, err = 0, run = 0;
  const failures = [];
  const t0 = Date.now();
  for (const [name, dat] of tests) {
    if (filter && !name.toLowerCase().includes(filter)) continue;
    if (run >= limit) break;
    run++;
    const [source, inputs, expected, targetLevel, seed] = dat;
    const loaded = await d.call('load_raw', { source, raw_level: targetLevel || 0, seed: seed === undefined ? null : seed, auto_advance: true });
    if (!loaded.ok) { err++; failures.push(`ERROR ${name}: ${loaded.error}`); continue; }
    const stepped = await d.call('step', { actions: inputs });
    if (!stepped.ok) { err++; failures.push(`ERROR ${name}: ${stepped.error}`); continue; }
    const ls = await d.call('level_string');
    if (ls.level_string === expected) pass++;
    else { fail++; failures.push(`FAIL ${name}`); }
  }
  d.close();
  console.log(`fidelity: ${pass} pass, ${fail} fail, ${err} error of ${run} sessions in ${((Date.now() - t0) / 1000).toFixed(1)}s`);
  for (const f of failures.slice(0, 30)) console.log('  ' + f);
  process.exit(fail + err > 0 ? 1 : 0);
})();
