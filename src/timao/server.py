"""Servidor local 127.0.0.1:4700 com API JSON (200/400/404/405)."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .core import ErroYaml, auditar_pasta, auditar_texto, demo
from .web import pagina

PORTA = 4700


class Manipulador(BaseHTTPRequestHandler):
    def log_message(self, *args):  # silêncio no convés
        pass

    def _json(self, codigo, obj):
        corpo = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        if self.path == "/":
            corpo = pagina().encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)
        elif self.path == "/api/saude":
            self._json(200, {"ok": True, "agente": "ara470-timao", "porta": PORTA})
        elif self.path == "/api/demo":
            self._json(200, demo())
        elif self.path == "/api/scan":
            self._json(405, {"erro": "use POST /api/scan"})
        else:
            self._json(404, {"erro": "rota não encontrada"})

    def do_POST(self):
        if self.path in ("/", "/api/saude", "/api/demo"):
            self._json(405, {"erro": "método não permitido nesta rota"})
            return
        if self.path != "/api/scan":
            self._json(404, {"erro": "rota não encontrada"})
            return
        try:
            tamanho = int(self.headers.get("Content-Length") or 0)
            dados = json.loads(self.rfile.read(tamanho) or b"{}")
        except (ValueError, json.JSONDecodeError):
            self._json(400, {"erro": "JSON inválido"})
            return
        try:
            if dados.get("texto"):
                rel = auditar_texto(str(dados["texto"]))
            elif dados.get("pasta"):
                rel = auditar_pasta(str(dados["pasta"]))
            else:
                self._json(400, {"erro": "informe 'texto' (YAML) ou 'pasta' local"})
                return
        except FileNotFoundError as e:
            self._json(400, {"erro": str(e)})
            return
        except ErroYaml as e:
            self._json(400, {"erro": str(e)})
            return
        self._json(200, rel)

    do_PUT = do_DELETE = do_PATCH = lambda self: self._json(405, {"erro": "método não permitido"})


def servir(porta=PORTA):
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), Manipulador)
    print(f"ARA 470 Timão na ponte: http://127.0.0.1:{porta} (Ctrl+C para atracar)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()
