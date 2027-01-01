/* ===== إندونيسيا — قاعدة وزارة الشؤون الدينية (Kemenag RI، نظام SIHAT) =====
   Indonesia's own file: nothing in it applies to any other country (Hassan 3 Dec 2026: every country its own file).
   The Ministry (Ditjen Bimas Islam, SIHAT — sihat.kemenag.go.id, bimasislam.kemenag.go.id/en/jadwal-sholat) publishes a
   schedule for each of the 514 kabupaten/kota, computed at one point per city. Its rule, found from the official Excel
   files for Kota Adm. Jakarta Pusat (-6.17291, 106.81870), downloaded by Hassan 1 Jan 2027:
   · Subuh: sun 20° below the horizon, +2 min, rounded up
   · Terbit: sun 1.0° below the horizon, −2 min, rounded down
   · Dzuhur: transit +3 min, rounded up
   · Ashar: shadow = object + noon shadow (Shafi'i, the sun's declination at noon), +2 min, rounded up
   · Maghrib: sun 1.0° below the horizon, +2 min, rounded up
   · Isya: sun 18° below the horizon, +2 min, rounded up
   Learned on January 2027 (182/186); blind exam — predictions frozen before the files came (sha c936cc17a64c5d7d):
   June 2027 180/180, July 2027 182/186; Kota Makassar (WITA, -5.13042, 119.41973) January 2027 176/186 blind.
   After the blind review (Ashar with the noon declination): 724/738 = 98.1%; every miss one minute, on the edge of the minute.
   Hassan 1 Jan 2027 (choice أ): computed at the phone's own point with the Ministry's rule (not at the city's point):
   inside a city the difference from the Ministry's point is ~2.2 s per km east–west, under 1 s per km north–south.
   Sun: the Ministry's times are closest with the standard low-precision solar formulas (Meeus / NOAA: mean longitude,
   anomaly, centre, apparent longitude with nutation; equation of time from the same), each event iterated from noon —
   544/552 with them; Al-Zij's own precise sun gives 530/552 (the Ministry's program sits a few seconds from it). So this
   file keeps its own sun, like au.js keeps a mosque's own equation.
   Inside Indonesia: the coordinates' time zone is Indonesian — Papua's coarse border cell says Port Moresby, so west of
   141°E there counts as Indonesia (test 1 Jan 2027: Jayapura). */
window.zijID = (function(){
  const ZONES = { 'Asia/Jakarta':1, 'Asia/Pontianak':1, 'Asia/Makassar':1, 'Asia/Jayapura':1 };
  const H = -1.0;                                     // sunrise / Maghrib: the sun's centre 1.0° below the horizon
  const D = Math.PI / 180;
  function zone(lat, lon){ try{ return typeof tzlookup === 'function' ? tzlookup(lat, lon) : ''; }catch(e){ return ''; } }
  function at(lat, lon){
    if (!isFinite(lat) || !isFinite(lon)) return false;
    const z = zone(lat, lon);
    return !!ZONES[z] || (z === 'Pacific/Port_Moresby' && lon < 141.0);
  }
  function sun(jd){
    const T = (jd - 2451545) / 36525;
    const L0 = ((280.46646 + T*(36000.76983 + 0.0003032*T)) % 360 + 360) % 360;
    const M = 357.52911 + T*(35999.05029 - 0.0001537*T), e = 0.016708634 - T*(0.000042037 + 0.0000001267*T);
    const C = (1.914602 - T*(0.004817 + 0.000014*T))*Math.sin(M*D) + (0.019993 - 0.000101*T)*Math.sin(2*M*D) + 0.000289*Math.sin(3*M*D);
    const om = (125.04 - 1934.136*T)*D, lam = L0 + C - 0.00569 - 0.00478*Math.sin(om);
    const eps = 23 + (26 + (21.448 - T*(46.815 + T*(0.00059 - T*0.001813)))/60)/60 + 0.00256*Math.cos(om);
    const dec = Math.asin(Math.sin(eps*D)*Math.sin(lam*D)) / D, y = Math.tan(eps*D/2)**2;
    const E = 4*(y*Math.sin(2*L0*D) - 2*e*Math.sin(M*D) + 4*e*y*Math.sin(M*D)*Math.cos(2*L0*D) - 0.5*y*y*Math.sin(4*L0*D) - 1.25*e*e*Math.sin(2*M*D)) / D;
    return { dec, E };
  }
  const up = x => Math.ceil(x - 1e-9), dn = x => Math.floor(x + 1e-9);
  // the Ministry's times (whole local minutes) for the local date (y, mo, d) at (lat, lon), time zone tz hours
  function calc(lat, lon, tz, y, mo, d){
    const J = Date.UTC(y, mo - 1, d) / 864e5 + 2440587.5;          // 0h UT of the date
    let s = sun(J + 0.5 - tz/24), noon = 720 - 4*lon - s.E + tz*60;
    s = sun(J + (noon - tz*60)/1440); noon = 720 - 4*lon - s.E + tz*60;
    const ev = (altFn, sg) => { let t = noon;
      for (let i = 0; i < 4; i++){ const q = sun(J + (t - tz*60)/1440), n = 720 - 4*lon - q.E + tz*60;
        const c = (Math.sin(altFn(q.dec)*D) - Math.sin(lat*D)*Math.sin(q.dec*D)) / (Math.cos(lat*D)*Math.cos(q.dec*D));
        t = n + sg*Math.acos(Math.max(-1, Math.min(1, c)))/D*4; }
      return t; };
    // Ashar: the noon shadow is taken with the sun's declination AT NOON (the classic hisab; Egypt's Authority does the same):
    // found after the blind review (1 Jan 2027: every Ashar miss had Al-Zij a few seconds early) — Ashar misses 8 → 4 of 123
    const decNoon = sun(J + (noon - tz*60)/1440).dec, asrAlt = Math.atan(1/(1 + Math.tan(Math.abs(lat - decNoon)*D)))/D;
    const asr = () => asrAlt;
    return { fajr: up(ev(() => -20, -1) + 2), sunrise: dn(ev(() => H, -1) - 2), dhuhr: up(noon + 3), asr: up(ev(asr, +1) + 2),
             maghrib: up(ev(() => H, +1) + 2), isha: up(ev(() => -18, +1) + 2), noon };
  }
  // at the observer's point, for the observer's local date of d
  function times(o, d){
    const tz = o.tzAt(d), ld = new Date(d.getTime() + tz*3600000);
    return calc(o.lat, o.lon, tz, ld.getUTCFullYear(), ld.getUTCMonth() + 1, ld.getUTCDate());
  }
  return { at, times, calc };
})();
