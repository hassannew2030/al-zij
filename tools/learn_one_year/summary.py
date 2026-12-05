import json
old=json.load(open('results/old_engine_scores.json'))
def agg(res,keys,col):
    n=sum(res[k][col]['n'] for k in keys); d=sum(res[k][col]['diff'] for k in keys)
    return 100*(1-d/n), d, max(res[k][col]['max_diff'] for k in keys)
def aggold(keys):
    n=sum(old[k]['n'] for k in keys); d=sum(old[k]['diff'] for k in keys); return 100*(1-d/n), d, max(old[k]['max_diff'] for k in keys)
rows=[]
for e,lbl in [('y2026','سنة ٢٠٢٦ كاملة'),('y2027','سنة ٢٠٢٧ كاملة'),('jan2026','يناير ٢٠٢٦ فقط'),('3cities','٣ مدن، سنة ٢٠٢٦')]:
    r=json.load(open(f'results/{e}.json'))['results']
    K=[k for k in r if not k.startswith('jeddah')]; J=[k for k in r if k.startswith('jeddah')]
    row=dict(exp=e,label=lbl,cities_years=K)
    for g,keys in [('all',K),('jeddah',J)]:
        row[g]=dict(learned=agg(r,keys,'learned'),periodic=agg(r,keys,'learned_periodic'),full=agg(r,keys,'full'),old=aggold(keys))
    m=json.load(open(f'results/{e}.json'))['model']; row['kept_periodic']=m['use_periodic']
    rows.append(row)
    print(lbl, K, 'kept periodic:',m['use_periodic'])
    for g in ['all','jeddah']:
        print('  ',g, ' | '.join(f"{c} {row[g][c][0]:.2f}% ({row[g][c][1]}) max{row[g][c][2]}" for c in ['learned','periodic','full','old']))
json.dump(rows,open('results/summary.json','w'),ensure_ascii=False,indent=1)
