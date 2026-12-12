"""LIBERO language transfer. No demos. Native, varied initial joint poses."""
import argparse,gc,random
from pathlib import Path
import numpy as np
import mujoco
from libero.libero import benchmark
from libero.libero.envs import TASK_MAPPING
from libero.libero.envs.bddl_utils import get_problem_info
from arena import Arena,GOALS,CAMS,HORIZON,camera,load_composite_controller_config
import server

class LiberoArena(Arena):
    def __init__(self,task,seed):
        random.seed(seed)
        np.random.seed(seed)
        self.task,self.seed,self.n=task,seed,1
        part,i=task[:-1],int(task[-1])
        bench=benchmark.get_benchmark_dict()['libero_'+part]()
        f=bench.get_task_bddl_file_path(i)
        GOALS[task]=bench.get_task(i).language+'. End with stable completion and hold the final state.'
        cfg=load_composite_controller_config(robot='Panda')
        cfg['body_parts']['right'].update(input_ref_frame='world',kp=240)
        # In this LIBERO version internal observation creation needs use_object_obs.
        # The broker drops the entire return value of reset and step.
        self.env=e=TASK_MAPPING[get_problem_info(f)['problem_name']](f,robots=['Panda'],
            controller_configs=cfg,gripper_types='default',initialization_noise=None,has_renderer=False,
            has_offscreen_renderer=False,use_camera_obs=False,use_object_obs=True,hard_reset=False,
            horizon=HORIZON,control_freq=20)
        e.reset()
        data=bench.get_task_init_states(i)[seed]
        e.sim.set_state_from_flattened(data)
        e.sim.forward()
        e._check_success()
        e._post_process()
        e._update_observables(force=True)
        self.m,self.d=e.sim.model._model,e.sim.data._data
        self.m.vis.global_.offwidth=1280
        self.m.vis.global_.offheight=800
        dz=-.76 if part=='object' else .11
        for key,(name,pos,look,up,angle) in CAMS.items():
            offset=np.array([0,0,dz])
            camera(self.m,name,offset+pos,offset+look,up,angle+4)
        mujoco.mj_forward(self.m,self.d)
        self.sites=[e.robots[0].eef_site_id['right']]
        self.targets=[(p.copy(),r.copy(),-1) for p,r in self.frames()]
        self.t=0
        self.actions=[]
        self.q=[self.d.qpos.copy()]
        self.truth=[]
        self.renderer=None

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('suite',choices=['goal','object','spatial'])
    p.add_argument('sessions',type=Path)
    p.add_argument('private',type=Path)
    p.add_argument('--start',type=int,default=0)
    p.add_argument('--end',type=int,default=10)
    p.add_argument('--state',type=int,default=0)
    args=p.parse_args()
    server.Arena=LiberoArena
    for i in range(args.start,args.end):
        t=args.suite+str(i)
        server.run(args.sessions/t,args.private/t,t,args.state)
        gc.collect()
