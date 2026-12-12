"""Paired evaluation runner. Only the broker is passed to frozen policies."""
import os
import numpy as np
from scipy.spatial.transform import Rotation
from register import Anchor,transform
import cv2
import mujoco
from arena import Arena,CAMS,GOALS,HORIZON
from pathlib import Path
import json,sys,importlib,time,hashlib

def displacement(seed):
    rng=np.random.default_rng(879123+seed)
    a=rng.uniform(0,2*np.pi)
    d=rng.uniform(.015,.060)
    r=Rotation.from_euler('xyz',rng.uniform([-3,-3,-12],[3,3,12]),degrees=True).as_matrix()
    c=np.array([0,0,.88])
    T=np.eye(4)
    T[:3,:3]=r
    T[:3,3]=c+[d*np.cos(a),d*np.sin(a),rng.uniform(-.025,.025)]-r@c
    return T

def shift(a,T):
    for cam,*_ in CAMS.values():
        c=a.m.camera(cam)
        c.pos[:]=transform(c.pos,T)
        c.quat[:]=np.roll((Rotation.from_matrix(T[:3,:3])*Rotation.from_quat(np.roll(c.quat,-1))).as_quat(),1)
    mujoco.mj_forward(a.m,a.d)

def capture(a,key):
    w,h=576,448
    if a.renderer is None: a.renderer=mujoco.Renderer(a.m,height=h,width=w)
    ren=a.renderer
    name,pos,look,up,fov=CAMS[key]
    opt=mujoco.MjvOption()
    opt.sitegroup[:]=0
    opt.geomgroup[0]=0
    ren.disable_depth_rendering()
    ren.update_scene(a.d,camera=name,scene_option=opt)
    rgb=ren.render()
    ren.enable_depth_rendering()
    z=np.rint(ren.render()*1000)*.001
    z=np.round(z.astype(float),3)
    v,u=np.indices(z.shape)
    f=.5*h/np.tan(np.deg2rad(fov/2))
    axis=np.subtract(pos,look)
    axis/=np.linalg.norm(axis)
    x=np.cross(up,axis)
    x/=np.linalg.norm(x)
    R=np.stack([x,np.cross(axis,x),axis],axis=1)
    pc=np.stack([(u+.5-w/2)*z/f,(h/2-v-.5)*z/f,-z],axis=-1)@R.T+pos
    return rgb,z,pc

def snapshots(a):
    return [capture(a,k)[::2] for k in CAMS]

class Sensors:
    def __init__(self,a,T):
        self._arena=a
        self._map=T
        self._cache={}
        self.moves=[]
        self.reads=[]
    def _get(self,view):
        if view not in self._cache:
            rgb,z,pc=capture(self._arena,view)
            self._cache[view]=rgb,z,transform(pc,self._map)
            self.reads.append((self.t,view))
        return self._cache[view]
    def rgb(self,view='top'): return self._get(view)[0].copy()
    def depth(self,view='top'): return self._get(view)[1].copy()
    def xyz(self,view='top'): return self._get(view)[2].copy()
    @property
    def arms(self): return self._arena.proprio()
    @property
    def t(self): return self._arena.t
    def move(self,rows,note):
        if len(self.moves)>=24 or sum(r[0] for r in rows)>HORIZON-self.t: raise ValueError('budget exceeded')
        self.moves.append([rows,note])
        self._cache.clear()
        for row in rows: self._arena.move(row)
        return self.arms

def ref(task):
    source={"PickPlaceBread":"PickPlaceCan","Stack":"Lift","Door":"Lift","NutAssemblySquare":"Lift","NutAssemblyRound":"Lift"}.get(task,task)
    a=Arena(source,17)
    b=Anchor(snapshots(a))
    a.close()
    return b

def estimates(a,anchor,T):
    shift(a,T)
    s=time.monotonic()
    start,reg,n=anchor.estimate(snapshots(a))
    return {'clean':np.eye(4),'stale':np.eye(4),'sparse':start,'repair':reg,'oracle':T},n,time.monotonic()-s

def error(pred,T):
    points=np.array([[x,y,z] for x in [-.25,0,.25] for y in [-.35,0,.35] for z in [.8,.95]])
    diff=transform(transform(points,np.linalg.inv(T)),pred)-points
    return np.sqrt(np.mean((diff**2).sum(1)))*1000

if __name__=='__main__' and sys.argv[1]=='measure':
    t=sys.argv[2]
    refdata=ref(t)
    for seed in range(41,44):
        a=Arena(t,seed)
        T=displacement(seed)
        maps,n,secs=estimates(a,refdata,T)
        print('test',t,seed,n,round(secs,2),[round(error(maps[k],T),2) for k in ('stale','sparse','repair')],flush=True)
        a.close()

def outcome(a):
    truth=np.array(a.truth,bool)
    return dict(steps=int(a.t),ever=int(truth.any()),final=int(len(truth)>0 and truth[-1]),
                hold=int(len(truth)>=10 and truth[-10:].all()),positive_ticks=int(truth.sum()))

def trial(task,seed,cond,T,M,record=None):
    policy=importlib.import_module('policies.'+task)
    a=Arena(task,seed)
    if cond not in ('clean','tape'): shift(a,T)
    r=Sensors(a,M)
    exception=''
    try:
        if cond=='tape':
            trace=json.loads((Path(__file__).parent/'logs'/task/'trace.json').read_text())
            for e in trace['history']:
                req=e['request'] or {}
                if 'rows' in req and 'error' not in req: r.move(req['rows'],req['note'])
        else:
            policy.run(r)
    except Exception as e:
        exception=type(e).__name__+': '+str(e)[:120]
    result=dict(task=task,seed=seed,condition=cond,**outcome(a),calls=len(r.moves),images=len(r.reads),error=exception,
        reset_hash=hashlib.sha256(a.q[0].tobytes()).hexdigest()[:16],
        policy=hashlib.sha256(Path(policy.__file__).read_bytes()).hexdigest()[:16],
        rmse_mm=float(error(M,T)) if cond not in ('clean','tape') else 0.)
    if record:
        folder=Path(record)
        folder.mkdir(exist_ok=True,parents=True)
        tag=folder/f'{task}-{seed}-{cond}'
        np.savez_compressed(str(tag)+'.npz',qpos=a.q,actions=a.actions,success=a.truth)
        Path(str(tag)+'.json').write_text(json.dumps(dict(result=result,reads=r.reads,moves=r.moves),indent=1,default=lambda v:v.tolist()))
    a.close()
    return result

def batch(task,lo,hi,dest,conds,record=None):
    root=Path(dest)
    root.mkdir(parents=True,exist_ok=True)
    refdata=ref(task)
    for seed in range(lo,hi):
        name=root/f'{task}-{seed}.json'
        if name.exists(): continue
        T=displacement(seed)
        a=Arena(task,seed)
        maps,n,secs=estimates(a,refdata,T)
        a.close()
        maps['tape']=np.eye(4)
        results=[trial(task,seed,c,T,maps[c],record) for c in conds]
        row=dict(sparse_inliers=n,calibration_s=secs,matrices={k:m.tolist() for k,m in maps.items()},results=results)
        name.with_suffix('.tmp').write_text(json.dumps(row))
        name.with_suffix('.tmp').replace(name)
        print(task,seed,[(v['condition'],v['hold'],v['steps'],v['error']) for v in results],flush=True)
if __name__=='__main__' and sys.argv[1]=='run':
    task,lo,hi,dest=sys.argv[2:6]
    conds=sys.argv[6].split(',') if len(sys.argv)>6 else ['tape','clean','stale','sparse','repair','oracle']
    batch(task,int(lo),int(hi),dest,conds,sys.argv[7] if len(sys.argv)>7 else None)
