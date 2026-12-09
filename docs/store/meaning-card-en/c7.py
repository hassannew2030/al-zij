from playwright.sync_api import sync_playwright
import os
from compose import CSS
R=os.environ.get('ZIJ_CARDS_OUT','/tmp/zij-cards')+'/'
items=[('raw-7a-k.png','Clock and Moon'),('raw-7b-list.png','The list'),('raw-7c-horizon.png','Horizon and Sun'),('raw-7d-sentence.png','The sentence')]
css=CSS.split('.f{')[0]+'''.m{position:absolute;width:160px;height:320px;border-radius:22px;border:1.5px solid #a8834a;overflow:hidden;background:#0a0c12}
.m img{width:100%;display:block}.l{position:absolute;width:160px;text-align:center;color:#efd9a0;font-size:17px}
.d{position:absolute;left:181px;top:730px;width:40px;height:1px;background:#a8834a}
.c{position:absolute;left:18px;right:18px;top:752px;text-align:center;color:#efd9a0;font-size:27px;line-height:1.22;font-weight:600}'''
h=''
for k,(f,t) in enumerate(items):
    x=28+(k%2)*186; y=26+(k//2)*352
    h+=f'<div class="m" style="left:{x}px;top:{y}px"><img src="file://{R}{f}"></div><div class="l" style="left:{x}px;top:{y+326}px">{t}</div>'
html=f'<html><head><style>{css}</style></head><body>{h}<div class="d"></div><div class="c">More than one home screen to choose from</div></body></html>'
open('/tmp/c7.html','w').write(html)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--allow-file-access-from-files'])
    pg=b.new_page(viewport={'width':402,'height':874},device_scale_factor=3); pg.goto('file:///tmp/c7.html'); pg.wait_for_timeout(600)
    pg.screenshot(path=R+'7-homes.png'); b.close()
