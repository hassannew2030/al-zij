import time, numpy as np
from learn import *
t0=time.time()
ids,lat,lon,names,D=load_years(range(2026,2031))
tot=[]
for y in range(2026,2031):
    S=Sun(D[y]['dates']); p=full_equation(S,lat,lon,D[y]['dates'],D[y]['hmonth']); s=score(p,D[y]['obs']); tot.append((p==D[y]['obs'])); print(y,s)
a=np.concatenate(tot,axis=1); print('all', a.mean()*100, (~a).sum(), time.time()-t0)
