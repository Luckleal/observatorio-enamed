"""Desenha o contorno dos estados (malha do IBGE) como fundo do gráfico de dispersão. Gera powerbi/mapa.png.
Os limites precisam ser iguais aos dos eixos em paginas_powerbi.py."""
import json
from PIL import Image, ImageDraw
OESTE, LESTE, SUL, NORTE, PX = -80, -28, -35, 7, 60
t = json.load(open("dados/brutos/ibge/malha_uf_topojson.json", encoding="utf-8"))
tr = t.get("transform"); arcos = []
for a in t["arcs"]:
    x = y = 0; pts = []
    for p in a:
        if tr: x += p[0]; y += p[1]; pts.append((x*tr["scale"][0] + tr["translate"][0], y*tr["scale"][1] + tr["translate"][1]))
        else: pts.append(tuple(p[:2]))
    arcos.append(pts)
def anel(ids):
    r = []
    for i in ids: r += (arcos[i] if i >= 0 else arcos[~i][::-1])[1 if r else 0:]
    return [((lo - OESTE)*PX, (NORTE - la)*PX) for lo, la in r]
im = Image.new("RGB", ((LESTE - OESTE)*PX, (NORTE - SUL)*PX), "#FFFFFF"); d = ImageDraw.Draw(im); n = 0
for g in next(iter(t["objects"].values()))["geometries"]:
    n += 1
    for pol in (g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]):
        p = anel(pol[0]); d.polygon(p, fill="#E9EEF4"); d.line(p + p[:1], fill="#9AA5B4", width=4, joint="curve")
im.resize((im.width//2, im.height//2), Image.LANCZOS).save("powerbi/mapa.png", optimize=True)
print("estados:", n, "imagem:", im.width//2, im.height//2)
