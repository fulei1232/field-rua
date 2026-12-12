"""Offline spectator view. One frame per logged control state, no retiming or pose interpolation."""
from arena import *
from pathlib import Path
import json,sys,subprocess
ROOT=Path(__file__).resolve().parent
def cam_spec(t):
    if t=='TwoArmLift': return ([.92,-.17,1.42],[0,0,.99],38)
    if t=='TwoArmHandover': return ([1.04,-.23,1.43],[0,-.14,1.00],40)
    if t=='Door': return ([.71,.28,1.65],[-.09,-.31,1.04],40)
    if t.startswith('PickPlace'): return ([.86,.25,1.71],[.04,.07,.96],41)
    if t.startswith('Nut'): return ([.64,-.38,1.48],[0,0,.90],35)
    if t.startswith('object'): return ([.78,-.20,.86],[0,0,.15],43)
    if t.startswith(('spatial','goal')): return ([.87,-.14,1.68],[0,0,1.01],44)
    return ([.55,-.34,1.35],[0,0,.90],37)
def render(t,log,out,preview=False):
    root=Path(log)
    info=json.loads((root/'trace.json').read_text())
    if t in GOALS:
        a=Arena(t,info['seed'])
    else:
        from transfer import LiberoArena
        a=LiberoArena(t,info['seed'])
    q=np.load(root/'rollout.npz')['qpos']
    assert np.allclose(a.q[0],q[0],atol=1e-7)
    pos,look,fov=cam_spec(t)
    camera(a.m,'agentview',pos,look,[0,0,1],fov)
    w,h=864,540
    opt=mujoco.MjvOption()
    opt.geomgroup[0]=0
    opt.sitegroup[:]=0
    out=Path(out)
    out.mkdir(exist_ok=True,parents=True)
    if not preview:
        ff=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
            '-s',f'{w}x{h}','-r','20','-i','-','-an','-c:v','libx264','-preset','fast','-crf','19',
            '-threads','2','-pix_fmt','yuv420p','-movflags','+faststart',str(out/(t+'.mp4'))],stdin=subprocess.PIPE)
    with mujoco.Renderer(a.m,height=h,width=w) as ren:
        for j in ([0,len(q)//2,len(q)-1] if preview else range(len(q))):
            a.d.qpos[:]=q[j]
            mujoco.mj_forward(a.m,a.d)
            ren.update_scene(a.d,camera='agentview',scene_option=opt)
            frame=ren.render()
            if preview:
                cv2.imwrite(str(out/f'{t}-{j}.jpg'),cv2.resize(frame,(432,270))[:,:,::-1])
            else:
                ff.stdin.write(frame.tobytes())
                if j==len(q)-1: cv2.imwrite(str(out/f'{t}.jpg'),frame[:,:,::-1])
    if not preview:
        ff.stdin.close()
        assert ff.wait()==0
    a.close()
if __name__=='__main__':
    for t in sys.argv[3:]: render(t,Path(sys.argv[1])/t,sys.argv[2],bool(__import__('os').getenv('PREVIEW')))
