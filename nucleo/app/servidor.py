"""Servidor HTTP local (http.server da biblioteca padrão). Escuta só em 127.0.0.1."""
import json
import mimetypes
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from nucleo.app.api import ForaDoProjeto, Projeto

WEB = Path(__file__).resolve().parents[2] / "web"


def criar_servidor(raiz, porta=0):
    projeto = Projeto(raiz)

    class Tratador(BaseHTTPRequestHandler):
        def log_message(self, *a):            # silencioso no terminal
            pass

        def _json(self, dados, status=200):
            corpo = json.dumps(dados, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)

        def do_GET(self):
            u = urlparse(self.path)
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            try:
                if u.path == "/api/projeto":
                    return self._json(projeto.listar())
                if u.path == "/api/arquivo":
                    return self._json({"texto": projeto.ler(q["caminho"])})
                if u.path == "/api/trace.js":         # carregado como <script> pela visão Física
                    trace = projeto.traces.get(q.get("id", ""))
                    if trace is None:
                        return self._json({"erro": "trace não encontrado"}, 404)
                    corpo = ("window.TRACE = " + json.dumps(trace, ensure_ascii=False) + ";").encode()
                    self.send_response(200)
                    self.send_header("Content-Type", "text/javascript; charset=utf-8")
                    self.send_header("Content-Length", str(len(corpo)))
                    self.end_headers()
                    return self.wfile.write(corpo)
                rel = "ide.html" if u.path == "/" else u.path.lstrip("/")
                arq = (WEB / rel).resolve()
                if WEB not in arq.parents or not arq.is_file():
                    return self._json({"erro": "não encontrado"}, 404)
                corpo = arq.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", mimetypes.guess_type(arq.name)[0] or "text/plain")
                self.send_header("Content-Length", str(len(corpo)))
                self.end_headers()
                self.wfile.write(corpo)
            except (ForaDoProjeto, KeyError, FileNotFoundError) as e:
                self._json({"erro": str(e)}, 400)

        def do_POST(self):
            # só aceita pedidos da própria página (evita que outro site mande escrever arquivos)
            origem = self.headers.get("Origin")
            if origem and urlparse(origem).hostname not in ("127.0.0.1", "localhost"):
                return self._json({"erro": "origem recusada"}, 403)
            dados = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            try:
                if self.path == "/api/analisar":
                    return self._json(projeto.analisar(**dados))
                if self.path == "/api/ordem":
                    return self._json(projeto.ordem(dados["caminho"], dados["funcao"], dados.get("texto")))
                if self.path == "/api/perfil":
                    return self._json(projeto.perfil(dados["caminho"], dados.get("texto")))
                if self.path == "/api/cobertura":
                    return self._json(projeto.cobertura(dados["caminho"], dados.get("texto")))
                if self.path == "/api/rastrear":
                    return self._json(projeto.rastrear(dados["caminho"], dados.get("texto")))
                if self.path == "/api/simbolos":
                    return self._json(projeto.simbolos(dados.get("buffers")))
                if self.path == "/api/salvar":
                    return self._json(projeto.salvar(dados["caminho"], dados["texto"]))
                self._json({"erro": "rota desconhecida"}, 404)
            except (ForaDoProjeto, KeyError, TypeError, ValueError) as e:
                self._json({"erro": str(e)}, 400)

    return ThreadingHTTPServer(("127.0.0.1", porta), Tratador)


def abrir(raiz, porta=8765, navegador=True, janela=True):
    """Abre o app. Com `janela`, usa uma janela nativa do sistema (pywebview, opcional:
    `pip install pywebview`); sem ela instalada, cai para o navegador."""
    srv = criar_servidor(raiz, porta)
    url = f"http://127.0.0.1:{srv.server_address[1]}/"
    print(f"code_graph aberto em {url}  (pasta: {Path(raiz).resolve()})  · Ctrl+C para sair")
    if janela:
        try:
            import webview                      # janela nativa: WebView2 no Windows, WebKit no macOS
        except ImportError:
            print("(janela nativa indisponível: pip install pywebview · abrindo no navegador)")
        else:
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            webview.create_window(f"code_graph · {Path(raiz).resolve().name}", url,
                                  width=1600, height=950, min_size=(1100, 700), background_color="#0d1016")
            webview.start()
            srv.shutdown(); srv.server_close()
            return
    if navegador:
        threading.Timer(0.5, webbrowser.open, [url]).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
