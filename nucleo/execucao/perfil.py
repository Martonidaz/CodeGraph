"""Tempo por função, medido com cProfile (biblioteca padrão).

Para cada função DO ARQUIVO analisado:
  chamadas = quantas vezes foi chamada
  proprio  = tempo gasto nas linhas dela, sem contar as funções que ela chama (tottime)
  total    = tempo dela + de tudo que ela chamou (cumtime)
  memoria_kb = memória alocada pelas linhas dela e ainda viva no fim (tracemalloc)
Tempos em milissegundos. Medição real, mas varia de uma execução para outra
(outros programas usam a CPU ao mesmo tempo): compare ordens de grandeza.
"""
import builtins
import cProfile
import io
import json
import os
import pstats
import ast
import tracemalloc
import sys


def medir(codigo, nome, raiz="."):
    co = compile(codigo, nome, "exec")
    # nome qualificado "Classe.metodo" a partir de co_qualname (3.11+) ou só co_name (3.10)
    if raiz not in sys.path:
        sys.path.insert(0, raiz)
    g = {"__name__": "__main__", "__builtins__": builtins, "__file__": nome}
    perfil, saida, erro = cProfile.Profile(), io.StringIO(), None
    antigo_out, antigo_in = sys.stdout, sys.stdin
    sys.stdout, sys.stdin = saida, io.StringIO("")
    tracemalloc.start()
    perfil.enable()
    try:
        exec(co, g)
    except BaseException as e:
        erro = f"{type(e).__name__}: {e}"
    finally:
        perfil.disable()
        foto = tracemalloc.take_snapshot()
        _, pico = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        sys.stdout, sys.stdin = antigo_out, antigo_in
    qual = _qualificados(co)
    funcoes = {}
    for (arq, linha, fn), (cc, nc, tt, ct, _) in pstats.Stats(perfil).stats.items():
        if arq != nome or fn == "<module>":
            continue
        chave = qual.get((linha, fn), fn)
        funcoes[chave] = {"chamadas": nc, "proprio_ms": round(tt * 1000, 3), "total_ms": round(ct * 1000, 3), "linha": linha}
    # memória: soma por linha do arquivo, depois por função (a linha cai no intervalo def..fim)
    por_linha = {}
    for est in foto.filter_traces([tracemalloc.Filter(True, nome)]).statistics("lineno"):
        ln = est.traceback[0].lineno
        por_linha[ln] = por_linha.get(ln, 0) + est.size
    intervalos = _intervalos(codigo)
    for ln, tam in por_linha.items():
        dono = min((f for f, (a, b) in intervalos.items() if a <= ln <= b),
                   key=lambda f: intervalos[f][1] - intervalos[f][0], default=None)   # a mais interna
        if dono in funcoes:
            funcoes[dono]["memoria_kb"] = round(funcoes[dono].get("memoria_kb", 0) + tam / 1024, 2)
    return {"funcoes": funcoes, "erro": erro, "pico_kb": round(pico / 1024, 1),
            "memoria_por_linha": {str(k): v for k, v in sorted(por_linha.items())}}


def _intervalos(codigo):
    """"Classe.metodo" → (primeira linha, última linha) a partir da AST."""
    r = {}
    def visitar(corpo, prefixo):
        for no in corpo:
            if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                nome = prefixo + no.name
                if not isinstance(no, ast.ClassDef):
                    r[nome] = (no.lineno, no.end_lineno)
                visitar(no.body, nome + ".")
    visitar(ast.parse(codigo).body, "")
    return r


def _qualificados(co):
    """(linha, nome) → "Classe.metodo", lendo os objetos de código aninhados."""
    r, pilha = {}, [(co, "")]
    while pilha:
        c, prefixo = pilha.pop()
        for k in c.co_consts:
            if hasattr(k, "co_code"):
                if k.co_name.startswith("<"):            # <lambda>, <listcomp>…: entra, sem prefixo novo
                    pilha.append((k, prefixo)); continue
                nome = f"{prefixo}{k.co_name}"
                r[(k.co_firstlineno, k.co_name)] = nome
                pilha.append((k, nome + "."))
    return r


if __name__ == "__main__":
    raiz, nome = sys.argv[1], sys.argv[2]
    os.chdir(raiz)
    sys.__stdout__.write(json.dumps(medir(sys.stdin.read(), nome, raiz)))
