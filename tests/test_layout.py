import unittest

from nucleo.saida.layout import camadas, posicoes


class TestLayout(unittest.TestCase):
    def test_maior_caminho(self):
        nivel, _ = camadas({"a", "b", "c"}, [("a", "b"), ("b", "c"), ("a", "c")])
        self.assertEqual(nivel, {"a": 0, "b": 1, "c": 2})

    def test_ciclo_nao_trava(self):
        nivel, dag = camadas({"a", "b"}, [("a", "b"), ("b", "a")])
        self.assertEqual(len(dag), 1)

    def test_posicoes_distintas(self):
        p = posicoes(["a", "b", "c", "d"], [("a", "b"), ("a", "c"), ("b", "d")])
        self.assertEqual(len(set(p.values())), 4)
        self.assertLess(p["a"][1], p["d"][1])


if __name__ == "__main__":
    unittest.main()
