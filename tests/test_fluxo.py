"""Teste de aceitação do nível `fluxo` (grafo de fluxo de controle).

Rode com:  python tests/test_fluxo.py
Cada aresta é (texto_origem, texto_destino, rotulo). Igualdade exata.
"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from nucleo.analise.fluxo import fluxo_do_arquivo, INICIO, FIM


def _comparar(obtido, esperado):
    assert obtido == esperado, (
        "\nFaltando:\n  " + "\n  ".join(map(str, sorted(esperado - obtido)))
        + "\nSobrando:\n  " + "\n  ".join(map(str, sorted(obtido - esperado)))
    )


def test_fluxo_classificar():
    esperado = {
        (INICIO, "total = 0", ""),
        ("total = 0", "for x in xs", ""),
        ("for x in xs", "if x < 0", "próximo"),
        ("if x < 0", "continue", "sim"),
        ("continue", "for x in xs", ""),
        ("if x < 0", "if x > 100", "não"),
        ("if x > 100", "break", "sim"),
        ("break", "return total", ""),
        ("if x > 100", "total += x", "não"),
        ("total += x", "for x in xs", ""),
        ("for x in xs", "return total", "fim"),
        ("return total", FIM, ""),
    }
    _comparar(fluxo_do_arquivo(str(RAIZ / "exemplos" / "fluxo.py"), "classificar").arestas_por_texto(), esperado)


def test_fluxo_hello_world():
    esperado = {
        (INICIO, "print('hello world!')", ""),
        ("print('hello world!')", FIM, ""),
    }
    _comparar(fluxo_do_arquivo(str(RAIZ / "exemplos" / "hello.py")).arestas_por_texto(), esperado)


if __name__ == "__main__":
    test_fluxo_classificar()
    test_fluxo_hello_world()
    print("OK: fluxos conferem.")
