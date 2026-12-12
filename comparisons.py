"""Recreate the paired live/program movies with a common spectator camera."""
from analyze import HERE,E,load_csv
from bench import trial
from film import render
import numpy as np
import json,sys,shutil,subprocess
from pathlib import Path

def one(label,folder):
    root=HERE/'logs'/label
    meta=json.loads((root/'assignment.json').read_text())
    k,t,s=meta['condition'],meta['task'],meta['seed']
    d=Path(folder)/label
    d.mkdir(parents=True,exist_ok=True)
    orig=next(x for x in load_csv(E/'matched.csv') if x['id']==label)
    test=trial(t,s,k,np.array(meta['rig']),np.array(meta['estimate']),record=d)
    assert all(str(test[x])==orig[x] for x in ('hold','steps','final','policy','reset_hash'))
    shutil.copyfile(d/f'{t}-{s}-{k}.npz',d/'rollout.npz')
    (d/'trace.json').write_text(json.dumps(dict(seed=s)))
    render(t,root,d/'online')
    render(t,d,d/'frozen')
    out=HERE/'docs'/'pairs'
    out.mkdir(exist_ok=True)
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(d/'online'/(t+'.mp4')),'-i',str(d/'frozen'/(t+'.mp4')),
        '-filter_complex','[0:v]scale=640:400[l];[1:v]scale=640:400[r];[l][r]hstack=inputs=2:shortest=0',
        '-c:v','libx264','-threads','2','-crf','19','-movflags','+faststart',str(out/(label+'.mp4'))],check=True)
if __name__=='__main__':
    for name in sys.argv[2:]:one(name,sys.argv[1])
