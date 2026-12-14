"""ARA 470 Timão — auditor local de manifestos Kubernetes.

Só lê texto local: nunca fala com cluster, nunca acessa rede e nunca
imprime valor de Secret (só os nomes das chaves).
"""
from __future__ import annotations

import os
import re
from collections import Counter

# ---------------------------------------------------------------- YAML subset

class ErroYaml(Exception):
    pass


def _escalar(s: str):
    s = s.strip()
    if s == "" or s in ("~", "null", "Null", "NULL"):
        return None
    if s in ("true", "True", "TRUE"):
        return True
    if s in ("false", "False", "FALSE"):
        return False
    if len(s) >= 2 and s[0] == s[-1] and s[0] in "\"'":
        corpo = s[1:-1]
        return corpo.replace('\\"', '"').replace("\\\\", "\\") if s[0] == '"' else corpo.replace("''", "'")
    if s.startswith("[") and s.endswith("]"):
        dentro = s[1:-1].strip()
        return [_escalar(p) for p in _dividir_fluxo(dentro)] if dentro else []
    if s.startswith("{") and s.endswith("}"):
        dentro = s[1:-1].strip()
        saida = {}
        for parte in _dividir_fluxo(dentro) if dentro else []:
            k, _, v = parte.partition(":")
            saida[str(_escalar(k))] = _escalar(v)
        return saida
    try:
        return int(s)
    except ValueError:
        pass
    try:
        return float(s)
    except ValueError:
        pass
    return s


def _dividir_fluxo(s: str):
    partes, atual, prof, aspas = [], "", 0, None
    for ch in s:
        if aspas:
            atual += ch
            if ch == aspas:
                aspas = None
        elif ch in "\"'":
            aspas = ch
            atual += ch
        elif ch in "[{":
            prof += 1
            atual += ch
        elif ch in "]}":
            prof -= 1
            atual += ch
        elif ch == "," and prof == 0:
            partes.append(atual)
            atual = ""
        else:
            atual += ch
    if atual.strip():
        partes.append(atual)
    return partes


def _sem_comentario(linha: str) -> str:
    aspas = None
    for i, ch in enumerate(linha):
        if aspas:
            if ch == aspas:
                aspas = None
        elif ch in "\"'":
            aspas = ch
        elif ch == "#" and (i == 0 or linha[i - 1] in " \t"):
            return linha[:i].rstrip()
    return linha.rstrip()


def _linhas(texto: str):
    """(indent, conteudo, numero) ignorando vazias/comentários puros."""
    saida = []
    for n, bruta in enumerate(texto.splitlines(), 1):
        if "\t" in bruta[: len(bruta) - len(bruta.lstrip())]:
            raise ErroYaml(f"linha {n}: tabulação na indentação (YAML não aceita)")
        limpa = _sem_comentario(bruta)
        if not limpa.strip():
            continue
        indent = len(limpa) - len(limpa.lstrip(" "))
        saida.append([indent, limpa.strip(), n])
    return saida


_CHAVE = re.compile(r"^([^:\[\]{},#]+?):(?:\s+(.*))?$")


def _parse_bloco(linhas, i, indent):
    """Parse recursivo por indentação. Devolve (valor, próximo_i)."""
    if i >= len(linhas):
        return None, i
    if linhas[i][1].startswith("- ") or linhas[i][1] == "-":
        lista = []
        while i < len(linhas) and linhas[i][0] == indent and (
            linhas[i][1].startswith("- ") or linhas[i][1] == "-"
        ):
            resto = linhas[i][1][1:].strip()
            num = linhas[i][2]
            if not resto:
                valor, i = _parse_bloco(linhas, i + 1, linhas[i + 1][0]) if i + 1 < len(linhas) else (None, i + 1)
                lista.append(valor)
            elif _CHAVE.match(resto) and not resto.startswith(("[", "{", '"', "'")):
                # item é mapa: reescreve a linha como se estivesse indentada
                linhas[i] = [indent + 2, resto, num]
                valor, i = _parse_bloco(linhas, i, indent + 2)
                lista.append(valor)
            else:
                lista.append(_escalar(resto))
                i += 1
        return lista, i
    if _CHAVE.match(linhas[i][1]):
        mapa = {}
        while i < len(linhas) and linhas[i][0] == indent and _CHAVE.match(linhas[i][1]):
            m = _CHAVE.match(linhas[i][1])
            chave = str(_escalar(m.group(1).strip()))
            resto = (m.group(2) or "").strip()
            i += 1
            if resto in ("|", ">", "|-", ">-", "|+", ">+"):
                partes = []
                base = None
                while i < len(linhas) and linhas[i][0] > indent:
                    if base is None:
                        base = linhas[i][0]
                    partes.append(" " * (linhas[i][0] - base) + linhas[i][1])
                    i += 1
                mapa[chave] = ("\n" if resto.startswith("|") else " ").join(partes)
            elif resto:
                mapa[chave] = _escalar(resto)
            elif i < len(linhas) and linhas[i][0] > indent:
                mapa[chave], i = _parse_bloco(linhas, i, linhas[i][0])
            elif i < len(linhas) and linhas[i][0] == indent and linhas[i][1].startswith("-"):
                mapa[chave], i = _parse_bloco(linhas, i, indent)
            else:
                mapa[chave] = None
        return mapa, i
    return _escalar(linhas[i][1]), i + 1


def parse_yaml(texto: str):
    """Lista de documentos (dicts) de um YAML multi-documento."""
    docs_brutos, atual = [], []
    for linha in texto.splitlines():
        if re.match(r"^---\s*$", linha):
            docs_brutos.append("\n".join(atual))
            atual = []
        elif re.match(r"^\.\.\.\s*$", linha):
            docs_brutos.append("\n".join(atual))
            atual = []
        else:
            atual.append(linha)
    docs_brutos.append("\n".join(atual))
    docs = []
    for bruto in docs_brutos:
        linhas = _linhas(bruto)
        if not linhas:
            continue
        valor, _ = _parse_bloco(linhas, 0, linhas[0][0])
        if isinstance(valor, dict):
            docs.append(valor)
        elif valor is not None:
            docs.append({"_documento": valor})
    return docs


# ------------------------------------------------------------------- auditoria

PESOS = {"alto": 12, "medio": 6, "baixo": 2}
WORKLOADS = {"Deployment", "StatefulSet", "DaemonSet", "ReplicaSet", "Job", "CronJob", "Pod"}
COM_NAMESPACE = WORKLOADS | {"Service", "Ingress", "ConfigMap", "Secret",
                             "PodDisruptionBudget", "PersistentVolumeClaim"}


def _get(d, *caminho, padrao=None):
    atual = d
    for parte in caminho:
        if not isinstance(atual, dict) or parte not in atual:
            return padrao
        atual = atual[parte]
    return atual


def _pod_spec(doc):
    kind = doc.get("kind")
    if kind == "Pod":
        return _get(doc, "spec", padrao={}) or {}
    if kind == "CronJob":
        return _get(doc, "spec", "jobTemplate", "spec", "template", "spec", padrao={}) or {}
    return _get(doc, "spec", "template", "spec", padrao={}) or {}


def _labels_template(doc):
    if doc.get("kind") == "Pod":
        return _get(doc, "metadata", "labels", padrao={}) or {}
    if doc.get("kind") == "CronJob":
        return _get(doc, "spec", "jobTemplate", "spec", "template", "metadata", "labels", padrao={}) or {}
    return _get(doc, "spec", "template", "metadata", "labels", padrao={}) or {}


def _imagem_sem_fixo(imagem: str) -> str | None:
    if "@sha256:" in imagem:
        return None
    ultimo = imagem.rsplit("/", 1)[-1]
    if ":" not in ultimo:
        return "sem tag (equivale a latest)"
    tag = ultimo.rsplit(":", 1)[-1]
    if tag in ("latest", ""):
        return "tag latest"
    return None


def auditar_documentos(docs, origem="manifesto"):
    achados = []

    def add(regra, severidade, recurso, detalhe, correcao):
        achados.append({
            "regra": regra, "severidade": severidade, "recurso": recurso,
            "detalhe": detalhe, "correcao": correcao, "origem": origem,
        })

    inventario = Counter(str(d.get("kind", "?")) for d in docs)
    rotulos = [(_labels_template(d)) for d in docs if d.get("kind") in WORKLOADS]
    tem_pdb = any(d.get("kind") == "PodDisruptionBudget" for d in docs)

    for doc in docs:
        kind = str(doc.get("kind", "?"))
        nome = str(_get(doc, "metadata", "name", padrao="(sem nome)"))
        recurso = f"{kind}/{nome}"
        ns = _get(doc, "metadata", "namespace")
        if kind in COM_NAMESPACE and (ns is None or ns == "default"):
            add("namespace-default", "baixo", recurso,
                "sem namespace próprio (cai no default)",
                "defina metadata.namespace do ambiente")

        if kind in WORKLOADS:
            pod = _pod_spec(doc)
            if pod.get("hostNetwork") is True:
                add("host-network", "alto", recurso, "hostNetwork: true compartilha a rede do nó",
                    "remova hostNetwork ou justifique e isole o nó")
            if pod.get("hostPID") is True:
                add("host-pid", "alto", recurso, "hostPID: true enxerga processos do nó",
                    "remova hostPID")
            for vol in pod.get("volumes") or []:
                if isinstance(vol, dict) and "hostPath" in vol:
                    add("host-path", "alto", recurso,
                        f"volume {vol.get('name', '?')} usa hostPath",
                        "troque hostPath por PVC/ConfigMap/Secret projetado")
            sc_pod = pod.get("securityContext") or {}
            containers = (pod.get("containers") or []) + (pod.get("initContainers") or [])
            for c in containers:
                if not isinstance(c, dict):
                    continue
                cnome = c.get("name", "?")
                onde = f"{recurso} container {cnome}"
                imagem = str(c.get("image", ""))
                problema = _imagem_sem_fixo(imagem) if imagem else "sem imagem declarada"
                if problema:
                    add("imagem-sem-fixo", "medio", onde,
                        f"imagem {imagem or '(vazia)'}: {problema}",
                        "fixe tag imutável ou digest @sha256")
                recursos = c.get("resources") or {}
                faltam = [p for p in ("requests", "limits") if not recursos.get(p)]
                if faltam:
                    add("sem-recursos", "medio", onde,
                        "sem " + " e ".join(faltam) + " de CPU/memória",
                        "defina resources.requests e resources.limits")
                sc = c.get("securityContext") or {}
                if sc.get("privileged") is True:
                    add("privilegiado", "alto", onde, "securityContext.privileged: true",
                        "remova privileged; conceda só a capability necessária")
                run_as = sc.get("runAsUser", sc_pod.get("runAsUser"))
                non_root = sc.get("runAsNonRoot", sc_pod.get("runAsNonRoot"))
                if run_as == 0:
                    add("roda-root", "alto", onde, "runAsUser: 0 (root)",
                        "rode com usuário não-root (runAsUser > 0, runAsNonRoot: true)")
                elif non_root is not True and not (isinstance(run_as, int) and run_as > 0):
                    add("sem-security-context", "medio", onde,
                        "sem runAsNonRoot/runAsUser: pode rodar como root",
                        "defina securityContext.runAsNonRoot: true")
                if kind not in ("Job", "CronJob"):
                    for probe in ("livenessProbe", "readinessProbe"):
                        if c.get(probe) is None:
                            add(f"sem-{probe}", "medio", onde, f"sem {probe}",
                                f"adicione {probe} apontando para a saúde real do serviço")
            if kind == "Deployment":
                replicas = _get(doc, "spec", "replicas", padrao=1)
                if replicas == 1:
                    add("replica-unica", "medio", recurso,
                        "replicas: 1 — um pod só, sem margem para deploy/falha",
                        "suba para 2+ réplicas se for produção")
                elif isinstance(replicas, int) and replicas >= 2 and not tem_pdb:
                    add("sem-pdb", "baixo", recurso,
                        f"{replicas} réplicas sem PodDisruptionBudget no conjunto",
                        "adicione PodDisruptionBudget (minAvailable/maxUnavailable)")

        elif kind == "Service":
            selector = _get(doc, "spec", "selector")
            if not selector:
                add("service-sem-selector", "baixo", recurso,
                    "Service sem selector (endpoints manuais?)",
                    "declare spec.selector casando com os labels do template")
            elif not any(all(l.get(k) == v for k, v in selector.items()) for l in rotulos):
                add("service-orfao", "alto", recurso,
                    f"selector {selector} não casa com labels de nenhum workload",
                    "corrija o selector ou os labels do template")

        elif kind == "Ingress":
            if not _get(doc, "spec", "tls"):
                add("ingress-sem-tls", "medio", recurso, "Ingress sem spec.tls",
                    "adicione tls com secretName (cert-manager ou equivalente)")

        elif kind == "Secret":
            chaves = sorted(set((_get(doc, "data", padrao={}) or {}).keys())
                            | set((_get(doc, "stringData", padrao={}) or {}).keys()))
            if chaves:
                add("secret-em-texto", "alto", recurso,
                    "valores no manifesto (chaves: " + ", ".join(chaves) + ") — valor não impresso",
                    "mova para cofre/SealedSecret/ExternalSecret e rotacione o exposto")

    nota = max(0, 100 - sum(PESOS[a["severidade"]] for a in achados))
    return {
        "origem": origem,
        "documentos": len(docs),
        "inventario": dict(sorted(inventario.items())),
        "achados": achados,
        "resumo": {
            "total": len(achados),
            "alto": sum(1 for a in achados if a["severidade"] == "alto"),
            "medio": sum(1 for a in achados if a["severidade"] == "medio"),
            "baixo": sum(1 for a in achados if a["severidade"] == "baixo"),
        },
        "nota": nota,
        "risco": "alto" if nota < 50 else "medio" if nota < 80 else "baixo",
    }


def auditar_texto(texto: str, origem="texto colado"):
    return auditar_documentos(parse_yaml(texto), origem=origem)


def auditar_pasta(pasta: str):
    if not os.path.isdir(pasta):
        raise FileNotFoundError(f"pasta não encontrada: {pasta}")
    docs, arquivos = [], 0
    for raiz, dirs, nomes in os.walk(pasta):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for nome in sorted(nomes):
            if nome.endswith((".yaml", ".yml")):
                arquivos += 1
                with open(os.path.join(raiz, nome), encoding="utf-8", errors="replace") as f:
                    docs.extend(parse_yaml(f.read()))
    rel = auditar_documentos(docs, origem=pasta)
    rel["arquivos"] = arquivos
    return rel


# ----------------------------------------------------------------------- demo

DEMO_YAML = """\
apiVersion: apps/v1
kind: Deployment
metadata:
  name: loja-web
spec:
  replicas: 1
  selector:
    matchLabels: {app: loja-web}
  template:
    metadata:
      labels: {app: loja-web}
    spec:
      containers:
        - name: web
          image: nginx:latest
          ports: [{containerPort: 80}]
          securityContext:
            runAsUser: 0
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: api-pedidos
  namespace: producao
spec:
  replicas: 3
  selector:
    matchLabels: {app: api-pedidos}
  template:
    metadata:
      labels: {app: api-pedidos}
    spec:
      containers:
        - name: api
          image: registro.local/api-pedidos:1.4.2
          resources:
            requests: {cpu: 250m, memory: 256Mi}
            limits: {cpu: 500m, memory: 512Mi}
          securityContext:
            runAsNonRoot: true
            runAsUser: 10001
          livenessProbe:
            httpGet: {path: /saude, port: 8080}
          readinessProbe:
            httpGet: {path: /pronto, port: 8080}
---
apiVersion: v1
kind: Service
metadata:
  name: loja-web
  namespace: producao
spec:
  selector: {app: loja}
  ports: [{port: 80, targetPort: 80}]
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: loja
  namespace: producao
spec:
  rules:
    - host: loja.exemplo.com
---
apiVersion: v1
kind: Secret
metadata:
  name: banco
  namespace: producao
type: Opaque
stringData:
  usuario: loja
  senha: nao-imprimir-isto
"""


def demo():
    return auditar_texto(DEMO_YAML, origem="exemplo embutido (loja)")
