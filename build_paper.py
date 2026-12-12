"""Build tables directly from the checked artifacts. Run from the project root."""
from analyze import *
import typst,sys
import statistics
from collections import Counter
def table(path,head,rows,widths,font=8.5,pad=4):
    text=[f'#text(size:{font}pt)[#table(columns: ({widths}), align:(left,'+'right,'*(len(head)-1)+f'), stroke:none,inset:(x:3pt,y:{pad}pt),fill:(x,y)=>if y==0 {{rgb("#e8f2ea")}} else if calc.even(y) {{rgb("#f6f8f6")}} else {{white}},table.hline(stroke:.65pt),']
    if path in ('object','spatial','goal'):text[0]=text[0].replace('align:(left,right,','align:(left,left,')
    text.append('table.header('+','.join('[*'+s+'*]' for s in head)+'),')
    for row in rows:
        assert len(row)==len(head)
        text.append(','.join('['+str(s)+']' for s in row)+',')
    text.append('table.hline(stroke:.65pt))]')
    p=HERE/'paper/tables'
    p.mkdir(exist_ok=True)
    (p/(path+'.typ')).write_text('\n'.join(text))
def tables():
    s=json.loads((E/'summary.json').read_text())
    p=s['per_task']
    table('core',['Task','Tape','Clean','Stale','Sparse','Refined','Oracle'],
        [[lab]+[p[t][c] for c in CONDS] for t,lab in zip(TASKS,LABELS)]+
        [['*Mean (%)*']+[f"*{s['by_condition'][c]['estimate']*100:.1f}*" for c in CONDS]],
        '1.65fr,1fr,1fr,1fr,1fr,1fr,1fr',8.4,2.9)
    parts=load_csv(E/'components.csv')
    main=load_csv(E/'episodes.csv')
    data=parts+main
    a=[]
    for c,name in [('oracle','Exact pose'),('sparse','Full sparse residual'),('rot','Rotation only'),('trans','Translation only'),('repair','Refined residual')]:
        v=lambda t:[r for r in data if r['task']==t and r['condition']==c]
        d=v('Door')
        n=v('NutAssemblyRound')
        a.append([name,sum(int(r['hold']) for r in d),sum(int(r['hold']) for r in n),sum(int(r['steps'])==52 for r in n)])
    table('split',['Calibration','Door','Round nut','Nut search exits'],a,'2.1fr,1fr,1fr,1.3fr',8.8,3.2)
    live=load_csv(E/'live.csv')
    table('live',['Task','Moves','Ticks','Simulated s','Passing ticks','Final hold'],
       [[lab,r['moves'],r['steps'],f"{int(r['steps'])/20:.2f}",r['positive_ticks'],'Pass' if int(r['hold']) else 'Fail']
        for lab,r in zip(LABELS,live)],'1.5fr,.8fr,.8fr,1fr,1.1fr,.9fr',9.2,3.5)
    for i,part in enumerate(['object','spatial','goal']):
        start=9+10*i
        table(part,['ID','Instruction','Moves','Ticks','Any','Held'],
             [[j,r['goal'].split('. End with')[0].capitalize(),r['moves'],r['steps'],'Yes' if int(r['ever']) else 'No','Yes' if int(r['hold']) else '*No*']
             for j,r in enumerate(live[start:start+10])],'5%,60%,10%,9%,8%,8%',8.6,3.1)
    names=['Tape','Clean','Stale','Sparse','Refined','Oracle']
    entries=[]
    for c,name in zip(CONDS,names):
        a=s['by_condition'][c]
        entries.append([name,a['ever'],a['final'],a['held'],f"{a['families']*100:.1f}",f"{a['median_ticks']:.0f}",f"{a['mean_images']:.2f}"])
    table('cost',['Condition','Any','Final','Held','Family %','Ticks','Views'],entries,'1.3fr,1fr,1fr,1fr,1fr,1fr,1fr',9,3.8)
    entries=[]
    for name,x in zip(['Refined − stale','Sparse − stale','Refined − sparse','Refined − oracle','Oracle − clean','Clean − tape'],s['contrast'].values()):
        entries.append([name,x['wins'],x['losses'],x['both'],x['neither'],f"{100*x['estimate']:+.2f}",f"{100*x['low']:.2f} to {100*x['high']:.2f}"])
    table('switch',['Contrast','Gain','Loss','Both','Neither','Δ (pp)','95% interval'],entries,'1.9fr,.75fr,.75fr,.75fr,.85fr,.9fr,1.6fr',8.6,4)
    b=E/'blind.csv'
    if b.exists():
        rows=load_csv(b)
        def get(t,c):return next(r for r in rows if r['task']==t and r['condition']==c)
        lines=[]
        for lab,t in zip(LABELS,TASKS):
            x,y=get(t,'stale'),get(t,'repair')
            lines.append([lab,x['seed'],x['id'][4],y['id'][4],x['steps'],y['steps'],'Pass' if int(x['hold']) else '*Fail*','Pass' if int(y['hold']) else '*Fail*'])
        table('blind',['Task','Seed','S ID','R ID','S ticks','R ticks','Stale','Refined'],lines,'1.65fr,.9fr,.7fr,.7fr,.9fr,.9fr,.9fr,1fr',8.9,4)
def compile_doc(name):
    pdf,warnings=typst.compile_with_warnings('paper/'+name+'.typ',root='.')
    for warning in warnings: print(warning)
    (HERE/'docs'/'FieldRUA.pdf').write_bytes(pdf)
if __name__=='__main__':
    tables()
    if '--tables-only' not in sys.argv: compile_doc('main')
