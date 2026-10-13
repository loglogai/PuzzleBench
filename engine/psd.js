#!/usr/bin/env node
'use strict';
/*
 * psd.js - PuzzleScript daemon.
 *
 * Runs the unmodified PuzzleScript engine (engine/vendor, MIT) headlessly in Node and exposes it
 * over newline-delimited JSON on stdin/stdout. One process = one game at a time.
 *
 *   request : {"id": <any>, "op": "<name>", ...params}
 *   response: {"id": <any>, "ok": true, ...result} | {"id": <any>, "ok": false, "error": "..."}
 *
 * ops:
 *   load        {source, level=0, seed=null}          compile a game and load map-level `level` (message screens skipped)
 *   set_level   {level, seed=null}                    load another map level of the loaded game
 *   observe     {}                                    current map, legend, hash, won
 *   step        {actions:[...]}                       apply actions in order; stops early when the level is won
 *   undo / restart / tick                             single-action shortcuts (same result shape as step)
 *   hash        {}                                    sha1 of the level cell array
 *   bfs         {max_expansions, max_seconds}         breadth-first search from the current state (difficulty certificate)
 *   load_raw    {source, raw_level, seed, auto_advance} load by raw index into state.levels (fidelity tests)
 *   level_string {}                                   engine's own debug serialisation (fidelity tests)
 *   quit
 *
 * Actions: "up" "down" "left" "right" "action" "undo" "restart" "tick" (ints 0-4 = up,left,down,right,action are accepted too).
 */

const fs = require('fs');
const vm = require('vm');
const path = require('path');
const readline = require('readline');
const crypto = require('crypto');

const VENDOR = path.join(__dirname, 'vendor');

// ---- Browser shims (mirrors upstream src/tests/run_tests_node.js) ----
const _storage = {};
global.localStorage = {
  getItem(key) { return Object.prototype.hasOwnProperty.call(_storage, key) ? _storage[key] : null; },
  setItem(key, value) { _storage[key] = String(value); },
  removeItem(key) { delete _storage[key]; },
};
global.document = {
  URL: 'psd://',
  body: { classList: { contains() { return false; } }, addEventListener() {}, removeEventListener() {} },
  createElement() { return { style: {}, innerHTML: '', textContent: '', getContext() { return null; } }; },
  getElementById() { return null; },
};
global.window = global;
global.lastDownTarget = null;
global.canvas = null;
global.input = global.document.createElement('TEXTAREA');
for (const f of ['canvasResize', 'redraw', 'forceRegenImages', 'consolePrintFromRule', 'consolePrint', 'consoleError',
  'consoleCacheDump', 'addToDebugTimeline', 'killAudioButton', 'showAudioButton', 'regenSpriteImages', 'jumpToLine',
  'printLevel', 'playSound']) {
  global[f] = function () {};
}
global.console_print_raw = function () {};
global.levelString = '';
global.inputString = '';
global.outputString = '';
global.editor = { getValue() { return global.levelString; } };
global.PuzzleScriptTestAssertions = { push() {}, equal() {} };
global.UnitTestingThrow = function (error) { throw error; };

// The engine prints to console.log in places; keep stdout clean for the protocol.
const realStdoutWrite = process.stdout.write.bind(process.stdout);
console.log = function () {};
console.warn = function () {};
console.error = function () {};

const SOURCE_FILES = [
  'js/storagewrapper.js', 'js/bitvec.js', 'js/level.js', 'js/languageConstants.js', 'js/globalVariables.js',
  'js/debug.js', 'js/font.js', 'js/rng.js', 'js/riffwave.js', 'js/sfxr.js', 'js/codemirror/stringstream.js',
  'js/colorhelpers.js', 'js/colors.js', 'js/engine.js', 'js/parser.js', 'js/compiler.js', 'js/soundbar.js',
];
let allCode = '';
for (const file of SOURCE_FILES) {
  allCode += `\n// ---- ${file} ----\n` + fs.readFileSync(path.join(VENDOR, file), 'utf8') + '\n';
}
vm.runInThisContext(allCode, { filename: 'puzzlescript_engine.js' });

global.stripHTMLTags = function (s) { return String(s).replace(/<\/?[a-zA-Z][^>]*>/g, '').trim(); };

// unitTesting=true makes the engine skip rendering/sound and, in DoWin, jump to the next level.
// We intercept DoWin so a win is reported instead of auto-advancing (fidelity tests can opt back in).
unitTesting = true;
lazyFunctionGeneration = false;
const origDoWin = global.DoWin;
let WON = false;
let autoAdvance = false;
global.DoWin = function () {
  WON = true;
  if (autoAdvance) origDoWin();
};

// ---- Daemon state ----
const DIR_INDEX = { up: 0, left: 1, down: 2, right: 3, action: 4 };
let game = null; // { source, seed, mapLevels:[rawIdx...], messagesBefore:{rawIdx:[...]}, glyphs }

function levelBytes() {
  return Buffer.from(level.objects.buffer, level.objects.byteOffset, level.objects.byteLength);
}
function stateKey() { return levelBytes().toString('latin1'); }
function stateHash() { return crypto.createHash('sha1').update(levelBytes()).digest('hex').slice(0, 16); }

function cellObjects(idx) {
  const bm = level.getCell(idx);
  const objs = [];
  for (let bit = 0; bit < 32 * STRIDE_OBJ; ++bit) {
    if (bm.get(bit)) objs.push(state.idDict[bit]);
  }
  return objs;
}
function comboKey(objs) {
  return objs.filter((o) => o !== 'background').sort().join('+');
}

// Resolve a legend name to a list of base object names, or null when ambiguous (an "or" property).
function resolveLegendName(name, depth) {
  if (depth > 10) return null;
  if (name in state.objects) return [name];
  for (const syn of state.legend_synonyms) {
    if (syn[0] === name) return resolveLegendName(syn[1], depth + 1);
  }
  for (const agg of state.legend_aggregates) {
    if (agg[0] === name) return agg.slice(1);
  }
  return null;
}

// Glyph table: exact object combination -> single character, seeded from the game's own LEGEND.
class Glyphs {
  constructor() {
    this.byCombo = new Map();
    this.byGlyph = new Map();
    this.pool = null;
  }
  seedFromState() {
    const entries = [];
    for (const syn of state.legend_synonyms) entries.push(syn[0]);
    for (const agg of state.legend_aggregates) entries.push(agg[0]);
    for (const name of Object.keys(state.objects)) entries.push(name);
    for (const name of entries) {
      if (name.length !== 1 || /\s/.test(name)) continue;
      const objs = resolveLegendName(name, 0);
      if (objs === null) continue;
      const key = comboKey(objs);
      const display = (state.original_case_names && state.original_case_names[name]) || name;
      if (!this.byCombo.has(key) && !this.byGlyph.has(display)) {
        this.byCombo.set(key, display);
        this.byGlyph.set(display, key);
      }
    }
    let candidates = '.abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789#*@$%&+-=/:;<>?!^~|[]{}'
      + 'αβγδεζηθικλμνξπρστυφχψωΓΔΘΛΞΠΣΦΨΩ'
      + 'ÀÁÂÃÄÅÆÇÈÉÊËÌÍÎÏÐÑÒÓÔÕÖØÙÚÛÜÝÞßàáâãäåæçèéêëìíîïðñòóôõöøùúûüýþÿ'
      + 'БГДЖЗИЙЛПФЦЧШЩЪЫЬЭЮЯбвгджзийклмнптфцчшщъыьэюя';
    for (let cp = 0x2190; cp < 0x2200; cp++) candidates += String.fromCodePoint(cp); // arrows, math symbols
    for (let cp = 0x25A0; cp < 0x2600; cp++) candidates += String.fromCodePoint(cp); // geometric shapes, misc symbols
    this.pool = [...new Set(candidates)].filter((c) => !this.byGlyph.has(c));
    this.overflow = 0;
    if (!this.byCombo.has('')) this.assign('');
  }
  assign(key) {
    // beyond the readable pool, fall back to CJK ideographs: still one code point per cell
    const g = this.pool.length > 0 ? this.pool.shift() : String.fromCodePoint(0x4E00 + this.overflow++);
    this.byCombo.set(key, g);
    this.byGlyph.set(g, key);
    return g;
  }
  glyph(key) {
    let g = this.byCombo.get(key);
    if (g === undefined) g = this.assign(key);
    return g;
  }
  legend() {
    const out = [];
    for (const [g, key] of this.byGlyph.entries()) {
      out.push({ glyph: g, objects: key === '' ? [] : key.split('+') });
    }
    return out;
  }
}

function renderMap() {
  const rows = [];
  for (let y = 0; y < level.height; y++) {
    let row = '';
    for (let x = 0; x < level.width; x++) {
      row += game.glyphs.glyph(comboKey(cellObjects(x * level.height + y))); // engine is column-major
    }
    rows.push(row);
  }
  return rows;
}

function metadataFlags() {
  const md = state.metadata || {};
  return {
    title: md.title || '',
    author: md.author || '',
    homepage: md.homepage || '',
    noaction: 'noaction' in md,
    noundo: 'noundo' in md,
    norestart: 'norestart' in md,
    realtime_interval: md.realtime_interval !== undefined ? md.realtime_interval : null,
    flickscreen: md.flickscreen !== undefined ? md.flickscreen : null,
    zoomscreen: md.zoomscreen !== undefined ? md.zoomscreen : null,
    run_rules_on_level_start: 'run_rules_on_level_start' in md,
    require_player_movement: 'require_player_movement' in md,
    throttle_movement: 'throttle_movement' in md,
  };
}

function actionsAvailable() {
  const md = state.metadata || {};
  const a = ['up', 'down', 'left', 'right'];
  if (!('noaction' in md)) a.push('action');
  if (!('noundo' in md)) a.push('undo');
  if (!('norestart' in md)) a.push('restart');
  return a;
}

function compileOrThrow(command, source, seed) {
  global.levelString = source;
  compile(command, source, seed === null || seed === undefined ? null : seed);
  if (errorCount > 0) {
    throw new Error('compile errors: ' + errorStrings.map(global.stripHTMLTags).join(' | '));
  }
}

function observe() {
  return {
    level: game.currentMapLevel,
    raw_level: curlevel,
    n_levels: game.mapLevels.length,
    width: level.width,
    height: level.height,
    map: renderMap(),
    legend: game.glyphs.legend(),
    hash: stateHash(),
    won: WON,
  };
}

function loadMapLevel(mapLevel, seed) {
  if (mapLevel < 0 || mapLevel >= game.mapLevels.length) throw new Error(`level ${mapLevel} out of range (0..${game.mapLevels.length - 1})`);
  const raw = game.mapLevels[mapLevel];
  WON = false;
  autoAdvance = false;
  messagetext = '';
  compileOrThrow(['loadLevel', raw], game.source, seed === undefined ? game.seed : seed);
  game.currentMapLevel = mapLevel;
  // messages shown between the previous map level and this one (the engine shows them as text screens)
  const msgs = [];
  for (let i = raw - 1; i >= 0 && state.levels[i].message !== undefined; i--) msgs.unshift(state.levels[i].message);
  const after = [];
  for (let i = raw + 1; i < state.levels.length && state.levels[i].message !== undefined; i++) after.push(state.levels[i].message);
  return { ...observe(), messages_before: msgs, messages_after: after, actions: actionsAvailable() };
}

function opLoad(p) {
  const source = String(p.source);
  const seed = p.seed === undefined ? null : p.seed;
  game = { source, seed, mapLevels: [], glyphs: new Glyphs(), currentMapLevel: 0 };
  compileOrThrow(['restart'], source, seed);
  for (let i = 0; i < state.levels.length; i++) if (state.levels[i].message === undefined) game.mapLevels.push(i);
  if (game.mapLevels.length === 0) throw new Error('game has no map levels');
  game.glyphs.seedFromState();
  const res = loadMapLevel(p.level || 0, seed);
  return { ...res, metadata: metadataFlags(), raw_levels: state.levels.length, object_names: Object.keys(state.objects) };
}

function opLoadRaw(p) {
  const source = String(p.source);
  const seed = p.seed === undefined ? null : p.seed;
  game = { source, seed, mapLevels: [], glyphs: new Glyphs(), currentMapLevel: 0 };
  global.levelString = source;
  compile(['loadLevel', p.raw_level || 0], source, seed);
  const errors = errorStrings.map(global.stripHTMLTags);
  for (let i = 0; i < state.levels.length; i++) if (state.levels[i].message === undefined) game.mapLevels.push(i);
  game.glyphs.seedFromState();
  WON = false;
  autoAdvance = !!p.auto_advance;
  // mirror upstream runTest: flush pending `again` ticks after load
  let guard = 0;
  while (againing && guard++ < 1000) { againing = false; processInput(-1); }
  return { raw_level: curlevel, raw_levels: state.levels.length, errors };
}

function normaliseAction(a) {
  if (typeof a === 'number') {
    const names = ['up', 'left', 'down', 'right', 'action'];
    if (a >= 0 && a < 5) return names[a];
    if (a === -1) return 'tick';
    throw new Error('bad action int ' + a);
  }
  const s = String(a).toLowerCase();
  if (s in DIR_INDEX || s === 'undo' || s === 'restart' || s === 'tick') return s;
  throw new Error('bad action ' + JSON.stringify(a));
}

function doAction(a) {
  const before = stateKey();
  WON = false;
  messagetext = '';
  if (a === 'undo') DoUndo(false, true);
  else if (a === 'restart') DoRestart();
  else if (a === 'tick') processInput(-1);
  else processInput(DIR_INDEX[a]);
  let guard = 0;
  while (againing && (!WON || autoAdvance) && guard++ < 1000) { againing = false; processInput(-1); }
  const after = stateKey();
  const msg = messagetext !== '' ? messagetext : null;
  return { action: a, changed: before !== after, won: WON, message: msg };
}

function opStep(p) {
  if (!game) throw new Error('no game loaded');
  const actions = (p.actions || []).map(normaliseAction);
  const results = [];
  let won = false;
  for (const a of actions) {
    const r = doAction(a);
    results.push(r);
    if (r.won) { won = true; if (!autoAdvance) break; }
  }
  WON = won;
  return { results, executed: results.length, ...observe() };
}

function opBfs(p) {
  if (!game) throw new Error('no game loaded');
  const maxExp = p.max_expansions || 200000;
  const maxSec = p.max_seconds || 60;
  const names = ['up', 'left', 'down', 'right', 'action'];
  const nActions = ('noaction' in state.metadata) ? 4 : 5;
  const startBackup = backupLevel();
  const seen = new Set([stateKey()]);
  const queue = [[startBackup, []]];
  let head = 0;
  let expansions = 0;
  let solution = null;
  let timedOut = false;
  const t0 = performance.now();
  outer:
  while (head < queue.length) {
    const [st, acts] = queue[head++];
    for (let a = 0; a < nActions; a++) {
      restoreLevel(st);
      WON = false;
      processInput(a);
      let guard = 0;
      while (againing && !WON && guard++ < 1000) { againing = false; processInput(-1); }
      expansions++;
      if (WON) { solution = [...acts, a]; break outer; }
      const k = stateKey();
      if (!seen.has(k)) {
        seen.add(k);
        queue.push([backupLevel(), [...acts, a]]);
      }
      if (expansions >= maxExp || (expansions % 1000 === 0 && (performance.now() - t0) / 1000 > maxSec)) {
        timedOut = true;
        break outer;
      }
    }
    if (head > 4096 && head * 2 > queue.length) { queue.splice(0, head); head = 0; } // reclaim
  }
  const secs = (performance.now() - t0) / 1000;
  // restore the pre-search state
  restoreLevel(startBackup);
  WON = false;
  return {
    solved: solution !== null,
    solution: solution ? solution.map((i) => names[i]) : null,
    solution_length: solution ? solution.length : null,
    expansions,
    unique_states: seen.size,
    seconds: Math.round(secs * 1000) / 1000,
    exhausted: !timedOut && solution === null,
    budget_hit: timedOut,
  };
}

const OPS = {
  ping: () => ({ pong: true }),
  load: opLoad,
  load_raw: opLoadRaw,
  set_level: (p) => { if (!game) throw new Error('no game loaded'); return loadMapLevel(p.level || 0, p.seed); },
  observe: () => { if (!game) throw new Error('no game loaded'); return observe(); },
  step: opStep,
  undo: () => opStep({ actions: ['undo'] }),
  restart: () => opStep({ actions: ['restart'] }),
  tick: () => opStep({ actions: ['tick'] }),
  hash: () => { if (!game) throw new Error('no game loaded'); return { hash: stateHash() }; },
  level_string: () => { if (!game) throw new Error('no game loaded'); return { level_string: convertLevelToString() }; },
  bfs: opBfs,
};

function send(obj) { realStdoutWrite(JSON.stringify(obj) + '\n'); }

const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
rl.on('line', (line) => {
  if (!line.trim()) return;
  let req;
  try { req = JSON.parse(line); } catch (e) { send({ id: null, ok: false, error: 'bad json: ' + e.message }); return; }
  const id = req.id === undefined ? null : req.id;
  if (req.op === 'quit') { send({ id, ok: true }); process.exit(0); }
  const fn = OPS[req.op];
  if (!fn) { send({ id, ok: false, error: 'unknown op ' + req.op }); return; }
  try {
    const res = fn(req);
    send({ id, ok: true, ...res });
  } catch (e) {
    send({ id, ok: false, error: String(e && e.message ? e.message : e) });
  }
});
rl.on('close', () => process.exit(0));
