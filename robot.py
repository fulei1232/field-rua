"""Robot client. All inputs are sensor streams, all outputs are Cartesian commands."""
import json
import time
from pathlib import Path
import cv2
import numpy as np

class Robot:
    def __init__(self,session):
        self.path=Path(session)
        self.obs=json.loads((self.path/'state.json').read_text())
    def rgb(self,view='top'):
        return cv2.imread(str(self.path/self.obs['frame']/(view+'.png')))[:,:,::-1]
    def depth(self,view='top'):
        return cv2.imread(str(self.path/self.obs['frame']/(view+'_mm.png')),-1)*.001
    def xyz(self,view='top'):
        d=self.depth(view)
        c=self.obs['cameras'][view]
        v,u=np.indices(d.shape)
        pts=np.stack([(u+.5-c['width']/2)*d/c['f'],(c['height']/2-v-.5)*d/c['f'],-d],axis=-1)
        return pts@np.array(c['R']).T+c['xyz']
    @property
    def arms(self): return self.obs['arms']
    @property
    def t(self): return self.obs['step']
    def request(self,d):
        if self.obs['done']: raise RuntimeError('episode ended')
        d.update(seq=self.obs['seq'])
        tmp=self.path/'new.tmp'
        tmp.write_text(json.dumps(d,allow_nan=False))
        tmp.replace(self.path/'command.json')
        for _ in range(4500):
            time.sleep(.02)
            state=json.loads((self.path/'state.json').read_text())
            if state['seq']!=self.obs['seq']:
                self.obs=state
                if 'error' in state: raise ValueError(state['error'])
                return self.arms
        raise TimeoutError()
    def move(self,rows,note):
        return self.request(dict(rows=rows,note=note))
    def finish(self,note):
        self.request(dict(stop=True,note=note))

if __name__=='__main__':
    import sys
    r=Robot(sys.argv[1])
    if len(sys.argv)>2:
        if sys.argv[2]=='finish': r.finish(sys.argv[3])
        else: r.move(json.loads(sys.argv[2]),sys.argv[3])
    print({k:v for k,v in r.obs.items() if k!='cameras'})
