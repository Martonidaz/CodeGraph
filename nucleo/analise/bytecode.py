"""Nível `bytecode` (real): as instruções que o interpretador CPython executa.

O Python compila a AST para bytecode: uma lista de instruções simples para
uma "máquina de pilha" virtual. Funções têm o seu próprio objeto de código,
por isso percorremos também os code objects aninhados (co_consts).
"""
import dis
import types
from typing import NamedTuple


class Instrucao(NamedTuple):
    codigo: str          # "<modulo>" ou o nome da função
    linha: int | None    # linha do código-fonte que gerou a instrução
    offset: int          # posição em bytes dentro do bytecode
    opname: str          # nome da instrução (LOAD_CONST, CALL, ...)
    argrepr: str         # argumento legível


def _linha(i: dis.Instruction):
    pos = getattr(i, "positions", None)             # 3.11+
    if pos is not None and pos.lineno is not None:
        return pos.lineno
    return getattr(i, "line_number", None) or i.starts_line  # 3.13+ / 3.10


def _percorrer(code: types.CodeType, nome: str, saida: list):
    ultima = None
    for i in dis.get_instructions(code):
        if i.opname in ("CACHE", "EXTENDED_ARG"):     # detalhes internos de implementação
            continue
        linha = _linha(i)
        if isinstance(linha, int) and linha > 0:
            ultima = linha
        arg = i.argrepr
        if isinstance(i.argval, types.CodeType):      # o repr traz endereço de memória,
            arg = f"<código de {i.argval.co_name}>"    # que muda a cada execução
        saida.append(Instrucao(nome, linha if linha else ultima, i.offset, i.opname, arg))
    for c in code.co_consts:                          # funções/classes definidas aqui
        if isinstance(c, types.CodeType):
            _percorrer(c, c.co_qualname if hasattr(c, "co_qualname") else c.co_name, saida)


def bytecode_do_codigo(codigo: str) -> list[Instrucao]:
    saida: list[Instrucao] = []
    _percorrer(compile(codigo, "<script>", "exec"), "<modulo>", saida)
    return saida
