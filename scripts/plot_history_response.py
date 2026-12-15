"""Run after scripts.history_response, with Matplotlib installed."""
import csv
from datetime import date

import matplotlib as mpl
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from scripts.history_response import ROOT

mpl.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "vh-history",
                     "font.family": "DejaVu Sans", "font.size": 10, "path.simplify": True})
ink = "#143447"
fig, axes = plt.subplots(3, 1, figsize=(12, 7.6), sharex=True)
fig.subplots_adjust(left=.083, right=.97, bottom=.14, top=.83, hspace=.51)
fig.text(.045, .93, "Corrientes–Goya   /   Nivel del río y superficie detectada por radar",
         fontsize=17, weight="bold", color=ink)
fig.text(.045, .882, "Enero de 2016 a diciembre de 2026    ·    Sentinel-1 VH    ·    Agua abierta fuera de la máscara permanente",
         color="#48636c", fontsize=11)


def draw(ax, label, x, y, color):
    ax.plot(x, y, color=color, lw=1.4, marker="o", markersize=2.5)
    ax.set_title(label, loc="left", fontsize=11, color=ink, weight="bold")
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", color="#dce5e8")
    ax.tick_params(length=0, pad=6, colors=ink)
    ax.set_axisbelow(True)
    ax.spines[:].set_visible(False)


with (ROOT/"daily.csv").open() as f:
    daily = list(csv.DictReader(f))
with (ROOT/"corridor.csv").open() as f:
    full = list(csv.DictReader(f))
with (ROOT/"fixed68.csv").open() as f:
    fixed = list(csv.DictReader(f))
days = [date.fromisoformat(r["end"]) for r in full]
series = {r["day"]:float(r["26261"]) for r in daily if r["26261"]}
draw(axes[0], "Altura en Corrientes al cierre de cada ventana (m)", days,
     [series.get(str(d)) for d in days], "#18659b")
for ax, rows, title, color in [
    (axes[1], full, "Corredor completo (km² de agua)", "#087873"),
    (axes[2], fixed, "Zona fija de la órbita 68 (km² de agua)", "#a44920")]:
    draw(ax, title, days, [float(r["outside_km2"]) if r["outside_km2"] else None
                          for r in rows], color)
gap = axes[1]
gap.axvspan(date(2022,1,1), date(2025,5,20), color="#eef2f5", zorder=-1)
gap.text(date(2023,9,1), 685, "Cobertura inferior al 95 %", ha="center", color="#425e71")
axes[-1].xaxis.set_major_locator(mdates.YearLocator())
axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
axes[-1].set_xlim(date(2015,11,1), date(2026,12,31))
fig.text(.045, .051, "Los cortes indican falta de datos válidos. Cada panel tiene su propia escala. La zona fija se superpone al corredor.",
         color=ink)
fig.text(.045, .021, "Fuentes: INA y Sentinel-1. Los ajustes estadísticos usan las alturas de los días de adquisición.", color=ink, fontsize=9)
fig.savefig(ROOT/"history.svg", metadata={"Date":None})
