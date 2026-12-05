"""Column 3: Al-Zij's old engine (the one used today as fallback and as the daily witness), run inside the real page
with the official table and the sky equation hidden. Needs the main site checked out at /home/claude/al-zij."""
import json, http.server, threading, functools, time, sys
from playwright.sync_api import sync_playwright
job=json.load(open('/tmp/oldjob.json'))
http.server.SimpleHTTPRequestHandler.log_message=lambda *a:None
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8791),functools.partial(http.server.SimpleHTTPRequestHandler,directory='/home/claude/al-zij'))
threading.Thread(target=srv.serve_forever,daemon=True).start()
JS="""(a)=>{const [pts,y0,y1]=a; const L=zijUQ.lookup, U=window.UQSky; zijUQ.lookup=()=>null; window.UQSky=null; const out=[];
 try{ for(const [la,lo] of pts){ observer.set(la,lo,3,'x'); const rows=[];
   for(let y=y0;y<=y1;y++){ for(let t=Date.UTC(y,0,1,9);;t+=864e5){ const d=new Date(t); if(d.getUTCFullYear()!==y)break;
     const h=hijriCal.fromGregorian(d), p=observer.realPrayerTimes(d,h); rows.push([p.fajr,p.sunrise,p.dhuhr,p.asr,p.maghrib,p.isha].map(v=>Math.round(v))); } }
   out.push(rows);} } finally{ zijUQ.lookup=L; window.UQSky=U; } return out; }"""
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome')
    ctx=b.new_context(timezone_id='Asia/Riyadh'); pg=ctx.new_page()
    pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://127.0.0.1') else r.abort())
    pg.goto('http://127.0.0.1:8791/'); pg.wait_for_timeout(3000)
    print('method', pg.evaluate("observer.activeMethod? observer.activeMethod():observer.calcMethod"))
    res={}; t0=time.time()
    for y in job['years']:
        out=[]
        for i in range(0,len(job['cities']),25):
            out+=pg.evaluate(JS,[job['cities'][i:i+25],y,y])
        res[str(y)]=out; print(y,len(out),len(out[0]),round(time.time()-t0)); sys.stdout.flush()
    for y in job['jy']:
        res['jeddah-'+str(y)]=pg.evaluate(JS,[[job['jeddah']],y,y])
    b.close()
json.dump(res,open('results/old_engine.json','w'))
srv.shutdown()
