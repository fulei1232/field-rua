"""Exploratory split of the sparse residual at the workbench pivot."""
from bench import *
from analyze import write_csv,load_csv
import sys
def run(task,start,stop,source,dest):
    out=Path(dest)
    out.mkdir(parents=True,exist_ok=True)
    for seed in range(start,stop):
        maps=json.loads((Path(source)/f'{task}-{seed}.json').read_text())['matrices']
        S,T=np.array(maps['sparse']),np.array(maps['oracle'])
        B=S@np.linalg.inv(T)
        pivot=np.array([0,0,.88])
        rot=np.eye(4)
        rot[:3,:3]=B[:3,:3]
        rot[:3,3]=pivot-B[:3,:3]@pivot
        trans=np.eye(4)
        trans[:3,3]=transform(pivot,B)-pivot
        assert np.allclose(trans@rot@T,S)
        rows=[trial(task,seed,c,matrix,M=part@T) for c,matrix,part in [('rot',T,rot),('trans',T,trans)]]
        (out/f'{task}-{seed}.json').write_text(json.dumps(rows))
def collate(directory):
    extra=[r for p in sorted(Path(directory).glob('*.json')) for r in json.loads(p.read_text())]
    assert len(extra)==400
    E=Path(__file__).parent/'experiments'
    write_csv(E/'components.csv',extra)
    original=load_csv(E/'episodes.csv')
    for t in ['Door','NutAssemblyRound']:
        for c in ['oracle','sparse','rot','trans','repair']:
            arr=[r for r in extra+original if r['task']==t and r['condition']==c]
            assert len(set(r['seed'] for r in arr))==len(arr)==100
            print(t,c,'success',sum(int(r['hold']) for r in arr),'52 ticks',sum(int(r['steps'])==52 for r in arr))
if __name__=='__main__':
    if len(sys.argv)==2: collate(sys.argv[1])
    else: run(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4],sys.argv[5])
