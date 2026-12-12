import json
from analyze import HERE,E,TASKS,LABELS,load_csv
def build():
    labels=dict(zip(TASKS,LABELS))
    obj=['Alphabet soup','Cream cheese','Salad dressing','BBQ sauce','Ketchup','Tomato sauce','Butter','Milk','Chocolate pudding','Orange juice']
    spatial=['Between plate and ramekin','Next to ramekin','At table center','On cookie box','In top drawer','On ramekin','Next to cookie box','On stove','Next to plate','On cabinet']
    goal=['Middle drawer','Bowl to stove','Bottle to cabinet','Open and load drawer','Bowl to cabinet','Plate to stove front','Cheese into bowl','Switch on stove','Bowl to plate','Bottle to rack']
    live={}
    for entry in load_csv(E/'live.csv'):
        t=entry['task']
        d=json.loads((HERE/'logs'/t/'trace.json').read_text())
        part='core' if t in TASKS else t[:-1]
        name=labels[t] if t in TASKS else {'object':obj,'spatial':spatial,'goal':goal}[part][int(t[-1])]
        notes=[[u['step'],v['request']['note']] for u,v in zip(d['history'],d['history'][1:]) if 'rows' in v['request'] and 'error' not in v['request']]
        live[t]=dict(suite=part,name=name,notes=notes,goal=entry['goal'].split('. End with stable')[0].rstrip('.')+'.',
                    hold=int(entry['hold']),steps=int(entry['steps']))
    summary=json.loads((E/'summary.json').read_text())
    data=dict(live=live,labels=labels,summary=summary,blind=load_csv(E/'blind.csv'),matched=load_csv(E/'matched.csv'))
    (HERE/'docs/data.js').write_text('window.FIELD='+json.dumps(data,ensure_ascii=False)+';\n')
if __name__=='__main__':build()
