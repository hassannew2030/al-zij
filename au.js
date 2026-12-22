/* ===== أستراليا — ملف أستراليا (قرار حسن ٢٢ ديسمبر ٢٠٢٦: «لكل مدينة ملفها كما نجدها الآن») =====
   Australia's own file: nothing in it applies to any other country. Australia has no single national table — each city
   follows its own body, so each city that has a known table gets its own rule here. Everywhere else in Australia Al-Zij
   keeps its default (Muslim World League: Fajr 18°, Isha 17°, Shafi'i Asr).
   Rules found by «معادلة السماء» (#55): each body's published times were fitted against the sun, prayer by prayer
   (angle, shadow, fixed minutes, rounding), and the rule kept is the one that gives back their own times:
   · Canberra — Islamic Society of ACT (Canberra Mosque, Yarralumla), timetable 10 Dec 2026 – 8 Jan 2027 (30 days,
     isact.org.au): Fajr 18°, Isha 17°, Shafi'i Asr, sunrise −5 min, Dhuhr +5, Maghrib +5, nearest minute.
     Fajr, sunrise, Isha 30/30; Asr 29/30; Dhuhr and Maghrib 30/30 and 28/30 at the city's centre (every miss is within
     a few seconds of the half-minute).
   · Sydney — Darulfatwa, Islamic High Council of Australia (Bankstown), six dated days of its published Sydney times
     (Apr 2025, Jun, Oct ×2, Nov, Dec 2026): Fajr 18.5°, Isha 17° +2 min, Shafi'i Asr +1.5, Dhuhr +3, Maghrib +1.5 (nearest minute).
     26 of 30 times to the minute at Bankstown, all within one minute (only six days were published with a date — to be
     confirmed against a full table, #198). Lakemba Mosque's table was not used: its Asr follows no sun rule.
   · Melbourne — Islamic Council of Victoria: one day (19 Nov 2026) matched the default within a minute, so no entry.
   A city's rule applies within its radius of the city's centre; the two radii do not overlap. */
window.zijAU = (function(){
  const C = [
    { key:'AU_CANBERRA', ar:'كانبرا — جمعية مسجد كانبرا', en:'Canberra — Islamic Society of ACT',
      lat:-35.2809, lon:149.1300, km:45,
      m:{ fajr:18, isha:17, adj:{ sunrise:-5, dhuhr:5, maghrib:5 }, aladhan:3 } },
    { key:'AU_SYDNEY', ar:'سيدني — دار الفتوى', en:'Sydney — Darulfatwa',
      lat:-33.8688, lon:151.2093, km:75,
      m:{ fajr:18.5, isha:17, adj:{ dhuhr:3, asr:1.5, maghrib:1.5, isha:2 }, aladhan:3 } }
  ];
  const R = Math.PI/180;
  const km = (a,b,c,d) => { const x = Math.sin((c-a)*R/2)**2 + Math.cos(a*R)*Math.cos(c*R)*Math.sin((d-b)*R/2)**2; return 12742*Math.asin(Math.sqrt(x)); };
  return {
    list: C,
    at(lat, lon){
      if (!isFinite(lat) || !isFinite(lon) || lat > -10 || lon < 110 || lon > 160) return null;   // not Australia's east
      for (const c of C) if (km(lat, lon, c.lat, c.lon) <= c.km) return c;
      return null;
    }
  };
})();
