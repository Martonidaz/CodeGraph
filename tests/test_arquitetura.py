"""Camadas e DSM: valores exatos."""
import unittest

from nucleo.analise.arquitetura import camadas_de_arquitetura, matriz_de_dependencias


class TestArquitetura(unittest.TestCase):
    def test_camadas(self):
        arestas = [("main", "servico"), ("servico", "util"), ("main", "util")]
        self.assertEqual(camadas_de_arquitetura({"main", "servico", "util"}, arestas),
                         {"util": 0, "servico": 1, "main": 2})

    def test_ciclo_vira_uma_camada(self):
        arestas = [("a", "b"), ("b", "a"), ("main", "a"), ("b", "base")]
        c = camadas_de_arquitetura({"a", "b", "main", "base"}, arestas)
        self.assertEqual(c, {"base": 0, "a": 1, "b": 1, "main": 2})

    def test_dsm_sem_ciclo_fica_abaixo_da_diagonal(self):
        r = matriz_de_dependencias({"main", "servico", "util"}, [("main", "servico"), ("servico", "util")])
        self.assertEqual(r["ordem"], ["util", "servico", "main"])
        self.assertEqual(r["matriz"], [[0, 0, 0], [1, 0, 0], [0, 1, 0]])
        self.assertEqual(r["acima_da_diagonal"], [])

    def test_dsm_ciclo_aparece_acima(self):
        r = matriz_de_dependencias({"a", "b"}, [("a", "b"), ("b", "a")])
        self.assertEqual(r["acima_da_diagonal"], [("a", "b")])


if __name__ == "__main__":
    unittest.main()
