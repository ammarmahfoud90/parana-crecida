"""Draw six overview maps of dominant confidence and detected area."""
from datetime import date
import json
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np

from scripts.summarize_confidence import ROOT, CASES

mpl.rcParams.update({"svg.fonttype":"none", "svg.hashsalt":"confidence"})
ink = "#12334a"
colors = ["#d05720","#e6b133","#006f75"]
lines = json.loads(Path("data/corridors.json").read_text())["stretches"]
x,y = zip(*next(s for s in lines if s["key"] == "corrientes_goya")["centreline"])
fig, axes = plt.subplots(2,3,figsize=(10.5,10.4))
fig.subplots_adjust(left=.045,right=.96,top=.837,bottom=.102,wspace=.02,hspace=.28)
fig.text(.05,.95,"Corrientes–Goya   /   Confianza en las detecciones de agua",color=ink,size=17,weight="bold")
fig.text(.05,.912,"Sentinel-1   ·   Fuera del agua permanente   ·   Seis ciclos de 12 días identificados por su cierre",color=ink,size=11)
for i,title in enumerate(["Baja","Media","Alta"]):
    fig.text(.05+.135*i,.874,"●  "+title,color=colors[i],size=12,weight="bold")
fig.text(.51,.874,"La línea gris indica el eje del Paraná.",color=ink,size=10)
for ax,d in zip(axes.flat, CASES):
    _,_,cells = json.loads((ROOT/(d+".json")).read_text())
    z = np.array(cells)
    areas = z[:,2:]
    total = areas.sum(axis=1)
    ax.plot(x,y,color="#8296a6",lw=.85,zorder=0)
    for k,col in enumerate(colors):
        use = areas.argmax(axis=1)==k
        ax.scatter((z[use,1]+.5)/40, (z[use,0]+.5)/40,s=2+3.2*total[use],
                   color=col,linewidths=0,rasterized=True)
    for j,name in [(0,"Corrientes"),(-1,"Goya")]:
        ax.scatter(x[j],y[j],s=12,color=ink,zorder=4)
        ax.annotate(name,(x[j],y[j]),xytext=(-26,6 if j==0 else -10),
                    textcoords="offset points",ha="right",size=9,color=ink,bbox=dict(facecolor="white",edgecolor="none",pad=.5))
    ax.set_title(date.fromisoformat(d).strftime("%d/%m/%Y"),size=12,weight="bold",color=ink)
    ax.set_aspect(1.14)
    ax.set(xlim=(-60,-58.35),ylim=(-29.53,-27.1))
    ax.axis("off")
    for i,v in enumerate(areas.sum(axis=0)):
        ax.text(.17+.33*i,-.035,f"{100*v/total.sum():.1f} %".replace(".",","),
                ha="center",transform=ax.transAxes,color=colors[i],weight="bold",size=10)
fig.text(.05,.05,"Cada punto resume una celda de 0,025°. El tamaño indica superficie detectada y el color, la clase predominante.",color=ink,size=10)
fig.text(.05,.024,"Los porcentajes corresponden al área de cada clase. Para examinar los píxeles, usar los GeoTIFF.",color=ink,size=10)
fig.savefig(ROOT/"map.png",dpi=155)
