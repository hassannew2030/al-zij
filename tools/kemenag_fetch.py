#!/usr/bin/env python3
"""Indonesia step 1 (Hassan 30 Dec 2026: «ابدأ»): download the OFFICIAL Kemenag (Ditjen Bimas Islam) prayer
tables from bimasislam.kemenag.go.id, as JAKIM's are downloaded for Malaysia. Runs on GitHub's machine (the work
container cannot reach the site). Discovery mode: every page and answer is saved untouched under data/id/raw/,
with a REPORT.txt, so nothing is guessed. ONLY env picks what to fetch (default: Jakarta only)."""
import os, re, json, time, html
import urllib.request, urllib.parse, http.cookiejar

BASE = 'https://bimasislam.kemenag.go.id'
OUT = 'data/id/raw'
DISC = os.path.join(OUT, '_discovery')
YEARS = [int(y) for y in os.environ.get('YEARS', '2026 2027').split()]
ONLY = os.environ.get('ONLY', 'KOTA JAKARTA').strip().upper()   # 'ALL' = every kabupaten/kota
UA = 'Mozilla/5.0 (Al-Zij prayer app; alzijapp.com)'
os.makedirs(DISC, exist_ok=True)
report = []
def log(s): print(s); report.append(s)

cj = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
def req(path, data=None, ajax=False):
    url = path if path.startswith('http') else BASE + path
    h = {'User-Agent': UA, 'Referer': BASE + '/jadwalshalat'}
    if ajax: h['X-Requested-With'] = 'XMLHttpRequest'
    body = urllib.parse.urlencode(data).encode() if data is not None else None
    for attempt in range(3):
        try:
            r = op.open(urllib.request.Request(url, data=body, headers=h), timeout=60)
            return r.status, r.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'replace')
        except Exception as e:
            err = repr(e); time.sleep(3)
    return 0, err
def save(name, text):
    with open(os.path.join(DISC, name), 'w', encoding='utf-8') as f: f.write(text)
def options(text):
    return [(v, html.unescape(re.sub('<[^>]+>', '', t)).strip())
            for v, t in re.findall(r'<option[^>]*value="([^"]*)"[^>]*>(.*?)</option>', text, re.S) if v]
def slug(s): return re.sub(r'[^A-Z0-9]+', '-', s.upper()).strip('-')

st, page = req('/jadwalshalat'); save('jadwalshalat.html', page)
log(f'GET /jadwalshalat -> {st}, {len(page)} chars')
# save the page's own scripts and every ajax path it names, so the real endpoints can be read if these differ
for p in sorted(set(re.findall(r'["\'](/?(?:[\w./-]*ajax/[\w./-]+))["\']', page))): log(f'ajax path in page: {p}')
for i, js in enumerate(sorted(set(re.findall(r'<script[^>]+src="([^"]+)"', page)))[:30]):
    if 'kemenag' in js or js.startswith('/') or not js.startswith('http'):
        s2, t = req(js if js.startswith('http') else urllib.parse.urljoin(BASE + '/', js))
        save(f'script-{i}.js.txt', f'// {js}\n' + t)
        for p in sorted(set(re.findall(r'["\'](/?[\w./-]*ajax/[\w./-]+)["\']', t))): log(f'ajax path in {js}: {p}')
provs = options(page)
log(f'options on page: {len(provs)}')
json.dump(provs, open(os.path.join(DISC, 'provinces.json'), 'w'), ensure_ascii=False, indent=1)

done = 0
for pv, pname in provs:
    if ONLY != 'ALL' and 'JAKARTA' not in pname.upper() and ONLY not in pname.upper(): continue
    st, kab = req('/ajax/getKabkoshalat', {'x': pv}, ajax=True)
    save(f'kabko-{slug(pname)}.html', kab)
    ks = options(kab)
    log(f'kabko {pname}: {st}, {len(ks)} options')
    for kv, kname in ks:
        if ONLY != 'ALL' and kname.upper() != ONLY: continue
        d = os.path.join(OUT, slug(pname)); os.makedirs(d, exist_ok=True)
        for y in YEARS:
            for m in range(1, 13):
                st, t = req('/ajax/getShalatbln', {'x': pv, 'y': kv, 'bln': m, 'thn': y}, ajax=True)
                f = os.path.join(d, f'{slug(kname)}-{y}-{m:02d}.json')
                open(f, 'w', encoding='utf-8').write(t)
                try: n = len((json.loads(t).get('data') or {}))
                except Exception: n = -1
                log(f'  {kname} {y}-{m:02d}: {st}, {len(t)} chars, days={n}')
                done += 1; time.sleep(1)
log(f'monthly answers saved: {done}')
open(os.path.join(OUT, 'REPORT.txt'), 'w', encoding='utf-8').write('\n'.join(report) + '\n')
