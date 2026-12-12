"""Reconstruct one registration example for the paper from sensor measurements."""
from bench import *
def example():
    seed=1000
    ref_arena=Arena("TwoArmLift",17)
    base=snapshots(ref_arena)
    ref_arena.close()
    a=Arena("TwoArmLift",seed)
    T=displacement(seed)
    maps,n,secs=estimates(a,Anchor(base),T)
    raw=snapshots(a)
    a.close()
    def high(frames):
        xyz=np.vstack([f[1].reshape(-1,3) for f in frames])[::2]
        return xyz[(xyz[:,2]>1.025)&(xyz[:,2]<1.48)&(np.abs(xyz[:,:2]).max(axis=1)<.58)]
    r,x=high(base),high(raw)
    np.savez_compressed(Path(__file__).parent/'experiments/example.npz',reference=r[::4].astype('f'),
         current=x[::4].astype('f'),T=maps['repair'],nominal=base[0][0],moved=raw[0][0])
if __name__=='__main__':example()
