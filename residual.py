"""Exploratory test, specified after inspecting partial core results. Same remounted cameras as oracle."""
from bench import trial,displacement
from pathlib import Path
import numpy as np
import json,sys

def run(task,start,stop,dest):
    root=Path(dest)
    root.mkdir(exist_ok=True,parents=True)
    for seed in range(start,stop):
        p=root/f'{task}-{seed}.json'
        if p.exists(): continue
        try: p.with_suffix('.lock').touch(exist_ok=False)
        except FileExistsError: continue
        T=displacement(seed)
        ang=np.random.default_rng(seed+81350).uniform(0,2*np.pi)
        results=[]
        for mm in [1,3,10,30]:
            M=T.copy()
            M[:2,3]+=.001*mm*np.array([np.cos(ang),np.sin(ang)])
            results.append(trial(task,seed,'xy'+str(mm),T,M))
        p.with_suffix('.tmp').write_text(json.dumps(dict(angle=float(ang),results=results)))
        p.with_suffix('.tmp').replace(p)
        p.with_suffix('.lock').unlink()
        print(task,seed,[r['hold'] for r in results],flush=True)

if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4])
