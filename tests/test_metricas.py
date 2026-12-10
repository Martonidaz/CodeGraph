"""Complexidade ciclomática M = E − N + 2, medida no grafo de fluxo (CFG) de cada função."""
import unittest

from nucleo.analise.metricas import complexidade_do_codigo

CODIGO = '''
def reta():
    x = 1

def um_if(x):
    if x:
        y = 1
    return 2

def laços(x):
    for i in x:
        if i:
            break
    while x:
        x -= 1

class C:
    def m(self, x):
        if x:
            return 1
        elif x > 2:
            return 2
        return 3
'''


class TestComplexidade(unittest.TestCase):
    def test_valores_conhecidos(self):
        r = complexidade_do_codigo(CODIGO)
        self.assertEqual({k: v["M"] for k, v in r.items()},
                         {"reta": 1, "um_if": 2, "laços": 4, "C.m": 3})

    def test_formula_vale(self):
        for v in complexidade_do_codigo(CODIGO).values():
            self.assertEqual(v["M"], v["E"] - v["N"] + 2)


if __name__ == "__main__":
    unittest.main()
