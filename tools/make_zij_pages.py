#!/usr/bin/env python3
"""Builds the «ما الزِّيج؟» pages: /zij/ and its four sub-pages.

Usage: python3 tools/make_zij_pages.py
The drawings are drawn here or kept in tools/zij_art (no image is taken from another site).
"""
import math, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(ROOT, 'tools', 'zij_art')
AR = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')
EN = False   # set by build(): the same pages are written in Arabic (/zij/) and in English (/en/zij/)


def L(ar, en):
    return en if EN else ar


def LA(svg):
    """the drawings kept in zij_art carry Arabic labels: the English pages get them in English, with Western digits"""
    if not EN:
        return svg
    for a, e in [('الشروق', 'Sunrise'), ('الظهر', 'Dhuhr'), ('العصر', 'Asr'), ('المغرب', 'Maghrib'), ('زيج البتّاني', 'Zij of al-Battānī'),
                 ('ميل الشمس', 'Declination of the Sun'), ('البُعد', 'Longitude'), ('درجة', 'Deg.'), ('دقيقة', 'Min.')]:
        svg = svg.replace('>' + a + '<', '>' + e + '<')
    if 'Declination of the Sun' in svg:   # the table's columns read left to right in English: longitude first
        svg = svg.replace('x="121"', 'x="@@"').replace('x="29"', 'x="121"').replace('x="@@"', 'x="29"')
    return re.sub(r'>([٠-٩]+)<', lambda m: '>' + m.group(1).translate(str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')) + '<', svg)


def art(name):
    return open(os.path.join(ART, name), encoding='utf-8').read()


def sized(svg, css):
    svg = re.sub(r'^<svg([^>]*?) (width="[\d.]+" height="[\d.]+"|style="[^"]*")', r'<svg\1', svg)
    return svg.replace('<svg', f'<svg role="img" style="{css}"', 1)


GOLD, LITE, DIM, INK = '#d6b46a', '#f6e6b0', '#d8ccae', '#0a0d1a'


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
    o.append(T(cx+58, cy-10, f'{L(str(alt).translate(AR), str(alt))}°', 18, '#ffb3a6'))
    o.append(T(180, cy+R+32, L('العضادة نحو الشمس، والارتفاع على الحافة', 'The alidade to the sun; the altitude on the rim'), 16, LITE))
    o.append(T(58, 36, L('الحلقة', 'Ring'), 15, DIM))
    o.append(f'<line x1="80" y1="30" x2="{cx-8}" y2="{cy-R-30}" stroke="{DIM}" stroke-width=".8"/>')
    o.append(T(sx, sy+44, L('الشمس', 'Sun'), 16, LITE))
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
    o.append(T(180, 222, L('ظلّ الشاخص يدلّ على الوقت', 'The gnomon’s shadow shows the time'), 16, LITE))
    o.append(T(88, 104, L('الشاخص', 'Gnomon'), 16, LITE))
    o.append(f'<line x1="108" y1="108" x2="{fx-20}" y2="{fy-30}" stroke="{DIM}" stroke-width=".8"/>')
    o.append(T(280, 150, L('الظل', 'Shadow'), 16, LITE))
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
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{LITE}"/>' + T(x+dx, y+dy, name, 17) + (T(x+dx, y+dy+17, sub, 13.5, DIM) if sub else '')

    fx, fy = under(-0.3)
    o.append(dot(fx, fy, L('الفجر', 'Fajr'), L('الشمس تحت الأفق', 'sun below horizon'), L(-34, -44), 4))
    o.append(dot(*P(0), L('الشروق', 'Sunrise'), '', L(-30, -34), -6))
    x, y = P(math.pi/2); o.append(sun(x, y, 11)); o.append(T(x, y-30, L('الظهر', 'Dhuhr'), 17) + T(x, y+40, L('بعد الزوال', 'after noon'), 13.5, DIM))
    o.append(dot(*P(math.pi*0.74), L('العصر', 'Asr'), L('بطول الظل', 'by the shadow'), L(-36, 44), L(0, 2)))
    o.append(dot(*P(math.pi), L('المغرب', 'Maghrib'), '', L(30, 36), -6))
    ix, iy = under(math.pi + 0.3)
    o.append(dot(ix, iy, L('العشاء', 'Isha'), L('مغيب الشفق', 'twilight gone'), L(34, 44), 4))
    return frame(W, H, ''.join(o))


CSS = '''@font-face{font-family:Amiri;src:url(/fonts/Amiri-Regular.woff) format("woff");font-weight:400;font-display:swap}
@font-face{font-family:Amiri;src:url(/fonts/Amiri-Bold.woff) format("woff");font-weight:700;font-display:swap}
@font-face{font-family:AmiriR;src:url(/fonts/Amiri-Regular.woff) format("woff");font-display:swap}
@font-face{font-family:AmiriB;src:url(/fonts/Amiri-Bold.woff) format("woff");font-display:swap}
@font-face{font-family:P;src:url(/fonts/Amiri-Bold.woff) format("woff");font-display:swap}
@font-face{font-family:'EB Garamond';src:url(/fonts/EBGaramond.woff) format("woff");font-weight:400 800;font-display:swap}
:root{--bg:#0a0c12;--card:#11141d;--brass:#d4af68;--brass-l:#f0dfa8;--text:#f1eadb;--dim:#d2c8b0;--line:rgba(201,163,93,.28)}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--text);font:20px/1.95 Amiri,"Noto Naskh Arabic",serif}
.wrap{max-width:720px;margin:0 auto;padding:22px 16px calc(40px + env(safe-area-inset-bottom,0px))}
header{text-align:center;padding:10px 0 16px;border-bottom:1px solid var(--line);margin-bottom:18px}
header img{width:64px;height:64px;border-radius:16px}
header .name{font-size:26px;font-weight:700;color:var(--brass-l);margin:4px 0 0}
nav{display:flex;flex-wrap:wrap;justify-content:center;gap:8px;margin:12px 0 0}
nav a{color:var(--brass-l);text-decoration:none;border:1px solid var(--line);border-radius:20px;padding:5px 14px;font-size:17px;font-weight:700}
nav a[aria-current]{background:#2a2416;border-color:var(--brass)}
.crumb{font-size:17px;margin:0 0 6px}.crumb a{text-decoration:none}
h1{font-size:30px;color:var(--brass-l);margin:6px 0 6px;line-height:1.5}
h2{font-size:22px;color:var(--brass);margin:28px 0 6px}
p,li{color:var(--text)}
ul{padding-inline-start:22px;margin:6px 0}li{margin:4px 0}
.lead{font-size:22px}
.box{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:14px 16px;margin:14px 0}
.box.key{border-color:var(--brass)}
figure{margin:18px 0}figure svg{display:block;width:100%;height:auto}
figcaption{font-size:17px;color:var(--dim);text-align:center;margin-top:6px;line-height:1.7}
:lang(en) body,html[lang=en] body{font-family:'EB Garamond',Amiri,serif}
html[lang=en] svg text{font-family:'EB Garamond',serif}
.pair{display:flex;gap:14px;justify-content:center;align-items:flex-end}
.pair div{flex:1;text-align:center;font-size:17px;font-weight:700;color:var(--brass-l)}
.cards{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:12px 0}
.cards a{display:block;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px;text-decoration:none;color:var(--text);font-size:17px;line-height:1.65}
.cards a b{display:block;color:var(--brass-l);font-size:21px}
a{color:var(--brass-l)}
.note{font-size:17px;color:var(--dim)}
.warn{border-color:#e0533d80}
.src{font-size:16px;color:var(--dim);border-top:1px solid var(--line);margin-top:30px;padding-top:10px}
.src ol{padding-inline-start:20px}.src li{color:var(--dim);margin:3px 0;line-height:1.6}
.src a{word-break:break-word}
.next{display:flex;justify-content:space-between;gap:10px;margin-top:26px;font-size:18px;font-weight:700}
footer{text-align:center;color:var(--dim);font-size:16px;border-top:1px solid var(--line);margin-top:24px;padding-top:14px}
'''

PAGES = [  # path, short title, card blurb
    ('asturlab', 'الأسطرلاب', 'آلة الرصد: كيف يقيس ارتفاع الشمس ويُعرف به الوقت'),
    ('battani', 'زيج البتّاني', 'فلكيّ الرقّة الذي قاس ميل الشمس بدقة نادرة'),
    ('ibn-al-shatir', 'ابن الشاطر', 'موقّت الجامع الأموي بدمشق وصاحب «الزيج الجديد»'),
    ('hisab', 'من الزيج إلى جوالك', 'كيف تُحسب المواقيت من موضع الشمس اليوم'),
]

PAGES_EN = [
    ('asturlab', 'The astrolabe', 'The observing instrument: how it measures the sun’s altitude and tells the time'),
    ('battani', 'The Zij of al-Battānī', 'The astronomer of Raqqa who measured the sun’s declination with rare accuracy'),
    ('ibn-al-shatir', 'Ibn al-Shāṭir', 'Timekeeper of the Umayyad Mosque in Damascus and author of «The New Zij»'),
    ('hisab', 'From the zij to your phone', 'How the prayer times come from the sun’s position today'),
]


def page(path, title, desc, body, sources, crumb=True):
    base = '/en/zij/' if EN else '/zij/'
    other = ('/zij/' if EN else '/en/zij/') + (path + '/' if path else '')
    here = base + (path + '/' if path else '')
    PG = PAGES_EN if EN else PAGES
    idx = [q[0] for q in PG]
    home = L('ما الزِّيج؟', 'What is a zij?')
    nxt = ''
    if path:
        i = idx.index(path)
        if EN:
            prev = (f'<a href="{base}">← {home}</a>' if i == 0 else f'<a href="{base}{PG[i-1][0]}/">← {PG[i-1][1]}</a>')
            after = (f'<a href="{base}{PG[i+1][0]}/">{PG[i+1][1]} →</a>' if i+1 < len(PG) else '<a href="/">Open Al-Zij →</a>')
        else:
            prev = (f'<a href="{base}">→ {home}</a>' if i == 0 else f'<a href="{base}{PG[i-1][0]}/">→ {PG[i-1][1]}</a>')
            after = (f'<a href="{base}{PG[i+1][0]}/">{PG[i+1][1]} ←</a>' if i+1 < len(PG) else '<a href="/">افتح الزيج ←</a>')
        nxt = f'<div class="next">{prev}{after}</div>'
    src = ''.join(f'<li><a href="{u}" rel="noopener">{t}</a></li>' for t, u in sources)
    cr = f'<div class="crumb"><a href="{base}">{home}</a> › ' + title + '</div>' if path else ''
    sw = f'<a href="{other}" lang="{"ar" if EN else "en"}" hreflang="{"ar" if EN else "en"}">{"العربية" if EN else "English"}</a>'
    return f'''<!doctype html>
<html lang="{L('ar', 'en')}" dir="{L('rtl', 'ltr')}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{title} — {home} | {L('الزيج', 'Al-Zij')}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="https://alzijapp.com{here}">
<link rel="alternate" hreflang="ar" href="https://alzijapp.com/zij/{path + '/' if path else ''}">
<link rel="alternate" hreflang="en" href="https://alzijapp.com/en/zij/{path + '/' if path else ''}">
<meta name="theme-color" content="#0a0c12">
<link rel="icon" href="/icons/favicon-32.png">
<link rel="apple-touch-icon" href="/icons/apple-touch-icon.png">
<style>
{CSS}</style>
</head>
<body>
<div class="wrap">
<header>
  <a href="/"><img src="/icons/icon-192.png" alt="{L('شعار الزيج', 'Al-Zij logo')}"></a>
  <div class="name">{L('الزيج', 'Al-Zij')}</div>
  <nav><a href="/">{L('افتح الزيج', 'Open Al-Zij')}</a><a href="{base}"{' aria-current="page"' if not path else ''}>{home}</a><a href="/about/">{L('عن الزيج', 'About')}</a>{'' if EN else '<a href="/mawaqit/">مواقيت المدن</a>'}{sw}</nav>
</header>
{cr}
{body}
{nxt}
<div class="src"><b>{L('المصادر', 'Sources')}</b><ol>{src}</ol></div>
<footer>{L('الزيج — Al-Zij · مجاني', 'Al-Zij · free')} · <a href="https://alzijapp.com">alzijapp.com</a></footer>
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
    scene = sized(LA(art('sceneE.svg')), 'width:100%;height:auto;display:block')
    table = sized(LA(art('battani.svg')), 'width:150px;height:auto')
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

    big = sized(LA(art('battani.svg')), 'width:min(320px,100%);height:auto;display:block;margin:0 auto')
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



S_EN = dict(S, beapdf=('St Andrews — the same article (PDF)', 'https://mathshistory.st-andrews.ac.uk/BEA/al_battani_bea.pdf'),
            kennedy=('Kennedy, A Survey of Islamic Astronomical Tables (1956) — publisher’s summary', S['kennedy'][1]),
            vandalen=('van Dalen, Islamic Astronomical Tables — contents of the zijes (prayer-time and qibla tables)', S['vandalen'][1]),
            about=('About Al-Zij — questions and answers', 'https://alzijapp.com/about/'))


def src_en(*k):
    return [S_EN[x] for x in k]


def build_en():
    global EN
    EN = True
    try:
        scene = sized(LA(art('sceneE.svg')), 'width:100%;height:auto;display:block')
        table = sized(LA(art('battani.svg')), 'width:150px;height:auto')
        astro = sized(art('astro.svg'), 'width:150px;height:auto')
        cards = ''.join(f'<a href="/en/zij/{p}/"><b>{t}</b>{b}</a>' for p, t, b in PAGES_EN)
        out = {}
        out[''] = page('', 'What does «Al-Zij» mean?', 'A zij is a book of astronomical tables for finding the time and the positions of the Sun and Moon; the Al-Zij app takes its name from it: the astrolabe, the Zij of al-Battānī, Ibn al-Shāṭir, and how prayer times are computed.', f'''
<h1>What does «Al-Zij» mean?</h1>
<p class="lead">A <b>zij</b> (Arabic <span lang="ar">زِيج</span>, pronounced <i>zeej</i>) is a book of astronomy: numerical tables with instructions for using them, from which the time is found and the positions of the Sun, the Moon and the planets are computed.<sup>1</sup></p>
<figure>{scene}<figcaption>The astronomer observes the sun with the astrolabe; the dotted line is the sun’s path through the day, with the prayer times on it.</figcaption></figure>
<h2>Observe, then record</h2>
<p>The astronomer observed the sky with instruments such as the astrolabe, then recorded what he saw and computed the tables from it. The astrolabe is for observing; the zij is for computing.</p>
<div class="pair"><div>{astro}<br>The astrolabe · observing</div><div>{table}<br>A table from a zij · computing</div></div>
<h2>What is in a zij?</h2>
<ul>
<li>Calendars, and converting dates from one calendar to another.</li>
<li>Trigonometric tables, on which all the computing rests.</li>
<li>The positions of the Sun, the Moon and the planets, and eclipses.</li>
<li>And in many of them, tables of prayer times and tables for finding the qibla direction.<sup>2</sup></li>
</ul>
<p>More than two hundred zijes written by Muslim astronomers between the eighth and the fifteenth centuries are known.<sup>3</sup></p>
<h2>Read more</h2>
<div class="cards">{cards}</div>
<h2>Why is the app called «Al-Zij»?</h2>
<div class="box key">Because it does the work of a zij: it computes the position of the Sun and the Moon for your place and your day, and from it the prayer times, the qibla direction and the Hijri calendar. The difference is that a computation once written out in a volume now runs on your phone, with no internet.</div>
''', src_en('kennedy', 'vandalen', 'wzij'))

        out['asturlab'] = page('asturlab', 'The astrolabe', 'The astrolabe is an astronomical instrument for measuring the altitude of the Sun and the stars and finding the time; mosque timekeepers used it to check the prayer times.', f'''
<h1>The astrolabe</h1>
<p class="lead">The astrolabe is an astronomical instrument made of plates and rotating rules. It measures the altitude of the Sun or a star above the horizon, and from that altitude the time is found, by day or by night.<sup>1</sup></p>
<figure>{astrolabe_use()}<figcaption>Illustration: the astrolabe hangs from its ring, the alidade is turned towards the sun, and the red angle is the sun’s altitude above the horizon.</figcaption></figure>
<h2>How is the sun’s altitude measured?</h2>
<ul>
<li>The astrolabe is hung from its ring, so it hangs straight down.</li>
<li>The <b>alidade</b>, the sighting rule on its back, is turned until the sunlight passes through both of its holes, or the star is seen through them.</li>
<li>The altitude is read in degrees on the scale engraved on its rim.<sup>2</sup></li>
</ul>
<div class="box warn">Warning: never look at the sun directly, with the eye or through any instrument. The right way is to follow the alidade’s shadow or the spot of light.</div>
<h2>From altitude to time</h2>
<p>On the front of the astrolabe is a plate engraved for the latitude of the town, and over it a rotating openwork plate called the <b>rete</b> (Arabic <i>al-ʿankabūt</i>, «the spider»), which stands for the sky. The observer turns the rete until the sun’s place matches the altitude he measured, then reads the time on the rim.<sup>3</sup></p>
<h2>The astrolabe and prayer</h2>
<p>Many Islamic astrolabes carry lines for the prayer times. The <b>muwaqqit</b>, the astronomer who served the mosque, computed the times from the tables and then checked with the instrument that the time had truly come; astrolabes and sundials were the instruments most used for this.<sup>4</sup></p>
''', src_en('cab', 'ox', 'acad', 'cam'))

        big = sized(LA(art('battani.svg')), 'width:min(320px,100%);height:auto;display:block;margin:0 auto')
        out['battani'] = page('battani', 'The Zij of al-Battānī', 'Muḥammad ibn Jābir al-Battānī, the astronomer of Raqqa, and his zij, in which he measured the obliquity of the ecliptic as 23° 35′ with rare accuracy.', f'''
<h1>The Zij of al-Battānī</h1>
<p class="lead"><b>Abū ʿAbdallāh Muḥammad ibn Jābir ibn Sinān al-Battānī</b>, one of the greatest astronomers of Islamic civilisation, known in Europe as <i>Albategnius</i>.<sup>1</sup></p>
<h2>His life</h2>
<ul>
<li>Born in Ḥarrān before 858 CE.<sup>1</sup></li>
<li>He observed in Raqqa, in northern Syria, for about forty years, and built a private observatory there at his own expense, where he observed between 877 and 918 CE.<sup>1</sup></li>
<li>He died in 929 CE at Qaṣr al-Jiṣṣ near Samarra, on his way back from Baghdad.<sup>2</sup></li>
</ul>
<h2>His zij</h2>
<p>His book, «the Zij», is his most important work, in fifty-seven chapters.<sup>3</sup> In it he used trigonometry instead of the geometrical methods followed by Ptolemy, an important step forward.<sup>3</sup></p>
<h2>The declination of the Sun</h2>
<p>Al-Battānī measured the <b>obliquity of the ecliptic</b>, the angle between the celestial equator and the ecliptic along which the sun moves, and found it to be <b>23 degrees 35 minutes</b>. The true value in 880 CE was 23 degrees 35 minutes 6 seconds: a difference of only six seconds of arc.<sup>4</sup></p>
<p>From this value the sun’s <b>declination</b> on any day is computed, that is, how far north or south it is, and on it rest the length of the day and the prayer times.</p>
<figure>{big}<figcaption>A table of the sun’s declination in the manner of the zij tables: «Longitude» is the sun’s place on the ecliptic in degrees from the equinox, and beside it its declination in degrees and minutes.</figcaption></figure>
<p class="note">A note in honesty: we computed the numbers in this table ourselves from al-Battānī’s value of the obliquity (23 degrees 35 minutes); they are not copied from the manuscript of his zij. The old zijes wrote their numbers in letters (the <i>abjad</i> numerals).</p>
''', src_en('bea', 'wbat', 'stand', 'beapdf'))

        out['ibn-al-shatir'] = page('ibn-al-shatir', 'Ibn al-Shāṭir', 'Ibn al-Shāṭir, chief muezzin and timekeeper of the Umayyad Mosque in Damascus, author of «The New Zij» and maker of the minaret’s sundial.', f'''
<h1>Ibn al-Shāṭir</h1>
<p class="lead"><b>ʿAlāʾ al-Dīn Abū al-Ḥasan ʿAlī ibn Ibrāhīm</b>, known as Ibn al-Shāṭir, an astronomer of Damascus, born about 1304 CE and died about 1375 CE.<sup>1</sup></p>
<h2>Timekeeper of the Umayyad Mosque</h2>
<p>For many years he was chief muezzin and timekeeper (<i>muwaqqit</i>) of the Umayyad Mosque in Damascus.<sup>2</sup> His work included fixing the times of the five daily prayers, and the beginning and end of the month of Ramadan.<sup>1</sup></p>
<h2>The sundial</h2>
<p>He made a sundial for the minaret of the Umayyad Mosque in 1371 or 1372 CE.<sup>1</sup></p>
<figure>{sundial()}<figcaption>Illustration of a horizontal sundial; it is not a picture of Ibn al-Shāṭir’s own sundial.</figcaption></figure>
<h2>The New Zij</h2>
<p>He wrote «The New Zij» (<i>al-Zīj al-jadīd</i>), tables for astronomy and timekeeping,<sup>3</sup> and «The Final Inquiry concerning the Rectification of Planetary Theory» (<i>Nihāyat al-sūl fī taṣḥīḥ al-uṣūl</i>), in which he set out new models for the motion of the Moon and the planets. His models for the Moon and for Mercury are the same as those of Copernicus, who came about a century later; whether Copernicus knew of them is not known for certain.<sup>1</sup></p>
''', src_en('wshat', 'ismi', 'deblock'))

        out['hisab'] = page('hisab', 'From the zij to your phone', 'Every prayer is tied to the position of the Sun: Fajr, Dhuhr, Asr, Maghrib and Isha, and how the Al-Zij app computes them today.', f'''
<h1>From the zij to your phone</h1>
<p class="lead">Each prayer time is tied to the position of the sun in the sky. Whoever knows where the sun is on his day and in his place knows his prayer times.</p>
<figure>{prayer_path()}<figcaption>The sun’s path through the day from the east (right of the drawing) to the west, with the prayer times on it. The part below the horizon is for Fajr and Isha.</figcaption></figure>
<h2>Each prayer and the sun</h2>
<ul>
<li><b>Fajr:</b> when the sun is a set angle below the eastern horizon, and the white light spreads across the horizon.</li>
<li><b>Sunrise:</b> when the sun’s upper edge rises above the horizon; the time of Fajr ends with it.</li>
<li><b>Dhuhr:</b> after the sun passes its highest point in the sky.</li>
<li><b>Asr:</b> when an object’s shadow equals its length plus its shadow at noon (twice its length in the Ḥanafī school).</li>
<li><b>Maghrib:</b> at sunset.</li>
<li><b>Isha:</b> when the twilight is gone; computed from the sun’s angle below the western horizon, or as a fixed time after Maghrib in some countries.</li>
</ul>
<h2>What has changed?</h2>
<p>The astronomer computed the tables by hand for a single town, and the timekeeper needed an astrolabe or a sundial to be sure the time had come. The Al-Zij app computes the sun’s position with astronomical equations for any place and any day, on your phone, with no internet.</p>
<div class="box key">In Saudi Arabia, Al-Zij takes the times from the official Umm al-Qura calendar table itself, for the nearest city to you; outside the Kingdom it computes them by the country’s official method.<sup>1</sup></div>
''', src_en('about'))
        for p, html in out.items():
            d = os.path.join(ROOT, 'en', 'zij', p) if p else os.path.join(ROOT, 'en', 'zij')
            os.makedirs(d, exist_ok=True)
            open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(html)
            print('wrote', os.path.relpath(os.path.join(d, 'index.html'), ROOT))
    finally:
        EN = False


if __name__ == '__main__':
    build()
    build_en()
