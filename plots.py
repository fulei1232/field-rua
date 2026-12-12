"""Data-driven paper figures. Rebuild from the published tables and live videos."""
from analyze import *
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.colors import LinearSegmentedColormap
import cv2
import shutil
F=HERE/'paper/figures'
F.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':7.4,'pdf.fonttype':42,'svg.fonttype':'none',
    'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.55,'axes.edgecolor':'#69746c',
    'xtick.major.width':.5,'ytick.major.width':.5,'xtick.major.size':2.5,'ytick.major.size':2.5,
    'text.color':'#16241a','axes.labelcolor':'#16241a','xtick.color':'#314337','ytick.color':'#314337'})
green='#196b44'
blue='#4576b0'
red='#c45332'
grey='#67726b'
lime='#8aae32'
cm=LinearSegmentedColormap.from_list('green',['#f9f9f5','#cce5cf','#70b381','#185d42'])
def save(fig,key):
    for ext in ('pdf','png'):
        fig.savefig(F/(key+'.'+ext),bbox_inches='tight',pad_inches=.035,dpi=280,facecolor='white')
    plt.close(fig)
def frame(t,k):
    v=cv2.VideoCapture(str(HERE/'docs'/'films'/(t+'.mp4')))
    n=int(v.get(cv2.CAP_PROP_FRAME_COUNT))
    v.set(cv2.CAP_PROP_POS_FRAMES,int((n-1)*k) if isinstance(k,float) else k)
    ok,im=v.read()
    v.release()
    assert ok,t
    return im[:,:,::-1]
def grid(name,items,cols):
    rows=len(items)//cols
    f,axs=plt.subplots(rows,cols,figsize=(7.05,7.05*.625*rows/cols),squeeze=False)
    f.subplots_adjust(wspace=.013,hspace=.018)
    for ax,(task,t,label) in zip(axs.ravel(),items):
        ax.imshow(frame(task,t),interpolation='none')
        ax.set_axis_off()
        ax.text(.033,.055,label,transform=ax.transAxes,color='white',fontsize=6.9,weight='normal',
            bbox=dict(boxstyle='round,pad=.28',facecolor='#101b16',alpha=.86,edgecolor='none'))
    save(f,name)
def tagged(ax,t):
    ax.set_title(t,loc='left',fontweight='bold',fontsize=8.5,pad=8)
def board():
    grid('teaser',[
      ('TwoArmLift',.91,'Lift a pot'),('TwoArmHandover',.77,'Hand over a hammer'),('Stack',.94,'Stack cubes'),('Door',.95,'Open a door'),
      ('NutAssemblySquare',.54,'Insert a square nut'),('NutAssemblyRound',.68,'Insert a round nut'),('PickPlaceCan',.85,'Sort a can'),('PickPlaceBread',.86,'Sort bread'),
      ('object7',.78,'Move milk'),('spatial1',.84,'Place a bowl'),('goal3',.9,'Load a drawer'),('goal2',.79,'Place a bottle')],4)
def handover():
    task='TwoArmHandover'
    f=plt.figure(figsize=(7.05,3.24))
    gs=f.add_gridspec(2,4,height_ratios=[.96,1.28],wspace=.05,hspace=.46)
    for i,(tick,label) in enumerate([(0,'Start'),(146,'Carry'),(264,'Dual contact'),(342,'Release')]):
        ax=f.add_subplot(gs[0,i])
        ax.imshow(frame(task,tick));ax.set_axis_off()
        ax.set_title(f'{label} · {tick/20:g} s',fontsize=7.3,pad=2)
    a=f.add_subplot(gs[1,:])
    contacts=np.array(json.loads((E/'checks'/(task+'.json')).read_text())['contacts'])
    t=np.arange(1,len(contacts)+1)/20
    a.plot(t,100*contacts[:,2],color=green,lw=1.4,label='Adjusted height')
    a.axhline(10,c=grey,linestyle='--',lw=.7)
    a.text(.13,10.8,'10 cm threshold',color=grey,va='bottom',fontsize=6.8)
    for i,c,desc,high in [(0,blue,'Giver',26),(1,red,'Receiver',31)]:
        a.fill_between(t,high-1.4,high+1.4,where=contacts[:,i]>0,step='mid',color=c,linewidth=0)
        a.text(.15,high,desc,color=c,va='center',weight='bold',fontsize=6.9)
    a.axvspan(12.8,13.55,color='#dbecd9',zorder=0)
    a.set(xlim=(0,17.1),ylim=(min(contacts[:,2]*100)-1,34),yticks=[0,10,20],xticks=np.arange(0,17,2),
          xlabel='Simulated time (s)',ylabel='Height (cm)')
    save(f,'handover')
def plots():
    d=json.loads((E/'summary.json').read_text())
    rows=load_csv(E/'episodes.csv')
    f,(a,b)=plt.subplots(1,2,figsize=(7.05,2.36),gridspec_kw={'width_ratios':[1.16,1]})
    f.subplots_adjust(wspace=.38)
    tagged(a,'a   Sustained success')
    tagged(b,'b   Registration error')
    colors=[grey,'#284239',red,blue,green,lime]
    for i,(c,color) in enumerate(zip(CONDS,colors)):
        t=d['by_condition'][c]
        x,l,h=[t[k]*100 for k in ['estimate','low','high']]
        a.barh(5-i,x,height=.56,color=color)
        a.errorbar(x,5-i,xerr=[[x-l],[h-x]],fmt='none',ecolor='#1d211e',elinewidth=.9,capsize=2,capthick=.75)
        a.text(111,5-i,f'{x:.1f}',ha='right',va='center',fontsize=7.1)
    a.set_yticks(range(6),['Oracle','Refined','Sparse','Stale','Clean','Tape'])
    a.set_xlim(0,112);a.set_xticks([0,25,50,75,100]);a.set_xlabel('Success (%)')
    a.set_axisbelow(True);a.grid(axis='x',lw=.4,color='#dfe4df')
    for c,color,name in [('stale',red,'Stale'),('sparse',blue,'Sparse'),('repair',green,'Refined')]:
        errors=np.sort([float(v['rmse_mm']) for v in rows if v['condition']==c])
        b.step(errors,np.arange(1,len(errors)+1)*100/len(errors),color=color,lw=1.45,label=name)
    b.set_xscale('log');b.set_xlim(.02,250);b.set_ylim(0,102)
    b.set_xticks([.1,1,10,100],['0.1','1','10','100']);b.minorticks_off()
    b.set_yticks([0,25,50,75,100]);b.set_xlabel('Workspace RMSE (mm)');b.set_ylabel('Cumulative share (%)')
    b.legend(loc='lower center',bbox_to_anchor=(.49,-.43),ncol=3,frameon=False,fontsize=6.6,handlelength=1.4,columnspacing=.9)
    save(f,'performance')
    f,(a,b)=plt.subplots(1,2,figsize=(7.05,2.76),gridspec_kw={'width_ratios':[1.17,1]})
    f.subplots_adjust(wspace=.44)
    mat=np.array([d['curve'][k]['by_task'] for k in ['oracle']+DOSES]).T
    tagged(a,'a   Task success (%)')
    a.imshow(4*mat,vmin=0,vmax=100,cmap=cm,aspect='auto')
    for ix in np.ndindex(mat.shape):
        v=mat[ix]*4
        a.text(ix[1],ix[0],str(v),color='white' if v>=72 else '#16241a',ha='center',va='center',fontsize=7.1)
    a.set_yticks(range(9),LABELS);a.set_xticks(range(5),[0,1,3,10,30])
    for sp in a.spines.values(): sp.set_visible(False)
    a.tick_params(length=0)
    a.set_xlabel('Horizontal bias (mm)')
    tagged(b,'b   Mean by arm count')
    for sl,c,symbol,name in [(slice(7),blue,'o','Single arm'),(slice(7,9),green,'s','Two arms')]:
        y=mat[sl].mean(0)*4
        b.plot(np.arange(5),y,color=c,marker=symbol,markersize=4,label=name,lw=1.4)
    b.set_xlabel('Horizontal bias (mm)');b.set_ylabel('Success (%)')
    b.set_ylim(0,105);b.set_yticks([0,25,50,75,100]);b.set_xticks(range(5),[0,1,3,10,30])
    b.grid(axis='y',lw=.4,c='#dfe4df')
    b.legend(loc='lower left',frameon=False)
    save(f,'dose')
    for suffix in ['png','pdf']:shutil.copy(F/('dose.'+suffix),HERE/'docs')
def registration():
    from matplotlib.patches import Patch
    z=np.load(E/'example.npz')
    r,x,T=z['reference'],z['current'],z['T']
    a=x@T[:3,:3].T+T[:3,3]
    f,ax=plt.subplots(1,4,figsize=(7.05,1.72),gridspec_kw=dict(width_ratios=[1.25,1.25,1,1]))
    f.subplots_adjust(wspace=.11)
    for i,k in enumerate(['nominal','moved']):
        ax[i].imshow(z[k])
        ax[i].set_axis_off()
    for i,cloud in enumerate([x,a]):
        g=ax[i+2]
        g.scatter(r[:,0],r[:,1],color=blue,alpha=.56,s=.09,linewidth=0,rasterized=True)
        g.scatter(cloud[:,0],cloud[:,1],color=red,alpha=.58,s=.09,linewidth=0,rasterized=True)
        g.set(xlim=(-.32,.32),ylim=(-.32,.32),aspect='equal',xticks=[],yticks=[])
        g.set_axis_off()
        g.plot([-.295,-.195],[-.299,-.299],color='#1f3224',lw=1.4)
    for i,t in enumerate(['a  Reference','b  Remounted','c  Stale map','d  Refined map']):
        ax[i].set_title(t,fontsize=7.2,loc='left',fontweight='bold',pad=4)
    f.legend(handles=[Patch(facecolor=blue,label='Reference points'),Patch(facecolor=red,label='Current points')],
       ncol=2,loc='lower center',bbox_to_anchor=(.5,-.11),fontsize=6.8,frameon=False)
    save(f,'alignment')

def changes():
    rows=load_csv(E/'episodes.csv')
    x={k:np.array([[int(row['hold']) for row in rows if row['task']==t and row['condition']==k] for t in TASKS]) for k in ['stale','repair','sparse','oracle']}
    f,axs=plt.subplots(1,2,figsize=(7.05,2.4))
    f.subplots_adjust(wspace=.22)
    for i,(other,title) in enumerate([('stale','a   Refined versus stale'),('sparse','b   Refined versus sparse')]):
        ax=axs[i]
        tagged(ax,title)
        d=x['repair']-x[other]
        ax.imshow(d,vmin=-1,vmax=1,cmap=matplotlib.colors.ListedColormap([red,'#e5eae5',green]),interpolation='nearest',aspect='auto')
        ax.set_yticks(np.arange(len(TASKS)),LABELS if i==0 else ['']*len(TASKS))
        ax.set_xticks([0,24,49,74,99],['1000','1024','1049','1074','1099'])
        ax.set_xlabel('Reset index')
        for k in range(1,9):ax.axhline(k-.5,c='white',lw=1)
        ax.tick_params(length=0,pad=3)
        for sp in ax.spines.values():sp.set_visible(False)
    from matplotlib.patches import Patch
    f.legend(handles=[Patch(facecolor=c,label=n) for c,n in [(green,'Gain'),(red,'Loss'),('#e5eae5','Same outcome')]],
          loc='lower center',bbox_to_anchor=(.5,-.19),ncol=3,frameon=False)
    save(f,'switches')

if __name__=='__main__':
    registration()
    changes()
    handover()
    board()
    grid('misses',[(t,pt,lab) for t,task in [('object0','Product'),('goal0','Drawer'),('goal5','Plate'),('goal7','Stove')] for pt,lab in [(0,task+' · start'),(.57,'During control'),(1.,'Final state')]],3)
    if (E/'summary.json').exists():plots()
