"""Métricas de qualidade medidas (não estimadas) a partir do código.

Complexidade ciclomática de McCabe (1976): M = E − N + 2
  E = arestas do grafo de fluxo da função, N = nós. Para um grafo conexo com
  uma entrada, M conta os caminhos independentes = quantos testes, no mínimo,
  cobrem todos os desvios. Cada if/for/while acrescenta 1.
Observação: `a and b` não vira desvio no nosso CFG, então não soma (algumas
ferramentas somam; aqui o número é o do grafo que você vê no fluxograma).
"""
import ast

from nucleo.analise.fluxo import fluxo_do_codigo


def _funcoes(arvore):
    for no in arvore.body:
        if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef)):
            yield no.name, no.lineno
        elif isinstance(no, ast.ClassDef):
            for m in no.body:
                if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    yield f"{no.name}.{m.name}", m.lineno


def complexidade_do_codigo(codigo):
    """{nome: {"M", "E", "N", "linha"}} para cada função e método do nível superior."""
    r = {}
    for nome, linha in _funcoes(ast.parse(codigo)):
        g = fluxo_do_codigo(codigo, nome)
        n, e = len(g.nos), len(g.arestas)
        r[nome] = {"M": e - n + 2, "E": e, "N": n, "linha": linha}
    return r
