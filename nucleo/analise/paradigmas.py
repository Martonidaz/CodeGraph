"""Participação de cada paradigma num arquivo, contada por LINHAS de código (regra fixa, sem opinião).

Cada linha com código recebe UM rótulo, do mais específico para o mais geral:
  funcional    : a linha tem lambda, compreensão (list/dict/set/gerador), ou map/filter/reduce/sorted(key=)
  orientado a objetos : a linha está dentro de uma classe
  procedural   : o resto (funções soltas, laços, comandos no nível do módulo)
Percentual = linhas do rótulo ÷ linhas com código. Comentários e linhas vazias não contam.
"""
import ast

FUNCIONAIS = (ast.Lambda, ast.ListComp, ast.DictComp, ast.SetComp, ast.GeneratorExp)
ORDEM_SUPERIOR = {"map", "filter", "reduce", "sorted", "min", "max"}


def paradigmas_do_codigo(codigo):
    arvore = ast.parse(codigo)
    com_codigo, oo, func = set(), set(), set()
    for no in ast.walk(arvore):
        if isinstance(no, ast.stmt):
            com_codigo.add(no.lineno)
        if isinstance(no, ast.ClassDef):
            oo.update(range(no.lineno, no.end_lineno + 1))
        if isinstance(no, FUNCIONAIS):
            func.update(range(no.lineno, no.end_lineno + 1))
        elif isinstance(no, ast.Call) and isinstance(no.func, ast.Name) and no.func.id in ORDEM_SUPERIOR:
            if no.func.id in ("map", "filter", "reduce") or any(k.arg == "key" for k in no.keywords):
                func.update(range(no.lineno, no.end_lineno + 1))
    linhas = {"funcional": [], "orientado a objetos": [], "procedural": []}
    for ln in sorted(com_codigo):
        rot = "funcional" if ln in func else "orientado a objetos" if ln in oo else "procedural"
        linhas[rot].append(ln)
    total = len(com_codigo) or 1
    return {k: {"linhas": len(v), "percentual": round(100 * len(v) / total, 1)} for k, v in linhas.items()}
