import os, sys
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..'))
OUT=os.environ.get('ZIJ_CARDS_OUT','/tmp/zij-cards')
from playwright.sync_api import sync_playwright
CSS='''@font-face{font-family:G;src:url(file://'''+ROOT+'''/fonts/EBGaramond.woff)}
body{margin:0;width:402px;height:874px;overflow:hidden;background:radial-gradient(120% 70% at 50% 30%,#1a2034,#06080e 70%);font-family:G,serif}
.f{position:absolute;left:35px;top:35px;width:330px;height:666px;border-radius:40px;border:2px solid #a8834a;box-sizing:border-box;background:#0a0c12;overflow:hidden;box-shadow:0 10px 40px #000a}
.f img{position:absolute;left:7px;top:7px;width:312px;border-radius:32px 32px 0 0}
.d{position:absolute;left:181px;top:730px;width:40px;height:1px;background:#a8834a}
.c{position:absolute;left:18px;right:18px;top:752px;text-align:center;color:#efd9a0;font-size:27px;line-height:1.22;font-weight:600}'''
def card(raw,caption,out,crop_top=0):
    html=f'<html><head><style>{CSS}</style></head><body><div class="f"><img src="file://{raw}" style="top:{7-crop_top}px"></div><div class="d"></div><div class="c">{caption}</div></body></html>'
    open('/tmp/card.html','w').write(html)
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--allow-file-access-from-files'])
        pg=b.new_page(viewport={'width':402,'height':874},device_scale_factor=3); pg.goto('file:///tmp/card.html'); pg.wait_for_timeout(500)
        pg.screenshot(path=out); b.close()
if __name__=='__main__':
    card(os.path.join(OUT,'raw-1-clock.png'),'Prayer times matching the official Umm al-Qura calendar',os.path.join(OUT,'1-clock.png'))
