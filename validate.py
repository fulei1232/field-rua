"""Offline result and artifact audit, requires only Python and NumPy."""
from analyze import *
from collections import Counter
import zipfile
def validate():
    for line in (E/'frozen.sha256').read_text().splitlines():
        digest,file=line.split()
        assert hashlib.sha256((HERE/file).read_bytes()).hexdigest()==digest,file
    core=load_csv(E/'episodes.csv')
    aux=load_csv(E/'sensitivity.csv')
    parts=load_csv(E/'components.csv')
    lookup={(r['task'],r['seed'],r['condition']):r for r in core+aux+parts}
    assert len(lookup)==len(core+aux+parts)==6700
    assert {(r['task'],int(r['seed']),r['condition']) for r in parts}=={(t,i,c) for i in range(1000,1100) for t in ['NutAssemblyRound','Door'] for c in ['rot','trans']}
    for row in core+aux+parts:
        clean=lookup[row['task'],row['seed'],'clean']
        assert (clean['reset_hash'],clean['policy'])==(row['reset_hash'],row['policy'])
        assert not row['error'] and int(row['hold'])<=int(row['final'])<=int(row['ever'])
    assert len({(r['x'],r['y'],r['z'],r['qw'],r['qx'],r['qy'],r['qz']) for r in load_csv(E/'door_reset.csv')})==100
    live_rows=load_csv(E/'live.csv')
    blind_rows=load_csv(E/'blind.csv')
    assert len(blind_rows)==18 and len(live_rows)==39
    assert {r['id'] for r in blind_rows}=={f'wave{w}_{i}' for w in range(6) for i in range(3)}
    assert len(set(x['task'] for x in live_rows))==39
    more=load_csv(E/'matched.csv')
    assert len(more)==18 and {v['id'] for v in more}=={v['id'] for v in blind_rows}
    for v in more:
        row=next(y for y in blind_rows if y['id']==v['id'])
        assert all(v[k]==row[k] for k in ('seed','task','condition','rmse_mm'))
        assert v['policy']==lookup[v['task'],'1000','clean']['policy'] and not v['error']
    loaded=0
    for r in live_rows+blind_rows:
        p=HERE/'logs'/r.get('id',r['task'])
        trace=json.loads((p/'trace.json').read_text())
        assert trace['done'] and trace['goal']==r['goal'] and trace['task']==r['task']
        assert r['score_match']=='True' and float(r['action_error'])<1e-7 and float(r['qpos_error'])<1e-7
        with np.load(p/'rollout.npz') as z:
            n=int(r['steps'])
            assert len(z['actions'])==n and len(z['qpos'])==n+1 and len(z['success'])==n
            assert int(r['hold'])==int(z['success'][-10:].all()) and n<=600
        assert len(trace['history'])<=25
        for s in trace['history']:
            for name,h in s['sha256'].items():
                image=p/s['frame']/name
                if image.exists():
                    assert h==hashlib.sha256(image.read_bytes()).hexdigest()
                    loaded+=1
    for t in TASKS:
        match=[x for x in blind_rows if x['task']==t]
        assert {x['condition'] for x in match}=={'stale','repair'}
        sensors=[json.loads((HERE/'logs'/x['id']/'trace.json').read_text())['history'][0]['sha256'] for x in match]
        assert all(sensors[0][p]==sensors[1][p] for p in sensors[0] if p.endswith('.png'))
    print(f"Passed {len(lookup)+len(more)} frozen runs and {len(live_rows)+len(blind_rows)} live episodes. Verified {loaded} unpacked sensor files.")
if __name__=='__main__':validate()
