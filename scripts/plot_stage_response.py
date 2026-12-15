"""Draw the archived comparative scatterplots with matplotlib."""
import csv
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt

folder = Path("docs/corrientes-goya")
mpl.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "corrientes-goya",
                     "font.family": "DejaVu Sans", "font.size": 10})
with (folder / "pairs.csv").open(encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

fig, axes = plt.subplots(1, 2, figsize=(11.4, 5.9), sharey=True)
fig.subplots_adjust(left=.09, right=.97, bottom=.22, top=.73, wspace=.1)
ink = "#13364a"
fig.text(.05, .91, "Corrientes–Goya  |  Altura del río y agua fuera de la máscara permanente",
         weight="bold", fontsize=15, color=ink)
fig.text(.05, .85, "31 ventanas de Sentinel-1  ·  noviembre de 2025 a diciembre de 2026  ·  superficie en km²",
         color="#435868", fontsize=11)
for ax, gauge in zip(axes, ("Corrientes", "Goya")):
    group = [r for r in rows if r["gauge"] == gauge]
    ax.set_title(gauge, loc="left", color=ink, weight="bold")
    ax.set(xlim=(1.4, 7.7), ylim=(0, 1690), xlabel="Altura media en días de adquisición (m)")
    ax.set_yticks(range(0, 1501, 250))
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=7, colors=ink)
    ax.grid(axis="y", color="#dbe5e7")
    ax.set_axisbelow(True)
    for i, r in enumerate(group):
        x, y = float(r["stage_m"]), float(r["outside_km2"])
        if i < 25:
            ax.scatter(x, y, color="#007c82", s=37, alpha=.65, edgecolor="white", linewidth=.5)
        else:
            ax.scatter(x, y, color="#bc491e", s=49, marker="D", zorder=4)
            dx, dy = [(-15,11),(-9,10),(7,8),(-34,10),(-45,-16),(-15,-19)][i-25]
            ax.annotate(r["end"][8:]+"/"+r["end"][5:7], (x,y), xytext=(dx,dy),
                        textcoords="offset points", color=ink, fontsize=9)
fig.text(.06, .075, "●  Primeras 25 ventanas", color="#007c82", weight="bold")
fig.text(.36, .075, "◆  Últimas 6 ventanas • fecha de cierre (día/mes)", color="#bc491e", weight="bold")
fig.text(.06, .025, "Fuente: INA y Sentinel-1. La superficie del tramo es la misma en ambos gráficos. Cada estación tiene su propio cero.", color=ink, fontsize=9)
fig.savefig(folder / "stage-area.svg", metadata={"Date": None})
