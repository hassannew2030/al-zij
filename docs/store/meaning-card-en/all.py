from shot import shot
import json
AL={'on':True,'v':1,'p':{}}
IQ={'fajr':25,'dhuhr':20,'asr':20,'maghrib':10,'isha':20}
for k in IQ: AL['p'][k]={'pre':{'on':k=='fajr','min':10,'snd':'soft'},'adhan':{'on':True,'snd':'muezzin'},'iqama':{'on':k=='fajr','min':IQ[k],'auto':True,'snd':'bell'}}
ALJ="localStorage.setItem('zijAlerts',%s);"%json.dumps(json.dumps(AL))
def go(tab): return lambda pg:(pg.click(f'button[data-go="{tab}"]'),pg.clock.run_for(1500))
def alerts(pg):
    pg.click('button[data-go="prayer"]'); pg.clock.run_for(1200)
    pg.evaluate("""()=>{const e=document.getElementById('pAlert');let n=e;while(n){if(n.tagName==='DETAILS')n.open=true;n=n.parentElement;}
      const c=document.getElementById('zAlCust');if(c&&c.tagName==='DETAILS')c.open=true;
      const h=[...document.querySelectorAll('summary,div,b')].find(x=>/Customise each prayer/.test(x.textContent)&&x.children.length<3);const r=(h||e).getBoundingClientRect();window.scrollBy(0,r.top-60);window.scrollBy(0,250);return 0}""")
def calendar(pg):
    pg.evaluate("()=>{const b=[...document.querySelectorAll('button,a')].find(x=>/Calendar/.test(x.textContent)&&x.getBoundingClientRect().width>0);if(b)b.click();return 0}")
    pg.clock.run_for(2000)
def qibla(pg):
    pg.click('button[data-go="qibla"]'); pg.clock.run_for(2500)
    pg.evaluate("""()=>{const fire=w=>{try{for(let i=0;i<6;i++){const ev=new w.Event('deviceorientation');ev.alpha=360-244.3;ev.beta=0;ev.gamma=0;ev.absolute=true;ev.webkitCompassHeading=244.3;ev.webkitCompassAccuracy=10;w.dispatchEvent(ev);
        const e2=new w.Event('deviceorientationabsolute');e2.alpha=360-244.3;e2.beta=0;e2.gamma=0;e2.absolute=true;w.dispatchEvent(e2);}}catch(e){}};
      fire(window);document.querySelectorAll('iframe').forEach(f=>{try{fire(f.contentWindow)}catch(e){}});return 0}""")
shot('2-alerts',alerts,extra=ALJ)
shot('3-prayer',go('prayer'),extra=ALJ)
shot('4-qibla',qibla,extra=ALJ)
shot('5-calendar',calendar,extra=ALJ)
shot('6-sky',go('sky'),extra=ALJ)
for nm,ex in [('7a-k',"localStorage.setItem('zijBetaVariant','k');"),('7b-list',"localStorage.setItem('zijBetaVariant','b');"),
              ('7c-horizon',"localStorage.setItem('zijHomeDesign','e');"),('7d-sentence',"localStorage.setItem('zijHomeDesign','f');")]:
    shot(nm,None,extra=ALJ+ex,h=880)
