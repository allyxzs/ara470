"""CLI: demo / scan / serve / grafico / help."""
import os
import sys

from .core import ErroYaml, auditar_pasta, auditar_texto, demo
from .grafico import gerar_svg
from .report import como_json, texto
from .server import PORTA, servir

AJUDA = """ARA 470 TIMÃO — auditor local de manifestos Kubernetes
Cada pod, no seu rumo. Só lê texto local: sem cluster, sem rede,
e valor de Secret nunca é impresso.

Uso:
  bin/ara470 demo [--json]            exemplo embutido (loja)
  bin/ara470 scan <pasta|arquivo.yaml> [--json]
  bin/ara470 serve [--porta 4700]     ponte web em 127.0.0.1
  bin/ara470 grafico [caminho.svg]    regenera assets/grafico.svg
  bin/ara470 help                     esta ajuda
"""


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    comando = args[0] if args else "help"
    resto = args[1:]
    quer_json = "--json" in resto
    resto = [a for a in resto if a != "--json"]

    if comando in ("help", "--help", "-h"):
        print(AJUDA)
        return 0
    if comando == "demo":
        rel = demo()
        print(como_json(rel) if quer_json else texto(rel), end="")
        return 0
    if comando == "scan":
        if not resto:
            print("uso: bin/ara470 scan <pasta|arquivo.yaml>", file=sys.stderr)
            return 2
        alvo = resto[0]
        try:
            if os.path.isdir(alvo):
                rel = auditar_pasta(alvo)
            elif os.path.isfile(alvo):
                with open(alvo, encoding="utf-8", errors="replace") as f:
                    rel = auditar_texto(f.read(), origem=alvo)
            else:
                print(f"não encontrado: {alvo}", file=sys.stderr)
                return 2
        except ErroYaml as e:
            print(f"YAML recusado: {e}", file=sys.stderr)
            return 2
        print(como_json(rel) if quer_json else texto(rel), end="")
        return 0
    if comando == "serve":
        porta = PORTA
        if "--porta" in resto:
            porta = int(resto[resto.index("--porta") + 1])
        servir(porta)
        return 0
    if comando == "grafico":
        destino = resto[0] if resto else os.path.join(
            os.path.dirname(__file__), "..", "..", "assets", "grafico.svg")
        with open(destino, "w", encoding="utf-8", newline="\n") as f:
            f.write(gerar_svg())
        print(f"grafico escrito em {os.path.normpath(destino)}")
        return 0
    print(f"comando desconhecido: {comando}\n\n{AJUDA}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
