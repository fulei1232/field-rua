"""Verify sensor hashes (if unpacked) and reconstruct every submitted command in a new arena."""
import hashlib,json,sys
import numpy as np
from pathlib import Path
from arena import Arena,GOALS
from bench import outcome

def check(root,output):
    info=json.loads((root/'trace.json').read_text())
    task=info['task']
    assert info['done']
    z=np.load(root/'rollout.npz')
    if task in GOALS:
        a=Arena(task,info['seed'])
    else:
        from transfer import LiberoArena
        a=LiberoArena(task,info['seed'])
    logs=[]
    def observe():
        e=a.env
        if task=='TwoArmHandover':
            g,h,z,base=e._get_task_info()
            logs.append([int(g),int(h),round(float(z-base),6)])
        elif task=='TwoArmLift':
            touch=[]
            for i in range(2):
                g=e.robots[i].gripper
                touch.append(int(any(e._check_grasp(gripper=g,object_geoms=geoms)
                       for geoms in (e.pot.handle0_geoms,e.pot.handle1_geoms))))
            normal=a.d.xmat[e.pot_body_id].reshape(3,3)[2,2]
            logs.append(touch+[round(float(np.rad2deg(np.arccos(np.clip(normal,-1,1)))),5)])
    orig=a.advance
    def advance(v):
        orig(v)
        observe()
    a.advance=advance
    counts=0
    verified=0
    for entry in info['history']:
        req=entry['request'] or {}
        for file,digest in entry['sha256'].items():
            path=root/entry['frame']/file
            if path.exists():
                assert hashlib.sha256(path.read_bytes()).hexdigest()==digest
                verified+=1
        if 'rows' in req and 'error' not in req:
            counts+=1
            for row in req['rows']: a.move(row)
        assert a.t==entry['step']
    drift=float(np.max(np.abs(np.asarray(a.q)-z['qpos'])))
    actdiff=float(np.max(np.abs(np.asarray(a.actions)-z['actions'])))
    matches=bool(np.array_equal(a.truth,z['success']))
    results=dict(task=task,goal=info['goal'],moves=counts,requests=len(info['history'])-1,
                 **outcome(a),files_verified=verified,qpos_error=drift,action_error=actdiff,score_match=matches)
    if logs: results['contacts']=logs
    output.mkdir(parents=True,exist_ok=True)
    (output/(task+'.json')).write_text(json.dumps(results))
    print(task,results['hold'],verified,drift,actdiff,matches,flush=True)
    a.close()

if __name__=='__main__':
    for t in sys.argv[3:]: check(Path(sys.argv[1])/t,Path(sys.argv[2]))
