// The silent update's first-launch switch (27 Dec 2026). Run: cd app && npm test
// The real zij-live-update.js runs in a sandbox with a fake phone: storage, a site that has a newer build, files, the web view.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const SRC = fs.readFileSync(path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'www-src', 'zij-live-update.js'), 'utf8');
const page = '<!DOCTYPE html><html><head><meta charset="utf-8"></head><body>' + 'x'.repeat(210000) +
  'id="alertsJs" realPrayerTimes window.zijUQ</body></html>';

function phone({ store = {}, bundled = '100', site = '200', audio = false } = {}) {
  const ls = new Map(Object.entries(store)), ss = new Map(), listeners = {}, switched = [], timers = [];
  const mkStore = m => ({ getItem: k => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), removeItem: k => m.delete(k) });
  const doc = {
    visibilityState: 'visible',
    addEventListener: (e, f) => { (listeners[e] = listeners[e] || []).push(f); },
    querySelectorAll: () => (audio ? [{ paused: false }] : []),
    getElementById: () => null,
  };
  const ok = t => Promise.resolve({ ok: true, status: 200, text: () => Promise.resolve(t), json: () => Promise.resolve(JSON.parse(t)),
    blob: () => Promise.resolve({ size: 1 }) });
  const win = {
    ZIJ_NATIVE: true,
    ZIJ_NATIVE_CFG: { site: 'https://alzijapp.com', build: bundled, native: '51' },
    ZijInject: { buildOf: () => site, inject: h => h },
    Capacitor: { Plugins: {
      Filesystem: { writeFile: () => Promise.resolve(), getUri: () => Promise.resolve({ uri: 'file:///lib/zij-web/' + site }), rmdir: () => Promise.resolve() },
      WebView: { setServerBasePath: o => { switched.push(o.path); return Promise.resolve(); } },
    } },
    addEventListener: (e, f) => { (listeners[e] = listeners[e] || []).push(f); },
  };
  const ctx = {
    window: win, document: doc, localStorage: mkStore(ls), sessionStorage: mkStore(ss), navigator: { onLine: true },
    console: { log() {} }, JSON, Math, String, Promise, Date,
    fetch: url => ok(String(url).includes('version.json') ? JSON.stringify({ build: site }) : String(url).includes('files.json') ? '[]' : page),
    FileReader: class { readAsDataURL() { this.result = 'data:x;base64,AA=='; this.onload(); } },
    setTimeout: (f, ms) => { timers.push(f); return timers.length; },
  };
  Object.assign(win, { localStorage: ctx.localStorage, sessionStorage: ctx.sessionStorage });
  vm.createContext(ctx);
  vm.runInContext(SRC, ctx);
  // run the page: 'load' fires, then every timer (their delays are skipped), with the clock moved forward each round
  let now = Date.now();
  ctx.Date = class extends Date { static now() { return now; } };
  vm.runInContext('Date = this.Date', ctx);
  const run = async (rounds = 40, step = 1000) => {
    (listeners.load || []).forEach(f => f());
    for (let i = 0; i < rounds; i++) {
      const due = timers.splice(0); due.forEach(f => f());
      await new Promise(r => setImmediate(r)); await new Promise(r => setImmediate(r));
      now += step;
    }
  };
  return { ls, switched, run, touch: () => (listeners.pointerdown || []).forEach(f => f()) , doc };
}

test('a fresh install switches to the newer copy once, after the welcome and the location answer', async () => {
  const p = phone({ store: { zijWelcomed: '1', zijLocDenied: '0' } });
  await p.run();
  assert.deepEqual(p.switched, ['/lib/zij-web/200']);
  assert.equal(p.ls.get('zijLiveFirst'), '200');
});

test('waits while the welcome screens are still open', async () => {
  const p = phone({ store: {} });
  await p.run();
  assert.deepEqual(p.switched, []);
  p.ls.set('zijWelcomed', '1'); p.ls.set('zijLocDenied', '1');
  await p.run(10);
  assert.deepEqual(p.switched, ['/lib/zij-web/200'], 'switches once both are settled');
});

test('never while a sound plays', async () => {
  const p = phone({ store: { zijWelcomed: '1', zijLocDenied: '0' }, audio: true });
  await p.run();
  assert.ok(p.ls.get('zijLiveSnap'), 'the newer copy was prepared');
  assert.deepEqual(p.switched, []);
});

test('not within 3 seconds of a touch', async () => {
  const p = phone({ store: { zijWelcomed: '1', zijLocDenied: '0' } });
  const orig = p.run;
  // touch on every round: the user is busy, so no switch
  await (async () => { for (let i = 0; i < 20; i++) { p.touch(); await orig(1, 1000); } })();
  assert.ok(p.ls.get('zijLiveSnap'), 'the newer copy was prepared');
  assert.deepEqual(p.switched, []);
});

test('only once per installation: a second newer copy waits for the next opening', async () => {
  const p = phone({ store: { zijWelcomed: '1', zijLocDenied: '0', zijLiveFirst: '150' } });
  await p.run();
  assert.ok(p.ls.get('zijLiveSnap'), 'the newer copy was prepared');
  assert.deepEqual(p.switched, []);
});

test('gives up after 10 minutes without a quiet moment, forcing nothing', async () => {
  const p = phone({ store: {} });
  await p.run(40, 20000);   // 13 minutes pass with the welcome still open
  p.ls.set('zijWelcomed', '1'); p.ls.set('zijLocDenied', '0');
  await p.run(10);
  assert.ok(p.ls.get('zijLiveSnap'), 'the newer copy was prepared');
  assert.deepEqual(p.switched, []);
});
