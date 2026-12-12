"""Door placement is stored in a model body transform, not the joint state."""
from bench import Arena,displacement,shift,capture
from analyze import write_csv,HERE
from pathlib import Path
import hashlib,sys,numpy as np
out=Path(sys.argv[1])
def record(seed):
    a=Arena('Door',seed)
    i=a.m.body(a.env.door.root_body)
    p=i.pos.tolist()+i.quat.tolist()
    shift(a,displacement(seed))
    rgb,z,_=capture(a,'front')
    h=hashlib.sha256(rgb.tobytes()+z.tobytes()).hexdigest()
    a.close()
    return p,h
records=[]
for seed in range(1000,1100):
    a,h=record(seed)
    b,g=record(seed)
    assert np.array_equal(a,b) and h==g
    records.append(dict(seed=seed,**dict(zip(['x','y','z','qw','qx','qy','qz'],a)),front=h))
assert len({tuple(row.values())[1:8] for row in records})==100
write_csv(out,records)
