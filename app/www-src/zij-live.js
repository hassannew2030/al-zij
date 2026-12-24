/* Al-Zij native app — Live Activity planner (pure logic, no device APIs). Branch pending/live-activities, not approved yet.
   The Live Activity is a countdown to the next prayer on the iPhone Lock Screen and in the Dynamic Island. It is a separate
   surface from the app: nothing here touches the clock face.
   Given the coming days' prayer times (the same `days` list the alert planner gets, from the page's own engine) it returns what
   the Live Activity shows: the next prayer, its adhan time, its iqamah time (optional), and where the progress ring starts.
     - phase 'adhan': the adhan is still ahead → countdown to the adhan;
     - phase 'iqama': the adhan has come, the iqamah is still ahead → countdown to the iqamah.
   Apple's limit (ActivityKit): a Live Activity stays active at most 8 hours. If the next event is further away than that,
   nothing is shown (`tooFar`) — the next open of Al-Zij starts it.
   Works in the browser (window.ZijLive) and in Node (module.exports) so it can be unit-tested. */
(function (root) {
  'use strict';
  var PRAYERS = [['fajr', 'الفجر', 'Fajr'], ['dhuhr', 'الظهر', 'Dhuhr'], ['asr', 'العصر', 'Asr'], ['maghrib', 'المغرب', 'Maghrib'], ['isha', 'العشاء', 'Isha']];
  var MIN = 60000, HOUR = 3600000;
  var MAX_ACTIVE_MS = 8 * HOUR;          // ActivityKit: «A Live Activity can be active for up to eight hours»
  var AR_DIGITS = '٠١٢٣٤٥٦٧٨٩';

  function localToEpoch(y, mo, d, m, offMin) { return Date.UTC(y, mo - 1, d) + (m - offMin) * MIN; }
  function pad(n) { return (n < 10 ? '0' : '') + n; }

  // the words, in the user's language and digits — the same style as the screen (AstroMath.minToHHMM: 12-hour, hour padded, ص / م)
  function words(lang, digits) {
    var EN = lang === 'en', latin = EN || digits === 'en';
    var D = function (s) { return latin ? String(s) : String(s).replace(/\d/g, function (d) { return AR_DIGITS[d]; }); };
    return {
      EN: EN,
      latin: latin,
      name: function (k, friday) {
        if (k === 'dhuhr' && friday) return EN ? 'Jumu\'ah' : 'الجمعة';
        for (var i = 0; i < PRAYERS.length; i++) if (PRAYERS[i][0] === k) return EN ? PRAYERS[i][2] : PRAYERS[i][1];
        return k;
      },
      // epoch ms → «٣:١٢» (the row of the five prayers: no ص / م, to fit five in the Lock Screen's width).
      // 24 Dec (Hassan): the hour without a leading zero, as the app writes it («٥:٣٦», not «٠٥:٣٦»)
      short: function (at, offMin) {
        var t = new Date(at + offMin * MIN), h = t.getUTCHours(), m = t.getUTCMinutes();
        return D((h % 12 || 12) + ':' + pad(m));
      },
      // epoch ms → «٣:١٢ م» on that day's own clock (offMin = minutes east of UTC)
      clock: function (at, offMin) {
        var t = new Date(at + offMin * MIN), h = t.getUTCHours(), m = t.getUTCMinutes();
        return D((h % 12 || 12) + ':' + pad(m)) + ' ' + (h < 12 ? (EN ? 'AM' : 'ص') : (EN ? 'PM' : 'م'));
      },
      adhan: EN ? 'Adhan' : 'الأذان',
      iqama: EN ? 'Iqamah' : 'الإقامة',
      toAdhan: EN ? 'Adhan in' : 'الأذان بعد',
      toIqama: EN ? 'Iqamah in' : 'الإقامة بعد',
      adhanNow: EN ? 'It is time for the adhan' : 'حان وقت الأذان',
      iqamaNow: EN ? 'It is time for the iqamah' : 'حان وقت الإقامة',
      brand: EN ? 'Al-Zij' : 'الزّيج'
    };
  }

  /**
   * @param {object} o
   * @param {Array}  o.days     [{y,m,d,off,times:{fajr…isha},iq:{fajr…isha}|null}] — as zij-native.js days() builds them
   * @param {object} [o.settings] the web app's zijAlerts object (only the iqamah minutes are read: p[k].iqama / p.dhuhr.friIqama)
   * @param {number} o.now      epoch ms
   * @param {boolean}[o.iqama]  show the iqamah (default true)
   * @param {string} [o.lang] 'ar'|'en'   @param {string} [o.digits] 'ar'|'en'
   * @returns {null | {key, prayer, phase, name, friday, fromAt, adhanAt, iqamaAt, switchAt, endAt, tooFar, state}}
   *   switchAt = when the app (if it is open) must move on to the next event; endAt = the last moment this event matters.
   *   state = what the native plugin gets (ZijLive.start / update), strings already in the user's language.
   */
  function next(o) {
    var now = o.now, W = words(o.lang, o.digits), S = o.settings || {}, P = (S && S.p) || {};
    var withIq = o.iqama !== false;
    var ev = [];
    (o.days || []).forEach(function (day) {
      var friday = new Date(Date.UTC(day.y, day.m - 1, day.d)).getUTCDay() === 5;
      PRAYERS.forEach(function (Pr) {
        var k = Pr[0], t = day.times && day.times[k];
        if (t == null || !isFinite(t)) return;
        var adhanAt = localToEpoch(day.y, day.m, day.d, Math.round(t), day.off);
        var iqMin = null;
        if (withIq) {
          if (k === 'dhuhr' && friday) {
            // Jumu'ah: the imam calls the iqamah — shown only if the user set Friday's own iqamah (same rule as the alerts, 10 Nov)
            var f = P.dhuhr && P.dhuhr.friIqama;
            if (f && f.on && +f.min > 0) iqMin = +f.min;
          } else if (day.iq && isFinite(day.iq[k]) && +day.iq[k] > 0) iqMin = +day.iq[k];
          else if (P[k] && P[k].iqama && +P[k].iqama.min > 0) iqMin = +P[k].iqama.min;
        }
        ev.push({ k: k, friday: friday, off: day.off, day: day.y + '-' + day.m + '-' + day.d, adhanAt: adhanAt, iqamaAt: iqMin ? adhanAt + iqMin * MIN : null });
      });
    });
    ev.sort(function (a, b) { return a.adhanAt - b.adhanAt; });
    for (var i = 0; i < ev.length; i++) {
      var e = ev[i], endAt = e.iqamaAt || e.adhanAt;
      if (endAt <= now) continue;
      var phase = now < e.adhanAt ? 'adhan' : 'iqama';
      var prev = ev[i - 1];
      // the ring runs from the previous event (its iqamah, else its adhan) — or, in the iqamah phase, from this adhan
      var fromAt = phase === 'iqama' ? e.adhanAt : prev ? (prev.iqamaAt && prev.iqamaAt < e.adhanAt ? prev.iqamaAt : prev.adhanAt) : now;
      if (fromAt > now) fromAt = now;
      var target = phase === 'adhan' ? e.adhanAt : e.iqamaAt;
      var name = W.name(e.k, e.friday);
      var r = {
        key: e.k + '@' + e.adhanAt, prayer: e.k, phase: phase, name: name, friday: e.friday,
        fromAt: fromAt, adhanAt: e.adhanAt, iqamaAt: e.iqamaAt, switchAt: target, endAt: endAt,
        tooFar: target - now > MAX_ACTIVE_MS
      };
      r.state = {
        prayer: e.k, name: name,
        fromAt: fromAt, adhanAt: e.adhanAt, iqamaAt: e.iqamaAt,
        adhanLine: W.adhan + ' ' + W.clock(e.adhanAt, e.off),
        iqamaLine: e.iqamaAt ? W.iqama + ' ' + W.clock(e.iqamaAt, e.off) : null,
        toAdhan: W.toAdhan, toIqama: W.toIqama, adhanNow: W.adhanNow, iqamaNow: W.iqamaNow, brand: W.brand,
        rtl: !W.EN, latinDigits: W.latin,
        // the five prayers of that day (owner, 23 Dec 2026: «الخمس كلها + عدّ القادمة»); the next one is `prayer`
        five: ev.filter(function (x) { return x.day === e.day; }).map(function (x) {
          return { prayer: x.k, name: W.name(x.k, x.friday), at: x.adhanAt, time: W.short(x.adhanAt, x.off) };
        })
      };
      return r;
    }
    return null;
  }

  /* ---------- the in-app reminder to turn the Lock Screen countdown on (owner, 23 Dec 2026: «مثلهم: تذكير متكرر») ----------
     Proposal, waiting for the owner's approval:
       - never on the first launch (the owner's zero-interaction rule), never when it is already on, never where the iPhone
         cannot show it (iOS < 16.2) or where Live Activities are off in iPhone Settings;
       - at most once a local day, when Al-Zij is opened;
       - stops for good once the user turns it on (even if later turned off from the card: that is a deliberate choice);
       - from the third time on, the sheet also offers «لا تسألني مرة أخرى», and after that choice it never comes back.
     ask = what the app keeps in localStorage zijLiveAsk: { last: epoch ms of the last showing, count, never, enabledOnce } */
  var NEVER_FROM = 3;
  function remind(o) {
    var a = o.ask || {};
    if (!o.supported || o.enabled === false || o.on || a.never || a.enabledOnce) return { show: false };
    if ((o.opens || 0) < 2) return { show: false };
    var off = (o.offMin || 0) * MIN;
    var dayOf = function (t) { return Math.floor((t + off) / 86400000); };
    if (a.last && dayOf(a.last) === dayOf(o.now)) return { show: false };
    var count = (a.count || 0) + 1;
    return { show: true, count: count, offerNever: count >= NEVER_FROM };
  }

  var api = { next: next, words: words, remind: remind, NEVER_FROM: NEVER_FROM, MAX_ACTIVE_MS: MAX_ACTIVE_MS };
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.ZijLive = api;
})(typeof window !== 'undefined' ? window : this);
