"""Post hoc contact audit of successful bimanual runs. No new trials enter the averages."""
import sys,json
from pathlib import Path
import numpy as np
import bench
from analyze import E,load_csv,write_csv
class AuditArena(bench.Arena):
    def __init__(self,*args):
        super().__init__(*args)
        self.contact=[]
        global current
        current=self
    def advance(self,a):
        super().advance(a)
        e=self.env
        if self.task=='TwoArmLift':
            both=[any(e._check_grasp(gripper=r.gripper,object_geoms=g) for g in (e.pot.handle0_geoms,e.pot.handle1_geoms)) for r in e.robots]
            angle=np.rad2deg(np.arccos(np.clip(self.d.xmat[e.pot_body_id].reshape(3,3)[2,2],-1,1)))
            self.contact.append([*both,angle])
        else:
            g,h,z,base=e._get_task_info()
            self.contact.append([g,h,z-base])
def run(t,lo,hi,root):
    bench.Arena=AuditArena
    data=load_csv(E/'episodes.csv')
    records=[]
    for seed in range(lo,hi):
        for row in data:
            if row['task']!=t or int(row['seed'])!=seed or int(row['hold'])!=1:continue
            c=row['condition']
            maps=json.loads((Path(root)/f'{t}-{seed}.json').read_text())['matrices']
            actual=bench.trial(t,seed,c,np.array(maps['oracle']),np.array(maps[c]))
            assert all(str(actual[k])==row[k] for k in ('seed','condition','steps','hold','ever','positive_ticks','policy','calls','reset_hash'))
            g,h,z=np.asarray(current.contact).T
            if t=='TwoArmLift':
                strict=bool((g[-10:]*h[-10:]).all() and (z[-10:]<=30).all())
                summary=dict(both_ticks=int(sum(g*h)),end_max_degrees=float(z[-10:].max()))
            else:
                overlap=(g*h>0)&(z>0)
                strict=bool(np.any(overlap) and not g[-10:].any() and h[-10:].all())
                summary=dict(both_ticks=int(overlap.sum()),end_max_degrees='')
            records.append(dict(task=t,seed=seed,condition=c,strict=int(strict),**summary))
    return records
if __name__=='__main__':
    if len(sys.argv)>2:
        folder=Path(sys.argv[1])
        folder.mkdir(exist_ok=True)
        a=int(sys.argv[2])
        b=int(sys.argv[3])
        data=[]
        for task in ['TwoArmLift','TwoArmHandover']:data+=run(task,a,b,sys.argv[4])
        write_csv(folder/f'{a}.csv',data)
    else:
        records=[r for f in sorted(Path(sys.argv[1]).glob('*.csv')) for r in load_csv(f)]
        ok={(r['task'],r['seed'],r['condition']) for r in load_csv(E/'episodes.csv') if r['task'].startswith('TwoArm') and int(r['hold'])}
        assert len(records)==len(ok) and {(r['task'],r['seed'],r['condition']) for r in records}==ok
        write_csv(E/'contacts.csv',records)
        for t in ['TwoArmLift','TwoArmHandover']:
            for c in ['tape','clean','stale','sparse','repair','oracle']:
                v=[r for r in records if r['task']==t and r['condition']==c]
                print(t,c,sum(int(r['strict']) for r in v),len(v))
