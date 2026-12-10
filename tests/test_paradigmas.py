"""Paradigmas por linha: contagens exatas."""
import unittest

from nucleo.analise.paradigmas import paradigmas_do_codigo

CODIGO = """class Conta:
    def __init__(self):
        self.saldo = 0

def total(xs):
    s = 0
    for x in xs:
        s += x
    return s

dobros = [x * 2 for x in range(3)]
pares = list(filter(lambda x: x % 2 == 0, dobros))
"""


class TestParadigmas(unittest.TestCase):
    def test_contagem(self):
        r = paradigmas_do_codigo(CODIGO)
        self.assertEqual({k: v["linhas"] for k, v in r.items()},
                         {"orientado a objetos": 3, "procedural": 5, "funcional": 2})
        self.assertEqual(r["procedural"]["percentual"], 50.0)


if __name__ == "__main__":
    unittest.main()
