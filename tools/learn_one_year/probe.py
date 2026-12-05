import json, numpy as np
from learn import *
ids,lat,lon,names,D=load_years([2026,2027])
m=json.load(open('results/y2026.json'))['model']
rule=m['rule']; rule['isha']['minutes_by_hijri_month']={int(k):v for k,v in rule['isha']['minutes_by_hijri_month'].items()}
d=D[2027]; S=Sun(d['dates'])
p=apply_rule(S,lat,lon,rule,d['hmonth']); o=d['obs']
dif=p-o; w=np.argwhere(np.abs(dif)>=2); print('>=2 count',len(w)); 
for c,j,k in w[:8]: print(names[c],d['dates'][j],PR[k],p[c,j,k],o[c,j,k])
# per prayer and delay-day share
lag=ieee_lag(d['dates']); 
for k in range(6): print(PR[k], int((dif[:,:,k]!=0).sum()), 'on delay days', int((dif[:,lag,k]!=0).sum()))
pr={'P':m['periodic']['P'],'phase':m['periodic']['phase'],'W':m['periodic']['W']}
f=periodic_flags(d['dates'],pr); print('periodic flags',f.sum(),'true lag',lag.sum(),'overlap',(f&lag).sum())
