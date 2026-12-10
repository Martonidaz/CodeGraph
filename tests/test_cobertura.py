"""Cobertura de linhas com settrace: conjuntos exatos de linhas."""
import unittest

from nucleo.execucao.cobertura import medir

CODIGO = """def dobro(x):
    if x > 0:
        return 2 * x
    return 0

print(dobro(3))
"""


class TestCobertura(unittest.TestCase):
    def test_conjuntos_exatos(self):
        r = medir(CODIGO, "t.py")
        self.assertEqual(r["executaveis"], [1, 2, 3, 4, 6])
        self.assertEqual(r["nao_executadas"], [4])          # x > 0: o "return 0" nunca roda
        self.assertEqual(r["percentual"], 80.0)

    def test_tudo_coberto(self):
        r = medir(CODIGO + "print(dobro(-1))\n", "t.py")
        self.assertEqual(r["nao_executadas"], [])
        self.assertEqual(r["percentual"], 100.0)

    def test_erro_nao_derruba(self):
        r = medir("x = 1\n1/0\ny = 2\n", "t.py")
        self.assertEqual(r["nao_executadas"], [3])
        self.assertTrue(r["erro"].startswith("ZeroDivisionError"))


if __name__ == "__main__":
    unittest.main()
