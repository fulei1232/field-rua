from plots import *
def mosaic():
    live=load_csv(E/'live.csv')
    for i,k in enumerate(['object','spatial','goal']):
        rows=live[9+10*i:19+10*i]
        grid('sheet-'+k,[(r['task'],1.,str(j)+'   '+('Pass' if int(r['hold']) else 'Fail')) for j,r in enumerate(rows)],5)
def pair():
    f,axes=plt.subplots(3,4,figsize=(7.05,3.4))
    f.subplots_adjust(wspace=.025,hspace=.04)
    for i,(label,name) in enumerate([('wave0_2','Handover'),('wave3_0','Stack'),('wave3_2','Pot lift')]):
        v=cv2.VideoCapture(str(HERE/'docs'/'pairs'/(label+'.mp4')))
        n=int(v.get(cv2.CAP_PROP_FRAME_COUNT))
        for j,fraction in enumerate([.4,1.]):
            v.set(cv2.CAP_PROP_POS_FRAMES,int((n-1)*fraction))
            ok,img=v.read()
            assert ok
            for l,half in enumerate(np.hsplit(img,2)):
                ax=axes[i,2*j+l]
                ax.imshow(half[:,:,::-1],interpolation='none')
                ax.set_xticks([])
                ax.set_yticks([])
                for sp in ax.spines.values():sp.set_visible(False)
                if i==0: ax.set_title(['Live','Frozen'][l]+[' · 40%',' · end'][j],fontsize=8,pad=5,weight='bold')
                if j==0 and l==0:ax.set_ylabel(name,rotation=90,fontsize=7.1)
        v.release()
    save(f,'paired')
if __name__=='__main__':mosaic();pair()
