"""cProfile: contagem exata de chamadas e tempo total ≥ tempo próprio."""
import unittest

from nucleo.execucao.perfil import medir

CODIGO = """def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)

class C:
    def m(self):
        return fib(10)

C().m()
"""


class TestPerfil(unittest.TestCase):
    def test_chamadas_exatas(self):
        f = medir(CODIGO, "t.py")["funcoes"]
        self.assertEqual(f["fib"]["chamadas"], 177)    # fib(10) faz 177 chamadas: 2·fib(11) − 1
        self.assertEqual(f["C.m"]["chamadas"], 1)

    def test_total_inclui_proprio(self):
        for v in medir(CODIGO, "t.py")["funcoes"].values():
            self.assertGreaterEqual(v["total_ms"], v["proprio_ms"])

    def test_memoria_da_funcao_que_aloca(self):
        codigo = "def cria():\n    return [0] * 100000\n\ndados = cria()\n"
        r = medir(codigo, "t.py")
        self.assertGreater(r["funcoes"]["cria"]["memoria_kb"], 700)   # 100 000 ponteiros × 8 bytes ≈ 781 KB
        self.assertIn("2", r["memoria_por_linha"])


if __name__ == "__main__":
    unittest.main()
