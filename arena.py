"""Simulation side. No geometry, object queries or evaluator in the operator's API."""
import random
import numpy as np
import cv2
import mujoco
from scipy.spatial.transform import Rotation as Rot
import robosuite as suite
from robosuite.controllers import load_composite_controller_config

GOALS = {
    'Door':'Open the hinged door by pulling its handle. Leave the door open at least 18 degrees.',
    'NutAssemblySquare':'Pick up the square nut and seat it on the matching square peg. Release and withdraw.',
    'NutAssemblyRound':'Pick up the round nut and seat it on the matching round peg. Release and withdraw.',
    'PickPlaceCan':'Pick up the can in the source bin and place it in the target grid, +x +y quadrant of the grid relative to its center. Release and withdraw.',
    'PickPlaceBread':'Pick up the bread in the source bin and place it in the target grid, +x -y quadrant of the grid relative to its center. Release and withdraw.',
    'TwoArmLift':'Use both arms to lift the pot by its handles. Keep it level, with its bottom over 10 cm above the table. Hold it there.',
    'TwoArmHandover':'Starting with the hammer on the table, arm 0 must pick it up and pass it in the air to arm 1. End with arm 1 alone gripping the handle over 10 cm above the table.',
    'Stack':'Stack the small red cube on the green cube. Release it completely and move clear.',
    'Lift':'Lift the red block at least 10 cm off the table and hold it.',
}
HORIZON = 600
CAMS = {'top': ('birdview',[0,0,1.83],[0,0,.8], [0,1,0], 48),
        'oblique': ('agentview',[.62,-.48,1.44],[0,0,.91], [0,0,1], 43),
        'front': ('frontview',[1.13,0,1.19],[0,0,.93], [0,0,1], 38)}
def camera(m, name, pos, look, up, angle):
    z=np.subtract(pos,look)
    z/=np.linalg.norm(z)
    x=np.cross(up,z)
    x/=np.linalg.norm(x)
    cam=m.camera(name)
    cam.pos[:]=pos
    cam.quat[:]=np.roll(Rot.from_matrix(np.stack([x,np.cross(z,x),z],axis=1)).as_quat(),1)
    cam.fovy[0]=angle

def orientation(yaw,tilt=0,roll=0):
    # x is the finger separation axis, z points out along the fingers
    return Rot.from_euler('ZYX',[yaw,tilt,180+roll],degrees=True).as_matrix()

class Arena:
    def __init__(self,task,seed):
        random.seed(seed)
        np.random.seed(seed)
        self.task,self.seed=task,seed
        cfg=load_composite_controller_config(robot='Panda')
        cfg['body_parts']['right'].update(input_ref_frame='world',kp=240)
        n=2 if task.startswith('TwoArm') else 1
        self.n=n
        self.env=suite.make(task,robots=['Panda']*n,controller_configs=cfg,
            has_renderer=False,has_offscreen_renderer=False,use_camera_obs=False,
            use_object_obs=False,hard_reset=False,control_freq=20,initialization_noise=None,
            horizon=HORIZON,**({'prehensile':True} if task=='TwoArmHandover' else {}))
        self.env.reset()
        self.m,self.d=self.env.sim.model._model,self.env.sim.data._data
        self.m.vis.global_.offwidth=1280
        self.m.vis.global_.offheight=800
        for spec in CAMS.values(): camera(self.m,*spec)
        mujoco.mj_forward(self.m,self.d)
        self.sites=[r.eef_site_id['right'] for r in self.env.robots]
        self.targets=[(p.copy(),r.copy(),-1) for p,r in self.frames()]
        self.t=0
        self.actions=[]
        self.q=[self.d.qpos.copy()]
        self.truth=[]
        self.renderer=None
    def frames(self):
        return [(self.d.site_xpos[i],self.d.site_xmat[i].reshape(3,3)) for i in self.sites]
    def proprio(self):
        states=[]
        for i,(p,r) in enumerate(self.frames()):
            robot=self.env.robots[i]
            f=robot._ref_gripper_joint_pos_indexes['right']
            states.append(dict(xyz=p.round(5).tolist(),gap=float(np.abs(self.d.qpos[f]).sum().round(5)),
                closing_axis=r[:,0].round(4).tolist(),fingers_point=r[:,2].round(4).tolist(),
                joints=self.d.qpos[robot._ref_joint_pos_indexes].round(5).tolist()))
        return states
    def advance(self,a):
        self.env.step(a)
        self.t+=1
        self.q.append(self.d.qpos.copy())
        self.actions.append(a.copy())
        self.truth.append(bool(self.env._check_success()))
    def move(self,row):
        steps,*arms=row
        if type(steps)!=int or not (0<steps<=HORIZON-self.t) or len(arms)!=self.n:
            raise ValueError('check step budget or arm count')
        update=list(self.targets)
        for i,arm in enumerate(arms):
            if arm is None: continue
            if len(arm) not in (5,7) or not np.isfinite(arm).all() or arm[4] not in [-1,1]:
                raise ValueError('arm format [x,y,z,yaw,grip,optional tilt,optional roll]')
            R=orientation(arm[3],*arm[5:])
            if self.frames()[i][1][:,0]@R[:,0]<0: R[:,:2]*=-1
            update[i]=(np.array(arm[:3]),R,arm[4])
        self.targets=update
        for _ in range(steps):
            a=[]
            for (p,r),(target,R,g) in zip(self.frames(),self.targets):
                dp=target-p
                delta=dp/max(1.,np.linalg.norm(dp)/.042)
                rv=Rot.from_matrix(R@r.T).as_rotvec()
                a.extend([*(delta/.05),*np.clip(rv/.5,-1,1),g])
            self.advance(np.asarray(a))
    def photo(self,folder):
        w,h=576,448
        if self.renderer is None: self.renderer=mujoco.Renderer(self.m,height=h,width=w)
        ren=self.renderer
        opt=mujoco.MjvOption()
        opt.sitegroup[:]=0
        opt.geomgroup[0]=0
        calib={}
        for key,(name,*_) in CAMS.items():
            ren.disable_depth_rendering()
            ren.update_scene(self.d,camera=name,scene_option=opt)
            rgb=ren.render()
            cv2.imwrite(str(folder/(key+'.png')),rgb[:,:,::-1])
            ren.enable_depth_rendering()
            depth=ren.render()
            cv2.imwrite(str(folder/(key+'_mm.png')),np.clip(np.rint(depth*1000),0,65535).astype(np.uint16))
            cam=self.d.camera(name)
            calib[key]=dict(xyz=cam.xpos.tolist(),R=cam.xmat.reshape(3,3).tolist(),
                 f=float(.5*h/np.tan(np.deg2rad(self.m.camera(name).fovy[0]/2))),width=w,height=h)
        return calib
    def close(self):
        if self.renderer: self.renderer.close()
        self.env.close()
