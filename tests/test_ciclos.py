"""Componentes fortemente conexos (Tarjan): grupos de módulos que se importam em ciclo."""
import unittest

from nucleo.analise.ciclos import componentes_fortes


class TestTarjan(unittest.TestCase):
    def test_sem_ciclo(self):
        self.assertEqual(componentes_fortes({"a", "b"}, [("a", "b")]), [])

    def test_ciclo_simples_e_isolado(self):
        nos = {"a", "b", "c", "d"}
        arestas = [("a", "b"), ("b", "a"), ("b", "c"), ("c", "d")]
        self.assertEqual(componentes_fortes(nos, arestas), [["a", "b"]])

    def test_dois_ciclos_e_triangulo(self):
        nos = set("abcdef")
        arestas = [("a", "b"), ("b", "c"), ("c", "a"), ("c", "d"), ("d", "e"), ("e", "d"), ("f", "f")]
        self.assertEqual(componentes_fortes(nos, arestas), [["a", "b", "c"], ["d", "e"], ["f"]])

    def test_grafo_grande_sem_recursao(self):
        n = 5000                                   # cadeia longa: recursão estouraria a pilha do Python
        nos = {str(i) for i in range(n)}
        arestas = [(str(i), str(i + 1)) for i in range(n - 1)] + [(str(n - 1), "0")]
        self.assertEqual(len(componentes_fortes(nos, arestas)[0]), n)


if __name__ == "__main__":
    unittest.main()
