"""Align a displaced RGB-D rig to a reference capture at the common home pose."""
import cv2
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.spatial import cKDTree
cv2.setNumThreads(1)

def transform(x,T):
    return x@T[:3,:3].T+T[:3,3]

def fit(x,y):
    a,b=x.mean(0),y.mean(0)
    u,s,v=np.linalg.svd((x-a).T@(y-b))
    R=v.T@u.T
    if np.linalg.det(R)<0:
        v[-1]*=-1
        R=v.T@u.T
    T=np.eye(4)
    T[:3,:3]=R
    T[:3,3]=b-R@a
    return T

def features(frames):
    sift=cv2.SIFT_create(nfeatures=900,contrastThreshold=.018)
    result=[]
    for rgb,pc in frames:
        k,d=sift.detectAndCompute(cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY),None)
        if d is None: result.append(None); continue
        u,v=np.rint([i.pt for i in k]).astype(int).T
        result.append((d,pc[v,u]))
    return result

def initial(live,ref):
    matcher=cv2.BFMatcher()
    pairs=[]
    for a,b in zip(live,ref):
        if a is None or b is None: continue
        for ks in matcher.knnMatch(a[0],b[0],k=2):
            if len(ks)<2 or ks[0].distance>=.78*ks[1].distance: continue
            k=ks[0]
            x,y=a[1][k.queryIdx],b[1][k.trainIdx]
            if .6<y[2]<1.7 and np.linalg.norm(x-y)<.27:
                pairs.append((x,y))
    if len(pairs)<4: return np.eye(4),0
    x,y=np.array(pairs).transpose(1,0,2)
    rng=np.random.default_rng(101)
    best=0
    result=np.eye(4)
    for _ in range(180):
        ids=rng.choice(len(x),3,replace=False)
        T=fit(x[ids],y[ids])
        err=np.linalg.norm(transform(x,T)-y,axis=1)
        mask=err<.012
        count=int(mask.sum())
        if count>max(best,3):
            result=fit(x[mask],y[mask])
            best=count
    return result,best

def surfaces(frames,stride,high):
    pts=[]
    normals=[]
    for _,p in frames:
        a=p[1:-1:stride,1:-1:stride]
        dx=p[1:-1:stride,2::stride]-p[1:-1:stride,:-2:stride]
        dy=p[2::stride,1:-1:stride]-p[:-2:stride,1:-1:stride]
        n=np.cross(dx,dy)
        size=np.linalg.norm(n,axis=-1)
        keep=(size>1e-8)&(size<.00012)&(a[:,:,2]>high)&(a[:,:,2]<1.72)&(np.abs(a[:,:,:2]).max(2)<.78)
        pts.append(a[keep])
        normals.append(n[keep]/size[keep,None])
    return np.concatenate(pts),np.concatenate(normals)

class Anchor:
    """Reference data contain RGB-D only. No robot mesh or segmentation."""
    def __init__(self,frames):
        self.k=features(frames)
        self.xyz,self.n=surfaces(frames,3,.985)
        self.tree=cKDTree(self.xyz)
    def estimate(self,frames):
        T,inliers=initial(features(frames),self.k)
        start=T.copy()
        p,_=surfaces(frames,5,.94)
        for radius in [.035]*4+[.016]*4+[.009]*5:
            x=transform(p,T)
            dist,j=self.tree.query(x,distance_upper_bound=radius)
            keep=dist<radius
            if keep.sum()<80: break
            x,j=x[keep],j[keep]
            y,n=self.xyz[j],self.n[j]
            e=np.sum((y-x)*n,1)
            # point-to-plane IRLS, with the update centred near the work surface
            center=np.array([0.,0.,1.])
            A=np.hstack((np.cross(x-center,n),n))
            weight=1/(1+(e/(.22*radius))**2)
            w=A.T*weight
            delta=np.linalg.solve(w@A+1.e-6*np.eye(6),w@e)
            U=np.eye(4)
            U[:3,:3]=Rotation.from_rotvec(delta[:3]).as_matrix()
            U[:3,3]=center+delta[3:]-U[:3,:3]@center
            T=U@T
            if radius<.01 and np.linalg.norm(delta)<1.e-5: break
        return start,T,inliers
