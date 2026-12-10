"""Lógica da API, separada do HTTP para poder ser testada diretamente.

Cada função recebe/devolve dicionários simples (JSON). O desenho sai pronto (x, y),
assim o navegador só pinta: toda a estrutura continua vindo da análise estática.
"""
import ast
import json
import os
import subprocess
import sys
import uuid
from pathlib import Path

from nucleo.analise.arquitetura import matriz_de_dependencias
from nucleo.analise.classes import classes_do_projeto
from nucleo.analise.paradigmas import paradigmas_do_codigo
from nucleo.analise.ciclos import componentes_fortes
from nucleo.analise.chamadas import grafo_do_codigo
from nucleo.analise.fluxo import fluxo_do_codigo
from nucleo.analise.entre_arquivos import chamadas_com_projeto
from nucleo.analise.metricas import complexidade_do_codigo
from nucleo.analise.modulos import arquivos_py, modulos_do_projeto
from nucleo.modelo import DESCONHECIDO, DINAMICA
from nucleo.saida.layout import posicoes


class ForaDoProjeto(ValueError):
    pass


class Projeto:
    def __init__(self, raiz):
        self.raiz = Path(raiz).resolve()
        self.traces = {}

    def _caminho(self, rel):
        p = (self.raiz / rel).resolve()
        if self.raiz not in p.parents and p != self.raiz:      # bloqueia ../../ para fora da pasta
            raise ForaDoProjeto(rel)
        return p

    def listar(self):
        return {"raiz": self.raiz.name, "arquivos": list(arquivos_py(self.raiz))}

    def ler(self, rel):
        return self._caminho(rel).read_text(encoding="utf-8", errors="replace")

    def salvar(self, rel, texto):
        p = self._caminho(rel)
        if p.suffix != ".py":
            raise ForaDoProjeto("só arquivos .py")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(texto, encoding="utf-8")
        return {"ok": True}

    def cobertura(self, caminho, texto=None, tempo=15):
        """Executa o arquivo num processo separado e devolve quais linhas rodaram (nucleo/execucao/cobertura.py)."""
        return self._executar("nucleo.execucao.cobertura", caminho, texto, tempo)

    def perfil(self, caminho, texto=None, tempo=15):
        """Executa com cProfile e devolve tempo e chamadas por função (nucleo/execucao/perfil.py)."""
        return self._executar("nucleo.execucao.perfil", caminho, texto, tempo)

    def ordem(self, caminho, funcao, texto=None, tempo=20):
        """Mede t(n) da função para vários n e ajusta log-log (nucleo/execucao/ordem.py)."""
        return self._executar("nucleo.execucao.ordem", caminho, texto, tempo, [funcao])

    def _executar(self, modulo, caminho, texto, tempo, extra=()):
        if texto is None:
            texto = self.ler(caminho)
        raiz_repo = Path(__file__).resolve().parents[2]
        amb = dict(os.environ, PYTHONPATH=str(raiz_repo) + os.pathsep + os.environ.get("PYTHONPATH", ""))
        try:
            r = subprocess.run([sys.executable, "-m", modulo, str(self.raiz), caminho, *extra],
                               input=texto, capture_output=True, text=True, timeout=tempo, env=amb,
                               cwd=str(self.raiz), encoding="utf-8")
        except subprocess.TimeoutExpired:
            return {"erro": f"o programa passou de {tempo} s e foi interrompido"}
        if r.returncode != 0 or not r.stdout:
            return {"erro": (r.stderr or "falha ao executar").strip().splitlines()[-1]}
        return json.loads(r.stdout)

    def rastrear(self, caminho, texto=None, tempo=15):
        """Executa o arquivo num processo separado e devolve o trace real (ver nucleo/execucao/rastreio.py).
        O código é do próprio usuário e roda na máquina dele, com tempo e passos limitados."""
        if texto is None:
            texto = self.ler(caminho)
        raiz_repo = Path(__file__).resolve().parents[2]
        amb = dict(os.environ, PYTHONPATH=str(raiz_repo) + os.pathsep + os.environ.get("PYTHONPATH", ""))
        try:
            r = subprocess.run([sys.executable, "-m", "nucleo.execucao.rastreio", str(self.raiz), caminho],
                               input=texto, capture_output=True, text=True, timeout=tempo, env=amb,
                               cwd=str(self.raiz), encoding="utf-8")
        except subprocess.TimeoutExpired:
            return {"erro": f"o programa passou de {tempo} s e foi interrompido"}
        if r.returncode != 0 or not r.stdout:
            return {"erro": (r.stderr or "falha ao rastrear").strip().splitlines()[-1]}
        trace = json.loads(r.stdout)
        tid = uuid.uuid4().hex[:12]
        self.traces[tid] = trace
        if len(self.traces) > 20:                         # guarda só os últimos
            self.traces.pop(next(iter(self.traces)))
        return {"id": tid, "passos": len(trace["passos"]), "erro": trace["erro"], "cortado": trace["cortado"]}

    def simbolos(self, buffers=None):
        """Hierarquia: arquivo → classes/funções (com linha), para o painel da esquerda."""
        buffers = dict(buffers or {})
        r = {}
        for rel in sorted(set(arquivos_py(self.raiz)) | set(buffers)):
            texto = buffers.get(rel)
            if texto is None:
                texto = self.ler(rel)
            try:
                arvore = ast.parse(texto)
            except SyntaxError:
                r[rel] = None                      # None = arquivo com erro de sintaxe agora
                continue
            itens = []
            for no in arvore.body:
                if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    itens.append({"nome": no.name, "tipo": "funcao", "linha": no.lineno, "filhos": []})
                elif isinstance(no, ast.ClassDef):
                    itens.append({"nome": no.name, "tipo": "classe", "linha": no.lineno, "filhos": [
                        {"nome": f"{no.name}.{m.name}", "tipo": "metodo", "linha": m.lineno, "filhos": []}
                        for m in no.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))]})
            r[rel] = itens
        return r

    def analisar(self, nivel, caminho=None, texto=None, funcao=None, buffers=None):
        buffers = dict(buffers or {})
        if caminho and texto is not None:
            buffers[caminho] = texto
        try:
            if nivel == "modulos":
                g = modulos_do_projeto(self.raiz, buffers)
                arestas = [(a.origem, a.destino, a.tipo, a.detalhe) for a in g.arestas]
                nos = set(g.nos)
                for mod, libs in g.externos.items():           # biblioteca de fora: nó "📦 nome", aresta externa
                    for lib in libs:
                        nos.add(f"📦 {lib}")
                        arestas.append((mod, f"📦 {lib}", "externo", ""))
                return _desenho(nos, arestas, erros=g.erros,
                                extra={"externos": {k: sorted(v) for k, v in g.externos.items()},
                                       "dsm": matriz_de_dependencias(g.nos, [(a.origem, a.destino) for a in g.arestas
                                                                              if a.tipo == "importa"])})
            if nivel == "classes":
                cl, ars, erros = classes_do_projeto(self.raiz, buffers)
                nos = set(cl) | {d for _, d, _ in ars}
                return _desenho(nos, [(o, d, t, "") for o, d, t in ars], erros=erros,
                                extra={"classes": {k: vars(v) for k, v in cl.items()}})
            if texto is None:
                texto = self.ler(caminho)
            if nivel == "chamadas":
                if caminho:                                     # com projeto: liga chamadas a outros arquivos
                    nos, ars = chamadas_com_projeto(self.raiz, caminho, texto, buffers)
                else:
                    nos, ars = grafo_do_codigo(texto)
                return _desenho(nos, [(a.origem, a.destino, a.tipo, a.detalhe) for a in ars],
                                extra={"complexidade": complexidade_do_codigo(texto),
                                       "paradigmas": paradigmas_do_codigo(texto)})
            if nivel == "fluxo":
                g = fluxo_do_codigo(texto, funcao or None)
                rot = {i: f"{i}: {n.texto}" for i, n in g.nos.items()}
                return _desenho(set(rot.values()), [(rot[o], rot[d], "fluxo", r) for o, d, r in g.arestas],
                                formas={rot[i]: n.forma for i, n in g.nos.items()})
        except SyntaxError as e:          # enquanto a pessoa digita, o código fica inválido: normal
            return {"nos": [], "arestas": [], "erros": {caminho or "?": f"linha {e.lineno}: {e.msg}"}}
        except ValueError as e:
            return {"nos": [], "arestas": [], "erros": {caminho or "?": str(e)}}
        raise ValueError(f"nível desconhecido: {nivel}")


def _desenho(nos, arestas, erros=None, extra=None, formas=None):
    nos = set(nos)
    ciclos = componentes_fortes(nos, [(o, d) for o, d, t, _ in arestas if t not in (DINAMICA, "externo", "fluxo")])
    for i, (o, d, tipo, det) in enumerate(list(arestas)):
        if tipo == DINAMICA:                              # cada "?" é um nó próprio: nunca fundimos destinos
            novo = f"?{i}"
            nos.add(novo)
            arestas[i] = (o, novo, tipo, det)
    pos = posicoes(sorted(nos), [(o, d) for o, d, _, _ in arestas])
    r = {"nos": [{"id": n, "rotulo": DESCONHECIDO if n.startswith("?") and n[1:].isdigit() else n,
                  "x": pos[n][0], "y": pos[n][1], "forma": (formas or {}).get(n, "")} for n in sorted(nos)],
         "arestas": [{"origem": o, "destino": d, "tipo": t, "detalhe": det} for o, d, t, det in sorted(arestas)],
         "erros": erros or {}, "ciclos": ciclos}
    r.update(extra or {})
    return r
