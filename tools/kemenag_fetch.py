#!/usr/bin/env python3
"""Indonesia (Hassan 30 Dec 2026: «ابدأ»): download the OFFICIAL Kemenag prayer tables — SIHAT (Sistem Informasi
Hisab Rukyat, Kementerian Agama RI), as served by the official page bimasislam.kemenag.go.id/jadwal-sholat
(its own note: «angkanya sama dengan sihat.kemenag.go.id»). Same endpoints the page itself calls:
  /api/sihat/provinsi · /api/sihat/kabko?prov= · /api/sihat/jadwal?prov=&kabko=&thn=&bln=MM   (each with &v=2)
Runs on GitHub's machine (the work container cannot reach the site). Answers are saved untouched under data/id/raw/.
ONLY: 'KOTA JAKARTA' (default, step 1) or 'ALL'."""
import os, re, json, time, urllib.request, urllib.parse

BASE = 'https://bimasislam.kemenag.go.id/api/sihat/'
OUT = 'data/id/raw'
YEARS = [int(y) for y in os.environ.get('YEARS', '2026 2027').split()]
ONLY = os.environ.get('ONLY', 'KOTA JAKARTA').strip().upper()
UA = 'Mozilla/5.0 (Al-Zij prayer app; alzijapp.com)'
os.makedirs(OUT, exist_ok=True)
report = []
def log(s): print(s, flush=True); report.append(s)
def get(path, **q):
    q['v'] = 2
    url = BASE + path + '?' + urllib.parse.urlencode(q)
    last = ''
    for attempt in range(3):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json',
                 'Referer': 'https://bimasislam.kemenag.go.id/jadwal-sholat'}), timeout=60)
            return r.status, r.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            last = f'HTTP {e.code}'; body = e.read().decode('utf-8', 'replace')
            if e.code < 500: return e.code, body
        except Exception as e:
            last = repr(e)
        time.sleep(5)
    return 0, last
def slug(s): return re.sub(r'[^A-Z0-9]+', '-', s.upper()).strip('-')

st, t = get('provinsi'); open(os.path.join(OUT, 'provinsi.json'), 'w', encoding='utf-8').write(t)
provs = (json.loads(t).get('data') or []) if st == 200 else []
log(f'provinsi: {st}, {len(provs)} provinces')
done = full = 0; short = []
for p in provs:
    if ONLY != 'ALL' and 'JAKARTA' not in p['name'].upper(): continue
    st, t = get('kabko', prov=p['id'])
    d = os.path.join(OUT, slug(p['name'])); os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'kabko.json'), 'w', encoding='utf-8').write(t)
    ks = (json.loads(t).get('data') or []) if st == 200 else []
    log(f"kabko {p['name']}: {st}, {len(ks)}")
    for k in ks:
        if ONLY != 'ALL' and k['name'].strip().upper() != ONLY: continue
        for y in YEARS:
            for m in range(1, 13):
                f = os.path.join(d, f"{slug(k['name'])}-{y}-{m:02d}.json")
                if os.path.exists(f):
                    try:
                        if len(json.load(open(f)).get('data') or {}) >= 28: continue
                    except Exception: pass
                st, t = get('jadwal', prov=p['id'], kabko=k['id'], thn=y, bln=f'{m:02d}')
                try: n = len(json.loads(t).get('data') or {})
                except Exception: n = -1
                if n >= 28: open(f, 'w', encoding='utf-8').write(t); full += 1
                else: short.append(f"{k['name']} {y}-{m:02d} ({st}, {n})")
                done += 1
                if ONLY != 'ALL': log(f"  {k['name']} {y}-{m:02d}: {st}, days={n}")
                time.sleep(1)
log(f'monthly requests: {done}, saved full months: {full}, missing: {len(short)}')
for s in short[:200]: log('  missing ' + s)
open(os.path.join(OUT, 'REPORT.txt'), 'w', encoding='utf-8').write('\n'.join(report) + '\n')
