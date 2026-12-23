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
  assert.equal(r.state.adhanLine, 'الأذان ٠٣:٢٥ م');
  assert.equal(r.state.iqamaLine, 'الإقامة ٠٣:٤٥ م');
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
  assert.equal(r.state.adhanLine, 'Adhan 05:33 AM');
  assert.equal(r.state.rtl, false);
  const r2 = L.next({ days, now: at(2026, 12, 22, 4, 0), digits: 'en' });
  assert.equal(r2.state.adhanLine, 'الأذان 05:33 ص');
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
