"""Draw the conditional radar detection rate by antecedent cover and date."""
from datetime import date
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, PowerNorm

from scripts.summarize_cover import ROOT, table, CASES

mpl.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "vh-cover"})
labels = {"bare":"Suelo desnudo", "crops":"Cultivos", "grass":"Pastizales",
          "flooded_vegetation":"Vegetación inundada", "trees":"Árboles",
          "shrub":"Arbustos", "water":"Agua previa", "uncertain":"Incierta"}
data = {(r["end"], r["cover"]): r for r in [*table(True), *table()] if not r["permanent"]}
ink = "#15384a"
fig, ax = plt.subplots(figsize=(12,5.9))
fig.subplots_adjust(left=.204, right=.96, top=.69, bottom=.19)
fig.text(.035,.91,"Corrientes–Goya   /   ¿Sobre qué coberturas aparece agua solo en radar?",
         fontsize=16,color=ink,weight="bold")
fig.text(.035,.835,"Porcentaje del área sin agua óptica donde Sentinel-1 detectó agua, fuera de la máscara permanente.",
         fontsize=11,color=ink)
days = [*CASES,"all"]
ax.set(xlim=(0,9),ylim=(8,0))
ax.axis("off")
cmap = LinearSegmentedColormap.from_list("tone",["#edf4f4","#77c6bb","#116568","#0a3046"])
norm = PowerNorm(.5,vmin=0,vmax=80)
for j,d in enumerate(days):
    ax.text(j+.5,-.38,"Conjunto" if d=="all" else date.fromisoformat(d).strftime("%d/%m/%y"),
            ha="center",color=ink,fontsize=10,weight="bold" if j==8 else "normal")
for i,(key,label) in enumerate(labels.items()):
    ax.text(-.12,i+.5,label,ha="right",va="center",color=ink,fontsize=10)
    for j,d in enumerate(days):
        v = data[d,key]["radar_given_optical_dry_pct"]
        ax.add_patch(plt.Rectangle((j+.02,i+.03),.96,.94,fc=cmap(norm(v))))
        ax.text(j+.5,i+.5,("<0,1" if 0<v<.1 else f"{v:.1f}".replace(".",",")),
                ha="center",va="center",color="white" if v>20 else ink,weight="bold" if j==8 else "normal")
fig.text(.035,.10,"Más oscuro indica mayor proporción. El conjunto pondera por superficie comparable de cada clase.",color=ink)
fig.text(.035,.047,"Cobertura previa de Dynamic World   ·   Sentinel-2 a ±3 días   ·   VH < −25 dB   ·   Las cifras no equivalen a errores verificados en campo.",color=ink,fontsize=9)
fig.savefig(ROOT/"rates.svg",metadata={"Date":None})
