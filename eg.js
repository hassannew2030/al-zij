/* ===== مصر — مواقيت الهيئة المصرية العامة للمساحة (#41) =====
   Egypt's own file: nothing in it applies to any other country. Dar al-Ifta (fatwa 3012 of 2015) obliges following the Authority's calendar.
   What the Authority does, found from its full 2026 tables (77 cities × 365 days = 168,630 times, esa.gov.eg, read 3 Dec 2026;
   docs/research/مصر-هيئة-المساحة.md and docs/research/eg/):
   · Fajr 19.5°, Isha 17.5° (the Egyptian method), Dhuhr = the sun's transit;
   · Asr: the noon shadow is taken with the sun's declination AT NOON (Al-Zij's general rule takes it at Asr time) —
     Asr mismatches 1799 → 203 of 28,105;
   · sunrise and Maghrib with the sun's centre at −0.845° (Al-Zij's general rule −0.833°): every time the two differed, the
     Authority's sunrise was earlier (1430 of 1430) and its Maghrib later (1456 of 1456), by 3–4 seconds — 2886 → 407;
   · every city computed at the Authority's own point for it (the list below, fitted to its table: for most cities the centre,
     for some a few km away, for a few — Taba, El Kharga, El Mahalla, Ras Gharib — tens of km);
   · rounded to the nearest minute.
   With all of this Al-Zij gives the Authority's 2026 table in 99.31% of the times; every other time is one minute off.
   Not causes: the clock (best common shift 0 s), the Fajr/Isha angles, the rounding rule.
   Used only inside Egypt (the coordinates' own time zone is Africa/Cairo) with the Egyptian method (automatic in Egypt), Shafi'i Asr:
   within NEAR_KM of a city in the Authority's table → that city's point (its official table, as people there follow it);
   farther → the user's own point with the same rules. */
window.zijEG = (function(){
  const NEAR_KM = 60;          // Taba's own point is ~48 km from the town, El Kharga's ~28 km: the town must still get its own table
  const HORIZON = -0.845;
  // [the city as the Authority writes it, English, lat, lon of the Authority's point]
  const C = [
    ["سيدى برانى","Sidi Barrani",31.765,25.9337],
    ["السلوم","Sallum",31.535,25.1734],
    ["المنصورة الجديدة","New Mansoura",31.49,31.4159],
    ["دمياط","Damietta",31.4275,31.8153],
    ["مطروح","Marsa Matruh",31.4,27.2578],
    ["رشيد الجديدة","New Rashid",31.395,30.3711],
    ["بلطيم","Baltim",31.3725,31.094],
    ["الحامول","El Hamool",31.315,31.1581],
    ["بورسعيد","Port Said",31.265,32.3066],
    ["الأسكندرية","Alexandria",31.225,29.9733],
    ["رفح الجديدة","New Rafah",31.2125,34.1837],
    ["العريش","Arish",31.125,33.8029],
    ["كفر الشيخ","Kafr El Sheikh",31.11,30.9412],
    ["المنصورة","Mansoura",31.0475,31.4013],
    ["دمنهور","Damanhur",31.045,30.4733],
    ["بئر العبد الجديدة","New Bir al-Abd",31.04,32.991],
    ["الضبعة","El Dabaa",31.035,28.4555],
    ["بورسعيد الجديدة (سلام)","New Port Said (Salam)",31.035,32.6168],
    ["المحلة الكبرى","El Mahalla El Kubra",30.9825,30.9555],
    ["الحمام","El Hammam",30.8425,29.4003],
    ["الدلنجات","El Delengat",30.83,30.5383],
    ["العلمين","El Alamein",30.8275,28.958],
    ["طنطا","Tanta",30.7875,31.0003],
    ["غرب النوبارية","West Nubaria",30.685,29.6684],
    ["النوبارية الجديدة","New Nubaria",30.665,30.0703],
    ["الصالحية الجديدة","New Salhia",30.6225,31.9387],
    ["الإسماعيلية","Ismailia",30.5975,32.2606],
    ["الزقازيق","Zagazig",30.585,31.5078],
    ["السادات","Sadat City",30.435,30.5209],
    ["العاشر من رمضان","10th of Ramadan",30.3125,31.746],
    ["العبور","Obour",30.245,31.5778],
    ["بدر","Badr",30.1425,31.7503],
    ["حدائق العاصمة","Capital Gardens",30.13,31.9003],
    ["سفنكس الجديدة","New Sphinx",30.11,30.7553],
    ["القاهرة","Cairo",30.08,31.2805],
    ["القاهرة الجديدة","New Cairo",30.0475,31.4115],
    ["السويس","Suez",29.9725,32.5467],
    ["العاصمة الادارية الجديدة","New Administrative Capital",29.965,31.8518],
    ["6 أكتوبر","6th of October",29.945,30.9362],
    ["راس سدر","Ras Sudr",29.6125,32.6734],
    ["طابا","Taba",29.49,34.3969],
    ["الفيوم","Faiyum",29.3025,30.8415],
    ["واحة سيوة","Siwa Oasis",29.205,25.533],
    ["بنى سويف","Beni Suef",29.1175,31.094],
    ["نويبع","Nuweiba",29.08,34.6615],
    ["ابوزنيمة","Abu Zenima",29.0625,33.0856],
    ["الفشن الجديدة","New Fashn",28.815,30.6659],
    ["كاترين","Saint Catherine",28.57,33.9555],
    ["بنى مزار الجديدة","New Beni Mazar",28.53,30.9555],
    ["دهب","Dahab",28.5025,34.5124],
    ["راس غارب","Ras Gharib",28.41,33.3415],
    ["البويطى","El Bawiti",28.355,28.9555],
    ["الطور","El Tor",28.2275,33.6314],
    ["المنيا","Minya",28.0975,30.7606],
    ["شرم الشيخ","Sharm El Sheikh",27.8675,34.302],
    ["أسيوط","Asyut",27.1775,31.1812],
    ["الغردقة","Hurghada",27.1725,33.844],
    ["الفرافرة","Farafra",27.1025,28.0053],
    ["سفاجة","Safaga",26.7325,33.9462],
    ["سوهاج","Sohag",26.5575,31.6996],
    ["قنا","Qena",26.1625,32.7155],
    ["نجع حمادى","Nag Hammadi",26.05,32.2385],
    ["القصير","El Quseir",26.04,34.2933],
    ["الأقصر","Luxor",25.7,32.6547],
    ["موط (الداخلة)","Mut (Dakhla)",25.5075,28.9159],
    ["الخارجة","El Kharga",25.4375,30.2684],
    ["اسنا","Esna",25.2975,32.5609],
    ["مرسى علم","Marsa Alam",25.0675,34.8891],
    ["ادفو","Edfu",24.985,32.8365],
    ["باريس","Baris",24.4025,30.5053],
    ["أسوان","Aswan",23.935,32.9209],
    ["برنيس","Berenice",23.7525,35.5053],
    ["شلاتين","Shalateen",23.135,35.6043],
    ["توشكى الجديدة","New Toshka",22.875,31.589],
    ["توشكى","Toshka",22.7825,31.4234],
    ["شرق العوينات","East Owainat",22.7125,28.7258],
    ["حلايب","Halaib",22.2175,36.6572]
  ];
  // inside Egypt: the coordinates' own time zone is Cairo's; near the borders the time-zone map is coarse (Taba, Halayeb, Rafah: test 3 Dec),
  // so a point within NEAR_KM of a city in the Authority's table also counts when Al-Zij already places the user in Egypt (zijCountry)
  function zone(lat, lon){ try{ return typeof tzlookup === 'function' ? tzlookup(lat, lon) : ''; }catch(e){ return ''; } }
  function country(){ try{ return typeof zijCountry === 'function' ? zijCountry() : ''; }catch(e){ return ''; } }
  function km(a, b, c, d){ const x = (d - b) * Math.cos((a + c) / 2 * Math.PI / 180); return 111.2 * Math.sqrt((c - a) * (c - a) + x * x); }
  let last = null;
  // where to compute for a user at (lat, lon): null outside Egypt
  function at(lat, lon){
    if (!isFinite(lat) || !isFinite(lon)) return null;
    const cc = country(), k = lat.toFixed(4) + ',' + lon.toFixed(4) + ',' + cc; if (last && last.k === k) return last.v;
    let b = null, bd = 1e9; for (const c of C){ const d = km(lat, lon, c[2], c[3]); if (d < bd){ bd = d; b = c; } }
    const near = bd <= NEAR_KM, v = (zone(lat, lon) === 'Africa/Cairo' || (near && cc === 'EG'))
      ? { lat: near ? b[2] : lat, lon: near ? b[3] : lon, city: near, ar: b[0], en: b[1], km: Math.round(bd) } : null;
    last = { k, v }; return v;
  }
  // the Authority's times (minutes, not rounded) at the observer's current point; the caller rounds and adds the mosque offsets
  function times(o, d, M){
    const R = AstroMath.RADD, DG = AstroMath.DEGR, noon = o._noonMin(d), dn = o._sunAtLocalMinute(d, noon).dec;
    return { fajr: o._eventMinX(d, 'egF' + M.fajr, () => -M.fajr, -1), sunrise: o._eventMinX(d, 'egH', () => HORIZON, -1), dhuhr: noon,
             asr: o._eventMinX(d, 'egA', () => Math.atan(1 / (1 + Math.abs(Math.tan(o.lat * DG - dn)))) * R, +1),
             maghrib: o._eventMinX(d, 'egH', () => HORIZON, +1), isha: o._eventMinX(d, 'egI' + M.isha, () => -M.isha, +1) };
  }
  return { at, times, cities: () => C.map(c => c.slice()), NEAR_KM, HORIZON };
})();
