"""Cobertura de linhas, medida com sys.settrace (sem bibliotecas externas).

executáveis = linhas que têm bytecode (vêm de code.co_lines() de cada função, recursivamente)
executadas  = linhas em que o interpretador disparou o evento "line" durante a execução
cobertura   = |executadas ∩ executáveis| / |executáveis|

Roda num processo separado (como o rastreio), com tempo limitado pelo chamador.
"""
import builtins
import io
import json
import os
import sys


def linhas_executaveis(co):
    linhas = set()
    pilha = [co]
    while pilha:                                       # percorre o código e todas as funções dentro dele
        c = pilha.pop()
        primeira = c.co_firstlineno if c.co_name != "<module>" else None
        for _, _, ln in c.co_lines():
            if ln and ln != primeira:                  # a linha do "def" pertence ao código de fora
                linhas.add(ln)
        pilha.extend(k for k in c.co_consts if hasattr(k, "co_lines"))
    return linhas


def medir(codigo, nome, raiz="."):
    co = compile(codigo, nome, "exec")
    executaveis = linhas_executaveis(co)
    executadas = set()

    def tracer(frame, evento, arg):
        if frame.f_code.co_filename != nome:
            return None                               # não segue bibliotecas
        if evento == "line":
            executadas.add(frame.f_lineno)
        return tracer

    if raiz not in sys.path:
        sys.path.insert(0, raiz)
    g = {"__name__": "__main__", "__builtins__": builtins, "__file__": nome}
    saida, erro = io.StringIO(), None
    antigo_out, antigo_in = sys.stdout, sys.stdin
    sys.stdout, sys.stdin = saida, io.StringIO("")
    sys.settrace(tracer)
    try:
        exec(co, g)
    except BaseException as e:
        erro = f"{type(e).__name__}: {e}"
    finally:
        sys.settrace(None)
        sys.stdout, sys.stdin = antigo_out, antigo_in
    cobertas = executadas & executaveis
    pct = round(100 * len(cobertas) / len(executaveis), 1) if executaveis else 100.0
    return {"executaveis": sorted(executaveis), "executadas": sorted(cobertas),
            "nao_executadas": sorted(executaveis - cobertas), "percentual": pct, "erro": erro}


if __name__ == "__main__":
    raiz, nome = sys.argv[1], sys.argv[2]
    os.chdir(raiz)
    sys.__stdout__.write(json.dumps(medir(sys.stdin.read(), nome, raiz)))
