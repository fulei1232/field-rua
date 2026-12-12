"""Regenerate matched summaries from episodes.csv, sensitivity.csv and replay checks."""
import csv,sys,json,hashlib,collections
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
E=HERE/'experiments'
TASKS=['Lift','Stack','Door','PickPlaceCan','PickPlaceBread','NutAssemblySquare','NutAssemblyRound','TwoArmLift','TwoArmHandover']
FAMILIES=[[0],[1],[2],[3,4],[5,6],[7],[8]]
LABELS=['Lift','Stack','Door','Can','Bread','Square nut','Round nut','Pot lift','Handover']
CONDS=['tape','clean','stale','sparse','repair','oracle']
DOSES=['xy1','xy3','xy10','xy30']
def write_csv(path,lines):
    with open(path,'w',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=list(lines[0]))
        w.writeheader()
        w.writerows(lines)
def load_csv(path):
    with open(path) as f: return list(csv.DictReader(f))
def export(record,path):
    rows=[]
    for p in sorted(Path(record).glob('*.json')):
        data=json.loads(p.read_text())
        for r in data['results']:
            if 'sparse_inliers' in data:
                r.update(inliers=data['sparse_inliers'],calibration_s=data['calibration_s'])
            else: r['azimuth']=data['angle']
            rows.append(r)
    write_csv(path,rows)
def collect():
    core=load_csv(E/'episodes.csv')
    extra=load_csv(E/'sensitivity.csv')
    assert len(core)==5400 and len(extra)==900
    expected={(t,s,c) for t in TASKS for s in range(1000,1100) for c in CONDS}
    expected|={(t,s,c) for t in TASKS for s in range(1000,1025) for c in DOSES}
    lookup={(x['task'],int(x['seed']),x['condition']):x for x in core+extra}
    assert set(lookup)==expected
    distinct={}
    for t in TASKS:
        hashes=set()
        policy=hashlib.sha256((HERE/'policies'/(t+'.py')).read_bytes()).hexdigest()[:16]
        for seed in range(1000,1100):
            ids=[lookup[t,seed,c] for c in CONDS+(DOSES if seed<1025 else [])]
            assert {x['policy'] for x in ids}=={policy}
            assert len({x['reset_hash'] for x in ids})==1
            assert all(0<=int(x['steps'])<=600 and int(x['calls'])<=24 for x in ids)
            hashes.add(ids[0]['reset_hash'])
        distinct[t]=len(hashes)
    def panel(c,key='hold',n=100):
        return np.array([[float(lookup[t,s,c][key]) for s in range(1000,1000+n)] for t in TASKS])
    a={c:panel(c) for c in CONDS}
    boot=np.random.default_rng(839).integers(0,100,(20000,100))
    def fam(x):return float(np.mean([x[f].mean() for f in FAMILIES]))
    def stat(x):
        lo,hi=np.quantile(x.mean(0)[boot].mean(1),[.025,.975])
        return dict(estimate=float(x.mean()),low=float(lo),high=float(hi),families=fam(x))
    summary={'unique_initial_qpos':distinct,'by_condition':{},'contrast':{},'curve':{},'per_task':{},
             'failure_exceptions':dict(collections.Counter(r['error'] for r in core+extra if r['error']))}
    for c in CONDS:
        x=a[c]
        summary['by_condition'][c]=dict(**stat(x),held=int(x.sum()),final=int(panel(c,'final').sum()),
            ever=int(panel(c,'ever').sum()),median_ticks=float(np.median(panel(c,'steps'))),
            mean_images=float(panel(c,'images').mean()),zero_steps=int((panel(c,'steps')==0).sum()),
            median_calls=float(np.median(panel(c,'calls'))),exceptions=sum(1 for r in core if r['condition']==c and r['error']),
            error_mm=np.quantile(panel(c,'rmse_mm'),[.05,.5,.95]).tolist())
    for l,r in [('repair','stale'),('sparse','stale'),('repair','sparse'),('repair','oracle'),('oracle','clean'),('clean','tape')]:
        delta=a[l]-a[r]
        summary['contrast'][l+'-'+r]=dict(**stat(delta),wins=int((delta>0).sum()),losses=int((delta<0).sum()),
                  both=int((a[l]*a[r]).sum()),neither=int(((1-a[l])*(1-a[r])).sum()))
    for i,t in enumerate(TASKS):
        summary['per_task'][t]={c:int(x[i].sum()) for c,x in a.items()}
    for c in ['oracle']+DOSES:
        x=panel(c,n=25)
        summary['curve'][c]={'held':int(x.sum()),'by_task':x.sum(1).astype(int).tolist()}
    s=summary['by_condition']
    summary['calibration_seconds']=np.quantile(panel('repair','calibration_s'),[.05,.5,.95]).tolist()
    summary['recovered_fraction']=(s['repair']['held']-s['stale']['held'])/(s['oracle']['held']-s['stale']['held'])
    (E/'summary.json').write_text(json.dumps(summary,indent=2))
    print('Held in last 10 frames',[(c,s[c]['held']) for c in CONDS])
    print('Repair vs stale',summary['contrast']['repair-stale'])
def live():
    rows=[]
    for task in TASKS+[name+str(i) for name in ['object','spatial','goal'] for i in range(10)]:
        file=E/'checks'/(task+'.json')
        x=json.loads(file.read_text())
        x.pop('contacts',None)
        assert x['action_error']<1e-7 and x['qpos_error']<1e-7 and x['score_match']
        rows.append(x)
    write_csv(E/'live.csv',rows)
    print('Online',sum(i['hold'] for i in rows),len(rows))
if __name__=='__main__':
    if len(sys.argv)==3:
        export(sys.argv[1],E/'episodes.csv')
        export(sys.argv[2],E/'sensitivity.csv')
    collect()
    live()
