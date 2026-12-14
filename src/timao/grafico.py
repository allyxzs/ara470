"""Gráfico SVG gerado pelo próprio código (determinístico, byte a byte)."""
from collections import Counter
from xml.sax.saxutils import escape

from .core import demo

CORES = {"alto": "#a63d2a", "medio": "#c98a2d", "baixo": "#5d7a52"}


def gerar_svg(rel=None) -> str:
    rel = rel or demo()
    por_regra = Counter(a["regra"] for a in rel["achados"])
    sev_regra = {}
    for a in rel["achados"]:
        sev_regra[a["regra"]] = a["severidade"]
    itens = sorted(por_regra.items(), key=lambda kv: (-kv[1], kv[0]))
    largura, altura = 820, 120 + 34 * max(len(itens), 1)
    maior = max([v for _, v in itens], default=1)
    linhas = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" height="{altura}" viewBox="0 0 {largura} {altura}">',
        f'<rect width="{largura}" height="{altura}" fill="#f3ead8"/>',
        '<rect x="0" y="0" width="820" height="64" fill="#2e3d4d"/>',
        '<text x="28" y="40" font-family="Georgia,serif" font-size="24" fill="#f3ead8">ARA 470 Timão — achados por regra (demo)</text>',
        f'<text x="792" y="40" text-anchor="end" font-family="Georgia,serif" font-size="20" fill="#e8c87a">nota {rel["nota"]}/100</text>',
    ]
    y = 96
    for regra, total in itens:
        w = int(430 * total / maior)
        linhas.append(f'<text x="28" y="{y + 16}" font-family="monospace" font-size="14" fill="#2e3d4d">{escape(regra)}</text>')
        linhas.append(f'<rect x="320" y="{y}" width="{w}" height="20" fill="{CORES[sev_regra[regra]]}"/>')
        linhas.append(f'<text x="{330 + w}" y="{y + 16}" font-family="monospace" font-size="14" fill="#2e3d4d">{total}</text>')
        y += 34
    linhas.append(f'<text x="28" y="{altura - 14}" font-family="Georgia,serif" font-size="13" fill="#6b5a43">Cada pod, no seu rumo — auditoria 100% local, sem falar com cluster.</text>')
    linhas.append("</svg>")
    return "\n".join(linhas) + "\n"
