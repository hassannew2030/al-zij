// End-to-end check of the native bridge inside the REAL bundled page (app/www), with a mock Capacitor in headless Chromium.
// Proves: no permission prompt at launch · the permission is asked from the alerts card · ≤ 64 notifications · their times are
// the screen's own times (official Umm al-Qura table in Jeddah; astronomical engine + summer time in Toronto) · the
// «add to home screen» banner/button are hidden · settings changes reschedule.
// Run: cd app && npm run bundle && npm run test:e2e        (needs Playwright + Chromium; set PLAYWRIGHT_PATH if not global)
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const APP = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const WWW = path.join(APP, 'www');
let chromium;
for (const p of [process.env.PLAYWRIGHT_PATH, 'playwright', '/opt/npm-tools/node_modules/playwright', '/opt/node22/lib/node_modules/playwright']) {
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

// a stand-in for Capacitor on iOS: records what the bridge hands to the native side
const MOCK = () => {
  const rec = window.__nat = { asked: 0, scheduled: [], cancelled: 0, files: [], perm: 'prompt' };
  const LocalNotifications = {
    checkPermissions: async () => ({ display: rec.perm }),
    requestPermissions: async () => { rec.asked++; rec.perm = 'granted'; return { display: 'granted' }; },
    getPending: async () => ({ notifications: rec.scheduled.map(n => ({ id: n.id })) }),
    cancel: async o => { rec.cancelled += o.notifications.length; const ids = new Set(o.notifications.map(n => n.id)); rec.scheduled = rec.scheduled.filter(n => !ids.has(n.id)); },
    // like iOS: a request with an existing id replaces it; more than 64 pending is an error here (iOS would drop the rest silently)
    schedule: async o => {
      if (rec.failNext) { rec.failNext--; throw new Error('injected schedule failure'); }
      const byId = new Map(rec.scheduled.map(n => [n.id, n])); for (const n of o.notifications) byId.set(n.id, n);
      if (byId.size > 64) throw new Error('more than 64 pending');
      rec.scheduled = [...byId.values()]; return { notifications: o.notifications.map(n => ({ id: String(n.id) })) };
    },
  };
  rec.writes = {}; rec.base = [];
  rec.siteJs = {};
  const Filesystem = { writeFile: async o => { rec.files.push(o.path); rec.writes[o.path] = typeof o.data === 'string' ? o.data.length : 0; if (o.path.endsWith('/index.html')) rec.page = o.data;
      if (typeof o.data === 'string' && o.data.endsWith('/* from-site */')) rec.siteJs[o.path] = 1; return { uri: 'file:///lib/' + o.path }; },
    getUri: async o => ({ uri: 'file:///Library/NoCloud/' + o.path }), rmdir: async () => {} };
  const WebView = { setServerBasePath: async o => { rec.base.push(o.path); }, setServerAssetPath: async o => { rec.base.push('asset:' + o.path); } };
  // the app's own plugin: Apple's place names (#98)
  rec.geo = [];
  const ZijGeocoder = { forward: async o => { rec.fwd = (rec.fwd || []).concat(o.q); return { results: /قرية/.test(o.q) ? [{ name: 'قرية الاختبار', city: 'قرية الاختبار', admin: 'منطقة الباحة', country: 'السعودية', countryCode: 'SA', lat: 20.1, lon: 41.3, tz: 'Asia/Riyadh' }] : [] }; },
    openSettings: async () => { rec.settings = 1; },
    // like Apple's map service, the country follows the place: Toronto (west of Greenwich) is Canada, the rest of the test is Jeddah
    reverse: async o => { rec.geo.push(o); if (o.lon < -30) return { city: 'Toronto', hood: '', subAdmin: 'Toronto', admin: 'Ontario', country: 'Canada', countryCode: 'CA' };
      return { city: 'جدة', hood: 'الروضة', subAdmin: 'جدة', admin: 'منطقة مكة المكرمة', country: 'السعودية', countryCode: 'SA' }; } };
  window.Capacitor = { isNativePlatform: () => true, getPlatform: () => 'ios', Plugins: { LocalNotifications, Filesystem, WebView, ZijGeocoder, App: { addListener: () => {} } } };
};

const b = await chromium.launch();
let fails = 0;
const check = (ok, msg) => { console.log((ok ? '✅ ' : '❌ ') + msg); if (!ok) fails++; };

async function open({ zone, loc, method, lang, at, refused }) {
  const ctx = await b.newContext({ timezoneId: zone, locale: lang === 'en' ? 'en-US' : 'ar-SA', viewport: { width: 390, height: 844 } });
  await ctx.addInitScript(MOCK);
  await ctx.addInitScript(([loc, method, lang, refused]) => {
    if (sessionStorage.getItem('seeded')) return; sessionStorage.setItem('seeded', '1');
    localStorage.setItem('zijWelcomed', '1'); localStorage.setItem('zijLang', lang);
    if (refused) return;   // a new phone that refuses location (no permission is given to this browser context)
    localStorage.setItem('zijLocAuto', '0');
    localStorage.setItem('zijLastLocation', JSON.stringify(loc)); localStorage.setItem('zijLocationLocked', 'true'); localStorage.setItem('zijLockByUser', '1');
  }, [loc, method, lang, refused]);
  const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message));
  p.on('console', m => { if (/\[zij-update\]/.test(m.text())) console.log('   ' + m.text()); });   // the updater's own log, when a check fails
  // a fixed clock for the checks that depend on the calendar (e.g. a window that must cross a summer-time change)
  if (at) await p.clock.setFixedTime(new Date(at));
  // the real Capacitor scripts would look for the iOS bridge; the mock stands in for them
  await p.route(/\/native\/(capacitor|app|local-notifications|filesystem)\.js$/, r => r.fulfill({ body: '', contentType: 'text/javascript' }));
  await p.route(/^https?:\/\/(?!127\.0\.0\.1)/, r => r.abort());
  const out = []; p.on('request', q => { if (!q.url().startsWith(BASE)) out.push(q.url()); });   // every request that tried to leave the phone
  await p.goto(BASE + 'index.html'); await p.waitForTimeout(3500);
  p.out = out;
  return { ctx, p, errs };
}

/* ---- 1 · Jeddah: official table ---- */
{
  const { ctx, p, errs } = await open({ zone: 'Asia/Riyadh', loc: { lat: 21.5433, lon: 39.1728 }, lang: 'ar' });
  let r = await p.evaluate(() => ({ asked: __nat.asked, n: __nat.scheduled.length, perm: zijNative.perm(), bar: !!document.querySelector('#zInsBar'),
    mInstall: (() => { const m = document.getElementById('mInstall'); return m ? getComputedStyle(m).display : 'none'; })(), hide: localStorage.getItem('zijInstallHide') }));
  check(r.asked === 0 && r.n === 0, 'no permission prompt and nothing scheduled at launch (zero-interaction rule)');
  check(!r.bar && r.mInstall === 'none' && r.hide === '1', '«add to home screen» banner and button hidden in the app (#48)');
  // the alerts card shows the native permission button; tapping it asks once and schedules
  await p.evaluate(() => { document.querySelector('[data-scr="prayer"], #tabPrayer')?.click?.(); });
  const hasBtn = await p.evaluate(() => !!document.querySelector('#zNat [data-nat="ask"]'));
  check(hasBtn, 'alerts card offers «اسمح بتنبيه الأذان»');
  await p.evaluate(() => document.querySelector('#zNat [data-nat="ask"]').click());
  await p.waitForTimeout(2500);
  r = await p.evaluate(() => {
    const L = __nat.scheduled, pad = n => String(n).padStart(2, '0');
    const clock = ms => { const d = new Date(ms); return pad(d.getHours()) + ':' + pad(d.getMinutes()); };
    // compare every adhan notification with what the screen computes for that date
    let same = 0, diff = [], official = 0;
    for (const n of L.filter(n => n.extra.kind === 'adhan')) {
      const D = new Date(n.schedule.at); const day = new Date(D.getFullYear(), D.getMonth(), D.getDate(), 12);
      const t = observer.realPrayerTimes(day, hijriCal.fromGregorian(day)); if (t.official) official++;
      const want = AstroMath.minToHHMM(t[n.extra.prayer]).slice(0, 5), h = D.getHours() % 12 || 12;
      const got = pad(h) + ':' + pad(D.getMinutes());
      if (want === got) same++; else diff.push(n.extra.date + ' ' + n.extra.prayer + ' ' + want + '≠' + got);
    }
    return { n: L.length, asked: __nat.asked, adhans: L.filter(n => n.extra.kind === 'adhan').length, same, diff: diff.slice(0, 5), official,
      first: L[0] && { body: L[0].body, title: L[0].title, at: clock(L[0].schedule.at), sound: L[0].sound, silent: L[0].silent },
      reminder: L.find(n => n.extra.kind === 'reminder')?.body, status: document.getElementById('zNat')?.textContent, files: __nat.files };
  });
  check(r.asked === 1, 'permission asked exactly once, from the alerts card');
  check(r.n > 0 && r.n <= 64, `scheduled ${r.n} notifications (≤ 64)`);
  check(r.same === r.adhans && r.adhans > 0, `${r.same}/${r.adhans} adhan times identical to the screen` + (r.diff.length ? ' — ' + r.diff.join(', ') : ''));
  check(r.official === r.adhans, `all ${r.official} from the official Umm al-Qura table`);
  check(/^🕌 حان الآن أذان /.test(r.first.body) && r.first.title === 'الزّيج' && /^(zij-adhan-sd-a1|zij-brass)\.wav$/.test(r.first.sound) && r.first.silent === true, 'first alert: ' + r.first.body + ' at ' + r.first.at + ' · ' + r.first.sound);   // the muezzin by default (8 Dec); brass until his clip is written
  check(/افتح الزّيج/.test(r.reminder || ''), 'reminder to open Al-Zij is scheduled');
  check(/✅/.test(r.status || ''), 'status line: ' + (r.status || '').trim());
  check(r.files.filter(f => /^Sounds\/zij-\w+\.wav$/.test(f)).length === 3, 'alert sounds copied to Library/Sounds');
  // change a setting the way the user does (the card's own switch) → reschedules with the iqamah alerts
  await p.evaluate(() => { const c = document.querySelector('#zAl input[data-k="maghrib.iqama.on"]'); c.checked = true; c.dispatchEvent(new Event('change', { bubbles: true })); });
  await p.waitForTimeout(6000);
  r = await p.evaluate(() => ({ n: __nat.scheduled.length, iq: __nat.scheduled.filter(n => n.extra.kind === 'iqama' && n.extra.prayer === 'maghrib').length, bodies: __nat.scheduled.filter(n => n.extra.kind === 'iqama').slice(0, 1).map(n => n.body) }));
  check(r.iq > 0 && r.n <= 64, `after turning on Maghrib iqamah: ${r.iq} iqamah alerts, ${r.n} total — «${r.bodies[0]}»`);
  // all three alerts for every prayer → the adhan still covers 8 days (#71), the status line says how far each reaches
  await p.evaluate(() => {
    for (const k of ['fajr', 'dhuhr', 'asr', 'maghrib', 'isha']) for (const x of ['pre', 'iqama']) {
      const c = document.querySelector(`#zAl input[data-k="${k}.${x}.on"]`); if (c && !c.checked) { c.checked = true; c.dispatchEvent(new Event('change', { bubbles: true })); }
    }
    // 16 Dec 2026: Friday is its own card — its reminder and iqamah too
    for (const x of ['friPre', 'friIqama']) { const c = document.querySelector(`#zAl input[data-k="dhuhr.${x}.on"]`); if (c && !c.checked) { c.checked = true; c.dispatchEvent(new Event('change', { bubbles: true })); } }
  });
  await p.waitForTimeout(6000);
  r = await p.evaluate(() => {
    const L = __nat.scheduled, ad = L.filter(n => n.extra.kind === 'adhan');
    return { n: L.length, adhans: ad.length, days: new Set(ad.map(n => n.extra.date)).size, extra: L.filter(n => n.extra.kind === 'pre' || n.extra.kind === 'iqama').length,
             status: document.getElementById('zNat')?.textContent };
  });
  check(r.n === 64 && r.adhans >= 40 && r.days >= 8, `all three alerts on: ${r.adhans} adhans over ${r.days} days + ${r.extra} before/iqamah alerts (${r.n} total)`);
  check(/قبل الأذان والإقامة/.test(r.status || ''), 'status line with all three: ' + (r.status || '').trim());
  // Time Sensitive for every prayer alert, an ordinary level for the reminder (#71, review)
  r = await p.evaluate(() => {
    const L = __nat.scheduled;
    return { ts: L.filter(n => n.extra.kind !== 'reminder').every(n => n.interruptionLevel === 'timeSensitive'),
             rem: (L.find(n => n.extra.kind === 'reminder') || {}).interruptionLevel };
  });
  check(r.ts && r.rem === 'active', `interruption level: alerts timeSensitive, reminder ${r.rem}`);
  // a failing schedule() must not leave the phone without alerts: the old ones stay until the next good run
  r = await p.evaluate(async () => {
    const before = __nat.scheduled.length;
    __nat.failNext = 2;                                   // both the attempt and its single retry fail
    localStorage.setItem('zijAdhanOffsets', JSON.stringify({ fajr: 1 }));   // any change → resync
    await zijNative.resync('test-fail');
    const during = __nat.scheduled.length;
    __nat.failNext = 0;
    localStorage.removeItem('zijAdhanOffsets');
    await zijNative.resync('test-ok');
    return { before, during, after: __nat.scheduled.length };
  });
  check(r.before > 0 && r.during === r.before && r.after > 0, `schedule failure keeps the old alerts (${r.before} → ${r.during} during the failure → ${r.after} after)`);
  check(errs.length === 0, 'no page errors' + (errs.length ? ': ' + errs.slice(0, 3).join(' | ') : ''));
  await ctx.close();
}

/* ---- 2 · Toronto across the end of summer time (1 Nov 2026), English ---- */
{
  // pinned to 28 Oct 2026 so the alert window always crosses the clock change of 1 Nov (the check was written on 24 Oct and
  // failed once the real date moved past it)
  const { ctx, p, errs } = await open({ zone: 'America/Toronto', loc: { lat: 43.6532, lon: -79.3832 }, lang: 'en', at: '2026-10-28T12:00:00-04:00' });
  await p.evaluate(() => { __nat.perm = 'granted'; return zijNative.resync('test'); });
  await p.waitForTimeout(1500);
  const r = await p.evaluate(() => {
    const L = __nat.scheduled.filter(n => n.extra.kind === 'adhan'), pad = n => String(n).padStart(2, '0');
    let same = 0, diff = [], offs = new Set();
    for (const n of L) {
      const D = new Date(n.schedule.at); const day = new Date(D.getFullYear(), D.getMonth(), D.getDate(), 12);
      offs.add(day.getTimezoneOffset());
      const t = observer.realPrayerTimes(day, hijriCal.fromGregorian(day));
      const want = AstroMath.minToHHMM(t[n.extra.prayer]).slice(0, 5), got = pad(D.getHours() % 12 || 12) + ':' + pad(D.getMinutes());
      if (want === got) same++; else diff.push(n.extra.date + ' ' + n.extra.prayer + ' ' + want + '≠' + got);
    }
    const dates = [...new Set(L.map(n => n.extra.date))];
    return { n: __nat.scheduled.length, adhans: L.length, same, diff: diff.slice(0, 5), offs: [...offs], dates: [dates[0], dates[dates.length - 1]], body: L[0] && L[0].body, method: observer.activeMethod() };
  });
  check(r.method === 'ISNA', 'Toronto uses ISNA');
  check(r.offs.length === 2, `window crosses the clock change (UTC offsets seen: ${r.offs.map(o => -o / 60).join(', ')}) ${r.dates.join(' → ')}`);
  check(r.same === r.adhans && r.adhans > 0, `${r.same}/${r.adhans} adhan times identical to the screen across the change` + (r.diff.length ? ' — ' + r.diff.join(', ') : ''));
  check(r.n <= 64, `${r.n} notifications (≤ 64)`);
  check(/^🕌 \w+ adhan now$/.test(r.body || ''), 'English wording: ' + r.body);   // 16 Dec 2026: the timeline's words
  check(errs.length === 0, 'no page errors' + (errs.length ? ': ' + errs.slice(0, 3).join(' | ') : ''));
  await ctx.close();
}

/* ---- 3 · silent web update: a newer build on the site → snapshot saved → next launch switches to it ---- */
{
  const ROOT = path.resolve(APP, '..');
  const site = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
  const cur = /window\.ZIJ_BUILD="(\d+)"/.exec(site)[1], next = String(+cur + 1);
  const newer = site.replace('window.ZIJ_BUILD="' + cur + '"', 'window.ZIJ_BUILD="' + next + '"');
  const { ctx, p, errs } = await open({ zone: 'Asia/Riyadh', loc: { lat: 21.5433, lon: 39.1728 }, lang: 'ar' });
  const cors = { 'access-control-allow-origin': '*' };
  await p.route('https://alzijapp.com/version.json*', r => r.fulfill({ body: JSON.stringify({ build: next }), contentType: 'application/json', headers: cors }));
  await p.route('https://alzijapp.com/index.html*', r => r.fulfill({ body: newer, contentType: 'text/html', headers: cors }));
  // the page's own scripts come from the site with the page (review 18 Nov, item 2); marked so the test can tell them apart
  await p.route(/^https:\/\/alzijapp\.com\/[\w-]+\.js(\?|$)/, r => {
    const f = new URL(r.request().url()).pathname.slice(1);
    r.fulfill({ body: fs.readFileSync(path.join(ROOT, f), 'utf8') + '\n/* from-site */', contentType: 'text/javascript', headers: cors });
  });
  await p.waitForTimeout(15000);
  let r = await p.evaluate(() => ({ snap: JSON.parse(localStorage.getItem('zijLiveSnap') || 'null'), files: __nat.files.filter(f => f.startsWith('zij-web/')), page: __nat.page || '' }));
  check(r.snap && r.snap.build === next && /zij-web\/\d+$/.test(r.snap.path), 'newer build downloaded and saved as a snapshot: ' + (r.snap && r.snap.path));
  check(r.files.includes('zij-web/' + next + '/index.html') && r.files.includes('zij-web/' + next + '/data/uq/c/74.json') && r.files.includes('zij-web/' + next + '/native/zij-native.js'), `snapshot is complete (${r.files.length} files: page + fonts, data, sounds, native scripts)`);
  const sj = await p.evaluate(() => Object.keys(__nat.siteJs || {}));
  check(['variants.js', 'voice.js', 'home-designs.js'].every(f => sj.includes('zij-web/' + next + '/' + f)), 'the page\'s scripts came from the site with the page: ' + sj.map(f => f.split('/').pop()).join(', '));
  check(r.page.includes('<!-- zij-native -->') && r.page.includes('"snapshot":"' + next + '"'), 'downloaded page got the native bridge');
  // 25 Nov 22:20: no 6-hour wait — leaving the app switches to the ready page out of sight, so the next opening shows it
  await p.evaluate(() => { Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' }); document.dispatchEvent(new Event('visibilitychange')); });
  await p.waitForTimeout(500);
  const sw = await p.evaluate(() => __nat.base.slice());
  check(sw.length === 1 && /zij-web\/\d+$/.test(sw[0]), 'leaving the app switches to the ready page at once (no 6-hour wait, no fresh launch needed): ' + sw[0]);
  await p.evaluate(() => { document.dispatchEvent(new Event('visibilitychange')); });
  check((await p.evaluate(() => __nat.base.length)) === 1, 'and only once');
  const p2 = await ctx.newPage(); p2.on('pageerror', e => errs.push(e.message));
  await p2.route(/\/native\/(capacitor|app|local-notifications|filesystem)\.js$/, x => x.fulfill({ body: '', contentType: 'text/javascript' }));
  await p2.route(/^https?:\/\/(?!127\.0\.0\.1)/, x => x.abort());
  await p2.goto(BASE + 'index.html'); await p2.waitForTimeout(1500);
  r = await p2.evaluate(() => __nat.base);
  check(r.length === 1 && /zij-web\/\d+$/.test(r[0]), 'next launch switches the web view to the snapshot: ' + r[0]);
  check(errs.length === 0, 'no page errors' + (errs.length ? ': ' + errs.slice(0, 3).join(' | ') : ''));
  await ctx.close();
}

/* ---- 3b · privacy in the app (#98): no weather, place names from Apple, nothing to OpenStreetMap / BigDataCloud / Open-Meteo weather ---- */
{
  const { ctx, p, errs } = await open({ zone: 'Asia/Riyadh', loc: { lat: 21.5433, lon: 39.1728 }, lang: 'ar' });
  await p.waitForTimeout(4000);
  const r = await p.evaluate(() => {
    const hidden = id => { const e = document.getElementById(id); return !e || getComputedStyle(e.parentElement).display === 'none'; };
    let place = null; try { place = JSON.parse(localStorage.getItem('zijPlace2') || 'null'); } catch (e) {}
    return { geo: __nat.geo.length, place, wx: ['dataTemp', 'dataAQI', 'dataWeatherCondition', 'dataHumidity'].every(hidden),
             elev: !hidden('dataElevation'), guard: !!window.__zijGuard };
  });
  // the Sky screen is its own frame: it must get the same guard, and its weather card must be hidden
  const sky = await p.evaluate(() => new Promise(res => zijLoadMod('sky', w => setTimeout(() => {
    const card = w.document.getElementById('wx'), sec = card && card.closest('section');
    res({ guard: !!w.__zijGuard, hidden: !sec || w.getComputedStyle(sec).display === 'none' });
  }, 2500))));
  check(sky.guard && sky.hidden, 'Sky screen: guarded, weather card hidden');
  const leaked = p.out.filter(u => !/^https:\/\/alzijapp\.com\//.test(u));   // #98 (أ): only the app's own site may be asked
  check(r.guard, 'privacy guard installed before the page scripts');
  check(leaked.length === 0, 'nothing leaves the phone except alzijapp.com (no Aladhan, Open-Meteo, OpenStreetMap, BigDataCloud, IP services)' + (leaked.length ? ': ' + leaked.slice(0, 3).join(' | ') : ''));
  check(r.geo > 0 && r.place && r.place.city === 'جدة' && r.place.hood === 'الروضة', 'place name from Apple\'s map service: ' + JSON.stringify(r.place && [r.place.city, r.place.hood, r.place.src]));
  check(r.wx, 'weather and air-quality cells hidden in the app');
  check(!r.elev, 'elevation hidden too (#98 أ)');
  check(errs.length === 0, 'no page errors' + (errs.length ? ': ' + errs.slice(0, 3).join(' | ') : ''));
  await ctx.close();
}

/* ---- 3c · location refused (#98 أ): the card shows the alternative, the city is chosen in one tap, nothing leaves ---- */
{
  const { ctx, p, errs } = await open({ zone: 'Asia/Riyadh', loc: { lat: 21.5433, lon: 39.1728 }, lang: 'ar', refused: true });
  await p.waitForTimeout(2500);
  const big = await p.evaluate(() => [...document.querySelectorAll('#zPlaceCard #zPCbig button')].map(b => b.textContent));
  check(big.join(',') === 'مكة المكرمة,المدينة المنورة,الرياض,جدة,الدمام', 'refusal card by itself, with the big Saudi cities: ' + big.join('، '));
  await p.fill('#zPCq', 'تبو'); await p.waitForTimeout(1200);
  const local = await p.evaluate(() => [...document.querySelectorAll('#zPCres button')].map(b => b.textContent).join(' | '));
  await p.fill('#zPCq', 'قرية'); await p.waitForTimeout(1500);
  const apple = await p.evaluate(() => [...document.querySelectorAll('#zPCres button')].map(b => b.textContent).join(' | '));
  check(/تبوك/.test(local) && /قرية الاختبار/.test(apple), 'search: the phone\'s list (' + local.split(' | ')[0] + '), then Apple Maps (' + apple + ')');
  await p.click('#zPCbig button:nth-child(3)'); await p.waitForTimeout(1500);
  const after = await p.evaluate(() => ({ chip: (document.getElementById('hCityName') || {}).textContent, pick: JSON.parse(localStorage.getItem('zijPick') || 'null'), card: !!document.getElementById('zPlaceCard') }));
  check(after.pick && after.pick.name === 'الرياض' && /الرياض \(مختارة\)/.test(after.chip) && !after.card, 'one tap: Riyadh chosen, the chip says «' + after.chip + '»');
  const leaked = p.out.filter(u => !/^https:\/\/alzijapp\.com\//.test(u));
  check(leaked.length === 0, 'nothing left the phone while choosing' + (leaked.length ? ': ' + leaked.slice(0, 3).join(' | ') : ''));
  check(errs.length === 0, 'no page errors' + (errs.length ? ': ' + errs.slice(0, 3).join(' | ') : ''));
  await ctx.close();
}

/* ---- 4 · outside the app (plain browser): the bridge does nothing ---- */
{
  const ctx = await b.newContext({ timezoneId: 'Asia/Riyadh' }); const p = await ctx.newPage();
  await p.route(/^https?:\/\/(?!127\.0\.0\.1)/, r => r.abort());
  await p.route(/\/native\/(capacitor|app|local-notifications|filesystem)\.js$/, r => r.fulfill({ body: '', contentType: 'text/javascript' }));
  await p.addInitScript(() => localStorage.setItem('zijWelcomed', '1'));
  await p.goto(BASE + 'index.html'); await p.waitForTimeout(2000);
  const r = await p.evaluate(() => ({ nat: window.ZIJ_NATIVE, api: typeof window.zijNative, css: !!document.getElementById('zijNativeCss') }));
  check(r.nat === false && r.api === 'undefined' && !r.css, 'in a normal browser the bridge stays off');
  await ctx.close();
}

await b.close(); server.close();
console.log(fails ? `FAIL ${fails}` : 'ALL OK');
process.exit(fails ? 1 : 0);
