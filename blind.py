"""Paired live checks. A context controls three consecutive episodes with mixed calibration."""
from pathlib import Path
import sys,json,gc
from bench import Arena,ref,displacement,estimates,shift,error,transform
import server
from arena import CAMS,GOALS
import numpy as np

BLOCKS=[['Lift','NutAssemblySquare','TwoArmHandover'],
        ['Stack','PickPlaceCan','TwoArmLift'],
        ['Door','PickPlaceBread','NutAssemblyRound']]

def details(wave,i):
    task=BLOCKS[wave//2][i]
    condition='repair' if (wave+i+wave//2)%2 else 'stale'
    seed=1911+wave//2*3+i
    return task,condition,seed

class Displaced(Arena):
    def __init__(self,task,seed):
        super().__init__(task,seed)
        self.nominal={k:(self.d.camera(c[0]).xpos.copy(),self.d.camera(c[0]).xmat.copy().reshape(3,3)) for k,c in CAMS.items()}
        self.T=displacement(seed)
        shift(self,self.T)
    def photo(self,folder):
        cal=super().photo(folder)
        for k,(p,R) in self.nominal.items():
            cal[k]['xyz']=transform(p,self.M).tolist()
            cal[k]['R']=(self.M[:3,:3]@R).tolist()
        return cal

def run(wave,sessions,private,start):
    for i in range(start,3):
        task,cond,seed=details(wave,i)
        label=f'wave{wave}_{i}'
        # Compute the same independent RGB-D estimate even if the stale arm discards it.
        b=ref(task)
        a=Arena(task,seed)
        T=displacement(seed)
        maps,n,secs=estimates(a,b,T)
        a.close()
        del a,b
        gc.collect()
        Displaced.M=maps[cond]
        folder=private/label
        folder.mkdir(exist_ok=True,parents=True)
        (folder/'assignment.json').write_text(json.dumps(dict(wave=wave,period=i,task=task,seed=seed,
            condition=cond,rmse_mm=error(maps[cond],T),estimate=maps[cond].tolist(),rig=T.tolist())))
        server.Arena=Displaced
        server.run(sessions/label,folder,task,seed)
        gc.collect()

if __name__=='__main__':
    run(int(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]),int(sys.argv[4]) if len(sys.argv)>4 else 0)
