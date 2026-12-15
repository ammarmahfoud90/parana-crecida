"""Draw matched area, coverage and threshold sensitivity from comparison.csv."""
import csv
from datetime import date

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

from scripts.summarize_vh import ROOT
from scripts.vh_check import CASES, CUTS

mpl.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "vh-check", "font.size": 10})
ink, teal, orange, gray = "#153450", "#08766F", "#BC531D", "#627585"
cmap = LinearSegmentedColormap.from_list("score", ["#eff4f5", "#94d5c6", "#00665c"])
with (ROOT / "comparison.csv").open() as f:
    data = {(r["end"], -int(r["vh_db"])): r for r in csv.DictReader(f)}
fig, (ax, cov, bars, scores) = plt.subplots(1,4,figsize=(12,7),
    gridspec_kw={"width_ratios":[2.4,1.25,4,3.6]})
fig.subplots_adjust(left=.045,right=.955,bottom=.18,top=.785,wspace=.09)
fig.text(.045,.924,"Corrientes–Goya    /    ¿Qué cambia al ajustar el umbral de radar?",
         fontsize=17,weight="bold",color=ink)
fig.text(.045,.867,"Sentinel-1 y Sentinel-2   •   Pares a ±3 días   •   Fuera del agua permanente, con HAND ≤ 10 m",
         color=gray,fontsize=11)
for a, title, lim in zip((ax,cov,bars,scores),
        ("Fin del ciclo     Altura", "Cobertura", "Detecciones a −25 dB", "Coincidencia sobre la unión (%)"),
        (1,100,100,5)):
    a.set(xlim=(0,lim),ylim=(len(CASES)-.5,-.5))
    a.axis("off")
    a.set_title(title,loc="left",color=ink,fontsize=10,weight="bold",pad=13)
for i,d in enumerate(CASES):
    r = data[d,25]
    ax.text(0,i,date.fromisoformat(d).strftime("%d/%m/%Y"),va="center",color=ink)
    ax.text(.95,i,("%.2f m"%float(r["corrientes_m"])).replace(".",","),ha="right",va="center",color=ink)
    c = float(r["coverage_at_25_pct"])
    cov.barh(i,55,height=.28,color="#e5ebee")
    cov.barh(i,.55*c,height=.28,color=gray)
    cov.text(96,i,"<1%" if 0<c<1 else f"{c:.0f}%",ha="right",va="center",color=ink,fontsize=9)
    if c < 1:
        bars.text(0,i,"Cobertura menor al 1 %" if c else "Sin referencia",va="center",color=gray)
    elif r["disagreement_pct"]:
        x = float(r["disagreement_pct"])
        bars.barh(i,100,height=.58,color=teal)
        bars.barh(i,x,height=.58,color=orange)
        pos = x/2 if x>=20 else x+10
        bars.text(pos,i,(f"{x:.1f}%").replace(".",","),ha="center",va="center",
                  color="white",fontsize=9,weight="bold")
    else:
        bars.text(0,i,"Sin detecciones comparables",va="center",color=gray)
    for j,k in enumerate(CUTS):
        v = data[d,k]["iou_pct"] if c>=1 else ""
        t = min(float(v or 0)/65,1)
        scores.barh(i,.97,left=j+.015,height=.91,color=cmap(t) if v else "#fafafa")
        scores.text(j+.5,i,("%.1f"%float(v)).replace(".",",") if v else "–",va="center",
                    ha="center",color="white" if t>.74 else ink,weight="bold" if k==25 else "normal")
for j,k in enumerate(CUTS):
    scores.text(j+.5,len(CASES)+.04,f"−{k}",ha="center",color=ink,weight="bold" if k==25 else "normal")
fig.text(.045,.101,"Altura media en Corrientes   ·   Cobertura óptica del área radar",color=gray,fontsize=9)
fig.text(.53,.101,"■  Solo radar",color=orange)
fig.text(.65,.101,"■  Ambos",color=teal)
fig.text(.828,.101,"Umbral VH (dB)",color=ink)
fig.text(.045,.046,"La barra reparte el área radar comparable. La unión incluye también las detecciones exclusivas del óptico. El guion indica cobertura inferior al 1 %.",fontsize=9,color=ink)
fig.savefig(ROOT / "comparison.svg",metadata={"Date":None})
