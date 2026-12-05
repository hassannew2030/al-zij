import time, json, sys, numpy as np
from learn import *
YEARS=range(2026,2031); JY=[2000,2010,2012,2023,2031,2044,2045]
ids,lat,lon,names,D=load_years(YEARS)
ji=names.index('Jeddah')
SUN={y:Sun(D[y]['dates']) for y in YEARS}
JD={y:load_jeddah(y) for y in JY}
SUNJ={y:Sun(JD[y]['dates']) for y in JY}

def learn(train_year, cities=None, days=None, log=print):
    t0=time.time(); d=D[train_year]; S=SUN[train_year]
    c=np.arange(len(ids)) if cities is None else np.array(cities)
    obs=d['obs'][c]; L,O=lat[c],lon[c]
    mask=None
    if days is not None: mask=np.zeros(len(d['dates']),bool); mask[days]=True
    rule=fit_rule(S,L,O,obs,d['hmonth'],mask_days=mask)
    flags=detect_delays(S,L,O,rule,obs,d['hmonth'])
    if mask is not None: flags&=mask
    rule2=fit_rule(S,L,O,obs,d['hmonth'],shift=flags,mask_days=mask)
    # keep a periodic delay rule only if, fitted on the first half of the training days, it predicts the second half
    dd=d['dates']; idx=np.where(mask)[0] if mask is not None else np.arange(len(dd))
    half=idx[:len(idx)//2]; rest=idx[len(idx)//2:]
    per=None; per_ok=False
    if flags[idx].sum()>=3:
        ph=fit_periodic([dd[i] for i in half],flags[half])
        pred=periodic_flags([dd[i] for i in rest],ph)
        a_none=score(apply_rule(S,L,O,rule2,d['hmonth'],shift=np.zeros(len(dd),bool))[:,rest],obs[:,rest])['times']
        sh=np.zeros(len(dd),bool); sh[rest]=pred
        a_per=score(apply_rule(S,L,O,rule2,d['hmonth'],shift=sh)[:,rest],obs[:,rest])['times']
        per_ok=a_per>a_none
        per=fit_periodic([dd[i] for i in idx],flags[idx])
        per.update(holdout_none=round(a_none,3),holdout_periodic=round(a_per,3),kept=bool(per_ok))
    log(f'  learned in {time.time()-t0:.0f}s; delay days seen: {int(flags.sum())}')
    return dict(rule=rule2,delays_seen=[str(dd[i]) for i in np.where(flags)[0]],periodic=per,use_periodic=per_ok)

def gen(model,S,L,O,dates,hm):
    sh=periodic_flags(dates,model['periodic']) if model['use_periodic'] else None
    return apply_rule(S,L,O,model['rule'],hm,shift=sh)

def evaluate(model,exclude=()):
    res={}
    mp=dict(model); mp['use_periodic']=model['periodic'] is not None
    for y in YEARS:
        if y in exclude: continue
        d=D[y]; S=SUN[y]
        res[str(y)]=dict(learned=score(gen(model,S,lat,lon,d['dates'],d['hmonth']),d['obs']),
                         learned_periodic=score(gen(mp,S,lat,lon,d['dates'],d['hmonth']),d['obs']),
                         full=score(full_equation(S,lat,lon,d['dates'],d['hmonth']),d['obs']))
    for y in JY:
        d=JD[y]; S=SUNJ[y]; L,O=lat[[ji]],lon[[ji]]
        res['jeddah-'+str(y)]=dict(learned=score(gen(model,S,L,O,d['dates'],d['hmonth']),d['obs']),
                                   learned_periodic=score(gen(mp,S,L,O,d['dates'],d['hmonth']),d['obs']),
                                   full=score(full_equation(S,L,O,d['dates'],d['hmonth']),d['obs']))
    return res

which=sys.argv[1]
os.makedirs('results',exist_ok=True)
if which=='y2026': m=learn(2026); r=evaluate(m,exclude=(2026,))
elif which=='y2027': m=learn(2027); r=evaluate(m,exclude=(2027,))
elif which=='jan2026': m=learn(2026,days=np.arange(31)); r=evaluate(m)
elif which=='3cities': 
    c=[names.index(n) for n in ['Jeddah','Riyadh','Tabuk']]; m=learn(2026,cities=c); r=evaluate(m,exclude=(2026,))
json.dump(dict(model=m,results=r),open(f'results/{which}.json','w'),ensure_ascii=False,indent=1,default=str)
print(json.dumps(m['rule'],ensure_ascii=False)); print('periodic',m['periodic'],'use',m['use_periodic'])
for k,v in r.items(): print(k,'learned %.3f%% (%d)'%(v['learned']['times'],v['learned']['diff']),'+periodic %.3f%% (%d)'%(v['learned_periodic']['times'],v['learned_periodic']['diff']),'| full %.3f%% (%d)'%(v['full']['times'],v['full']['diff']),'max',v['learned']['max_diff'])
