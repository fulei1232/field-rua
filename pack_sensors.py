"""Pack only client-visible RGB-D frames and observations. No operator scratch files."""
from pathlib import Path
import hashlib,json,sys,zipfile
from analyze import HERE,TASKS
groups={'single':TASKS[:7],'dual':TASKS[7:]}
for name in ['object','spatial','goal']:
    groups[name]=[name+str(i) for i in range(10)]
for i in range(3):groups['pair'+str(i)]=[f'wave{w}_{j}' for w in range(2*i,2*i+2) for j in range(3)]
out=Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=True)
for name,tasks in groups.items():
    z=out/f'sensors-{name}.zip'
    if z.exists():continue
    if not all((HERE/'logs'/t/'trace.json').exists() for t in tasks):continue
    with zipfile.ZipFile(z.with_suffix('.tmp'),'w',compression=zipfile.ZIP_DEFLATED,compresslevel=2) as archive:
        for task in tasks:
            base=HERE/'logs'/task
            d=json.loads((base/'trace.json').read_text())
            assert d['done']
            for frame in d['history']:
                assert len(frame['sha256'])==7
                for key,digest in frame['sha256'].items():
                    p=base/frame['frame']/key
                    assert hashlib.sha256(p.read_bytes()).hexdigest()==digest
                    arcname=str(p.relative_to(HERE))
                    info=zipfile.ZipInfo(arcname,date_time=(2026,12,12,0,0,0))
                    archive.writestr(info,p.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=2)
    z.with_suffix('.tmp').replace(z)
    print(z,z.stat().st_size)
with open(out/'SHA256SUMS','w') as fp:
    for f in sorted(out.glob('sensors-*.zip')):
        print(hashlib.sha256(f.read_bytes()).hexdigest(),f.name,sep='  ',file=fp)
