#!/usr/bin/env python3
"""Builds the «ما الزِّيج؟» pages: /zij/ and its four sub-pages.

Usage: python3 tools/make_zij_pages.py
The drawings are drawn here or kept in tools/zij_art (no image is taken from another site).
"""
import math, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(ROOT, 'tools', 'zij_art')
AR = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')


def art(name):
    return open(os.path.join(ART, name), encoding='utf-8').read()


def sized(svg, css):
    svg = re.sub(r'^<svg([^>]*?) (width="[\d.]+" height="[\d.]+"|style="[^"]*")', r'<svg\1', svg)
    return svg.replace('<svg', f'<svg role="img" style="{css}"', 1)


GOLD, LITE, DIM, INK = '#d6b46a', '#f0dc9e', '#a99d80', '#0a0d1a'


def T(x, y, s, size=13, color=LITE, anchor='middle', bold=True):
    fam = 'AmiriB' if bold else 'AmiriR'
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-family="{fam}" font-size="{size}" fill="{color}">{s}</text>'


def sky_defs(h):
    return ('<defs><linearGradient id="sk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#121a3d"/>'
            '<stop offset=".6" stop-color="#2c3566"/><stop offset="1" stop-color="#7a6070"/></linearGradient>'
            '<radialGradient id="sg" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#fff3c4"/>'
            '<stop offset=".55" stop-color="#f2c75c"/><stop offset="1" stop-color="#f2c75c" stop-opacity="0"/></radialGradient></defs>')


def sun(x, y, r=14):
    rays = ''.join(
        f'<line x1="{x+math.cos(a)*(r+4):.1f}" y1="{y+math.sin(a)*(r+4):.1f}" x2="{x+math.cos(a)*(r+10):.1f}" y2="{y+math.sin(a)*(r+10):.1f}" stroke="{LITE}" stroke-width="2" stroke-linecap="round"/>'
        for a in [i*math.pi/6 for i in range(12)])
    return f'<circle cx="{x}" cy="{y}" r="{r*2.2}" fill="url(#sg)" opacity=".5"/>{rays}<circle cx="{x}" cy="{y}" r="{r}" fill="#f6d77a" stroke="{LITE}" stroke-width="1.5"/>'


def frame(w, h, inner):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">{sky_defs(h)}'
            f'<clipPath id="c{w}{h}"><rect width="{w}" height="{h}" rx="16"/></clipPath><g clip-path="url(#c{w}{h})">{inner}</g>'
            f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="16" fill="none" stroke="{GOLD}" stroke-width="2"/></svg>')


def astrolabe_use():
    """An astrolabe hanging from its ring, the alidade sighting the sun, the altitude read on the rim."""
    W, H, HZ = 360, 240, 200
    cx, cy, R = 150, 120, 62
    alt = 32
    a = math.radians(alt)
    o = [f'<rect width="{W}" height="{HZ}" fill="url(#sk)"/><rect y="{HZ}" width="{W}" height="{H-HZ}" fill="#0d1020"/>',
         f'<line x1="0" y1="{HZ}" x2="{W}" y2="{HZ}" stroke="{GOLD}" stroke-opacity=".6"/>']
    sx, sy = cx + math.cos(a)*150, cy - math.sin(a)*150
    o.append(sun(sx, sy))
    o.append(f'<line x1="{cx}" y1="{cy-R-26}" x2="{cx}" y2="{cy-R-6}" stroke="{GOLD}" stroke-width="1.6"/><circle cx="{cx}" cy="{cy-R-30}" r="4" fill="none" stroke="{GOLD}" stroke-width="1.6"/>')
    o.append(f'<circle cx="{cx}" cy="{cy-R-3}" r="5" fill="none" stroke="{GOLD}" stroke-width="2"/>')
    o.append(f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="#1f1a10" stroke="{GOLD}" stroke-width="2.5"/>')
    for i in range(0, 360, 10):
        t = math.radians(i)
        r1 = R-7 if i % 30 else R-12
        o.append(f'<line x1="{cx+math.cos(t)*r1:.1f}" y1="{cy-math.sin(t)*r1:.1f}" x2="{cx+math.cos(t)*(R-2):.1f}" y2="{cy-math.sin(t)*(R-2):.1f}" stroke="{GOLD}" stroke-width="1"/>')
    o.append(f'<line x1="{cx-R}" y1="{cy}" x2="{cx+R}" y2="{cy}" stroke="{GOLD}" stroke-opacity=".5" stroke-dasharray="3 3"/>')
    ex, ey = cx + math.cos(a)*(R+8), cy - math.sin(a)*(R+8)
    bx, by = cx - math.cos(a)*(R+8), cy + math.sin(a)*(R+8)
    o.append(f'<line x1="{bx:.1f}" y1="{by:.1f}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{LITE}" stroke-width="4" stroke-linecap="round"/><circle cx="{cx}" cy="{cy}" r="4" fill="{LITE}"/>')
    o.append(f'<line x1="{ex:.1f}" y1="{ey:.1f}" x2="{sx-20:.1f}" y2="{sy+12:.1f}" stroke="{LITE}" stroke-width="1.3" stroke-dasharray="3 5"/>')
    o.append(f'<path d="M{cx+40},{cy} A40,40 0 0,0 {cx+math.cos(a)*40:.1f},{cy-math.sin(a)*40:.1f}" fill="none" stroke="#e0533d" stroke-width="2.2"/>')
    o.append(T(cx+56, cy-10, f'{str(alt).translate(AR)}°', 15, '#ffb3a6'))
    o.append(T(cx, cy+R+30, 'العضادة تُوجَّه نحو الشمس، والارتفاع يُقرأ على الحافة', 13, LITE))
    o.append(T(62, 34, 'الحلقة', 12, DIM, bold=False))
    o.append(f'<line x1="80" y1="30" x2="{cx-8}" y2="{cy-R-30}" stroke="{DIM}" stroke-width=".8"/>')
    o.append(T(sx, sy+42, 'الشمس', 13, LITE))
    return frame(W, H, ''.join(o))


def sundial():
    """A horizontal sundial with a gnomon parallel to the Earth's axis (schematic)."""
    W, H = 360, 230
    o = ['<rect width="360" height="230" fill="url(#sk)"/>']
    o.append(sun(310, 46, 12))
    # the marble slab in perspective
    o.append(f'<path d="M30,200 L330,200 L290,120 L70,120 Z" fill="#2a2a30" stroke="{GOLD}" stroke-width="2"/>')
    fx, fy = 180, 190
    for i in range(-6, 7):
        t = math.radians(i*13)
        x2, y2 = fx + math.sin(t)*150, fy - math.cos(t)*68
        if y2 < 122: y2 = 122; x2 = fx + math.tan(t)*68
        o.append(f'<line x1="{fx}" y1="{fy}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{GOLD}" stroke-opacity=".6" stroke-width="1"/>')
    o.append(f'<path d="M{fx},{fy} L{fx},{fy-4} L{fx-4},128 Z" fill="{LITE}" stroke="{LITE}" stroke-width="1.5"/>')
    o.append(f'<path d="M{fx},{fy} L{fx+70},{fy-40}" stroke="#151515" stroke-opacity=".9" stroke-width="5" stroke-linecap="round"/>')
    o.append(f'<path d="M{fx},{fy} L{fx},{fy-62} " stroke="{LITE}" stroke-width="3" stroke-linecap="round"/>')
    o.append(f'<path d="M{fx},{fy} L{fx},{fy-62} L{fx-46},{fy}Z" fill="{LITE}" fill-opacity=".85" stroke="{LITE}" stroke-width="1"/>')
    o.append(T(180, 222, 'مزولة أفقية: الشاخص مائل موازيًا لمحور الأرض، وظله يدلّ على الوقت', 12.5, LITE))
    o.append(T(92, 104, 'الشاخص', 12.5, LITE))
    o.append(f'<line x1="108" y1="108" x2="{fx-20}" y2="{fy-30}" stroke="{DIM}" stroke-width=".8"/>')
    o.append(T(276, 150, 'الظل', 12.5, LITE))
    return frame(W, H, ''.join(o))


def prayer_path():
    """The sun's daily path with the five prayers (and sunrise) placed on it."""
    W, H, HZ = 360, 300, 190
    cx, rx, ry = 180, 150, 140
    P = lambda t: (cx + rx*math.cos(t), HZ - ry*math.sin(t))
    o = [f'<rect width="{W}" height="{HZ}" fill="url(#sk)"/><rect y="{HZ}" width="{W}" height="{H-HZ}" fill="#0d1020"/>']
    pts = ' '.join('%.1f,%.1f' % P(math.pi*i/80) for i in range(81))
    o.append(f'<polyline points="{pts}" fill="none" stroke="{LITE}" stroke-width="1.4" stroke-dasharray="2 5" stroke-linecap="round"/>')
    # below-horizon continuation (dawn east = right, dusk west = left)
    def under(t):
        return cx + rx*math.cos(t), HZ - 1.0*ry*math.sin(t)
    for a0, a1 in ((-0.34, 0), (math.pi, math.pi+0.34)):
        pts = ' '.join('%.1f,%.1f' % under(a0 + (a1-a0)*i/12) for i in range(13))
        o.append(f'<polyline points="{pts}" fill="none" stroke="{LITE}" stroke-opacity=".5" stroke-width="1.2" stroke-dasharray="2 5"/>')
    o.append(f'<line x1="0" y1="{HZ}" x2="{W}" y2="{HZ}" stroke="{GOLD}" stroke-width="1.4"/>')
    
    def dot(x, y, name, sub, dx=0, dy=-12, big=False):
        r = 5 if big else 4
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{LITE}"/>' + T(x+dx, y+dy, name, 14) + (T(x+dx, y+dy+15, sub, 11, DIM, bold=False) if sub else '')

    fx, fy = under(-0.3)
    o.append(dot(fx, fy, 'الفجر', 'الشمس تحت الأفق', -34, 4))
    o.append(dot(*P(0), 'الشروق', '', -30, -6))
    x, y = P(math.pi/2); o.append(sun(x, y, 11)); o.append(T(x, y-30, 'الظهر', 14) + T(x, y+38, 'بعد الزوال', 11, DIM, bold=False))
    o.append(dot(*P(math.pi*0.74), 'العصر', 'بطول الظل', -36, 0))
    o.append(dot(*P(math.pi), 'المغرب', '', 30, -6))
    ix, iy = under(math.pi + 0.3)
    o.append(dot(ix, iy, 'العشاء', 'مغيب الشفق', 34, 4))
    return frame(W, H, ''.join(o))


CSS = '''@font-face{font-family:Amiri;src:url(/fonts/Amiri-Regular.woff) format("woff");font-weight:400;font-display:swap}
@font-face{font-family:Amiri;src:url(/fonts/Amiri-Bold.woff) format("woff");font-weight:700;font-display:swap}
@font-face{font-family:AmiriR;src:url(/fonts/Amiri-Regular.woff) format("woff");font-display:swap}
@font-face{font-family:AmiriB;src:url(/fonts/Amiri-Bold.woff) format("woff");font-display:swap}
@font-face{font-family:P;src:url(/fonts/Amiri-Bold.woff) format("woff");font-display:swap}
:root{--bg:#0a0c12;--card:#11141d;--brass:#c9a35d;--brass-l:#eddba0;--text:#e8e0c8;--dim:#b9b09a;--line:rgba(201,163,93,.28)}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--text);font:18px/1.9 Amiri,"Noto Naskh Arabic",serif}
.wrap{max-width:720px;margin:0 auto;padding:22px 16px calc(40px + env(safe-area-inset-bottom,0px))}
header{text-align:center;padding:10px 0 16px;border-bottom:1px solid var(--line);margin-bottom:18px}
header img{width:64px;height:64px;border-radius:16px}
header .name{font-size:26px;font-weight:700;color:var(--brass-l);margin:4px 0 0}
nav{display:flex;flex-wrap:wrap;justify-content:center;gap:8px;margin:12px 0 0}
nav a{color:var(--brass-l);text-decoration:none;border:1px solid var(--line);border-radius:20px;padding:4px 14px;font-size:15px}
nav a[aria-current]{background:#2a2416;border-color:var(--brass)}
.crumb{font-size:15px;margin:0 0 6px}.crumb a{text-decoration:none}
h1{font-size:30px;color:var(--brass-l);margin:6px 0 6px;line-height:1.5}
h2{font-size:22px;color:var(--brass);margin:28px 0 6px}
p,li{color:var(--text)}
ul{padding-inline-start:22px;margin:6px 0}li{margin:4px 0}
.lead{font-size:20px}
.box{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:14px 16px;margin:14px 0}
.box.key{border-color:var(--brass)}
figure{margin:18px 0}figure svg{display:block;width:100%;height:auto}
figcaption{font-size:15px;color:var(--dim);text-align:center;margin-top:6px;line-height:1.7}
.pair{display:flex;gap:14px;justify-content:center;align-items:flex-end}
.pair div{flex:1;text-align:center;font-size:15px;color:var(--brass-l)}
.cards{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:12px 0}
.cards a{display:block;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px;text-decoration:none;color:var(--text);font-size:15px;line-height:1.6}
.cards a b{display:block;color:var(--brass-l);font-size:19px}
a{color:var(--brass-l)}
.note{font-size:15px;color:var(--dim)}
.warn{border-color:#e0533d80}
.src{font-size:14px;color:var(--dim);border-top:1px solid var(--line);margin-top:30px;padding-top:10px}
.src ol{padding-inline-start:20px}.src li{color:var(--dim);margin:3px 0;line-height:1.6}
.src a{word-break:break-word}
.next{display:flex;justify-content:space-between;gap:10px;margin-top:26px;font-size:16px}
footer{text-align:center;color:var(--dim);font-size:14px;border-top:1px solid var(--line);margin-top:24px;padding-top:14px}
'''

PAGES = [  # path, short title, card blurb
    ('asturlab', 'الأسطرلاب', 'آلة الرصد: كيف يقيس ارتفاع الشمس ويُعرف به الوقت'),
    ('battani', 'زيج البتّاني', 'فلكيّ الرقّة الذي قاس ميل الشمس بدقة نادرة'),
    ('ibn-al-shatir', 'ابن الشاطر', 'موقّت الجامع الأموي بدمشق وصاحب «الزيج الجديد»'),
    ('hisab', 'من الزيج إلى جوالك', 'كيف تُحسب المواقيت من موضع الشمس اليوم'),
]


def page(path, title, desc, body, sources, crumb=True):
    canon = f'https://alzijapp.com/zij/{path + "/" if path else ""}'
    idx = [p[0] for p in PAGES]
    nxt = ''
    if path:
        i = idx.index(path)
        prev = ('<a href="/zij/">→ ما الزِّيج؟</a>' if i == 0 else f'<a href="/zij/{PAGES[i-1][0]}/">→ {PAGES[i-1][1]}</a>')
        after = (f'<a href="/zij/{PAGES[i+1][0]}/">{PAGES[i+1][1]} ←</a>' if i+1 < len(PAGES) else '<a href="/">افتح الزيج ←</a>')
        nxt = f'<div class="next">{prev}{after}</div>'
    src = ''.join(f'<li><a href="{u}" rel="noopener">{t}</a></li>' for t, u in sources)
    cr = '<div class="crumb"><a href="/zij/">ما الزِّيج؟</a> › ' + title + '</div>' if path else ''
    return f'''<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{title} — ما الزِّيج؟ | الزيج</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{canon}">
<meta name="theme-color" content="#0a0c12">
<link rel="icon" href="/icons/favicon-32.png">
<link rel="apple-touch-icon" href="/icons/apple-touch-icon.png">
<style>
{CSS}</style>
</head>
<body>
<div class="wrap">
<header>
  <a href="/"><img src="/icons/icon-192.png" alt="شعار الزيج"></a>
  <div class="name">الزيج</div>
  <nav><a href="/">افتح الزيج</a><a href="/zij/"{' aria-current="page"' if not path else ''}>ما الزِّيج؟</a><a href="/about/">عن الزيج</a><a href="/mawaqit/">مواقيت المدن</a></nav>
</header>
{cr}
{body}
{nxt}
<div class="src"><b>المصادر</b><ol>{src}</ol></div>
<footer>الزيج — Al-Zij · مجاني · <a href="https://alzijapp.com">alzijapp.com</a></footer>
</div>
</body>
</html>
'''


S = {
    'kennedy': ('Kennedy, A Survey of Islamic Astronomical Tables (1956) — ملخص الناشر', 'https://blackwells.co.uk/bookshop/product/Survey-of-Islamic-Astronomical-Tables-by-E-S-Kennedy/9780871694621'),
    'vandalen': ('van Dalen, Islamic Astronomical Tables — فهرس محتويات الزيجات (جداول المواقيت والقبلة)', 'https://core.ac.uk/download/39128908.pdf'),
    'wzij': ('Wikipedia — Zij', 'https://en.wikipedia.org/wiki/Zij'),
    'cam': ('Whipple Museum, Cambridge — Religious calculations with the astrolabe', 'https://www.sites.hps.cam.ac.uk/starry/isaslabereligion.html'),
    'ox': ('History of Science Museum, Oxford — Using the astrolabe', 'https://www.mhs.ox.ac.uk/students/03to04/Astrolabes/Starholder_astronomy.html'),
    'oxparts': ('History of Science Museum, Oxford — Parts of the astrolabe', 'https://www.mhs.ox.ac.uk/students/03to04/Astrolabes/Starholder_parts.html'),
    'acad': ('Using an astrolabe (academia.edu)', 'https://www.academia.edu/2301156/Using_an_astrolabe'),
    'cab': ('Oxford, Cabinet — The Astrolabe', 'https://www.cabinet.ox.ac.uk/astrolabe'),
    'bea': ('van Dalen, «Battānī», Biographical Encyclopedia of Astronomers (Springer 2007)', 'https://islamsci.mcgill.ca/RASI/BEA/Battani_BEA.htm'),
    'beapdf': ('St Andrews — نص المقالة نفسها (PDF)', 'https://mathshistory.st-andrews.ac.uk/BEA/al_battani_bea.pdf'),
    'stand': ('MacTutor, University of St Andrews — Al-Battani', 'https://mathshistory.st-andrews.ac.uk/Biographies/Al-Battani/'),
    'wbat': ('Wikipedia — al-Battani', 'https://en.wikipedia.org/wiki/Al-Battani'),
    'wshat': ('Wikipedia — Ibn al-Shatir', 'https://en.wikipedia.org/wiki/Ibn_al-Shatir'),
    'ismi': ('ISMI, Max Planck Institute — Ibn al-Shāṭir', 'https://ismi.mpiwg-berlin.mpg.de/person/10017'),
    'deblock': ('DeBlock, Ibn al-Shāṭir’s Kitāb al-zīj al-jadīd (University of Chicago)', 'https://knowledge.uchicago.edu/record/3539/files/MSR-XXIV-DeBlock.pdf'),
    'about': ('عن الزيج — أسئلة شائعة', 'https://alzijapp.com/about/'),
}


def src(*k):
    return [S[x] for x in k]


def build():
    scene = sized(art('sceneE.svg'), 'width:100%;height:auto;display:block')
    table = sized(art('battani.svg'), 'width:150px;height:auto')
    astro = sized(art('astro.svg'), 'width:150px;height:auto')
    cards = ''.join(f'<a href="/zij/{p}/"><b>{t}</b>{b}</a>' for p, t, b in PAGES)
    out = {}
    out[''] = page('', 'ما معنى «الزِّيج»؟', 'الزِّيج كتاب جداول فلكية يُستخرج به الوقت ومواقع الشمس والقمر، ومنه أخذ تطبيق الزيج اسمه: الأسطرلاب، وزيج البتاني، وابن الشاطر، وكيف تُحسب المواقيت.', f'''
<h1>ما معنى «الزِّيج»؟</h1>
<p class="lead"><b>الزِّيج</b> (بكسر الزاي) كتابٌ في علم الفلك، فيه جداول عددية مع شرح طريقة استعمالها، يُعرف بها الوقت وتُحسب مواقع الشمس والقمر والكواكب.<sup>١</sup></p>
<figure>{scene}<figcaption>الفلكيّ يرصد الشمس بالأسطرلاب، والخط المنقّط مسار الشمس في يومها وعليه أوقات الصلاة.</figcaption></figure>
<h2>رصدٌ ثم تدوين</h2>
<p>كان الفلكيّ يرصد السماء بآلات مثل الأسطرلاب، ثم يدوّن ما رصده ويحسب منه الجداول. فالأسطرلاب للرصد، والزيج للحساب.</p>
<div class="pair"><div>{astro}<br>الأسطرلاب · للرصد</div><div>{table}<br>جدول من الزيج · للحساب</div></div>
<h2>ماذا في الزيج؟</h2>
<ul>
<li>التقاويم وتحويل التواريخ من تقويم إلى آخر.</li>
<li>جداول حساب المثلثات التي يقوم عليها الحساب كله.</li>
<li>مواقع الشمس والقمر والكواكب، والكسوف والخسوف.</li>
<li>وفي كثير منها جداول لأوقات الصلاة، وجداول لمعرفة اتجاه القبلة.<sup>٢</sup></li>
</ul>
<p>وقد عُرف أكثر من مئتي زيج ألّفها فلكيون مسلمون بين القرنين الثامن والخامس عشر الميلاديين.<sup>٣</sup></p>
<h2>اقرأ المزيد</h2>
<div class="cards">{cards}</div>
<h2>لماذا سُمّي التطبيق «الزيج»؟</h2>
<div class="box key">لأنه يعمل عمل الزيج: يحسب موضع الشمس والقمر لمكانك ويومك، ومنه يستخرج مواقيت الصلاة واتجاه القبلة والتقويم الهجري. الفرق أن الحساب الذي كان يُكتب في مجلّد صار يتمّ على جوالك، ويعمل دون إنترنت.</div>
''', src('kennedy', 'vandalen', 'wzij'))

    out['asturlab'] = page('asturlab', 'الأسطرلاب', 'الأسطرلاب آلة فلكية يُقاس بها ارتفاع الشمس والنجوم ويُعرف بها الوقت، واستعمله الموقّتون في ضبط أوقات الصلاة.', f'''
<h1>الأسطرلاب</h1>
<p class="lead">الأسطرلاب آلة فلكية من صفائح ومساطر دوّارة، يُقاس بها ارتفاع الشمس أو النجم فوق الأفق، ومن هذا الارتفاع يُعرف الوقت ليلًا ونهارًا.<sup>١</sup></p>
<figure>{astrolabe_use()}<figcaption>رسم توضيحي: الأسطرلاب معلّق من حلقته، والعضادة موجّهة نحو الشمس، والزاوية الحمراء ارتفاعها فوق الأفق.</figcaption></figure>
<h2>كيف يُقاس ارتفاع الشمس؟</h2>
<ul>
<li>يُعلَّق الأسطرلاب من حلقته فيتدلّى قائمًا.</li>
<li>تُدار <b>العضادة</b>، وهي مسطرة التصويب في ظهره، حتى يمرّ ضوء الشمس من ثقبيها، أو يُرى النجم من خلالهما.</li>
<li>يُقرأ الارتفاع بالدرجات على التدريج المحفور على حافته.<sup>٢</sup></li>
</ul>
<div class="box warn">تنبيه: لا تنظر إلى الشمس مباشرة أبدًا، لا بالعين ولا من خلال أي آلة. الطريقة الصحيحة أن تتبع ظلّ العضادة أو بقعة الضوء.</div>
<h2>ومن الارتفاع إلى الوقت</h2>
<p>في وجه الأسطرلاب صفيحة محفورة لخط عرض البلد، وفوقها شبكة دوّارة تُسمّى <b>العنكبوت</b> تمثّل السماء. يدير الراصد العنكبوت حتى يوافق موضعُ الشمس الارتفاعَ الذي قاسه، فيقرأ الوقت على الحافة.<sup>٣</sup></p>
<h2>الأسطرلاب والصلاة</h2>
<p>على كثير من الأسطرلابات الإسلامية خطوط لأوقات الصلاة. وكان <b>الموقّت</b>، وهو الفلكي الذي يعمل في المسجد، يحسب المواقيت من الجداول ثم يتحقّق بالآلة من دخول الوقت فعلًا، وكانت الأسطرلابات والمزاول أكثر الآلات استعمالًا لذلك.<sup>٤</sup></p>
''', src('cab', 'ox', 'acad', 'cam'))

    big = sized(art('battani.svg'), 'width:min(320px,100%);height:auto;display:block;margin:0 auto')
    out['battani'] = page('battani', 'زيج البتّاني', 'محمد بن جابر البتّاني، فلكيّ الرقة، وزيجه الذي قاس فيه ميل الشمس ٢٣° ٣٥′ بدقة نادرة.', f'''
<h1>زيج البتّاني</h1>
<p class="lead"><b>أبو عبد الله محمد بن جابر بن سنان البتّاني</b>، من أعظم فلكيّي الحضارة الإسلامية، وعُرف في أوروبا باسم <span dir="ltr">Albategnius</span>.<sup>١</sup></p>
<h2>حياته</h2>
<ul>
<li>وُلد في حرّان قبل سنة ٨٥٨م.<sup>١</sup></li>
<li>رصد في الرقّة شمال الشام نحو أربعين سنة، وأنشأ فيها مرصدًا خاصًا على نفقته، ورصد فيه بين سنتَي ٨٧٧ و٩١٨م.<sup>١</sup></li>
<li>توفي سنة ٩٢٩م في قصر الجصّ قرب سامرّاء، في طريق عودته من بغداد.<sup>٢</sup></li>
</ul>
<h2>زيجه</h2>
<p>كتابه «الزيج» أهمّ أعماله، وهو في سبعة وخمسين بابًا.<sup>٣</sup> واستعمل فيه حساب المثلثات بدل الطرق الهندسية التي اتّبعها بطليموس، وكان ذلك تقدّمًا مهمًا.<sup>٣</sup></p>
<h2>ميل الشمس</h2>
<p>قاس البتّاني <b>الميل الكلّي</b>، وهو الزاوية بين دائرة معدّل النهار ودائرة البروج التي تسير فيها الشمس، فوجده <b>٢٣ درجة و٣٥ دقيقة</b>. والقيمة الحقيقية في سنة ٨٨٠م كانت ٢٣ درجة و٣٥ دقيقة و٦ ثوانٍ، أي أن الفرق ست ثوانٍ قوسية فقط.<sup>٤</sup></p>
<p>ومن هذه القيمة يُحسب <b>ميل الشمس</b> في كل يوم، أي بُعدها شمالًا أو جنوبًا، وعليه يقوم حساب طول النهار وأوقات الصلاة.</p>
<figure>{big}<figcaption>جدول ميل الشمس على طريقة جداول الزيج: «البُعد» موضع الشمس على دائرة البروج بالدرجات من نقطة الاعتدال، وأمامه ميلها بالدرجات والدقائق.</figcaption></figure>
<p class="note">ملاحظة أمانة: أرقام هذا الجدول حسبناها نحن بقيمة البتّاني للميل الكلّي (٢٣ درجة و٣٥ دقيقة)، وليست منقولة من مخطوطة زيجه. وكانت الزيجات القديمة تكتب الأرقام بحروف الجُمَّل.</p>
''', src('bea', 'wbat', 'stand', 'beapdf'))

    out['ibn-al-shatir'] = page('ibn-al-shatir', 'ابن الشاطر', 'ابن الشاطر، رئيس المؤذنين والموقّت في الجامع الأموي بدمشق، صاحب «الزيج الجديد» ومزولة المئذنة.', f'''
<h1>ابن الشاطر</h1>
<p class="lead"><b>علاء الدين أبو الحسن علي بن إبراهيم</b>، المعروف بابن الشاطر، فلكيّ دمشقي وُلد نحو سنة ١٣٠٤م وتوفي نحو سنة ١٣٧٥م.<sup>١</sup></p>
<h2>موقّت الجامع الأموي</h2>
<p>كان رئيس المؤذنين والموقّت في الجامع الأموي بدمشق سنين طويلة.<sup>٢</sup> ومن عمله ضبط أوقات الصلوات الخمس، وبداية شهر رمضان ونهايته.<sup>١</sup></p>
<h2>المزولة</h2>
<p>صنع مزولة (ساعة شمسية) لمئذنة الجامع الأموي سنة ١٣٧١ أو ١٣٧٢م.<sup>١</sup></p>
<figure>{sundial()}<figcaption>رسم توضيحي لمزولة أفقية، وليس صورة مزولة ابن الشاطر نفسها.</figcaption></figure>
<h2>الزيج الجديد</h2>
<p>له «الزيج الجديد» في جداول الفلك والتوقيت،<sup>٣</sup> وكتاب «نهاية السُّول في تصحيح الأصول» الذي وضع فيه نماذج جديدة لحركة القمر والكواكب. وقد جاءت نماذجه للقمر ولعطارد مطابقة لنماذج كوبرنيكوس بعده بنحو قرن، ولا يُعرف يقينًا هل اطّلع عليها كوبرنيكوس.<sup>١</sup></p>
''', src('wshat', 'ismi', 'deblock'))

    out['hisab'] = page('hisab', 'من الزيج إلى جوالك', 'كل صلاة مربوطة بموضع الشمس: الفجر والظهر والعصر والمغرب والعشاء، وكيف يحسبها تطبيق الزيج اليوم.', f'''
<h1>من الزيج إلى جوالك</h1>
<p class="lead">كل وقت من أوقات الصلاة مربوط بموضع الشمس في السماء. فمن عرف موضع الشمس في يومه ومكانه، عرف مواقيته.</p>
<figure>{prayer_path()}<figcaption>مسار الشمس في يومها من الشرق (يمين الرسم) إلى الغرب، وعليه أوقات الصلاة. الجزء تحت الأفق للفجر والعشاء.</figcaption></figure>
<h2>كل صلاة وموضع الشمس</h2>
<ul>
<li><b>الفجر:</b> حين تكون الشمس تحت الأفق الشرقي بزاوية معيّنة، فيظهر الضوء الأبيض المعترض في الأفق.</li>
<li><b>الشروق:</b> حين يطلع طرف الشمس الأعلى من الأفق، وينتهي به وقت الفجر.</li>
<li><b>الظهر:</b> بعد زوال الشمس عن أعلى نقطة لها في السماء.</li>
<li><b>العصر:</b> حين يصير ظلّ الشيء مثله زائدًا على ظلّه وقت الزوال، وعند الحنفية مثليه.</li>
<li><b>المغرب:</b> عند غروب الشمس.</li>
<li><b>العشاء:</b> عند مغيب الشفق، ويُحسب بزاوية الشمس تحت الأفق الغربي، أو بمدة ثابتة بعد المغرب في بعض البلدان.</li>
</ul>
<h2>ما الذي تغيّر؟</h2>
<p>كان الفلكيّ يحسب الجداول بيده لمدينة واحدة، ويحتاج الموقّت إلى الأسطرلاب أو المزولة ليتأكد من دخول الوقت. أما تطبيق الزيج فيحسب موضع الشمس بمعادلات فلكية لأي مكان وأي يوم، على جوالك، ويعمل دون إنترنت.</p>
<div class="box key">داخل المملكة العربية السعودية يأخذ الزيج المواقيت من جدول تقويم أم القرى الرسمي نفسه لأقرب مدينة إليك، وخارج المملكة يحسبها بطريقة البلد الرسمية.<sup>١</sup></div>
''', src('about'))

    for p, html in out.items():
        d = os.path.join(ROOT, 'zij', p) if p else os.path.join(ROOT, 'zij')
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(html)
        print('wrote', os.path.relpath(os.path.join(d, 'index.html'), ROOT))


if __name__ == '__main__':
    build()
