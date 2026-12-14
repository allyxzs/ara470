import json
import os
import sys
import threading
import unittest
import urllib.error
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from timao.core import (ErroYaml, auditar_pasta, auditar_texto, demo,  # noqa: E402
                        parse_yaml)
from timao.grafico import gerar_svg  # noqa: E402
from timao.report import como_json, texto  # noqa: E402
from timao.server import Manipulador  # noqa: E402
from timao.web import pagina  # noqa: E402
from http.server import ThreadingHTTPServer  # noqa: E402

RAIZ = os.path.join(os.path.dirname(__file__), "..")


def regras(rel):
    return [a["regra"] for a in rel["achados"]]


class TestParser(unittest.TestCase):
    def test_multi_documento_e_tipos(self):
        docs = parse_yaml("kind: Service\nspec:\n  ports:\n    - port: 80\n      name: http\n"
                          "  clusterIP: None\n---\nkind: ConfigMap\ndata: {a: '1', b: dois}\n")
        self.assertEqual(len(docs), 2)
        self.assertEqual(docs[0]["spec"]["ports"][0]["port"], 80)
        self.assertEqual(docs[1]["data"], {"a": "1", "b": "dois"})

    def test_fluxo_e_comentario(self):
        docs = parse_yaml("kind: Deployment # comentário\nmetadata:\n  labels: {app: web, tier: '#front'}\n")
        self.assertEqual(docs[0]["metadata"]["labels"]["tier"], "#front")

    def test_bloco_literal(self):
        docs = parse_yaml("kind: ConfigMap\ndata:\n  conf: |\n    linha1\n    linha2\n")
        self.assertEqual(docs[0]["data"]["conf"], "linha1\nlinha2")

    def test_tab_recusado(self):
        with self.assertRaises(ErroYaml):
            parse_yaml("kind: Pod\n\tspec: {}\n")


class TestDemo(unittest.TestCase):
    def test_ancoras(self):
        rel = demo()
        self.assertEqual(rel["documentos"], 5)
        self.assertEqual(rel["inventario"],
                         {"Deployment": 2, "Ingress": 1, "Secret": 1, "Service": 1})
        self.assertEqual(rel["resumo"], {"total": 11, "alto": 3, "medio": 6, "baixo": 2})
        self.assertEqual(rel["nota"], 24)
        self.assertEqual(rel["risco"], "alto")

    def test_segredo_nunca_impresso(self):
        rel = demo()
        self.assertNotIn("nao-imprimir-isto", texto(rel))
        self.assertNotIn("nao-imprimir-isto", como_json(rel))
        self.assertIn("senha", texto(rel))  # só o nome da chave

    def test_exemplo_em_disco_bate(self):
        rel = auditar_pasta(os.path.join(RAIZ, "exemplo"))
        self.assertEqual(rel["resumo"]["total"], 11)
        self.assertEqual(rel["nota"], 24)


class TestRegras(unittest.TestCase):
    def auditar(self, yaml):
        return auditar_texto(yaml)

    def test_host_e_privilegiado(self):
        rel = self.auditar(
            "kind: Pod\nmetadata: {name: p, namespace: prod}\nspec:\n"
            "  hostNetwork: true\n  hostPID: true\n"
            "  volumes: [{name: v, hostPath: {path: /etc}}]\n"
            "  containers:\n    - name: c\n      image: app:1.0\n"
            "      securityContext: {privileged: true, runAsNonRoot: true}\n")
        for regra in ("host-network", "host-pid", "host-path", "privilegiado"):
            self.assertIn(regra, regras(rel))

    def test_imagem_digest_e_tag_fixa_ok(self):
        base = ("kind: Pod\nmetadata: {name: p, namespace: prod}\nspec:\n"
                "  containers:\n    - name: c\n      image: %s\n"
                "      resources: {requests: {cpu: 1}, limits: {cpu: 2}}\n"
                "      securityContext: {runAsNonRoot: true}\n"
                "      livenessProbe: {exec: {command: [true]}}\n"
                "      readinessProbe: {exec: {command: [true]}}\n")
        self.assertNotIn("imagem-sem-fixo", regras(self.auditar(base % "app@sha256:abc123")))
        self.assertNotIn("imagem-sem-fixo", regras(self.auditar(base % "app:2.1.0")))
        self.assertIn("imagem-sem-fixo", regras(self.auditar(base % "app")))
        self.assertEqual(self.auditar(base % "app:2.1.0")["achados"], [])

    def test_service_que_casa_e_ingress_tls(self):
        rel = self.auditar(
            "kind: Deployment\nmetadata: {name: web, namespace: prod}\nspec:\n  replicas: 2\n"
            "  template:\n    metadata: {labels: {app: web}}\n    spec:\n"
            "      containers: [{name: c, image: 'app:1', resources: {requests: {cpu: 1}, limits: {cpu: 2}},"
            " securityContext: {runAsNonRoot: true}, livenessProbe: {}, readinessProbe: {}}]\n"
            "---\nkind: Service\nmetadata: {name: web, namespace: prod}\nspec: {selector: {app: web}}\n"
            "---\nkind: Ingress\nmetadata: {name: i, namespace: prod}\n"
            "spec: {tls: [{secretName: cert}]}\n"
            "---\nkind: PodDisruptionBudget\nmetadata: {name: pdb, namespace: prod}\n")
        self.assertEqual(rel["achados"], [])
        self.assertEqual(rel["nota"], 100)

    def test_job_sem_probe_nao_acusa(self):
        rel = self.auditar(
            "kind: Job\nmetadata: {name: j, namespace: prod}\nspec:\n  template:\n    spec:\n"
            "      containers: [{name: c, image: 'app:1', resources: {requests: {cpu: 1}, limits: {cpu: 2}},"
            " securityContext: {runAsUser: 1000}}]\n")
        self.assertEqual(rel["achados"], [])


class TestGraficoEPagina(unittest.TestCase):
    def test_grafico_byte_a_byte(self):
        with open(os.path.join(RAIZ, "assets", "grafico.svg"), encoding="utf-8") as f:
            self.assertEqual(f.read(), gerar_svg())
        self.assertTrue(gerar_svg().endswith("\n"))

    def test_pagina_offline(self):
        html = pagina()
        self.assertIn("TIMÃO", html)
        self.assertNotIn("http://", html.replace("http://127.0.0.1", ""))
        self.assertNotIn("https://", html)


class TestApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = ThreadingHTTPServer(("127.0.0.1", 0), Manipulador)
        cls.porta = cls.servidor.server_address[1]
        cls.fio = threading.Thread(target=cls.servidor.serve_forever, daemon=True)
        cls.fio.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()

    def pedir(self, caminho, metodo="GET", corpo=None):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}{caminho}", method=metodo,
            data=json.dumps(corpo).encode() if corpo is not None else None,
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    def test_rotas(self):
        self.assertEqual(self.pedir("/")[0], 200)
        self.assertEqual(self.pedir("/api/saude")[0], 200)
        codigo, corpo = self.pedir("/api/demo")
        self.assertEqual((codigo, json.loads(corpo)["nota"]), (200, 24))
        self.assertEqual(self.pedir("/nada")[0], 404)
        self.assertEqual(self.pedir("/api/demo", "POST", {})[0], 405)
        self.assertEqual(self.pedir("/api/scan")[0], 405)
        self.assertEqual(self.pedir("/api/scan", "POST", {})[0], 400)
        codigo, corpo = self.pedir("/api/scan", "POST",
                                   {"texto": "kind: Secret\nmetadata: {name: s, namespace: p}\n"
                                             "stringData: {senha: segredo-x}\n"})
        self.assertEqual(codigo, 200)
        self.assertNotIn("segredo-x", corpo)


if __name__ == "__main__":
    unittest.main()
