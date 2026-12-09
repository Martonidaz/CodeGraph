"""Teste de aceitação do nível `chamadas`.

Rode com:  python tests/test_exemplo.py
Igualdade EXATA de conjuntos: aresta a mais ou a menos é erro.
"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from nucleo.analise.chamadas import analisar_arquivo
from nucleo.modelo import Aresta, CHAMA, REFERENCIA, DINAMICA, DESCONHECIDO

ESPERADO = {
    Aresta(CHAMA, "<modulo>", "main"),
    Aresta(CHAMA, "main", "Relatorio"),
    Aresta(CHAMA, "main", "Relatorio.gerar"),
    Aresta(CHAMA, "Relatorio.gerar", "ler"),
    Aresta(CHAMA, "Relatorio.gerar", "aplicar"),
    Aresta(CHAMA, "Relatorio.gerar", "somar"),
    Aresta(REFERENCIA, "Relatorio.gerar", "dobrar"),
    Aresta(REFERENCIA, "main", "somar"),
    Aresta(DINAMICA, "aplicar", DESCONHECIDO, "f"),
    Aresta(DINAMICA, "main", DESCONHECIDO, "getattr(r, 'gerar')"),
    Aresta(DINAMICA, "main", DESCONHECIDO, "acoes['s']"),
}


def test_arestas_do_exemplo():
    obtido = analisar_arquivo(str(RAIZ / "exemplos" / "exemplo.py"))
    faltando = ESPERADO - obtido
    sobrando = obtido - ESPERADO
    assert obtido == ESPERADO, (
        "\nFaltando:\n  " + "\n  ".join(map(str, sorted(faltando)))
        + "\nSobrando:\n  " + "\n  ".join(map(str, sorted(sobrando)))
    )


if __name__ == "__main__":
    test_arestas_do_exemplo()
    print("OK: todas as arestas conferem.")
