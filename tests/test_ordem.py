"""O(·) empírico: o ajuste é exato em dados sintéticos; a medição real cai na classe certa."""
import unittest

from nucleo.execucao.ordem import ajuste_loglog, medir


class TestAjuste(unittest.TestCase):
    def test_potencia_exata(self):
        ns = [10, 20, 40, 80]
        r = ajuste_loglog(ns, [3 * n ** 2 for n in ns])
        self.assertEqual((r["b"], r["r2"], r["classe"]), (2.0, 1.0, "O(n²)"))

    def test_constante(self):
        r = ajuste_loglog([10, 100, 1000], [5, 5, 5])
        self.assertEqual(r["b"], 0.0)
        self.assertEqual(r["classe"], "O(1)")


class TestMedicao(unittest.TestCase):
    def test_linear_e_quadratica(self):
        codigo = ("def soma(lista):\n    s = 0\n    for x in lista:\n        s += x\n    return s\n\n"
                  "def pares(n):\n    c = 0\n    for i in range(n):\n        for j in range(n):\n            c += 1\n    return c\n")
        lin = medir(codigo, "t.py", "soma", tamanhos=[1000, 2000, 4000, 8000, 16000])
        quad = medir(codigo, "t.py", "pares", tamanhos=[50, 100, 200, 400])
        self.assertTrue(0.8 < lin["b"] < 1.25, lin)
        self.assertTrue(1.7 < quad["b"] < 2.4, quad)
        self.assertGreater(quad["r2"], 0.95)


if __name__ == "__main__":
    unittest.main()
