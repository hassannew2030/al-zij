"""Al-Zij's prayer times for Gulf capitals on given dates, computed by the page's own engine (headless Chrome, fixed clock).
Run from the repo root: python3 tools/gulf_compare.py   — then compare with the reference table in docs/مقارنة-الخليج.md."""
import datetime, http.server, threading, functools, json
from playwright.sync_api import sync_playwright
http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory='.'))
threading.Thread(target=s.serve_forever, daemon=True).start(); PORT = s.server_address[1]
C=[('الكويت',29.3759,47.9774,'Asia/Kuwait','2026-12-08'),('الدوحة',25.2854,51.5310,'Asia/Qatar','2026-11-24'),('أبوظبي',24.4539,54.3773,'Asia/Dubai','2026-12-10'),('مسقط',23.5880,58.3829,'Asia/Muscat','2026-11-24'),('المنامة',26.2235,50.5876,'Asia/Bahrain','2026-12-10')]
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for name,lat,lon,tz,day in C:
        INIT = """try{const L=localStorage;if(!sessionStorage.getItem('s')){sessionStorage.setItem('s','1');L.setItem('zijLang','ar');L.setItem('zijWelcomed','1');L.setItem('zijEntryK','1');
L.setItem('zijLangPicked','1');L.setItem('zijLocAuto','0');L.setItem('zijLastLocation',JSON.stringify({lat:%s,lon:%s}));L.setItem('zijLocationLocked','true');L.setItem('zijLockByUser','1');}}catch(e){}"""%(lat,lon)
        ctx = b.new_context(timezone_id=tz, locale='ar'); ctx.add_init_script(INIT); pg = ctx.new_page()
        pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://127.0.0.1') and 'version.json' not in r.request.url else r.abort())
        pg.clock.install(time=datetime.datetime.fromisoformat(day+'T12:00:00')); pg.goto(f'http://127.0.0.1:{PORT}/index.html'); pg.clock.run_for(6000)
        r=pg.evaluate("""()=>{const d=new Date(),q=observer.realPrayerTimes(d,hijriCal.fromGregorian(d));const f=m=>AstroMath.minToHHMM(m).slice(0,5);
          return {m:observer.activeMethod&&observer.activeMethod(),t:['fajr','sunrise','dhuhr','asr','maghrib','isha'].map(k=>f(q[k]))}}""")
        print(name,day,r['m'],' '.join(r['t'])); ctx.close()
    b.close()
