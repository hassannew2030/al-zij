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
   · Melbourne — (Hassan 1 Jan 2027: «اعتمد المسجد» — a mosque's own times win over a general table) the Albanian
     Australian Islamic Society mosque, Carlton North, Melbourne's oldest: its own January 2027 month (31 days, athanplus
     page of the mosque): Fajr 18°, Isha 17° −15 min, Shafi'i Asr, no other minutes — reckoned the mosque's own way
     (PrayTimes, at the mosque; see «pt» below): 186 of 186 times to the minute. (In Dec 2026 its Isha was 17° with no
     minus, per the monthly search — the −15 is the mosque's current practice; the monthly search re-checks it.)
   · Adelaide — Adelaide City Mosque (Central Adelaide Mosque, 1888, Australia's oldest), its own masjidbox page, seven
     days read 24 Dec 2026 – 1 Jan 2027: Fajr 18°, Isha 18°, Hanafi Asr (shadow twice), no extra minutes, nearest minute.
     In Al-Zij: 38 of 42 times to the minute, four one minute off (each within seconds of the half-minute). The mosque's
     own equation is not known yet: PrayTimes at the mosque leaves two off — more days are needed (daily job).
   A city's rule applies within its radius of the city's centre; the radii do not overlap. */
window.zijAU = (function(){
  const C = [
    { key:'AU_CANBERRA', ar:'كانبرا — جمعية مسجد كانبرا', en:'Canberra — Islamic Society of ACT',
      src:{ ar:'جمعية مسجد كانبرا', en:'the Islamic Society of ACT' },
      lat:-35.2809, lon:149.1300, km:45,
      m:{ fajr:18, isha:17, adj:{ sunrise:-5, dhuhr:5, maghrib:5 }, aladhan:3 },
      // ① the society's own published table (Hassan 22 Dec: the table rules) — isact.org.au monthly PDFs, local minutes
      //    [Fajr, sunrise, Dhuhr, Asr, Maghrib, Isha], one row per day from `from` (12 Sep 2026 – 7 Feb 2027, 149 days)
      table:{ from:'2026-09-12', rows:[[284,364,725,920,1076,1152],[282,363,725,920,1077,1152],[281,361,724,921,1078,1153],[280,360,724,921,1079,1154],[278,358,724,921,1079,1155],[277,357,723,922,1080,1155],[275,355,723,922,1081,1156],[274,354,722,922,1082,1157],[272,352,722,922,1082,1158],[270,351,722,923,1083,1159],[269,350,721,923,1084,1159],[267,348,721,923,1085,1160],[266,347,721,923,1085,1161],[264,345,720,924,1086,1162],[263,344,720,924,1087,1163],[261,342,720,924,1088,1164],[260,341,719,924,1088,1165],[258,339,719,925,1089,1165],[257,338,719,925,1090,1166],[255,337,718,925,1091,1167],[253,335,718,925,1091,1168],[252,334,718,925,1092,1169],[310,392,777,986,1153,1230],[309,391,777,986,1154,1231],[307,389,777,986,1155,1232],[305,388,776,986,1155,1233],[304,387,776,986,1156,1234],[302,385,776,987,1157,1235],[301,384,776,987,1158,1236],[299,383,775,987,1159,1237],[298,381,775,987,1160,1238],[296,380,775,987,1160,1239],[295,378,775,987,1161,1240],[293,377,774,988,1162,1241],[291,376,774,988,1163,1242],[290,375,774,988,1164,1243],[288,373,774,988,1165,1245],[287,372,774,988,1166,1246],[285,371,773,989,1167,1247],[284,369,773,989,1168,1248],[282,368,773,989,1168,1249],[281,367,773,989,1169,1250],[279,366,773,989,1170,1251],[278,365,773,990,1171,1253],[276,363,773,990,1172,1254],[275,362,772,990,1173,1255],[273,361,772,990,1174,1256],[272,360,772,990,1175,1258],[271,359,772,991,1176,1259],[269,358,772,991,1177,1260],[268,357,772,991,1178,1261],[266,356,772,991,1179,1263],[265,355,772,991,1180,1264],[264,354,772,992,1181,1265],[262,353,772,992,1182,1267],[261,352,772,992,1183,1268],[260,351,772,992,1184,1269],[259,350,772,993,1185,1270],[257,349,772,993,1186,1272],[256,348,772,993,1187,1273],[255,348,773,993,1188,1274],[254,347,773,994,1189,1276],[253,346,773,994,1190,1277],[252,345,773,994,1191,1279],[251,345,773,995,1192,1280],[250,344,773,995,1193,1281],[249,343,773,995,1194,1283],[248,343,774,995,1195,1284],[247,342,774,996,1196,1285],[246,342,774,996,1197,1287],[245,341,774,996,1198,1288],[244,340,775,997,1199,1289],[243,340,775,997,1200,1291],[242,340,775,998,1201,1292],[242,339,775,998,1202,1293],[241,339,776,998,1203,1294],[240,338,776,999,1204,1296],[239,338,776,999,1205,1297],[239,338,777,999,1206,1298],[238,338,777,1000,1207,1299],[238,337,777,1000,1208,1301],[237,337,778,1001,1209,1302],[237,337,778,1001,1209,1303],[237,337,779,1002,1210,1304],[236,337,779,1002,1211,1305],[236,337,779,1002,1212,1306],[236,337,780,1003,1213,1307],[235,337,780,1003,1214,1308],[235,337,781,1004,1215,1309],[235,337,781,1004,1215,1310],[235,337,782,1005,1216,1311],[235,337,782,1005,1217,1312],[235,338,783,1006,1218,1313],[235,338,783,1006,1218,1314],[235,338,783,1007,1219,1315],[236,338,784,1007,1220,1315],[236,339,784,1008,1220,1316],[236,339,785,1008,1221,1317],[236,339,785,1009,1221,1317],[237,340,786,1009,1222,1318],[237,340,786,1010,1223,1318],[238,341,787,1010,1223,1319],[238,341,787,1011,1223,1319],[239,342,788,1011,1224,1320],[239,342,788,1012,1224,1320],[240,343,789,1012,1225,1320],[241,344,789,1013,1225,1321],[241,344,790,1013,1225,1321],[242,345,790,1014,1226,1321],[243,346,791,1014,1226,1321],[244,346,791,1015,1226,1321],[245,347,792,1015,1226,1321],[246,348,792,1015,1227,1321],[247,349,793,1016,1227,1321],[248,349,793,1016,1227,1321],[249,350,794,1017,1227,1321],[250,351,794,1017,1227,1321],[251,352,795,1018,1227,1321],[252,353,795,1018,1227,1320],[253,354,795,1018,1227,1320],[254,355,796,1019,1227,1320],[256,356,796,1019,1226,1319],[257,357,797,1019,1226,1319],[258,358,797,1020,1226,1318],[259,359,797,1020,1226,1318],[261,360,798,1020,1226,1317],[262,361,798,1021,1225,1317],[263,362,798,1021,1225,1316],[265,363,799,1021,1225,1315],[266,364,799,1021,1224,1315],[268,365,799,1022,1224,1314],[269,366,800,1022,1223,1313],[270,367,800,1022,1223,1312],[272,368,800,1022,1222,1312],[273,369,800,1022,1222,1311],[275,370,801,1022,1221,1310],[276,371,801,1023,1221,1309],[277,372,801,1023,1220,1308],[279,373,801,1023,1219,1307],[280,374,802,1023,1219,1306],[282,375,802,1023,1218,1305],[283,376,802,1023,1217,1304],[285,377,802,1023,1216,1303],[286,378,802,1023,1216,1301],[287,379,802,1023,1215,1300],[289,380,802,1023,1214,1299],[290,381,802,1022,1213,1298],[292,383,803,1022,1212,1297],[293,384,803,1022,1211,1295]] },
      // ② «التلميذة» — the rule learned from that table, for emergencies only: it takes over by itself on a day the table
      //    does not have (Hassan 22 Dec: «للطوارئ تتدخل اتوماتيكياً بجدول المعادلة إذا غاب»). Learned from all 149 days:
      //    Fajr sun 18° below the horizon, Isha 17.05°, sunrise when the sun is 1.6° below the horizon −0.5 min, Maghrib at
      //    1.9° below +(−1) min, Dhuhr +5, Asr (Shafi'i) +0, nearest minute. Exam before trusting it: taught on 12 Sep–10 Nov
      //    only, it predicted the hidden 10 Dec–7 Feb within one minute on every prayer (exact 72–98%).
      student:{ fajr:18.0, isha:17.05, sunrise:[1.6,-0.5], maghrib:[1.9,-1.0], dhuhr:5.0, asr:0.0 } },
    { key:'AU_SYDNEY', ar:'سيدني — دار الفتوى', en:'Sydney — Darulfatwa',
      lat:-33.8688, lon:151.2093, km:75,
      m:{ fajr:18.5, isha:17, adj:{ dhuhr:3, asr:1.5, maghrib:1.5, isha:2 }, aladhan:3 } },
    { key:'AU_MELBOURNE', ar:'ملبورن — مسجد كارلتون نورث', en:'Melbourne — Carlton North Mosque',
      src:{ ar:'مسجد كارلتون نورث', en:'Carlton North Mosque' },
      lat:-37.8136, lon:144.9631, km:75,
      m:{ fajr:18, isha:17, adj:{ isha:-15 }, aladhan:3 },
      // the mosque's own equation (Hassan 1 Jan 2027: «اعرف الفرق ونلغيه»): its page computes with the PrayTimes
      // algorithm (one pass, the simple sun formulas) at the mosque itself — with that, all 186 January times match to
      // the minute (Al-Zij's precise sun left 9 times one minute off, each within seconds of the half-minute). So every
      // phone in Melbourne gets the mosque's times, reckoned at the mosque: -37.7846, 144.9716 (middle of the area
      // where all 186 match: -37.7877…-37.7820, 144.9705…144.9728).
      pt:{ lat:-37.7846, lon:144.9716, fajr:18, isha:17, asr:1, adj:{ isha:-15 } } },
    { key:'AU_ADELAIDE', ar:'أديلايد — مسجد أديلايد المركزي', en:'Adelaide — Adelaide City Mosque',
      lat:-34.9285, lon:138.6007, km:60,
      m:{ fajr:18, isha:18, asr:2, aladhan:3 } }
  ];
  const R = Math.PI/180;
  const km = (a,b,c,d) => { const x = Math.sin((c-a)*R/2)**2 + Math.cos(a*R)*Math.cos(c*R)*Math.sin((d-b)*R/2)**2; return 12742*Math.asin(Math.sqrt(x)); };
  // the table's row for a local date (y, m, d), or null when the date is outside it
  const row = (c, y, mo, d) => {
    if (!c.table) return null;
    const f = c.table.from.split('-').map(Number), i = Math.round((Date.UTC(y, mo-1, d) - Date.UTC(f[0], f[1]-1, f[2])) / 864e5);
    return (i >= 0 && i < c.table.rows.length) ? c.table.rows[i] : null;
  };
  // PrayTimes (praytimes.org v2, the algorithm many mosque pages use): sun by its simple formulas, one pass from the
  // usual first guesses, minutes of local clock time; nearest minute. Returns local minutes for the date (y, mo, d).
  const pt = (c, y, mo, d, tz) => {
    const P = c.pt, D = Math.PI/180, sn = x => Math.sin(x*D), cs = x => Math.cos(x*D), tn = x => Math.tan(x*D);
    const fx = (a, b) => { a = a - b*Math.floor(a/b); return a < 0 ? a + b : a; };
    let Y = y, M = mo; if (M <= 2){ Y -= 1; M += 12; }
    const A = Math.floor(Y/100), B = 2 - A + Math.floor(A/4);
    const jD = Math.floor(365.25*(Y+4716)) + Math.floor(30.6001*(M+1)) + d + B - 1524.5 - P.lon/(15*24);
    const sun = jd => { const n = jd - 2451545, g = fx(357.529 + 0.98560028*n, 360), q = fx(280.459 + 0.98564736*n, 360);
      const L = fx(q + 1.915*sn(g) + 0.020*sn(2*g), 360), e = 23.439 - 0.00000036*n;
      const RA = Math.atan2(cs(e)*sn(L), cs(L))/D/15;
      return { dec: Math.asin(sn(e)*sn(L))/D, eqt: q/15 - fx(RA, 24) }; };
    const mid = t => fx(12 - sun(jD + t/24).eqt, 24);
    const ang = (a, t, ccw) => { const dec = sun(jD + t/24).dec, noon = mid(t);
      const h = Math.acos(Math.max(-1, Math.min(1, (-sn(a) - sn(dec)*sn(P.lat)) / (cs(dec)*cs(P.lat)))))/D/15;
      return noon + (ccw ? -h : h); };
    const asr = (f, t) => { const dec = sun(jD + t/24).dec; return ang(-Math.atan(1/(f + tn(Math.abs(P.lat - dec))))/D, t); };
    const T = { fajr: ang(P.fajr, 5, true), sunrise: ang(0.833, 6, true), dhuhr: mid(12), asr: asr(P.asr||1, 13),
                maghrib: ang(0.833, 18), isha: ang(P.isha, 18) }, out = {}, adj = P.adj || {};
    for (const k in T) out[k] = Math.floor((T[k] + tz - P.lon/15)*60 + (adj[k]||0) + 0.5);
    return out;
  };
  return {
    row, pt,
    list: C,
    at(lat, lon){
      if (!isFinite(lat) || !isFinite(lon) || lat > -10 || lon < 110 || lon > 160) return null;   // not Australia's east
      for (const c of C) if (km(lat, lon, c.lat, c.lon) <= c.km) return c;
      return null;
    }
  };
})();
