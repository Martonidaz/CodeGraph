"""Modelo de dados do grafo: o que é uma aresta.

Uma aresta é uma tupla de 4 campos (tipo, origem, destino, detalhe).
Usamos NamedTuple porque ela é imutável e "hashable", ou seja, pode
entrar num set. Isso permite comparar dois grafos com ==.
"""
from typing import NamedTuple

CHAMA = "chama"            # chamada direta resolvida estaticamente
REFERENCIA = "referencia"  # nome usado, mas não chamado ali
DINAMICA = "dinamica"      # chamada que só se resolve em execução
IMPORTA = "importa"        # nível módulos: um módulo do projeto importa outro

DESCONHECIDO = "?"         # destino de uma aresta dinâmica


class Aresta(NamedTuple):
    tipo: str
    origem: str
    destino: str
    detalhe: str = ""      # para dinamica: ast.unparse da expressão chamada
