"""Render IoU differences in the eight low-stage windows."""
from datetime import date

import matplotlib as mpl
import matplotlib.pyplot as plt

from scripts.summarize_holdout import ROOT, summarize

mpl.rcParams.update({"svg.fonttype":"none", "svg.hashsalt":"vh-holdout"})
data = {(r["end"], r["policy"]): r for r in summarize() if r["corrientes_m"] < 2}
dates = sorted({d for d,k in data})
ink, teal, amber = "#14324b", "#007268", "#ae510e"
fig, ax = plt.subplots(figsize=(10.4,5.7))
fig.subplots_adjust(left=.17, right=.95, bottom=.19, top=.74)
fig.text(.035,.91,"Corrientes–Goya   /   ¿Dónde mejora el ajuste en bajante?",color=ink,weight="bold",size=16)
fig.text(.035,.84,"Cambio de coincidencia con Sentinel-2 (IoU) frente a −25 dB, en puntos porcentuales", color=ink,size=11)
fig.text(.035,.78,"■  −26 dB en todo el corredor",color=amber,weight="bold")
fig.text(.42,.78,"■  −26 dB solo entre 44° y menos de 45°",color=teal,weight="bold")
ax.set_xlim(-6.8,6.8)
ax.set_ylim(len(dates)-.5,-.5)
ax.set_yticks(range(len(dates)),[date.fromisoformat(d).strftime("%d/%m/%Y") for d in dates])
ax.tick_params(length=0, colors=ink, pad=7)
ax.spines[:].set_visible(False)
ax.set_axisbelow(True)
ax.grid(axis="x",color="#e6edf2")
ax.axvline(0,color=ink,lw=.9)
for i,d in enumerate(dates):
    for p,dy,color in [("stage",-.2,amber),("joint",.2,teal)]:
        x = data[d,p]["delta_pp"]
        ax.barh(i+dy,x,height=.28,color=color)
        ax.text(x+(.11 if x>0 else -.11),i+dy,f"{x:+.2f}".replace(".",","),
                color=color,va="center",ha="left" if x>0 else "right",size=9,weight="bold")
fig.text(.035,.045,"Altura de Corrientes inferior a 2 m. La cobertura óptica de las detecciones originales varió entre 46 % y 96 %.",color=ink,size=9)
fig.savefig(ROOT/"changes.svg", metadata={"Date":None})
