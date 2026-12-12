"""One reset per session. Save observations, full actions and private evaluator trace separately."""
import argparse,json,time,hashlib
from pathlib import Path
import numpy as np
from arena import Arena,GOALS,HORIZON

def dump(path,obj):
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(obj,indent=1))
    temp.replace(path)

def run(folder,private,task,seed):
    folder.mkdir(parents=True,exist_ok=True)
    private.mkdir(parents=True,exist_ok=True)
    assert not (folder/'state.json').exists(), 'new directory required'
    a=Arena(task,seed)
    start=time.monotonic()
    history=[]
    seq=0
    done=False
    req=None
    while True:
        name='f%02d'%seq
        frame=folder/name
        frame.mkdir()
        cal=a.photo(frame)
        state=dict(seq=seq,frame=name,goal=GOALS[task],cameras=cal,step=a.t,arms=a.proprio(),done=done)
        if req and 'error' in req: state['error']=req['error']
        dump(frame/'obs.json',state)
        history.append(dict(request=req,frame=name,step=a.t,arms=state['arms'],
             elapsed_s=round(time.monotonic()-start,3),
             sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(frame.glob('*'))}))
        dump(private/'trace.json',dict(task=task,seed=seed,goal=GOALS[task],history=history,done=done))
        np.savez_compressed(private/'rollout.npz',actions=a.actions,qpos=a.q,success=a.truth)
        dump(folder/'state.json',state)
        if done: break
        cmd=folder/'command.json'
        while not cmd.exists(): time.sleep(.025)
        req=json.loads(cmd.read_text())
        cmd.unlink()
        try:
            if req['seq']!=seq or not isinstance(req['note'],str): raise ValueError('invalid request')
            if req.get('stop'): done=True
            else:
                if sum(r[0] for r in req['rows'])>HORIZON-a.t: raise ValueError('too many steps')
                for row in req['rows']: a.move(row)
        except (ValueError,TypeError,IndexError,KeyError) as e: req['error']=str(e)
        seq+=1
        done=done or seq>=24 or a.t>=HORIZON
    a.close()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('task',choices=GOALS)
    p.add_argument('seed',type=int)
    p.add_argument('session',type=Path)
    p.add_argument('private',type=Path)
    args=p.parse_args()
    run(args.session,args.private,args.task,args.seed)
