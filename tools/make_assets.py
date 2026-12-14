#!/usr/bin/env python3
"""Gera assets/logo.svg, demo.gif e print.png (820×460) da saída real da demo."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from timao.core import demo  # noqa: E402

RAIZ = os.path.join(os.path.dirname(__file__), "..")
W, H = 820, 460


def fonte(tamanho, negrito=False):
    candidatos = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf" if negrito
        else "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if negrito
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for c in candidatos:
        if os.path.exists(c):
            return ImageFont.truetype(c, tamanho)
    return ImageFont.load_default()


def roda(d, cx, cy, r, giro):
    for i in range(8):
        a = math.radians(i * 45 + giro)
        d.line([cx + r * 0.55 * math.cos(a), cy + r * 0.55 * math.sin(a),
                cx + r * 1.18 * math.cos(a), cy + r * 1.18 * math.sin(a)],
               fill=(122, 74, 33), width=9)
        x, y = cx + r * 1.18 * math.cos(a), cy + r * 1.18 * math.sin(a)
        d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=(150, 96, 44), outline=(93, 58, 23), width=2)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(122, 74, 33), width=14)
    d.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], fill=(176, 138, 62), outline=(110, 82, 32), width=3)
    d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=(93, 58, 23))


def cena(rel, giro=0, revelados=99):
    img = Image.new("RGB", (W, H), (74, 52, 33))
    d = ImageDraw.Draw(img)
    for x in range(0, W, 90):  # tábuas da ponte
        d.line([x, 0, x, H], fill=(60, 42, 24), width=4)
    d.rectangle([24, 18, 796, 118], fill=(185, 210, 221), outline=(60, 42, 24), width=8)
    for x in (335, 560):
        d.rectangle([x, 18, x + 12, 118], fill=(60, 42, 24))
    d.text((44, 36), "ARA 470 · TIMÃO", font=fonte(30, True), fill=(34, 48, 61))
    d.text((44, 78), "Cada pod, no seu rumo", font=fonte(19), fill=(67, 88, 106))
    d.text((588, 78), f"nota {rel['nota']}/100", font=fonte(24, True), fill=(166, 61, 42))
    roda(d, 140, 280, 92, giro)
    # telégrafo de máquinas
    d.rectangle([700, 170, 786, 400], fill=(89, 61, 34), outline=(60, 42, 24), width=3)
    d.text((712, 182), "MÁQUINAS", font=fonte(13, True), fill=(232, 200, 122))
    ang = math.radians(-38 if rel["risco"] == "alto" else 0 if rel["risco"] == "medio" else 38)
    bx, by = 743, 350
    tx, ty = bx + 105 * math.sin(ang), by - 105 * math.cos(ang)
    d.line([bx, by, tx, ty], fill=(176, 138, 62), width=9)
    d.ellipse([tx - 15, ty - 15, tx + 15, ty + 15], fill=(122, 46, 29))
    d.text((704, 362), "PARAR", font=fonte(10, True), fill=(243, 234, 216))
    d.text((744, 378), "AVANTE", font=fonte(10, True), fill=(243, 234, 216))
    # diário de bordo
    d.rectangle([282, 140, 682, 428], fill=(247, 239, 219), outline=(60, 42, 24), width=3)
    d.line([316, 140, 316, 428], fill=(192, 138, 122), width=2)
    for y in range(176, 428, 28):
        d.line([282, y, 682, y], fill=(227, 211, 174), width=1)
    d.text((330, 150), "DIÁRIO DE BORDO", font=fonte(17, True), fill=(43, 33, 24))
    cores = {"alto": (166, 61, 42), "medio": (201, 138, 45), "baixo": (93, 122, 82)}
    y = 184
    for a in rel["achados"][:revelados]:
        if y > 398:
            break
        d.rectangle([330, y + 2, 336, y + 18], fill=cores[a["severidade"]])
        d.text((344, y), f"{a['regra']} — {a['recurso'].replace(' container ','/')}"[:44], font=fonte(13), fill=(43, 33, 24))
        y += 28
    r = rel["resumo"]
    d.text((36, 432), f"{rel['documentos']} documentos · {r['total']} achados "
                      f"(alto {r['alto']}, médio {r['medio']}, baixo {r['baixo']})",
           font=fonte(16), fill=(243, 234, 216))
    return img


def logo_svg():
    partes = ['<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240" viewBox="0 0 240 240">',
              '<rect width="240" height="240" rx="24" fill="#2e3d4d"/>']
    cx = cy = 120
    for i in range(8):
        a = math.radians(i * 45)
        partes.append(f'<line x1="{cx + 52 * math.cos(a):.1f}" y1="{cy + 52 * math.sin(a):.1f}" '
                      f'x2="{cx + 104 * math.cos(a):.1f}" y2="{cy + 104 * math.sin(a):.1f}" '
                      'stroke="#96602c" stroke-width="11" stroke-linecap="round"/>')
        partes.append(f'<circle cx="{cx + 104 * math.cos(a):.1f}" cy="{cy + 104 * math.sin(a):.1f}" r="9" fill="#b08a3e"/>')
    partes.append(f'<circle cx="{cx}" cy="{cy}" r="74" fill="none" stroke="#7a4a21" stroke-width="15"/>')
    partes.append(f'<circle cx="{cx}" cy="{cy}" r="22" fill="#b08a3e" stroke="#6e5220" stroke-width="3"/>')
    partes.append(f'<circle cx="{cx}" cy="{cy}" r="7" fill="#5d3a17"/></svg>')
    return "\n".join(partes) + "\n"


def main():
    rel = demo()
    assets = os.path.join(RAIZ, "assets")
    os.makedirs(assets, exist_ok=True)
    with open(os.path.join(assets, "logo.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write(logo_svg())
    cena(rel).save(os.path.join(assets, "print.png"))
    quadros = [cena(rel, giro=g, revelados=n)
               for g, n in [(0, 0), (18, 3), (36, 6), (54, 9), (72, 11), (90, 11)]]
    quadros[0].save(os.path.join(assets, "demo.gif"), save_all=True,
                    append_images=quadros[1:], duration=650, loop=0)
    print("assets gerados: logo.svg, print.png, demo.gif (820×460)")


if __name__ == "__main__":
    main()
