"""English App Store cards: the app's own screens (main), framed like the Arabic set, 1206×2622."""
import os, sys, json, datetime, http.server, threading, functools
from playwright.sync_api import sync_playwright
http.server.SimpleHTTPRequestHandler.log_message=lambda *a:None
SITE=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..'))   # the repository root
OUT=os.environ.get('ZIJ_CARDS_OUT','/tmp/zij-cards'); os.makedirs(OUT,exist_ok=True)
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8971),functools.partial(http.server.SimpleHTTPRequestHandler,directory=SITE))
threading.Thread(target=srv.serve_forever,daemon=True).start()
LAT,LON=24.7136,46.6753
INIT=f"""try{{const L=localStorage;L.setItem('zijLang','en');L.setItem('zijWelcomed','1');L.setItem('zijEntryK','1');L.setItem('zijLangPicked','1');
L.setItem('zijHomeDesign','off');L.setItem('zijBetaVariant','');L.setItem('zijMzDefault','1');
L.setItem('zijPlace2',JSON.stringify({{key:'{LAT:.3f},{LON:.3f}',lat:{LAT},lon:{LON},city:'Riyadh',hood:'',lang:'en'}}));}}catch(e){{}}"""
def shot(name, setup=None, when='2026-11-26T09:41:00+03:00', w=440, h=908, extra=''):
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path='/usr/bin/google-chrome')
        ctx=b.new_context(viewport={'width':w,'height':h},device_scale_factor=3,timezone_id='Asia/Riyadh',locale='en-US',geolocation={'latitude':LAT,'longitude':LON},permissions=['geolocation'])
        ctx.add_init_script(INIT+extra)
        pg=ctx.new_page(); pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://127.0.0.1') and 'version.json' not in r.request.url else r.abort())
        pg.clock.install(time=datetime.datetime.fromisoformat(when))
        pg.goto('http://127.0.0.1:8971/'); pg.clock.run_for(4000)
        pg.evaluate("()=>{['zWelcome','zToast'].forEach(i=>{const e=document.getElementById(i);if(e)e.remove()});return 0}")
        if setup: setup(pg)
        pg.clock.run_for(1500)
        pg.screenshot(path=os.path.join(OUT,f'raw-{name}.png')); b.close()
if __name__=='__main__':
    shot('1-clock')
