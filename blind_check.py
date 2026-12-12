"""Blind-pair replay, verification of matching observations and transcript extraction."""
import sys,json,hashlib
from pathlib import Path
import numpy as np
import audit,blind
from analyze import write_csv
from bench import transform
def run(logdir,folder):
    folder=Path(folder)
    folder.mkdir(exist_ok=True,parents=True)
    rows=[]
    seen={}
    for wave in range(6):
        for i in range(3):
            label=f'wave{wave}_{i}'
            p=Path(logdir)/label
            meta=json.loads((p/'assignment.json').read_text())
            task,cond,seed=blind.details(wave,i)
            assert (meta['task'],meta['condition'],meta['seed'])==(task,cond,seed)
            info=json.loads((p/'trace.json').read_text())
            hashes=info['history'][0]['sha256']
            views={k:v for k,v in hashes.items() if k.endswith('.png')}
            if task in seen: assert seen[task]==views
            else: seen[task]=views
            blind.Displaced.M=np.array(meta['estimate'])
            audit.Arena=blind.Displaced
            audit.check(p,folder/label)
            stats=json.loads((folder/label/(task+'.json')).read_text())
            stats.pop('contacts',None)
            assert stats['score_match'] and stats['qpos_error']<1e-7 and stats['action_error']<1e-7
            rows.append(dict(id=label,condition=cond,seed=seed,rmse_mm=meta['rmse_mm'],**stats))
    write_csv(folder.parent/'blind.csv',rows)
if __name__=='__main__':run(*sys.argv[1:])
