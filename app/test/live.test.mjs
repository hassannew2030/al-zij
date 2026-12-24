// Unit tests for the Live Activity planner (app/www-src/zij-live.js). Run: cd app && npm test   (Node ≥ 18, no install needed)
import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const L = require('../www-src/zij-live.js');
const MIN = 60000, HOUR = 3600000;

// a plain Jeddah-like day (UTC+3), minutes after local midnight; Tue 22 Dec 2026 and Fri 25 Dec 2026
const T = { fajr: 5 * 60 + 33, dhuhr: 12 * 60 + 18, asr: 15 * 60 + 25, maghrib: 17 * 60 + 47, isha: 19 * 60 + 17 };
const IQ = { fajr: 25, dhuhr: 20, asr: 20, maghrib: 10, isha: 20 };
const day = (y, m, d) => ({ y, m, d, off: 180, times: { ...T }, iq: { ...IQ } });
const at = (y, m, d, hh, mm) => Date.UTC(y, m - 1, d, hh, mm) - 180 * MIN;   // local Jeddah time → epoch
const days = [day(2026, 12, 21), day(2026, 12, 22), day(2026, 12, 23)];

test('before Asr: countdown to the Asr adhan, iqamah 20 min later, ring from Dhuhr\'s iqamah', () => {
  const r = L.next({ days, now: at(2026, 12, 22, 14, 0) });
  assert.equal(r.prayer, 'asr');
  assert.equal(r.phase, 'adhan');
  assert.equal(r.adhanAt, at(2026, 12, 22, 15, 25));
  assert.equal(r.iqamaAt, at(2026, 12, 22, 15, 45));
  assert.equal(r.fromAt, at(2026, 12, 22, 12, 38));
  assert.equal(r.switchAt, r.adhanAt);
  assert.equal(r.state.name, 'العصر');
  assert.equal(r.state.adhanLine, 'الأذان ٣:٢٥ م');
  assert.equal(r.state.iqamaLine, 'الإقامة ٣:٤٥ م');
  assert.equal(r.tooFar, false);
});

test('between the adhan and the iqamah: countdown to the iqamah of the same prayer', () => {
  const r = L.next({ days, now: at(2026, 12, 22, 15, 30) });
  assert.equal(r.prayer, 'asr');
  assert.equal(r.phase, 'iqama');
  assert.equal(r.switchAt, at(2026, 12, 22, 15, 45));
  assert.equal(r.fromAt, at(2026, 12, 22, 15, 25));
});

test('after the iqamah: the next prayer', () => {
  const r = L.next({ days, now: at(2026, 12, 22, 15, 46) });
  assert.equal(r.prayer, 'maghrib');
  assert.equal(r.phase, 'adhan');
});

test('iqamah turned off: only the adhan, and the next prayer right after the adhan', () => {
  const r = L.next({ days, now: at(2026, 12, 22, 15, 30), iqama: false });
  assert.equal(r.prayer, 'maghrib');
  assert.equal(r.iqamaAt, null);
  assert.equal(r.state.iqamaLine, null);
});

test('after Isha: Fajr of the next day; more than 8 hours away → tooFar (Apple\'s 8-hour limit)', () => {
  const r = L.next({ days, now: at(2026, 12, 22, 20, 0) });
  assert.equal(r.prayer, 'fajr');
  assert.equal(r.adhanAt, at(2026, 12, 23, 5, 33));
  assert.equal(r.tooFar, true);
  const r2 = L.next({ days, now: at(2026, 12, 22, 23, 0) });
  assert.equal(r2.tooFar, false);
});

test('Friday: «الجمعة», and no iqamah unless Friday\'s own iqamah is set', () => {
  const fri = [day(2026, 12, 25)];
  const r = L.next({ days: fri, now: at(2026, 12, 25, 11, 0) });
  assert.equal(r.prayer, 'dhuhr');
  assert.equal(r.state.name, 'الجمعة');
  assert.equal(r.iqamaAt, null);
  const S = { p: { dhuhr: { friIqama: { on: true, min: 30 } } } };
  const r2 = L.next({ days: fri, now: at(2026, 12, 25, 11, 0), settings: S });
  assert.equal(r2.iqamaAt, at(2026, 12, 25, 12, 48));
});

test('English, and Latin digits in Arabic', () => {
  const r = L.next({ days, now: at(2026, 12, 22, 4, 0), lang: 'en' });
  assert.equal(r.state.name, 'Fajr');
  assert.equal(r.state.adhanLine, 'Adhan 5:33 AM');
  assert.equal(r.state.rtl, false);
  const r2 = L.next({ days, now: at(2026, 12, 22, 4, 0), digits: 'en' });
  assert.equal(r2.state.adhanLine, 'الأذان 5:33 ص');
  assert.equal(r2.state.latinDigits, true);
});

test('fractional minutes are rounded like the screen; nothing left → null', () => {
  const d = [{ y: 2026, m: 12, d: 22, off: 180, times: { ...T, asr: 15 * 60 + 24.6 }, iq: null }];
  const r = L.next({ days: d, now: at(2026, 12, 22, 14, 0), iqama: false });
  assert.equal(r.adhanAt, at(2026, 12, 22, 15, 25));
  assert.equal(L.next({ days: d, now: at(2026, 12, 22, 23, 0) }), null);
});

test('the state stays far below Apple\'s 4 KB limit', () => {
  const r = L.next({ days, now: at(2026, 12, 22, 14, 0) });
  assert.ok(Buffer.byteLength(JSON.stringify(r.state)) < 1024);
  assert.equal(L.MAX_ACTIVE_MS, 8 * HOUR);
});

test('the five prayers of the next prayer\'s day, in order, with short times; Friday is «الجمعة»', () => {
  const r = L.next({ days, now: at(2026, 12, 22, 14, 0) });
  assert.deepEqual(r.state.five.map(x => x.prayer), ['fajr', 'dhuhr', 'asr', 'maghrib', 'isha']);
  assert.deepEqual(r.state.five.map(x => x.time), ['٥:٣٣', '١٢:١٨', '٣:٢٥', '٥:٤٧', '٧:١٧']);
  assert.equal(r.state.five[2].at, r.adhanAt);
  // after Isha the next prayer is tomorrow's Fajr → tomorrow's five
  const n = L.next({ days, now: at(2026, 12, 22, 23, 0) });
  assert.equal(n.state.five[0].at, at(2026, 12, 23, 5, 33));
  const f = L.next({ days: [day(2026, 12, 25)], now: at(2026, 12, 25, 11, 0) });
  assert.equal(f.state.five[1].name, 'الجمعة');
  const e = L.next({ days, now: at(2026, 12, 22, 14, 0), lang: 'en' });
  assert.equal(e.state.five[2].time, '3:25');
});

test('with the five prayers the state stays far below 4 KB, also in English', () => {
  for (const lang of ['ar', 'en']) {
    const r = L.next({ days, now: at(2026, 12, 22, 14, 0), lang });
    assert.ok(Buffer.byteLength(JSON.stringify(r.state)) < 1536, lang + ' ' + Buffer.byteLength(JSON.stringify(r.state)));
  }
});

test('reminder rule: never at first launch, at most once a day, «لا تسألني» from the third time, never after enabling', () => {
  const base = { supported: true, enabled: true, on: false, opens: 2, offMin: 180, now: at(2026, 12, 22, 9, 0) };
  assert.equal(L.remind({ ...base, opens: 1 }).show, false, 'first launch');
  assert.deepEqual(L.remind(base), { show: true, count: 1, offerNever: false });
  const shown = at(2026, 12, 22, 8, 0);
  assert.equal(L.remind({ ...base, ask: { last: shown, count: 1 } }).show, false, 'same day');
  // the local day changes at local midnight (Jeddah), not UTC midnight
  assert.equal(L.remind({ ...base, now: at(2026, 12, 22, 23, 59), ask: { last: shown, count: 1 } }).show, false);
  assert.deepEqual(L.remind({ ...base, now: at(2026, 12, 23, 0, 1), ask: { last: shown, count: 1 } }), { show: true, count: 2, offerNever: false });
  assert.deepEqual(L.remind({ ...base, now: at(2026, 12, 24, 9, 0), ask: { last: shown, count: 2 } }), { show: true, count: 3, offerNever: true });
  assert.equal(L.remind({ ...base, ask: { never: true } }).show, false, 'never again');
  assert.equal(L.remind({ ...base, ask: { enabledOnce: true } }).show, false, 'turned on once');
  assert.equal(L.remind({ ...base, on: true }).show, false, 'already on');
  assert.equal(L.remind({ ...base, enabled: false }).show, false, 'off in iPhone Settings');
  assert.equal(L.remind({ ...base, supported: false }).show, false, 'iOS < 16.2 / no plugin');
});

// 24 Dec 2026 (Hassan): the hour without a leading zero, as the app writes it — «٥:٣٦» not «٠٥:٣٦»
test('no leading zero in any Live Activity time', () => {
  for (const hh of [3, 6, 10, 13, 16, 18, 20]) {
    const r = L.next({ days, now: at(2026, 12, 22, hh, 0) });
    if (r.tooFar) continue;
    const all = [r.state.adhanLine, r.state.iqamaLine, ...r.state.five.map(x => x.time)].join(' ');
    assert.doesNotMatch(all, /(^|\s)[0٠][0-9٠-٩]:/, 'a time starts with 0 at ' + hh + ':00 — ' + all);
  }
});
