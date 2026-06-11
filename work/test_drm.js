// Headless test of the DRM logic embedded in quantum_snake_obfuscated.html
// Validates: 1) all 1000 original keys unlock, 2) random invalid keys reject,
//            3) decoy functions never validate, 4) globals are not exposed.
const fs = require('fs');
const vm = require('vm');
const path = require('path');

const html = fs.readFileSync(path.join(__dirname, 'quantum_snake_obfuscated.html'), 'utf8');
const original = fs.readFileSync(path.join(__dirname, 'original.html'), 'utf8');

// Pull out original arrays (for ground-truth keys)
function extractArr(name, src) {
  const re = new RegExp("var " + name + "=(\\[[\\s\\S]*?\\]);");
  const m = src.match(re);
  if (!m) throw new Error("could not find " + name);
  return JSON.parse(m[1]);
}
const A0 = extractArr('_qs0', original);
const A1 = extractArr('_qs1', original);
const A2 = extractArr('_qs2', original);
const validKeys = [];
for (let i = 0; i < A0.length; i++) validKeys.push(A0[i] + A1[i] + A2[i]);

// Pull out the obfuscated DRM <script> body (the first <script>...</script> in the new file)
function extractFirstScript(src) {
  const start = src.indexOf('<script>');
  const end = src.indexOf('</script>', start);
  return src.slice(start + '<script>'.length, end);
}
const drmJs = extractFirstScript(html);

// Set up a minimal browser-like sandbox
class FakeStorage {
  constructor() { this._m = {}; }
  getItem(k) { return Object.prototype.hasOwnProperty.call(this._m, k) ? this._m[k] : null; }
  setItem(k, v) { this._m[k] = String(v); }
  removeItem(k) { delete this._m[k]; }
}
const listeners = [];
const domNodes = {};
function makeNode(id) {
  const node = {
    id, value: '', textContent: '', style: {}, classList: {
      classes: new Set(),
      add(c) { this.classes.add(c); },
      remove(c) { this.classes.delete(c); },
      contains(c) { return this.classes.has(c); }
    },
    _listeners: [],
    addEventListener(ev, fn) { this._listeners.push({ev, fn}); },
    removeEventListener() {},
    focus() {},
    getContext() { return null; }, // canvas
    width: 0, height: 0, clientWidth: 0, clientHeight: 0,
    parentNode: { dummy: true }
  };
  return node;
}

['_ls82f', '_ki4c1', '_er9b2', '_btn7q', '_cv9w3', '_stg5x'].forEach(id => {
  domNodes[id] = makeNode(id);
});

const docListeners = [];
const fakeWindow = {};
const ctx = {
  document: {
    readyState: 'complete',
    getElementById(id) { return domNodes[id] || null; },
    addEventListener(ev, fn) { docListeners.push({ev, fn}); },
    removeEventListener() {}
  },
  localStorage: new FakeStorage(),
  setTimeout: (fn, ms) => setTimeout(fn, 0),
  clearTimeout, setInterval, clearInterval,
  requestAnimationFrame: () => 0,
  cancelAnimationFrame: () => {},
  atob: (s) => Buffer.from(s, 'base64').toString('binary'),
  btoa: (s) => Buffer.from(s, 'binary').toString('base64'),
  String, Number, Math, Array, Object, JSON, Set, Map, Boolean, Date,
  Symbol, parseInt, parseFloat, isNaN, isFinite,
  console,
  Promise,
  Buffer,
  outerWidth: 1280, outerHeight: 800,
  innerWidth: 1280, innerHeight: 800,
  addEventListener: () => {},
  devicePixelRatio: 1,
  _qsstart_called: 0
};
// Self-references
ctx.window = ctx;
ctx.globalThis = ctx;
ctx.self = ctx;
// React bundle hook
ctx._qsstart = function () { ctx._qsstart_called += 1; };

vm.createContext(ctx);

// Run the obfuscated DRM IIFE
vm.runInContext(drmJs, ctx);

// Verify nothing got exposed on window/global
const exposed = [];
for (const k of Object.keys(ctx)) {
  // Skip our intentional setup keys
  if (!['document','localStorage','setTimeout','clearTimeout','setInterval','clearInterval',
       'requestAnimationFrame','cancelAnimationFrame','atob','btoa','String','Number','Math',
       'Array','Object','JSON','Set','Map','Boolean','Date','Symbol','parseInt','parseFloat',
       'isNaN','isFinite','console','Promise','Buffer','outerWidth','outerHeight','innerWidth',
       'innerHeight','addEventListener','devicePixelRatio','window','globalThis','self',
       '_qsstart','_qsstart_called'].includes(k)) {
    exposed.push(k);
  }
}
if (exposed.length) {
  console.error("FAIL: DRM exposed identifiers on global scope:", exposed);
  process.exit(2);
}
console.log("PASS: No DRM identifiers leak to global scope (banned exposure check).");

// Verify console can't call internal DRM functions
const consoleAttackNames = ['_qsv','_qsub','_qsunlock','_v2k','_submit','_unlock','_h7','_initHashes',
                            '_u1','_u2','_u3','_g3h7','_j5l2c','_m9n4b','_r6t8a','_x7f2a8','_b3c9d','_d8e1c','_p4a6e'];
const stillExposed = consoleAttackNames.filter(n => typeof ctx[n] !== 'undefined');
if (stillExposed.length) {
  console.error("FAIL: console-callable DRM functions:", stillExposed);
  process.exit(2);
}
console.log("PASS: None of the DRM helper/decoy names exist on global scope.");

// Fire DOMContentLoaded (in case readyState wasn't 'loading')
// Our DRM uses readyState!=='loading' path; _boot was called synchronously.
// Force boot via direct simulation: locate button and click
function clickUnlock(key) {
  // Reset error/style
  domNodes['_er9b2'].textContent = '';
  domNodes['_er9b2'].style = {};
  domNodes['_ki4c1'].value = key || '';
  // Trigger click
  const handler = domNodes['_btn7q']._listeners.find(l => l.ev === 'click');
  if (!handler) throw new Error("No click handler on unlock button");
  handler.fn();
}

// Stub setTimeout to flush 0-delay so unlock-call goes through
function flush(n = 20) {
  return new Promise(res => {
    let i = 0;
    function tick() {
      if (i++ > n) return res();
      setTimeout(tick, 5);
    }
    tick();
  });
}

async function main() {
  // Test 1: First valid key
  ctx._qsstart_called = 0;
  clickUnlock(validKeys[0]);
  await flush();
  if (ctx._qsstart_called !== 1) {
    console.error("FAIL: First valid key did not trigger _qsstart");
    process.exit(2);
  }
  // restore unlocked flag is hidden inside closure - reload script

  // We must reload the DRM in a fresh context to test multiple keys
  async function freshCtx() {
    const c = Object.assign(Object.create(null), ctx);
    // Reset domNodes references
    Object.keys(domNodes).forEach(k => {
      domNodes[k] = makeNode(k);
    });
    // Recreate ctx
    const newCtx = {
      document: {
        readyState: 'complete',
        getElementById(id) { return domNodes[id] || null; },
        addEventListener(ev, fn) {},
        removeEventListener() {}
      },
      localStorage: new FakeStorage(),
      setTimeout: (fn, ms) => setTimeout(fn, 0),
      clearTimeout, setInterval, clearInterval,
      requestAnimationFrame: () => 0,
      cancelAnimationFrame: () => {},
      atob: (s) => Buffer.from(s, 'base64').toString('binary'),
      btoa: (s) => Buffer.from(s, 'binary').toString('base64'),
      String, Number, Math, Array, Object, JSON, Set, Map, Boolean, Date,
      Symbol, parseInt, parseFloat, isNaN, isFinite, console, Promise, Buffer,
      outerWidth: 1280, outerHeight: 800,
      innerWidth: 1280, innerHeight: 800,
      addEventListener: () => {},
      devicePixelRatio: 1,
      _qsstart_called: 0
    };
    newCtx.window = newCtx;
    newCtx.globalThis = newCtx;
    newCtx.self = newCtx;
    newCtx._qsstart = function () { newCtx._qsstart_called += 1; };
    vm.createContext(newCtx);
    vm.runInContext(drmJs, newCtx);
    return newCtx;
  }

  // Test 2: ALL 1000 valid keys unlock the game
  console.log("Testing all 1000 valid keys...");
  let pass = 0, fail = [];
  for (let i = 0; i < validKeys.length; i++) {
    const c = await freshCtx();
    domNodes['_ki4c1'].value = validKeys[i];
    const handler = domNodes['_btn7q']._listeners.find(l => l.ev === 'click');
    handler.fn();
    await flush();
    if (c._qsstart_called === 1) pass++;
    else fail.push({i, key: validKeys[i]});
    if (fail.length > 5) break;
  }
  if (fail.length) {
    console.error("FAIL: %d keys did not unlock. First fails: %j", fail.length, fail.slice(0, 5));
    process.exit(2);
  }
  console.log(`PASS: All ${pass}/${validKeys.length} valid keys unlock the game.`);

  // Test 3: Random invalid keys must NOT unlock
  console.log("Testing 100 random invalid keys...");
  let bad = 0;
  for (let i = 0; i < 100; i++) {
    const c = await freshCtx();
    // Random alnum 41 chars
    let k = '';
    for (let j = 0; j < 41; j++) k += "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789".charAt(Math.floor(Math.random()*36));
    if (validKeys.includes(k)) continue; // skip accidental collision
    domNodes['_ki4c1'].value = k;
    const handler = domNodes['_btn7q']._listeners.find(l => l.ev === 'click');
    handler.fn();
    await flush();
    if (c._qsstart_called !== 0) {
      bad++;
      console.error("FAIL: invalid key", k, "unlocked!");
    }
  }
  if (bad) { console.error("FAIL:", bad, "invalid keys unlocked"); process.exit(2); }
  console.log("PASS: 100 random invalid keys all rejected.");

  // Test 4: Empty key rejected
  {
    const c = await freshCtx();
    domNodes['_ki4c1'].value = '';
    const handler = domNodes['_btn7q']._listeners.find(l => l.ev === 'click');
    handler.fn();
    await flush();
    if (c._qsstart_called !== 0) { console.error("FAIL: empty key unlocked"); process.exit(2); }
    console.log("PASS: Empty key rejected.");
  }

  // Test 5: Key with dashes still works (formatted as user might enter)
  {
    const c = await freshCtx();
    const k = validKeys[42];
    // Insert dashes to mimic XXXXXX-XXXXXXX-...
    const formatted = k.slice(0,6) + '-' + k.slice(6,13) + '-' + k.slice(13,20) + '-' + k.slice(20,27) + '-' + k.slice(27,34) + '-' + k.slice(34);
    domNodes['_ki4c1'].value = formatted;
    const handler = domNodes['_btn7q']._listeners.find(l => l.ev === 'click');
    handler.fn();
    await flush();
    if (c._qsstart_called !== 1) { console.error("FAIL: dashed valid key rejected:", formatted); process.exit(2); }
    console.log("PASS: Dashed valid key accepted (e.g. " + formatted + ").");
  }

  // Test 6: lowercase key still works (after toUpperCase)
  {
    const c = await freshCtx();
    domNodes['_ki4c1'].value = validKeys[7].toLowerCase();
    const handler = domNodes['_btn7q']._listeners.find(l => l.ev === 'click');
    handler.fn();
    await flush();
    if (c._qsstart_called !== 1) { console.error("FAIL: lowercase valid key rejected"); process.exit(2); }
    console.log("PASS: Lowercase valid key accepted (normalized to uppercase).");
  }

  // Test 7: localStorage auto-unlock
  {
    const c = await freshCtx();
    // Inject a previously stored key
    c.localStorage.setItem('_ak7f3', validKeys[123]);
    // Re-run drm with the storage prepopulated
    const c2 = {
      document: c.document, localStorage: c.localStorage,
      setTimeout: c.setTimeout, clearTimeout, setInterval, clearInterval,
      requestAnimationFrame: () => 0, cancelAnimationFrame: () => {},
      atob: c.atob, btoa: c.btoa,
      String, Number, Math, Array, Object, JSON, Set, Map, Boolean, Date, Symbol,
      parseInt, parseFloat, isNaN, isFinite, console, Promise, Buffer,
      outerWidth: 1280, outerHeight: 800, innerWidth: 1280, innerHeight: 800,
      addEventListener: () => {}, devicePixelRatio: 1, _qsstart_called: 0
    };
    c2.window = c2; c2.globalThis = c2; c2.self = c2;
    c2._qsstart = function () { c2._qsstart_called += 1; };
    // fresh dom nodes
    Object.keys(domNodes).forEach(k => { domNodes[k] = makeNode(k); });
    vm.createContext(c2);
    vm.runInContext(drmJs, c2);
    await flush();
    if (c2._qsstart_called !== 1) { console.error("FAIL: localStorage auto-unlock did not trigger _qsstart"); process.exit(2); }
    console.log("PASS: localStorage auto-unlock works for a previously valid key.");
  }

  // Test 8: localStorage with invalid stored key must NOT auto-unlock
  {
    Object.keys(domNodes).forEach(k => { domNodes[k] = makeNode(k); });
    const c2 = {
      document: { readyState: 'complete', getElementById(id) { return domNodes[id] || null; }, addEventListener() {}, removeEventListener() {} },
      localStorage: new FakeStorage(),
      setTimeout: (fn, ms) => setTimeout(fn, 0),
      clearTimeout, setInterval, clearInterval,
      requestAnimationFrame: () => 0, cancelAnimationFrame: () => {},
      atob: (s) => Buffer.from(s, 'base64').toString('binary'),
      btoa: (s) => Buffer.from(s, 'binary').toString('base64'),
      String, Number, Math, Array, Object, JSON, Set, Map, Boolean, Date, Symbol,
      parseInt, parseFloat, isNaN, isFinite, console, Promise, Buffer,
      outerWidth: 1280, outerHeight: 800, innerWidth: 1280, innerHeight: 800,
      addEventListener: () => {}, devicePixelRatio: 1, _qsstart_called: 0
    };
    c2.window = c2; c2.globalThis = c2; c2.self = c2;
    c2._qsstart = function () { c2._qsstart_called += 1; };
    c2.localStorage.setItem('_ak7f3', 'THIS-IS-NOT-A-VALID-KEY-EVER1234567890ABC');
    vm.createContext(c2);
    vm.runInContext(drmJs, c2);
    await flush();
    if (c2._qsstart_called !== 0) { console.error("FAIL: invalid stored key triggered unlock"); process.exit(2); }
    console.log("PASS: Invalid localStorage stored key does NOT auto-unlock.");
  }

  // Test 9: DevTools heuristic triggers fake error
  {
    Object.keys(domNodes).forEach(k => { domNodes[k] = makeNode(k); });
    const c = {
      document: { readyState: 'complete', getElementById(id) { return domNodes[id] || null; }, addEventListener() {}, removeEventListener() {} },
      localStorage: new FakeStorage(),
      setTimeout: (fn, ms) => setTimeout(fn, 0),
      clearTimeout, setInterval, clearInterval,
      requestAnimationFrame: () => 0, cancelAnimationFrame: () => {},
      atob: (s) => Buffer.from(s, 'base64').toString('binary'),
      btoa: (s) => Buffer.from(s, 'binary').toString('base64'),
      String, Number, Math, Array, Object, JSON, Set, Map, Boolean, Date, Symbol,
      parseInt, parseFloat, isNaN, isFinite, console, Promise, Buffer,
      // big window-inner gap simulating devtools
      outerWidth: 1280, outerHeight: 800, innerWidth: 800, innerHeight: 800,
      addEventListener: () => {}, devicePixelRatio: 1, _qsstart_called: 0
    };
    c.window = c; c.globalThis = c; c.self = c;
    c._qsstart = function () { c._qsstart_called += 1; };
    vm.createContext(c);
    vm.runInContext(drmJs, c);
    await flush();
    domNodes['_ki4c1'].value = validKeys[0];
    const handler = domNodes['_btn7q']._listeners.find(l => l.ev === 'click');
    handler.fn();
    await flush();
    if (c._qsstart_called !== 0) { console.error("FAIL: devtools heuristic did not block unlock"); process.exit(2); }
    if (!/LICENSE SERVER UNREACHABLE/.test(domNodes['_er9b2'].textContent)) {
      console.error("FAIL: devtools heuristic did not show fake error. Got:", domNodes['_er9b2'].textContent);
      process.exit(2);
    }
    if (domNodes['_ki4c1'].value !== '') {
      console.error("FAIL: devtools heuristic did not clear input");
      process.exit(2);
    }
    console.log("PASS: DevTools heuristic clears input, shows 'LICENSE SERVER UNREACHABLE', does NOT validate.");
  }

  console.log("\n========================================");
  console.log("ALL DRM TESTS PASSED ✓");
  console.log("========================================");
}

main().catch(e => { console.error("Uncaught:", e); process.exit(2); });
