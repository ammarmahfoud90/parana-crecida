"""Draw spatial diagnostics from archived areas. Requires matplotlib."""
import csv
import json
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch
from matplotlib.path import Path as Geometry
from matplotlib.colors import BoundaryNorm, ListedColormap

folder = Path("docs/august-2020")
with (folder / "cells.csv").open() as f:
    cells = list(csv.DictReader(f))
lines = json.loads(Path("data/corridors.json").read_text())["stretches"]
x, y = zip(*next(s for s in lines if s["key"] == "corrientes_goya")["centreline"])
mpl.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "aug2020", "font.size": 10})
fig, axes = plt.subplots(1, 3, figsize=(11.7, 7.5))
fig.subplots_adjust(left=.065, right=.96, bottom=.22, top=.78, wspace=.22)
ink = "#13364a"
fig.text(.045,.93,"Corrientes–Goya   /   ¿Dónde coincide el agua detectada?", weight="bold", size=17, color=ink)
fig.text(.045,.875,"14 al 25 de agosto de 2020   ·   Fuera de la máscara de agua permanente   ·   Referencia óptica a ±3 días", color=ink, size=11)
levels = [0,.1,.5,1,2,5,10,30]
cmap = ListedColormap(["#e4e9ed","#bde5df","#86cdc5","#3ca9a9","#14768f","#254779","#36194b"])
norm = BoundaryNorm(levels, cmap.N)
for ax, (key,title) in zip(axes, [("tp","Ambos sensores"), ("fp","Solo radar"), ("unpaired","Radar sin par óptico")]):
    for j in range(len(levels)-1):
        polygons = []
        for row in cells:
            if norm(float(row[key])) != j:
                continue
            a, b = float(row["west"]), float(row["south"])
            polygons.append(Geometry([(a,b),(a+.05,b),(a+.05,b+.05),(a,b+.05),(a,b)],
                                     [1,2,2,2,79]))
        if polygons:
            ax.add_patch(PathPatch(Geometry.make_compound_path(*polygons),
                                   color=cmap(j), linewidth=0))
    ax.plot(x,y,lw=1,color="#bd401c")
    for i, label in [(0,"Corrientes"),(-1,"Goya")]:
        ax.plot(x[i],y[i],"o",color=ink,ms=4)
        ax.annotate(label,(x[i],y[i]),xytext=(-5,8 if i==0 else -16),
                    textcoords="offset points",ha="right",color=ink,weight="bold")
    ax.set_aspect(1.14)
    ax.set_title(title,weight="bold",color=ink,pad=10)
    ax.set_xticks([-59.75,-59.25,-58.75],["59,75° O","59,25° O","58,75° O"])
    ax.set_yticks([-29,-28.5,-28,-27.5],["29° S","28,5° S","28° S","27,5° S"])
    ax.set(xlim=(-60,-58.45),ylim=(-29.5,-27.15))
    ax.tick_params(length=0,labelsize=8,colors=ink)
    ax.spines[:].set_visible(False)
bar = fig.colorbar(mpl.cm.ScalarMappable(norm=norm,cmap=cmap),cax=fig.add_axes([.18,.158,.64,.023]),orientation="horizontal")
bar.ax.set_xticks(levels,["0","0,1","0,5","1","2","5","10","30"])
fig.text(.5,.087,"km² detectados por celda de 0,05°   ·   La línea naranja indica el eje del río",ha="center",color=ink)
fig.text(.5,.038,"Sentinel-1 VH y Sentinel-2 MNDWI. La ausencia de un par óptico impide clasificar el desacuerdo.",ha="center",color=ink,size=9)
fig.savefig(folder/"map.svg",metadata={"Date":None})
