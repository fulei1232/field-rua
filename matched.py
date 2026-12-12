"""Run exactly the supplied maps, using pre-existing frozen programs on the blind scenes."""
from analyze import write_csv,load_csv,HERE,E
from bench import trial
import numpy as np
from pathlib import Path
import json,sys

def matched(folder,label):
    info=json.loads((Path(folder)/label/'assignment.json').read_text())
    x=trial(info['task'],info['seed'],info['condition'],np.array(info['rig']),np.array(info['estimate']))
    return dict(id=label,**x)
if __name__=='__main__':
    logs=Path(sys.argv[1])
    out=Path(sys.argv[2])
    out.mkdir(exist_ok=True,parents=True)
    if len(sys.argv)>3:
        for i in range(3):
            key=f'wave{sys.argv[3]}_{i}'
            (out/(key+'.json')).write_text(json.dumps(matched(logs,key)))
    else:
        data=[json.loads(p.read_text()) for p in sorted(out.glob('wave*.json'))]
        assert len(data)==18
        write_csv(E/'matched.csv',data)
        for r in data: print(r['task'],r['condition'],r['hold'],r['steps'])
