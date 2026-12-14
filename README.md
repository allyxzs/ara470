![ARA 470 Timão em ação](assets/demo.gif)

# ARA 470 · Timão

<img src="assets/logo.svg" width="96" align="right" alt="Timão de madeira">

**Cada pod, no seu rumo.**

Auditor **local e privado** de manifestos Kubernetes, da família ARA 4xx:
ferramentas de dev que rodam na sua máquina, sem mandar código pra nuvem.
O Timão lê os YAML do disco com um parser próprio de subconjunto (sem
PyYAML, só stdlib do Python), inventaria o que há a bordo e aponta o que
pode afundar o deploy — **sem falar com cluster, sem rede, e sem nunca
imprimir valor de Secret** (só os nomes das chaves).

![Ponte de comando do Timão](assets/print.png)

## O que ele detecta

- container sem `resources.requests`/`limits`;
- imagem com tag `latest`, sem tag ou sem digest;
- rodando como root (`runAsUser: 0`), sem `runAsNonRoot`, ou `privileged`;
- sem `livenessProbe`/`readinessProbe` (Job/CronJob são poupados);
- Deployment com réplica única; réplicas sem PodDisruptionBudget no conjunto;
- Service cujo `selector` não casa com os labels de nenhum workload (órfão);
- Ingress sem `spec.tls`;
- Secret com valores em texto no manifesto (o valor **nunca** é impresso);
- namespace `default`/ausente, `hostNetwork`, `hostPID`, volume `hostPath`.

Cada achado vem com severidade (alto/médio/baixo), evidência e o "rumo":
a correção sugerida. A nota vai de 0 a 100 (alto −12, médio −6, baixo −2).

## Demo

```console
$ ./bin/ara470 demo
ARA 470 TIMÃO — auditor local de manifestos Kubernetes
Cada pod, no seu rumo
Origem: exemplo embutido (loja)
Documentos: 5 (Deployment×2, Ingress×1, Secret×1, Service×1)
Achados: 11 (alto 3, médio 6, baixo 2)
Nota: 24/100 — risco alto

[✕] ALTO  roda-root — Deployment/loja-web container web
    runAsUser: 0 (root)
    rumo: rode com usuário não-root (runAsUser > 0, runAsNonRoot: true)
[✕] ALTO  service-orfao — Service/loja-web
    selector {'app': 'loja'} não casa com labels de nenhum workload
    rumo: corrija o selector ou os labels do template
[✕] ALTO  secret-em-texto — Secret/banco
    valores no manifesto (chaves: senha, usuario) — valor não impresso
    rumo: mova para cofre/SealedSecret/ExternalSecret e rotacione o exposto
...
```

A loja da demo também está em [`exemplo/loja.yaml`](exemplo/loja.yaml):
`./bin/ara470 scan exemplo` reproduz os mesmos 11 achados e a nota 24.

## Como rodar

Requer Python 3.10+ (só stdlib, zero dependências).

```console
./bin/ara470 demo [--json]              # exemplo embutido
./bin/ara470 scan <pasta|arquivo.yaml> [--json]
./bin/ara470 serve                      # ponte web em http://127.0.0.1:4700
./bin/ara470 grafico                    # regenera assets/grafico.svg
./bin/ara470 help
make test                               # suíte unittest
```

## Ponte web e API

`serve` sobe **só em 127.0.0.1:4700** uma ponte de comando de navio
antigo: timão de madeira que gira para filtrar por severidade, telégrafo
de máquinas de latão (PARAR/DEVAGAR/AVANTE conforme o risco), vigias
redondas com rebites por tipo de recurso e o diário de bordo pautado com
os achados. Dá para colar um manifesto e auditar na hora — ele não sai
da máquina. Página única, offline, sem CDN nem fontes externas.

| Rota | Método | Resposta |
| --- | --- | --- |
| `/` | GET | a ponte de comando |
| `/api/saude` | GET | `{"ok": true, ...}` |
| `/api/demo` | GET | relatório da demo em JSON |
| `/api/scan` | POST `{"texto": "<yaml>"}` ou `{"pasta": "<caminho>"}` | relatório em JSON |

Erros seguem o padrão da família: 400 (entrada inválida), 404 (rota
desconhecida), 405 (método errado na rota).

## Gráfico

![Achados por regra](assets/grafico.svg)

`assets/grafico.svg` é gerado pelo próprio código (`bin/ara470 grafico`)
e conferido byte a byte nos testes e no CI.

## Estrutura

```
bin/ara470            lançador executável
src/timao/core.py     parser YAML de subconjunto + regras de auditoria
src/timao/report.py   diário de bordo em texto/JSON
src/timao/web.py      ponte de comando (HTML/CSS/JS offline)
src/timao/server.py   servidor 127.0.0.1:4700 e API JSON
src/timao/grafico.py  gráfico SVG determinístico
src/timao/cli.py      demo/scan/serve/grafico/help
tests/test_timao.py   14 testes (parser, regras, segredo, API, gráfico)
tools/make_assets.py  gera logo.svg, demo.gif e print.png via PIL
exemplo/loja.yaml     os manifestos da demo
```

## Limitações honestas

- O parser é um **subconjunto** de YAML (mapas, listas, fluxo `{}`/`[]`,
  blocos `|`/`>`, multi-documento). Âncoras/aliases e tags exóticas não
  são suportados; tabulação na indentação é recusada com erro claro.
- É auditoria **textual e local**: não valida contra o schema da API do
  Kubernetes, não conhece o estado do cluster e não substitui
  kube-linter, policy engine (OPA/Kyverno) nem revisão humana.
- Réplica única e namespace default são sinais, não sentenças: em dev
  podem ser intencionais — por isso pesam pouco na nota.

## Licença

MIT © 2026 allyxzs — veja [LICENSE](LICENSE).
