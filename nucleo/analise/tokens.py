"""Nível `tokens` (real): o texto quebrado em "palavras" pelo tokenizador do Python.

É a PRIMEIRA coisa que o Python faz com o seu arquivo: antes de entender a
gramática, ele separa o texto em unidades (nomes, operadores, strings...).
"""
import io
import token
import tokenize
from typing import NamedTuple

IGNORAR = {tokenize.ENCODING, tokenize.NL, tokenize.COMMENT}  # não afetam a execução


class Token(NamedTuple):
    tipo: str      # "NAME", "OP", "STRING", "NUMBER", "NEWLINE", ...
    texto: str
    linha: int
    coluna: int


def tokens_do_codigo(codigo: str) -> list[Token]:
    leitor = io.StringIO(codigo).readline      # tokenize lê linha a linha
    saida = []
    for t in tokenize.generate_tokens(leitor):
        if t.type in IGNORAR:
            continue
        saida.append(Token(token.tok_name[t.type], t.string, t.start[0], t.start[1]))
    return saida
