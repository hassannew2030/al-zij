/* Al-Zij — native bridge (iPhone app only).
   Injected by app/scripts/bundle-web.mjs into the app's COPY of index.html, right after <meta charset>, so it runs before the
   page's own scripts. The live site never loads this file. Outside the Capacitor app it does nothing at all.

   What it does inside the app:
   1. Adhan alerts that fire with the phone locked or Al-Zij closed: the next alerts (before-adhan · adhan · iqamah, exactly as
      the user set them in Prayer → Alerts) are handed to iOS as local notifications — at most 64, the iOS ceiling, the adhan
      first: every adhan of the next 8 days is kept before any other alert, then the nearest of the rest (#71) — computed
      with the page's own prayer-time engine (observer.realPrayerTimes + the official Umm al-Qura table), so the minutes are
      the ones on the screen. Recomputed on every open, on every return to the screen, and whenever a setting, the place or
      the method changes. A gentle reminder near the end of the window asks the user to open Al-Zij so alerts keep coming.
   2. Notification permission is asked only from the alerts settings (a tap there), never on first launch.
   3. The web-only «add Al-Zij to your home screen» banner and button are hidden (table row #48).
   4. Links to the site's own pages (/privacy/, /support/ …) open on alzijapp.com.
   5. Silent web updates: see zij-live-update.js.
   6. (branch pending/live-activities — owner's approval pending) The prayer countdown on the Lock Screen and in the Dynamic
      Island (iOS Live Activity, plugin ZijLive). OFF unless the user turns it on in the alerts card. Local only: started
      while Al-Zij is open (Apple allows a start only then), it counts down by itself, and moves to the next prayer at the
      next open. Nothing is sent anywhere. Nothing is added to the clock face. */
(function () {
  'use strict';
  var Cap = window.Capacitor;
  var isNative = !!(Cap && typeof Cap.isNativePlatform === 'function' && Cap.isNativePlatform());
  window.ZIJ_NATIVE = isNative;
  if (!isNative) return;

  var CFG = window.ZIJ_NATIVE_CFG || {};
  var SITE = CFG.site || 'https://alzijapp.com';
  var LS = {
    get: function (k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
    set: function (k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  };
  var log = function () { try { console.log.apply(console, ['[zij-native]'].concat([].slice.call(arguments))); } catch (e) {} };
  function plugin(name) {
    try { if (Cap.Plugins && Cap.Plugins[name]) return Cap.Plugins[name]; } catch (e) {}
    try { if (typeof Cap.registerPlugin === 'function') return Cap.registerPlugin(name); } catch (e) {}
    return null;
  }
  var LN = plugin('LocalNotifications');
  var FS = plugin('Filesystem');
  var LA = plugin('ZijLive');            // Live Activity (pending/live-activities); null in an app built without it

  /* ---------- 3 · no «add to home screen» inside the app (#48), before the page's own script decides ---------- */
  LS.set('zijInstallHide', '1');
  var css = document.createElement('style');
  css.id = 'zijNativeCss';
  css.textContent = '#zInsBar,#mInstall,#zIns{display:none!important}' +
    '#zNat{margin:8px 0 4px;padding:10px 12px;border:1px solid var(--h-line,rgba(201,163,93,.22));border-radius:12px;font-size:14px;line-height:1.6;color:var(--h-dim,#8a8570)}' +
    '#zLive{margin:4px 0 8px;padding:10px 12px;border:1px solid var(--h-line,rgba(201,163,93,.22));border-radius:12px;font-size:14px;line-height:1.6;color:var(--h-dim,#8a8570)}' +
    '#zLive button{display:flex;align-items:center;gap:10px;width:100%;background:none;border:0;padding:0;color:var(--h-brass-l,#eddba0);font-family:inherit;font-size:16px;font-weight:700;text-align:start;cursor:pointer}' +
    '#zLive .sw{flex:none;width:42px;height:24px;border-radius:12px;background:var(--h-raise,#161c2c);border:1px solid var(--h-brass-d,#7c5f30);position:relative}' +
    '#zLive .sw:after{content:"";position:absolute;top:3px;inset-inline-start:3px;width:16px;height:16px;border-radius:50%;background:var(--h-dim,#8a8570);transition:inset-inline-start .15s}' +
    '#zLive [aria-checked=true] .sw{background:var(--h-brass-d,#7c5f30)}#zLive [aria-checked=true] .sw:after{inset-inline-start:21px;background:var(--h-brass-l,#eddba0)}' +
    '#zLive .n{margin-top:6px}' +
    '#zLiveAsk{position:fixed;inset:0;z-index:2147483000;background:rgba(0,0,0,.55);display:flex;align-items:flex-end;justify-content:center}' +
    '#zLiveAsk .sh{width:100%;max-width:480px;background:#0b1224;border:1px solid var(--h-brass-d,#7c5f30);border-bottom:0;border-radius:22px 22px 0 0;padding:20px 20px calc(18px + env(safe-area-inset-bottom));color:var(--h-ink,#cfc4a4);font-size:15px;line-height:1.7;text-align:center}' +
    '#zLiveAsk h3{margin:0 0 6px;color:#e8c983;font-size:19px}#zLiveAsk p{margin:0 0 14px}' +
    '#zLiveAsk button{display:block;width:100%;margin-top:8px;border-radius:22px;padding:11px 12px;font-family:inherit;font-size:16px;font-weight:700;cursor:pointer}' +
    '#zLiveAsk [data-ask=on]{background:#e8c983;color:#0b1224;border:0}#zLiveAsk [data-ask=later]{background:none;color:#e8c983;border:1px solid var(--h-brass-d,#7c5f30)}' +
    '#zLiveAsk [data-ask=never]{background:none;border:0;color:var(--h-dim,#8a8570);font-size:14px;font-weight:400}' +
    '#zNat b{color:var(--h-brass-l,#eddba0)}#zNat button{display:block;width:100%;margin-top:8px;background:var(--h-raise,#161c2c);border:1px solid var(--h-brass-d,#7c5f30);border-radius:20px;padding:9px 12px;color:var(--h-brass-l,#eddba0);font-family:inherit;font-size:16px;font-weight:700;cursor:pointer}';
  (document.head || document.documentElement).appendChild(css);

  /* ---------- 4 · the site's own pages open on alzijapp.com ---------- */
  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest && e.target.closest('a[href^="/"]');
    if (!a) return;
    var href = a.getAttribute('href');
    if (!/^\/(privacy|support|about|mawaqit)(\/|$)/.test(href)) return;
    e.preventDefault();
    window.open(SITE + href, '_blank');
  }, true);

  /* ---------- 1 · adhan alerts as iOS local notifications ---------- */
  var LANG = function () { return window.ZIJ_LANG === 'en' ? 'en' : 'ar'; };
  var T = function (a, e) { return LANG() === 'en' ? e : a; };
  // enough days for the planner (adhan first, #71): at least the guaranteed window (8 days), and enough for the main alerts
  // alone to fill all 63 slots when the other alerts are few (adhan only: 5 a day ≈ 12½ days)
  function daysNeeded(S) {
    var main = 0;
    if (S && S.on !== false && S.p) Object.keys(S.p).forEach(function (k) {
      var c = S.p[k]; if (c && ((c.pre && c.pre.on) || (c.adhan && c.adhan.on) || (c.iqama && c.iqama.on))) main++;
    });
    var g = (window.ZijSchedule && ZijSchedule.GUARANTEE_DAYS) || 8;
    return Math.max(3, Math.min(40, Math.max(g + 2, Math.ceil(63 / Math.max(main, 1)) + 2)));
  }
  var perm = 'unknown';          // granted | denied | prompt | unknown
  // kept in memory only: the first sync of every launch always rewrites the pending list, so the plugin knows each
  // notification's `silent` flag in this process (not shown on top of the page's own alert while Al-Zij is on screen)
  var lastSig = '';
  var lastPlan = null, busy = false, again = false;

  function settings() {
    try { if (window.zijAlerts && zijAlerts.get) return zijAlerts.get(); } catch (e) {}
    try { return JSON.parse(LS.get('zijAlerts') || 'null'); } catch (e) { return null; }
  }
  function engineReady() { return typeof window.observer !== 'undefined' && window.observer && typeof observer.realPrayerTimes === 'function' && window.hijriCal; }

  // the coming days' prayer times, from the page's own engine (same call the screen and the in-page alerts use)
  function days(now, count) {
    var out = [];
    var tz0 = observer.tzAt ? observer.tzAt(new Date(now)) : observer.tz;
    var l0 = new Date(now + tz0 * 3600000);
    // from YESTERDAY: yesterday's Isha / its iqamah can fall after midnight (high latitudes in summer, late iqamah) and must
    // still be scheduled when the plan is made at 00:05 (review, 10 Nov); the planner drops everything already past
    for (var i = -1; i < (count || 14); i++) {
      var y = l0.getUTCFullYear(), m = l0.getUTCMonth(), d = l0.getUTCDate() + i;
      var guess = Date.UTC(y, m, d, 12) - tz0 * 3600000;                         // local noon that day …
      var tz = observer.tzAt ? observer.tzAt(new Date(guess)) : tz0;             // … with that day's own offset (summer time)
      var D = new Date(Date.UTC(y, m, d, 12) - tz * 3600000);
      var p;
      try { p = observer.realPrayerTimes(D, hijriCal.fromGregorian(D)); } catch (e) { continue; }
      var ld = new Date(D.getTime() + tz * 3600000);
      out.push({ y: ld.getUTCFullYear(), m: ld.getUTCMonth() + 1, d: ld.getUTCDate(), off: Math.round(tz * 60),
                 times: { fajr: p.fajr, dhuhr: p.dhuhr, asr: p.asr, maghrib: p.maghrib, isha: p.isha }, official: !!p.official,
                 iq: iqOfDay(D) });
    }
    return out;
  }

  // that day's own iqamah minutes (Ramadan: Fajr and Isha 15 in Saudi Arabia) — not today's, applied to every day (review 10 Dec)
  function iqOfDay(D) {
    try { if (!window.zijAlerts || !zijAlerts.iqAt) return null;
      var o = {}; ['fajr', 'dhuhr', 'asr', 'maghrib', 'isha'].forEach(function (k) { o[k] = zijAlerts.iqAt(k, D); }); return o; } catch (e) { return null; }
  }
  function buildPlan(now) {
    var S = settings();
    return window.ZijSchedule.plan({ days: days(now, daysNeeded(S)), settings: S, now: now, lang: LANG(), digits: LS.get('zijDigits') === 'en' ? 'en' : 'ar' });
  }

  // wait (briefly) for the official table — Umm al-Qura (Saudi Arabia) or JAKIM (Malaysia) — so the first plan uses it, exactly
  // like the screen (review 18 Nov, item 4: without the JAKIM wait the first week in Malaysia was planned from the formula)
  function jakimReady() {
    try {
      var M = typeof ZIJ_METHODS !== 'undefined' && observer.activeMethod ? ZIJ_METHODS[observer.activeMethod()] : null;
      if (!M || !M.my || !window.zijMY) return true;                 // not on the JAKIM method: nothing to wait for
      zijMY.ensure(observer.lat, observer.lon);
      return !!zijMY.lookup(observer.lat, observer.lon, new Date());
    } catch (e) { return true; }
  }
  function uqSettled() {
    return new Promise(function (res) {
      var t0 = Date.now();
      (function poll() {
        try {
          var uq = !window.zijUQ || (zijUQ.ensure(observer.lat, observer.lon), zijUQ.ready());
          if (uq && jakimReady()) return res();
        } catch (e) { return res(); }
        if (Date.now() - t0 > 6000) return res();
        setTimeout(poll, 150);
      })();
    });
  }

  function checkPerm() {
    if (!LN) return Promise.resolve('unknown');
    return LN.checkPermissions().then(function (r) { perm = r && r.display === 'granted' ? 'granted' : r && r.display === 'denied' ? 'denied' : 'prompt'; return perm; })
      .catch(function () { return perm; });
  }
  function askPerm() {
    if (!LN) return Promise.resolve('unknown');
    return LN.requestPermissions().then(function (r) { perm = r && r.display === 'granted' ? 'granted' : 'denied'; return perm; })
      .catch(function () { return checkPerm(); })
      .then(function (p) { paint(); resync('permission'); return p; });
  }

  function sigOf(list) { return list.map(function (n) { return n.id + '@' + n.at + (n.sound || '') + n.body; }).join('|'); }

  function toNative(n) {
    var o = { id: n.id, title: n.title, body: n.body, schedule: { at: new Date(n.at), allowWhileIdle: true },
              threadIdentifier: 'zij-alerts', silent: true,  // silent = not shown while Al-Zij is on screen: the page itself rings then
              // Time Sensitive: passes Focus and the scheduled Notification Summary (needs the entitlement in App.entitlements);
              // it does NOT pass the ring/silent switch — only AlarmKit will (#66). The reminder is an ordinary message.
              interruptionLevel: n.kind === 'reminder' ? 'active' : 'timeSensitive',
              extra: { kind: n.kind, prayer: n.prayer || '', date: n.date || '' } };
    if (n.sound) o.sound = n.sound;
    return o;
  }

  function resync(why) {
    if (busy) { again = true; return Promise.resolve(); }
    if (!LN || !engineReady() || !window.ZijSchedule) return Promise.resolve();
    busy = true;
    return uqSettled().then(checkPerm).then(function () {
      var plan = buildPlan(Date.now());
      lastPlan = plan;
      var sig = perm + '#' + sigOf(plan.notifications);
      return LN.getPending().then(function (r) {
        var pending = (r && r.notifications) || [];
        if (sig === lastSig && pending.length === plan.notifications.length) return;    // nothing changed
        // never ask for the permission from here: the plugin's schedule() would prompt by itself when it is undecided
        var want = perm === 'granted' ? plan.notifications : [];
        var wanted = {}; want.forEach(function (n) { wanted[n.id] = 1; });
        // 1 · schedule FIRST: the same ids replace the old ones in place, so if anything fails the phone keeps the old alerts
        //     instead of being left with none (review, 10 Nov). 2 · then drop the ids that are no longer in the plan.
        // 3 · check the count iOS really holds; on a mismatch try once more.
        var attempt = function (left) {
          var sched = want.length ? LN.schedule({ notifications: want.map(toNative) }) : Promise.resolve();
          return sched.then(function () { return LN.getPending(); }).then(function (r2) {
            var now2 = (r2 && r2.notifications) || [];
            var stale = now2.filter(function (n) { return !wanted[+n.id]; }).map(function (n) { return { id: +n.id }; });
            return (stale.length ? LN.cancel({ notifications: stale }) : Promise.resolve()).then(function () { return LN.getPending(); });
          }).then(function (r3) {
            var n3 = ((r3 && r3.notifications) || []).length;
            if (n3 !== want.length && left > 0) { log('pending count', n3, '≠', want.length, '— retry'); return attempt(left - 1); }
          });
        };
        return attempt(1).then(function () {
          lastSig = sig;
          LS.set('zijNativeLast', JSON.stringify({ at: Date.now(), why: why, n: plan.alerts, first: plan.firstAt, last: plan.lastAt,
            adhanUntil: plan.mainUntil, extraUntil: plan.extraUntil, perm: perm }));
          log('scheduled', perm === 'granted' ? plan.notifications.length : 0, 'why=' + why);
        });
      });
    }).catch(function (e) { log('resync failed', e && e.message); })
      .then(function () { busy = false; paint(); if (again) { again = false; return resync('queued'); } });
  }

  /* ---------- 2 · the alerts card: status line + the permission button (only here) ----------
     9 Dec 2026: the button before Apple's window says «متابعة» / Continue, never «اسمح» / Allow (App Review 5.1.1(iv)) */
  var AR = '٠١٢٣٤٥٦٧٨٩';
  function num(n) { return (LANG() === 'en' || LS.get('zijDigits') === 'en') ? String(n) : String(n).replace(/\d/g, function (d) { return AR[d]; }); }
  function dayWord(n) { return LANG() === 'en' ? (n === 1 ? '1 day' : n + ' days') : (n === 1 ? 'يوم واحد' : n === 2 ? 'يومين' : num(n) + (n <= 10 ? ' أيام' : ' يومًا')); }
  function statusHTML() {
    var S = settings() || {};
    if (S.on === false) return null;
    if (perm === 'denied') {
      return '<div>' + T('🔇 التنبيه والجوال مقفول ممنوع من إعدادات الآيفون.', '🔇 Alerts with the phone locked are turned off in iPhone Settings.') + '</div>' +
        '<button type="button" data-nat="settings">' + T('افتح الإعدادات ← الإشعارات ← الزّيج', 'Open Settings → Notifications → Al-Zij') + '</button>';
    }
    if (perm !== 'granted') {
      return '<div>' + T('ليصلك الأذان والجوال مقفول أو الزّيج مغلق، يسألك الجوال مرة واحدة عن الإشعارات.', 'To get the adhan with the phone locked or Al-Zij closed, your phone asks you once about notifications.') + '</div>' +
        '<button type="button" data-nat="ask">' + T('🔊 متابعة', '🔊 Continue') + '</button>';
    }
    var p = lastPlan;
    if (!p || !p.alerts) return '<div>' + T('✅ التنبيه والجوال مقفول مسموح.', '✅ Alerts with the phone locked are allowed.') + '</div>';
    var left = function (t) { return Math.max(1, Math.round((t - Date.now()) / 86400000)); };
    var n = left(p.mainUntil != null ? p.mainUntil : p.lastAt);
    // the before-adhan / iqamah alerts get the slots left after the adhan (#71): say honestly how far they reach
    var x = p.extraUntil != null && p.mainUntil != null && p.extraUntil < p.mainUntil - 86400000 ? left(p.extraUntil) : 0;
    if (x) return '<div>✅ ' + T('الأذان يصلك والجوال مقفول أو الزّيج مغلق، محفوظ على جوالك لـ<b>' + dayWord(n) + '</b> قادمة، وتنبيهات قبل الأذان والإقامة لـ<b>' + dayWord(x) + '</b>. افتح الزّيج كل يومين تقريبًا لتستمر كلها؛ والأذان يستمر ولو لم تفتحه أسبوعًا.',
      'The adhan reaches you with the phone locked or Al-Zij closed — saved on your phone for the next <b>' + dayWord(n) + '</b>, and the before-adhan and iqamah alerts for <b>' + dayWord(x) + '</b>. Open Al-Zij every couple of days to keep them all; the adhan keeps going for a week even if you don\'t.') + '</div>';
    return '<div>✅ ' + T('الأذان يصلك والجوال مقفول أو الزّيج مغلق، محفوظ على جوالك لـ<b>' + dayWord(n) + '</b> قادمة. افتح الزّيج مرة كل أسبوع تقريبًا ليستمر.',
      'The adhan reaches you with the phone locked or Al-Zij closed — saved on your phone for the next <b>' + dayWord(n) + '</b>. Open Al-Zij about once a week to keep it coming.') + '</div>';
  }
  function paint() { paintNat(); paintLive(); }
  function paintNat() {
    var box = document.getElementById('zAl');
    if (!box) return;
    // the web text about «phone locked comes with the store app» and the browser-notification button don't apply here
    var note = box.querySelector('.note');
    if (note && !note.dataset.nat) {
      note.dataset.nat = '1';
      note.textContent = T('لكل صلاة ثلاثة تنبيهات تعدّلها كما تحب: قبل الأذان، والأذان، والإقامة.', 'Each prayer has three alerts you can set as you like: before the adhan, the adhan, and the iqamah.');
    }
    var wb = box.querySelector('#zAlNotif'); if (wb) wb.remove();
    var html = statusHTML();
    var el = box.querySelector('#zNat');
    if (!html) { if (el) el.remove(); return; }
    if (!el) {
      el = document.createElement('div'); el.id = 'zNat';
      ['data-notr', 'data-nodigit'].forEach(function (a) { el.setAttribute(a, ''); });
      var m = box.querySelector('.m'); if (m && m.nextSibling) box.insertBefore(el, m.nextSibling); else box.appendChild(el);
    }
    if (el.innerHTML !== html) el.innerHTML = html;
  }
  document.addEventListener('click', function (e) {
    var b = e.target && e.target.closest && e.target.closest('#zNat [data-nat]');
    if (b) {
      e.preventDefault();
      if (b.dataset.nat === 'ask') askPerm();
      else { try { location.href = 'app-settings:'; } catch (x) {} }   // UIApplication.openSettingsURLString
      return;
    }
    // a tap on the alerts switch or on any alert's on/off inside the alerts settings is the right moment to ask (never on first launch)
    var sw = e.target && e.target.closest && e.target.closest('#zAlMaster, #zAl input[type=checkbox]');
    if (sw && perm === 'prompt') {
      setTimeout(function () { var S = settings(); if (S && S.on !== false) askPerm(); }, 50);
    }
  }, true);

  /* ---------- 6 · the prayer countdown on the Lock Screen (Live Activity) — pending/live-activities ----------
     Off by default (localStorage zijLive = '1' turns it on). Apple: a Live Activity is started only while the app is in the
     foreground, lasts at most 8 hours, and its countdown runs without the app (zij-live.js / ZijPrayerLiveActivity.swift). */
  var live = { avail: null, key: '', sig: '', switchAt: 0, active: false, cleaned: false };
  function liveOn() { return LS.get('zijLive') === '1'; }
  function askGet() { try { return JSON.parse(LS.get('zijLiveAsk') || '{}') || {}; } catch (e) { return {}; } }
  function askSet(a) { LS.set('zijLiveAsk', JSON.stringify(a)); }
  // launches, for the reminder rule (never on the first launch)
  LS.set('zijLiveOpens', String((+LS.get('zijLiveOpens') || 0) + 1));
  function liveCheck() {
    if (!LA || !LA.available) { live.avail = { supported: false }; return Promise.resolve(live.avail); }
    return LA.available().then(function (r) { live.avail = r || { supported: false }; return live.avail; })
      .catch(function () { live.avail = { supported: false }; return live.avail; })
      .then(function (a) { paintLive(); return a; });
  }
  function liveEnd() {
    live.key = ''; live.sig = ''; live.active = false;
    if (LA && LA.end) LA.end().catch(function (e) { log('live end failed', e && e.message); });
  }
  function liveSync(why) {
    if (!LA || !window.ZijLive || !engineReady() || document.visibilityState !== 'visible') return;
    if (!liveOn()) {
      // once per launch, and whenever it was running: nothing of Al-Zij may stay on the Lock Screen after the user turned it off
      if (live.active || !live.cleaned) { live.cleaned = true; liveEnd(); }
      return;
    }
    live.cleaned = true;
    if (live.avail && live.avail.enabled === false) return;            // turned off in iPhone Settings: Apple refuses the start
    var now = Date.now(), r = null;
    try {
      r = ZijLive.next({ days: days(now, 2), settings: settings(), now: now, lang: LANG(),
                         digits: LS.get('zijDigits') === 'en' ? 'en' : 'ar', iqama: LS.get('zijLiveIq') !== '0' });
    } catch (e) { log('live plan failed', e && e.message); return; }
    if (!r || r.tooFar) {
      if (live.active) liveEnd();
      // more than 8 hours to go (after Isha): start it once it fits, if Al-Zij is still open then
      live.switchAt = r ? r.switchAt - ZijLive.MAX_ACTIVE_MS : now + 3600000;
      return;
    }
    var sig = JSON.stringify(r.state);
    live.switchAt = r.switchAt;
    if (sig === live.sig) return;
    var fn = live.active && r.key === live.key ? 'update' : 'start';
    live.sig = sig; live.key = r.key;
    LA[fn](r.state).then(function () { live.active = true; log('live ' + fn, why, r.key, r.phase); })
      .catch(function (e) { live.active = false; live.sig = ''; log('live ' + fn + ' failed', e && e.message); });
  }
  function liveHTML() {
    if (!live.avail || !live.avail.supported) return null;
    var on = liveOn();
    var note = live.avail.enabled === false
      ? T('الأنشطة المباشرة مطفأة للزّيج في إعدادات الآيفون.', 'Live Activities are turned off for Al-Zij in iPhone Settings.')
      : T('الصلوات الخمس والعدّ إلى القادمة. يظهر حين تفتح الزّيج، ويعدّ وحده حتى الأذان ثم الإقامة، ويتجدّد كلما فتحت الزّيج.',
          'The five prayers and a countdown to the next. It appears when you open Al-Zij, counts down by itself to the adhan, then the iqamah, and moves on each time you open Al-Zij.');
    return '<button type="button" data-live="toggle" role="switch" aria-checked="' + on + '"><span class="sw"></span><span>' +
      T('العدّ التنازلي على شاشة القفل', 'Countdown on the Lock Screen') + '</span></button><div class="n">' + note + '</div>';
  }
  function paintLive() {
    var box = document.getElementById('zAl');
    if (!box) return;
    var html = liveHTML();
    var el = box.querySelector('#zLive');
    if (!html) { if (el) el.remove(); return; }
    if (!el) {
      el = document.createElement('div'); el.id = 'zLive';
      ['data-notr', 'data-nodigit'].forEach(function (a) { el.setAttribute(a, ''); });
      var after = box.querySelector('#zNat') || box.querySelector('.m');
      if (after && after.nextSibling) box.insertBefore(el, after.nextSibling); else box.appendChild(el);
    }
    if (el.innerHTML !== html) el.innerHTML = html;
  }
  document.addEventListener('click', function (e) {
    var b = e.target && e.target.closest && e.target.closest('#zLive [data-live=toggle]');
    if (!b) return;
    e.preventDefault(); e.stopPropagation();
    LS.set('zijLive', liveOn() ? '0' : '1');
    if (liveOn()) { var a = askGet(); a.enabledOnce = true; askSet(a); }      // turned on once: the reminder stops for good
    live.sig = '';
    if (liveOn()) liveCheck().then(function () { liveSync('toggle'); }); else liveEnd();
    paintLive();
  }, true);

  /* ---------- the reminder sheet (owner, 23 Dec 2026: «مثلهم: تذكير متكرر») — rule in zij-live.js remind() ----------
     A sheet over the app when it opens, at most once a day; never on the clock face itself and never on the first launch. */
  function liveAsk() {
    if (!window.ZijLive || document.visibilityState !== 'visible' || document.getElementById('zLiveAsk')) return;
    if (LS.get('zijWelcomed') !== '1') return;                          // the welcome screen comes first
    var a = askGet(), now = Date.now();
    var r = ZijLive.remind({ now: now, offMin: -new Date().getTimezoneOffset(), on: liveOn(), ask: a, opens: +LS.get('zijLiveOpens') || 0,
                             supported: !!(live.avail && live.avail.supported), enabled: live.avail ? live.avail.enabled : false });
    if (!r.show) return;
    a.last = now; a.count = r.count; askSet(a);
    var el = document.createElement('div'); el.id = 'zLiveAsk';
    ['data-notr', 'data-nodigit'].forEach(function (x) { el.setAttribute(x, ''); });
    el.setAttribute('role', 'dialog'); el.setAttribute('aria-modal', 'true');
    el.innerHTML = '<div class="sh"><h3>' + T('مواقيت اليوم على شاشة القفل', 'Today\'s prayers on the Lock Screen') + '</h3><p>' +
      T('الصلوات الخمس والعدّ التنازلي إلى القادمة، على شاشة القفل والجزيرة الديناميكية. يعمل على جوالك فقط ولا يُرسل شيئًا، وتطفئه متى شئت من بطاقة تنبيه الأذان.',
        'The five prayers and a countdown to the next, on the Lock Screen and in the Dynamic Island. It works on your phone only and sends nothing; turn it off any time from the adhan alerts card.') +
      '</p><button type="button" data-ask="on">' + T('فعّل', 'Turn on') + '</button><button type="button" data-ask="later">' + T('لاحقًا', 'Later') + '</button>' +
      (r.offerNever ? '<button type="button" data-ask="never">' + T('لا تسألني مرة أخرى', 'Don\'t ask again') + '</button>' : '') + '</div>';
    document.body.appendChild(el);
    el.addEventListener('click', function (e) {
      var b = e.target && e.target.closest && e.target.closest('[data-ask]');
      if (!b && e.target !== el) return;
      var what = b ? b.dataset.ask : 'later', x = askGet();
      if (what === 'on') { LS.set('zijLive', '1'); x.enabledOnce = true; live.sig = ''; liveCheck().then(function () { liveSync('ask'); }); }
      if (what === 'never') x.never = true;
      askSet(x); el.remove(); paintLive();
      log('live ask: ' + what);
    });
  }

  /* ---------- when to recompute ---------- */
  // a fingerprint of everything that changes the alerts: settings, place, method, Asr school, mosque offsets, language, digits, date
  function fingerprint() {
    if (!engineReady()) return '';
    // zijMyZone / zijRegion: the JAKIM zone chosen by hand or by state (review 18 Nov, item 5)
    var keys = ['zijAlerts', 'zijCalcMethod', 'zijAsr', 'zijAdhanOffsets', 'zijHighLat', 'zijLang', 'zijDigits', 'zijCountry', 'zijMyZone', 'zijRegion'];
    var day = new Date(); day = day.getFullYear() + '-' + day.getMonth() + '-' + day.getDate();
    // + the phone's time-zone offset: travelling to another zone changes nothing else here, but the plan must be rebuilt
    return keys.map(function (k) { return LS.get(k) || ''; }).join('§') + '§' + (+observer.lat).toFixed(3) + ',' + (+observer.lon).toFixed(3) +
      '§' + (observer.activeMethod ? observer.activeMethod() : '') + '§' + day + '§' + (hijriCal.offset || 0) + '§' + new Date().getTimezoneOffset();
  }
  var lastFp = '';
  function watch() {
    if (document.visibilityState !== 'visible') return;
    var fp = fingerprint();
    if (fp && fp !== lastFp) { var first = !lastFp; lastFp = fp; resync(first ? 'open' : 'change'); live.sig = first ? '' : live.sig; liveSync(first ? 'open' : 'change'); }
    else if (liveOn() && Date.now() >= live.switchAt) liveSync('next');       // the adhan / iqamah passed while Al-Zij is open
    paint();
  }
  function resumed() { lastFp = ''; Promise.all([checkPerm(), liveCheck()]).then(watch).then(function () { setTimeout(liveAsk, 3000); }); }
  document.addEventListener('visibilitychange', function () { if (document.visibilityState === 'visible') resumed(); });
  try { var APP = plugin('App'); if (APP && APP.addListener) APP.addListener('resume', resumed); } catch (e) {}
  window.addEventListener('load', function () {
    var start = function () { if (!engineReady()) return setTimeout(start, 300); liveCheck().then(watch).then(function () { setTimeout(liveAsk, 3000); }); setInterval(watch, 4000); };
    start();
    var mo = new MutationObserver(function () { paint(); });
    var tryObs = function () { var b = document.getElementById('pAlert'); if (b) mo.observe(b, { childList: true }); else setTimeout(tryObs, 500); };
    tryObs();
  });

  window.zijNative = { resync: resync, plan: function () { return lastPlan; }, perm: function () { return perm; }, ask: askPerm, days: days,
                       live: { sync: liveSync, state: function () { return live; } } };

  /* ---------- notification sounds: iOS plays custom sounds only from the app's Library/Sounds folder ---------- */
  function installSounds() {
    if (!FS || !window.ZijSchedule) return;
    var files = Object.keys(ZijSchedule.SOUND_FILES).map(function (k) { return ZijSchedule.SOUND_FILES[k]; });
    var want = (CFG.build || '') + ':' + files.join(',');
    if (LS.get('zijNativeSounds') === want) return;
    Promise.all(files.map(function (f) {
      return fetch('sounds/' + f).then(function (r) { return r.blob(); }).then(function (b) {
        return new Promise(function (res, rej) { var fr = new FileReader(); fr.onload = function () { res(String(fr.result).split(',')[1]); }; fr.onerror = rej; fr.readAsDataURL(b); });
      }).then(function (data) { return FS.writeFile({ path: 'Sounds/' + f, data: data, directory: 'LIBRARY', recursive: true }); });
    })).then(function () { LS.set('zijNativeSounds', want); log('sounds installed'); })
      .catch(function (e) { log('sounds failed', e && e.message); });
  }
  installSounds();
})();
