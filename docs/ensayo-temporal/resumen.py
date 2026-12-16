"""Recalculate the trial tables using only the Python standard library."""
import json,csv
from pathlib import Path
from statistics import mean,median
from math import isclose
root=Path(__file__).resolve().parent
def div(a,b):
    return a/b if b else None
def classify(end,v):
    assert 0<=v['paired']<=v['common']+.001<=v['full']+.002
    for key in ('recent','history','repeat','fallback'):
        assert 0<=v[key]<=v['paired']+.001
    assert v['repeat']<=v['recent']+.001
    assert v['fallback']+v['history']<=v['paired']+.001
    cov=div(v['paired'],v['common'])
    for prefix in ['tp','fp']:
        for a,b in [('C','E'),('C','F'),('F','E'),('G','F')]:
            assert v[b+'_'+prefix]<=v[a+'_'+prefix]+.001
    assert sum(v['F_'+k]-v['E_'+k] for k in ['tp','fp'])<=v['repeat']+.001
    for method in 'ACEFG':
        tp,fp,fn=[v[method+'_'+k] for k in ('tp','fp','fn')]
        assert min(tp,fp,fn)>=0 and tp+fp+fn<=v['paired']+.001
        assert isclose(tp+fn,v['reference'],abs_tol=.001)
        group=('control' if end in ('2020-08-25','2026-11-10') else
               'principal' if cov and cov>=.4 else 'parcial' if cov else 'sin_par')
        yield dict(cierre=end,grupo=group,metodo=method,cobertura=cov,area=v['paired'],historial=div(v['history'],v['paired']),recientes=div(v['recent'],v['paired']),referencia=v['reference'],
                   ambos=tp,solo_radar=fp,solo_optico=fn,iou=div(tp,tp+fp+fn),precision=div(tp,tp+fp),
                   sensibilidad=div(tp,tp+fn),sesgo=fp-fn,error_abs=abs(fp-fn))
def write(name,rows):
    with (root/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
        w.writeheader()
        for r in rows:w.writerow({k:round(v,7) if isinstance(v,float) else v for k,v in r.items()})
def run():
    data=json.loads((root/'areas.json').read_text())
    rows=[r for day,v in sorted(data.items()) for r in classify(day,v)]
    write('fechas.csv',rows)
    out=[]
    for group,gs in [('principal',['principal']),('todas',['principal','parcial']),('control',['control']),('historial90',['principal'])]:
        pool=[r for r in rows if r['grupo'] in gs and (group!='historial90' or (r['historial'] or 0)>=.90)]
        for m in 'ACEFG':
            sub=[r for r in pool if r['metodo']==m]
            if not sub:continue
            stat=dict(grupo=group,metodo=m,n=len(sub))
            for field in ['iou','precision','sensibilidad','sesgo','error_abs','solo_radar','solo_optico']:
                a=[r[field] for r in sub if r[field]!=None]
                stat[field]=mean(a) if a else None
                stat['n_'+field]=len(a)
            out.append(stat)
    write('medias.csv',out)

def paired():
    data=json.loads((root/'areas.json').read_text())
    cases={d:{r['metodo']:r for r in classify(d,v)} for d,v in data.items()}
    changes=[]
    for group in ('principal','todas'):
        for ref,trial in [('A','C'),('A','E'),('A','F'),('A','G'),('C','E'),('C','F'),('C','G'),('E','F'),('F','G')]:
            for field in ('iou','precision','sensibilidad','error_abs'):
                diffs=[]
                for d,obs in sorted(cases.items()):
                    if obs[ref]['grupo']!='principal' and not (group=='todas' and obs[ref]['grupo']=='parcial'):continue
                    left,right=obs[ref][field],obs[trial][field]
                    if None not in (left,right):diffs.append(right-left)
                if len(diffs)<2:continue
                loo=[mean(diffs[:i]+diffs[i+1:]) for i in range(len(diffs))]
                changes.append(dict(grupo=group,delta=trial+'-'+ref,variable=field,n=len(diffs),
                    media=mean(diffs),mediana=median(diffs),mejor=sum(x<0 if field=='error_abs' else x>0 for x in diffs),
                    iguales=diffs.count(0),sin_una_min=min(loo),sin_una_max=max(loo)))
    if changes:write('diferencias.csv',changes)


def transitions():
    """Area changed relative to preceding nested rule, in square km."""
    data=json.loads((root/'areas.json').read_text())
    out=[]
    for end,v in sorted(data.items()):
        group=next(classify(end,v))['grupo']
        for old,new,sign in [('C','E',-1),('E','F',1),('F','G',1)]:
            water=sign*(v[new+'_tp']-v[old+'_tp'])
            dry=sign*(v[new+'_fp']-v[old+'_fp'])
            out.append(dict(cierre=end,grupo=group,paso=old+new,accion='agrega' if sign==1 else 'retira',
                            agua_optica=water,seco_optico=dry,total=water+dry,
                            fraccion_agua=div(water,water+dry)))
    write('cambios.csv',out)

if __name__=='__main__':
    run()
    paired()
    transitions()
