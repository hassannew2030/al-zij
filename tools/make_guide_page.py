#!/usr/bin/env python3
"""Build guide/index.html (دليل الساعة) from the guide rows in index.html (المزيد ← دليل الساعة), so the page and the app
never say two different things (Hassan, 16 Dec 2026). Run after changing the guide in index.html."""
import re, html, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
src = (ROOT / 'index.html').read_text(encoding='utf-8')
i = src.index('/* دليل الساعة (22 Nov; shortened 16 Dec 2026')
block = src[i:src.index('const draw=()=>', i)]
def js(s):  # a JS single-quoted string
    return s.replace("\\'", "'")
rows = []
for m in re.finditer(r"\[(dot|bar)\(([^)]*)\),'((?:[^'\\]|\\.)*)','((?:[^'\\]|\\.)*)','((?:[^'\\]|\\.)*)','((?:[^'\\]|\\.)*)'\]", block):
    kind, args, ar, en, art, ent = m.groups()
    cols = re.findall(r"'([^']*)'", args)
    rows.append((kind, cols, js(ar), js(en), js(art), js(ent)))
more = re.search(r"const MORE=\['((?:[^'\\]|\\.)*)',\s*'((?:[^'\\]|\\.)*)'\]", block)
more_ar, more_en = js(more.group(1)), js(more.group(2))
assert len(rows) == 8, len(rows)
priv = (ROOT / 'privacy' / 'index.html').read_text(encoding='utf-8')
css = priv[priv.index('<style>') + 7:priv.index('</style>')]
logo = re.search(r'<a href="/"><img [^>]+></a>', priv).group(0)
def sw(kind, cols):
    if kind == 'dot':
        return f'<i class="sw" style="background:{cols[0]}"></i>'
    return f'<i class="sw bar" style="background:linear-gradient(90deg,{",".join(cols)})"></i>'
def table(lang):
    out = []
    for n, (kind, cols, ar, en, art, ent) in enumerate(rows):
        name, text = (ar, art) if lang == 'ar' else (en, ent)
        extra = ''
        if n == 6:
            extra = f'<details class="more"><summary>{"اعرف أكثر" if lang == "ar" else "Learn more"} ▾</summary><p>{html.escape(more_ar if lang == "ar" else more_en)}</p></details>'
        out.append(f'<tr><th>{sw(kind, cols)}{html.escape(name)}</th><td>{html.escape(text)}{extra}</td></tr>')
    return '<table class="g">' + ''.join(out) + '</table>'
page = f'''<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>دليل الساعة — الزيج</title>
<meta name="description" content="دليل ساعة الزيج: ماذا تعني العقارب والحلقة ولونها وعلامات الصلوات والشمس والليل.">
<meta name="theme-color" content="#0a0c12">
<link rel="icon" href="/icons/favicon-32.png">
<link rel="apple-touch-icon" href="/icons/apple-touch-icon.png">
<!-- built by tools/make_guide_page.py from the guide in index.html — edit there, not here -->
<style>{css}
table.g{{width:100%;border-collapse:collapse;margin:10px 0}}
table.g th{{text-align:start;vertical-align:top;color:var(--brass-l);white-space:nowrap;padding:10px 6px 10px 10px;border-bottom:1px solid var(--line);font-weight:700}}
table.g td{{padding:10px 6px;border-bottom:1px solid var(--line)}}
.en table.g th{{padding:10px 10px 10px 6px}}
.sw{{display:inline-block;width:14px;height:14px;border-radius:50%;margin-inline-end:8px;vertical-align:-1px;box-shadow:0 0 0 1px rgba(255,255,255,.18)}}
.sw.bar{{width:36px;height:11px;border-radius:6px;vertical-align:1px}}
details.more summary{{cursor:pointer;color:var(--brass-l);font-size:17px;list-style:none;margin-top:4px}}
details.more summary::-webkit-details-marker{{display:none}}
details.more p{{color:var(--dim);font-size:18px;margin:4px 0 0}}
</style>
</head>
<body>
<div class="wrap">
<header>
  {logo}
  <div class="name">الزيج</div>
  <div class="sub">مواقيت الصلاة والأذان والقبلة والتقويم الهجري — مجاني</div>
  <nav><a href="/#clock">افتح الزيج</a><a href="/about/">عن الزيج</a><a href="/guide/" aria-current="page">دليل الساعة</a><a href="/mawaqit/">مواقيت المدن</a><a href="/privacy/">الخصوصية</a><a href="/support/">الدعم الفني</a><a href="#en">English</a></nav>
</header>

<h1>دليل الساعة</h1>
<p class="note">ماذا يعني كل شيء تراه في ساعة الزيج، من وسطها إلى خارجها.</p>
{table('ar')}

<section class="en" id="en" lang="en">
<h1>Clock guide</h1>
<p class="note">What everything on the Al-Zij clock means, from its middle outward.</p>
{table('en')}
</section>

<footer>الزيج — Al-Zij · مجاني · <a href="https://alzijapp.com">alzijapp.com</a></footer>
</div>
</body>
</html>
'''
(ROOT / 'guide').mkdir(exist_ok=True)
(ROOT / 'guide' / 'index.html').write_text(page, encoding='utf-8')
print('guide/index.html:', len(rows), 'rows')
