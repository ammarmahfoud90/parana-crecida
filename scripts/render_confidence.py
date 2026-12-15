"""Build transparent class maps with a common river axis and extent."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np

from scripts.vh_confidence import CASES
from scripts.summarize_confidence import ROOT

OUT = Path("site/data/confidence")
axes = json.loads(Path("data/corridors.json").read_text())["stretches"]
line = next(s for s in axes if s["key"] == "corrientes_goya")["centreline"]


def draw(end):
    src = Image.open(ROOT/(end + ".tif"))
    sx,sy,_ = src.tag_v2[33550]
    _,_,_,ox,oy,_ = src.tag_v2[33922]
    a = np.asarray(src)
    assert a.ndim == 2 and a.max() <= 3
    # Represent the dominant nonzero class per 5 x 5 display block.
    h,w = a.shape
    mask = np.pad(a,((0,-h%5),(0,-w%5)))
    blocks = mask.reshape(mask.shape[0]//5,5,mask.shape[1]//5,5)
    counts = np.stack([(blocks==i).sum(axis=(1,3)) for i in (1,2,3)])
    codes = np.where(counts.max(axis=0)>0,counts.argmax(axis=0)+1,0)
    colors = np.array([[0,0,0,0],[205,84,30,255],[230,173,41,255],[0,110,112,255]],dtype="uint8")
    pixels = Image.fromarray(colors[codes])
    im = Image.new("RGBA",(480,820))
    pixels = pixels.resize((296,786),Image.Resampling.NEAREST)
    im.alpha_composite(pixels,(95,17))
    draw = ImageDraw.Draw(im)
    coords = [(95+296*(x-ox)/(mask.shape[1]*sx),17+786*(oy-y)/(mask.shape[0]*sy)) for x,y in line]
    draw.line(coords,fill="#526a74",width=3)
    font = ImageFont.truetype("DejaVuSans.ttf",24)
    for i,label in ((0,"Corrientes"),(-1,"Goya")):
        x,y=coords[i]
        draw.ellipse((x-7,y-7,x+7,y+7),fill="#102f36",outline="white",width=2)
        draw.text((x-12,y),label,font=font,fill="#102f36",anchor="rm",stroke_width=3,stroke_fill="#eaf2f1")
    im.save(OUT/(end+".png"),optimize=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True,exist_ok=True)
    for day in CASES:
        draw(day)
    (OUT/"agreement.csv").write_bytes((ROOT/"agreement.csv").read_bytes())
