"""Generate the per-window chart with Python's standard library."""
from resumen import root
import csv
from html import escape

data={}
for r in csv.DictReader((root/'fechas.csv').open()):
    data.setdefault(r['cierre'],{})[r['metodo']]=r
days=sorted(data,key=lambda d:(data[d]['A']['grupo']=='control',d))
scale=50/max(1,max(abs(100*(float(r[k]["iou"])-float(r["C"]["iou"]))) for r in data.values() for k in "EFG" if r[k]["iou"] and r["C"]["iou"]))
height=176+len(days)*34
lines=[f'<svg xmlns="http://www.w3.org/2000/svg" width="900" height="{height}" viewBox="0 0 900 {height}" font-family="Arial, sans-serif" fill="#143846">', '<rect width="100%" height="100%" fill="#ffffff"/>']
def label(x,y,t,size=14,color='#153745',bold=False):
    lines.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{700 if bold else 400}">{escape(t)}</text>')
label(23,32,'¿Qué cambia al exigir una caída de señal y reconocer repeticiones?',22,bold=True)
label(23,59,'Corrientes–Goya   /   Diferencia de IoU frente a VV + VH (C), en puntos porcentuales',16)
for x,t in [(23,'Cierre'),(140,'Muestra'),(247,'IoU de C'),(360,'E · Caída'),(540,'F · Recurrencia'),(720,'G · Ampliación')]:
    label(x,98,t,14,bold=True)
for i,d in enumerate(days):
    row=data[d];a=row['C'];y=128+i*34
    if i%2==0:lines.append(f'<rect x="14" y="{y-21}" width="872" height="32" fill="#f0f5f6"/>')
    label(23,y,d);label(140,y,a['grupo'])
    if not a['iou']:continue
    label(247,y,('%.2f %%'%(100*float(a['iou']))).replace('.',','))
    for x,key in zip([360,540,720],'EFG'):
        if not row[key]['iou']:continue
        delta=100*(float(row[key]['iou'])-float(a['iou']))
        color='#007665' if delta>=0 else '#a04118'
        label(x,y,('%+.2f'%delta).replace('.',','),14,color,True)
        zero=x+108
        lines.append(f'<path stroke="#97afb7" d="M{zero} {y-14}v18"/>')
        lines.append(f'<path stroke="{color}" stroke-width="7" d="M{zero} {y-5}h{delta*scale:.3f}"/>')
label(23,height-20,'Los controles y las fechas parciales se muestran por separado del promedio principal.',14)
lines.append('</svg>')
(root/'cambios.svg').write_text('\n'.join(lines))
