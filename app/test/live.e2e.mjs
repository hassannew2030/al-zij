// End-to-end check of the Live Activity wiring (branch pending/live-activities) inside the REAL bundled page (app/www),
// with a mock Capacitor + a mock ZijLive plugin in headless Chromium.
// Proves: OFF by default (nothing started; any leftover activity is ended once) · the switch is in the alerts card only ·
// turning it on starts ONE activity whose prayer and adhan minute are the screen's own · turning it off ends it ·
// an app without the plugin shows no switch · nothing leaves the phone.
// Run: cd app && npm run bundle && node test/live.e2e.mjs        (needs Playwright + Chromium)
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const APP = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const WWW = path.join(APP, 'www');
let chromium;
for (const p of [process.env.PLAYWRIGHT_PATH, 'playwright', '/opt/npm-tools/node_modules/playwright']) {
  if (!p) continue; try { ({ chromium } = require(p)); break; } catch (e) {}
}
if (!chromium) { console.log('SKIP: Playwright not found'); process.exit(0); }
if (!fs.existsSync(path.join(WWW, 'index.html'))) { console.error('run npm run bundle first'); process.exit(1); }

const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.json': 'application/json', '.woff': 'font/woff', '.png': 'image/png', '.svg': 'image/svg+xml', '.wav': 'audio/wav' };
const server = http.createServer((q, s) => {
  const u = decodeURIComponent(new URL(q.url, 'http://x').pathname); const f = path.join(WWW, u === '/' ? 'index.html' : u);
  if (!f.startsWith(WWW) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { s.writeHead(404); return s.end(); }
  s.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(s);
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const BASE = 'http://127.0.0.1:' + server.address().port + '/';

const MOCK = withLive => {
  const rec = window.__nat = { live: [] };
  const LocalNotifications = { checkPermissions: async () => ({ display: 'prompt' }), requestPermissions: async () => ({ display: 'granted' }),
    getPending: async () => ({ notifications: [] }), cancel: async () => {}, schedule: async o => ({ notifications: [] }) };
  const Filesystem = { writeFile: async () => ({ uri: 'file:///x' }), getUri: async o => ({ uri: 'file:///x/' + o.path }), rmdir: async () => {} };
  const Plugins = { LocalNotifications, Filesystem, WebView: { setServerBasePath: async () => {} }, App: { addListener: () => {} },
    ZijGeocoder: { reverse: async () => ({ city: 'جدة', countryCode: 'SA', country: 'السعودية' }), forward: async () => ({ results: [] }) } };
  if (withLive) Plugins.ZijLive = {
    available: async () => ({ supported: true, enabled: true }),
    start: async s => { rec.live.push(['start', s]); return { id: 'a1' }; },
    update: async s => { rec.live.push(['update', s]); return { id: 'a1' }; },
    end: async () => { rec.live.push(['end']); }
  };
  window.Capacitor = { isNativePlatform: () => true, getPlatform: () => 'ios', Plugins };
};

const b = await chromium.launch();
let fails = 0;
const check = (ok, msg) => { console.log((ok ? '✅ ' : '❌ ') + msg); if (!ok) fails++; };

async function open(withLive) {
  const ctx = await b.newContext({ timezoneId: 'Asia/Riyadh', locale: 'ar-SA', viewport: { width: 390, height: 844 } });
  await ctx.addInitScript(MOCK, withLive);
  await ctx.addInitScript(() => {
    if (sessionStorage.getItem('seeded')) return; sessionStorage.setItem('seeded', '1');
    localStorage.setItem('zijWelcomed', '1'); localStorage.setItem('zijLang', 'ar'); localStorage.setItem('zijLocAuto', '0');
    localStorage.setItem('zijLastLocation', JSON.stringify({ lat: 21.5433, lon: 39.1728 })); localStorage.setItem('zijLocationLocked', 'true'); localStorage.setItem('zijLockByUser', '1');
  });
  const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message));
  // a fixed daytime clock in Jeddah (10:00, 22 Dec 2026): the next prayer is Dhuhr, well inside Apple's 8 hours
  await p.clock.setFixedTime(new Date('2026-12-22T10:00:00+03:00'));
  await p.route(/\/native\/(capacitor|app|local-notifications|filesystem)\.js$/, r => r.fulfill({ body: '', contentType: 'text/javascript' }));
  await p.route(/^https?:\/\/(?!127\.0\.0\.1)/, r => r.abort());
  // the silent web update may ask alzijapp.com for version.json (the app's own rule); nothing else may leave the phone
  const out = []; p.on('request', q => { if (!q.url().startsWith(BASE) && !/^https:\/\/alzijapp\.com\//.test(q.url())) out.push(q.url()); });
  await p.goto(BASE + 'index.html'); await p.waitForTimeout(4500);
  return { ctx, p, errs, out };
}

{
  const { ctx, p, errs, out } = await open(true);
  let r = await p.evaluate(() => ({ live: __nat.live.map(x => x[0]), sw: !!document.querySelector('#zAl #zLive [data-live=toggle]'),
    on: document.querySelector('#zLive [data-live=toggle]')?.getAttribute('aria-checked'), outside: document.querySelectorAll('#zLive').length,
    text: document.querySelector('#zLive')?.textContent }));
  check(!r.live.includes('start'), 'off by default: nothing started at launch');
  check(r.live.filter(x => x === 'end').length === 1, 'off: a leftover activity is ended once at launch (' + r.live.join(',') + ')');
  check(r.sw && r.on === 'false' && r.outside === 1, 'the switch is in the alerts card only, off: «' + (r.text || '').trim() + '»');

  await p.evaluate(() => document.querySelector('#zLive [data-live=toggle]').click());
  await p.waitForTimeout(1500);
  r = await p.evaluate(() => {
    const st = __nat.live.filter(x => x[0] === 'start');
    const s = st.length ? st[st.length - 1][1] : null;
    if (!s) return { n: 0 };
    // the screen's own minute for that prayer, for the day of the adhan
    const D = new Date(s.adhanAt), day = new Date(D.getFullYear(), D.getMonth(), D.getDate(), 12);
    const t = observer.realPrayerTimes(day, hijriCal.fromGregorian(day));
    const want = AstroMath.minToHHMM(t[s.prayer]).slice(0, 5), pad = n => String(n).padStart(2, '0');
    const got = pad(D.getHours() % 12 || 12) + ':' + pad(D.getMinutes());
    return { n: st.length, s, want, got, nowAt: Date.now(), on: document.querySelector('#zLive [data-live=toggle]').getAttribute('aria-checked'),
      ls: localStorage.getItem('zijLive'), bytes: new Blob([JSON.stringify(s)]).size };
  });
  check(r.n === 1 && r.on === 'true' && r.ls === '1', 'turned on: one activity started');
  check(r.s && r.s.prayer === 'dhuhr' && r.s.adhanAt > r.nowAt && r.want === r.got, `next prayer ${r.s && r.s.name}: adhan ${r.got} = the screen's ${r.want} · «${r.s && r.s.adhanLine}» «${r.s && r.s.iqamaLine}»`);
  check(r.bytes < 4096, `state ${r.bytes} bytes (< 4 KB, Apple's limit)`);
  check(r.s && r.s.five && r.s.five.length === 5 && r.s.five.map(x => x.prayer).join() === 'fajr,dhuhr,asr,maghrib,isha' && r.s.five[1].at === r.s.adhanAt,
    'the five prayers of the day: ' + (r.s && r.s.five ? r.s.five.map(x => x.name + ' ' + x.time).join(' · ') : '—'));

  await p.waitForTimeout(9000);   // two watch ticks: nothing changed → no new start/update
  r = await p.evaluate(() => __nat.live.filter(x => x[0] !== 'end').length);
  check(r === 1, 'no repeated start/update while nothing changes (' + r + ')');

  await p.evaluate(() => document.querySelector('#zLive [data-live=toggle]').click());
  await p.waitForTimeout(800);
  r = await p.evaluate(() => ({ last: __nat.live[__nat.live.length - 1][0], ls: localStorage.getItem('zijLive') }));
  check(r.last === 'end' && r.ls === '0', 'turned off: the activity is ended');
  check(!out.length, 'nothing left the phone (except the app\'s own update check at alzijapp.com)' + (out.length ? ': ' + out.slice(0, 3).join(' ') : ''));
  check(!errs.length, 'no page errors' + (errs.length ? ': ' + errs.join(' | ') : ''));
  await ctx.close();
}
/* ---- the reminder sheet ---- */
{
  const { ctx, p, errs } = await open(true);
  await p.waitForTimeout(3500);
  const sheet = () => p.evaluate(() => { const e = document.getElementById('zLiveAsk'); return e ? [...e.querySelectorAll('[data-ask]')].map(b => b.dataset.ask).join(',') : ''; });
  check(await sheet() === '', 'first launch: no reminder (zero-interaction rule)');
  await p.reload(); await p.waitForTimeout(8000);
  check(await sheet() === 'on,later', 'second launch: the reminder with «فعّل» and «لاحقًا»');
  await p.evaluate(() => document.querySelector('#zLiveAsk [data-ask=later]').click());
  check(await sheet() === '' && !(await p.evaluate(() => __nat.live.some(x => x[0] === 'start'))), '«لاحقًا»: closed, nothing started');
  await p.reload(); await p.waitForTimeout(8000);
  check(await sheet() === '', 'same day again: no reminder');
  // the third time (two earlier days): «لا تسألني مرة أخرى» too
  await p.evaluate(() => localStorage.setItem('zijLiveAsk', JSON.stringify({ last: Date.now() - 2 * 86400000, count: 2 })));
  await p.reload(); await p.waitForTimeout(8000);
  check(await sheet() === 'on,later,never', 'third time: «لا تسألني مرة أخرى» offered');
  await p.evaluate(() => document.querySelector('#zLiveAsk [data-ask=never]').click());
  await p.evaluate(() => { const a = JSON.parse(localStorage.getItem('zijLiveAsk')); a.last = Date.now() - 5 * 86400000; localStorage.setItem('zijLiveAsk', JSON.stringify(a)); });
  await p.reload(); await p.waitForTimeout(8000);
  check(await sheet() === '' && await p.evaluate(() => !!document.querySelector('#zLive [data-live=toggle]')), '«لا تسألني»: never again, the switch in the card still works');
  // «فعّل» turns it on and starts it, and the reminder stops for good
  await p.evaluate(() => localStorage.setItem('zijLiveAsk', JSON.stringify({ last: Date.now() - 86400000, count: 1 })));
  await p.reload(); await p.waitForTimeout(8000);
  await p.evaluate(() => document.querySelector('#zLiveAsk [data-ask=on]').click());
  await p.waitForTimeout(1500);
  const r = await p.evaluate(() => ({ on: localStorage.getItem('zijLive'), a: JSON.parse(localStorage.getItem('zijLiveAsk')), st: __nat.live.filter(x => x[0] === 'start').length }));
  check(r.on === '1' && r.a.enabledOnce === true && r.st >= 1, '«فعّل»: turned on, started, and the reminder stops for good');
  check(!errs.length, 'no page errors' + (errs.length ? ': ' + errs.join(' | ') : ''));
  await ctx.close();
}
{
  const { ctx, p, errs } = await open(false);
  const r = await p.evaluate(() => ({ sw: !!document.querySelector('#zLive'), nat: !!document.querySelector('#zNat') }));
  check(!r.sw && r.nat, 'an app built without the plugin: no switch, the alerts card as before');
  check(!errs.length, 'no page errors' + (errs.length ? ': ' + errs.join(' | ') : ''));
  await ctx.close();
}
await b.close(); server.close();
console.log(fails ? 'FAIL ' + fails : 'ALL OK');
process.exit(fails ? 1 : 0);
