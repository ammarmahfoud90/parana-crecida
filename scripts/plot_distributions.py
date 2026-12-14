"""Rebuild the SVG and evaluation from archived half-dB bins using Python only."""
import json
from collections import Counter
from pathlib import Path
from statistics import mean

DOCS = Path("docs")
NAMES = {"posadas_ita_ibate": "Posadas – Itá Ibaté",
         "ita_ibate_corrientes": "Itá Ibaté – Corrientes",
         "la_paz_parana": "La Paz – Paraná",
         "parana_villa_constitucion": "Paraná – Villa Constitución",
         "corrientes_goya": "Corrientes – Goya"}


def distribution(bins, label, axis):
    counts = Counter()
    for c, vh, vv, area in bins:
        if c == label:
            counts[(vh, vv)[axis]] += area
    return counts


def overlap(fp, tp):
    return sum(min(fp[i] / fp.total(), tp[i] / tp.total()) for i in fp)


def score(r, cutoff):
    f, t = r["vv"]
    fp, tp = [sum(v for i, v in h.items() if i / 2 < cutoff) for h in (f, t)]
    water = t.total() + r["fn"]
    return [tp / (water + fp), 1 - fp / f.total(), 1 - tp / t.total(),
            abs(tp + fp - water) / 1e6]


def evaluate(rows):
    for year in sorted({r["day"][:4] for r in rows}):
        train = [r for r in rows if not r["day"].startswith(year)]
        options = [float("inf")] + [i / 2 for i in range(-20, -65, -1)]
        cut = max(options, key=lambda x: mean(score(r, x)[0] for r in train))
        for r in rows:
            if r["day"].startswith(year):
                r["cut"] = cut
                r["test"] = score(r, cut)
                r["base"] = score(r, float("inf"))


def draw(rows):
    ink, gray, orange, blue = "#15334b", "#486276", "#bf4613", "#0069a3"
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1450" height="1810" '
           'font-family="DejaVu Sans, sans-serif"><rect width="1450" height="1810" fill="#edf3f6"/>']
    def text(x, y, s, size=17, color=ink, weight=400):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}">{s}</text>')

    def path(d, color, width=1, fill="none"):
        svg.append(f'<path d="{d}" stroke="{color}" stroke-width="{width}" fill="{fill}"/>')

    text(34, 49, "Paraná   /   ¿Qué banda distingue mejor las detecciones de agua?", 32, ink, 700)
    text(36, 84, "Solo se comparan píxeles clasificados como agua por el radar actual. Menor solapamiento indica mayor separación.", 20, gray)
    text(36, 122, "●  Solo radar", 20, orange, 700)
    text(260, 122, "●  Radar y óptico", 20, blue, 700)
    text(36, 169, "Tramo y fecha óptica", 20, ink, 700)
    text(343, 169, "VH   /   solapamiento", 20, ink, 700)
    text(702, 169, "VV   /   solapamiento", 20, ink, 700)
    text(1050, 169, "Dispersión   /   VH frente a VV", 20, ink, 700)
    for idx, r in enumerate(rows):
        y = 187 + idx * 187
        svg.append(f'<rect x="22" y="{y}" width="1406" height="178" rx="12" fill="white"/>')
        text(38, y+50, NAMES[r["key"]], 18, ink, 700)
        text(38, y+80, "/".join(reversed(r["day"].split("-"))), 18, gray)
        text(38, y+119, f'Corte VV evaluado: {r["cut"]:g} dB', 16)
        text(38, y+145, f'IoU    {r["base"][0]:.3f}  →  {r["test"][0]:.3f}'.replace(".", ","), 17)
        for k, x, low, high in [("vh", 345, -38, -25), ("vv", 703, -32, -8)]:
            fp, tp = r[k]
            ov = overlap(fp, tp)
            text(x+99, y+25, f"{100*ov:.1f} %".replace(".", ","), 19, ink, 700)
            def xx(i):
                return x + round(284 * (i / 2 - low) / (high - low))
            for p in (0, 20, 40):
                path(f"M{x} {y+138-p*2.6}h284", "#c9d7de")
                if k == "vh":
                    text(x-42, y+143-p*2.6, f"{p}%", 13, gray)
            for h, color in ((tp, blue), (fp, orange)):
                d = f"M{x} {y+138}"
                for i in range(low*2, high*2):
                    top = y+138-round(260*h[i]/h.total())
                    d += f"V{top}H{xx(i+1)}"
                path(d, color, 2.5)
            for v in (low, high):
                text(xx(2*v)-12, y+162, v, 15, gray)
            text(x+132, y+162, "dB", 14, gray)

        for left, c, color in [(1060, 1, orange), (1246, 3, blue)]:
            path(f"M{left} {y+23}v115h146", "#a5b9c3")
            text(left, y+160, "−32", 14, gray)
            text(left+107, y+160, "−8", 14, gray)
            text(left+55, y+160, "VV", 14, gray)
            if c == 1:
                text(left-36, y+32, "−25", 14, gray)
                text(left-36, y+138, "−38", 14, gray)
                text(left-36, y+85, "VH", 14, gray)
            total = r["vv"][c//2].total()
            points = Counter()
            for label, h, v, m in r["bins"]:
                if label == c:
                    points[h//2, v//2] += m
            for (h, v), m in points.items():
                if -38 <= h < -25 and -32 <= v < -8 and m / total >= 0.001:
                    u = left+round((v+32.5)*146/24)
                    w = y+138-round((h+38.5)*115/13)
                    radius = round(12*(m/total)**0.5, 1)
                    svg.append(f'<circle cx="{u}" cy="{w}" r="{radius}" fill="{color}"/>')
    text(33, 1721, "Histogramas: porcentaje de superficie por clase en intervalos de 0,5 dB. Dispersión: área del punto proporcional a la fracción de cada clase en celdas de 1 dB.", 16, gray)
    text(33, 1752, "Se omiten puntos por debajo del 0,1 % y las colas fuera de los ejes. Los cálculos usan todos los intervalos. Los cortes se eligieron sin usar el año evaluado.", 16, gray)
    text(33, 1783, "Sentinel-1 y Sentinel-2   /   Fuera del agua permanente   /   Escala de cálculo de 60 m", 16, ink, 700)
    return "".join(svg) + "</svg>"


if __name__ == "__main__":
    source = json.loads((DOCS / "radar-triplets.json").read_text())["rows"]
    rows = json.loads((DOCS / "radar-bins.json").read_text())
    for r in rows:
        old = next(s for s in source if (s["key"], s["day"]) == (r["key"], r["day"]))
        r["fn"] = old["fn"]["area"] * 1e6
        for j, k in enumerate(("vh", "vv")):
            r[k] = [distribution(r["bins"], label, j) for label in (1, 3)]
    evaluate(rows)
    for r in rows:
        print(r["day"], r["key"], overlap(*r["vh"]), overlap(*r["vv"]), r["cut"], r["test"])
    (DOCS / "radar-distributions.svg").write_text(draw(rows), encoding="utf-8")
