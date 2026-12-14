"""Relatório em texto (diário de bordo) e JSON."""
import json

SIMBOLO = {"alto": "✕", "medio": "!", "baixo": "·"}


def texto(rel) -> str:
    r = rel["resumo"]
    inv = ", ".join(f"{k}×{v}" for k, v in rel["inventario"].items()) or "nada"
    linhas = [
        "ARA 470 TIMÃO — auditor local de manifestos Kubernetes",
        "Cada pod, no seu rumo",
        f"Origem: {rel['origem']}",
        f"Documentos: {rel['documentos']} ({inv})",
        f"Achados: {r['total']} (alto {r['alto']}, médio {r['medio']}, baixo {r['baixo']})",
        f"Nota: {rel['nota']}/100 — risco {rel['risco']}",
        "",
    ]
    for a in rel["achados"]:
        linhas.append(f"[{SIMBOLO[a['severidade']]}] {a['severidade'].upper():5} {a['regra']} — {a['recurso']}")
        linhas.append(f"    {a['detalhe']}")
        linhas.append(f"    rumo: {a['correcao']}")
    if not rel["achados"]:
        linhas.append("Mar calmo: nenhum achado.")
    return "\n".join(linhas) + "\n"


def como_json(rel) -> str:
    return json.dumps(rel, ensure_ascii=False, indent=2) + "\n"
