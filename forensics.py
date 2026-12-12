"""Offline endpoint checks of two cases, never imported into the operator workspace."""
import json,numpy as np
from pathlib import Path
from transfer import LiberoArena
root=Path(__file__).parent
data={}
for t in ('object0','goal0'):
    a=LiberoArena(t,0)
    z=np.load(root/'logs'/t/'rollout.npz')
    a.d.qpos[:]=z['qpos'][-1]
    import mujoco
    mujoco.mj_forward(a.m,a.d)
    if t=='object0':
        d={}
        for name in a.env.objects_dict:
            try:
                b=a.env.objects_dict[name].root_body
                d[name]=a.d.body(b).xpos.round(6).tolist()
            except Exception: pass
        data[t]=d
    else:
        data[t]={a.m.joint(j).name:float(a.d.qpos[a.m.jnt_qposadr[j]]) for j in range(a.m.njnt) if 'cabinet' in a.m.joint(j).name}
    a.close()
print(json.dumps(data))
(root/'experiments'/'cases.json').write_text(json.dumps(data,indent=2))
