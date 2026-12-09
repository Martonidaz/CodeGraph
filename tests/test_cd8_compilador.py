"""Compilador: subconjunto de Python → assembly CD-8. O teste roda o resultado e compara com o Python real."""
import contextlib
import io
import unittest

from nucleo.cd8.compilador import compilar, NaoSuportado
from nucleo.cd8.cpu import CPU
from nucleo.cd8.montador import montar


def na_cd8(codigo):
    return CPU(montar(compilar(codigo))).rodar(5000).saida


def no_python(codigo):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(codigo, {})
    return buf.getvalue()


CASOS = {
    "hello": 'print("hello world!")',
    "soma": "a = 2\nb = 3\nprint(a + b)",
    "negativo": "x = 2 - 5\nprint(x)",
    "while": "n = 3\nwhile n != 0:\n    print(n)\n    n = n - 1",
    "if_else": "a = 4\nb = 7\nif a < b:\n    print(a)\nelse:\n    print(b)",
    "igual": "a = 5\nif a == 5:\n    print(1)\nif a > 9:\n    print(2)",
    "fib": "a = 0\nb = 1\nn = 8\nwhile n != 0:\n    print(a)\n    t = a + b\n    a = b\n    b = t\n    n = n - 1",
}


class TestCompilador(unittest.TestCase):
    def test_mesma_saida_que_o_python(self):
        for nome, codigo in CASOS.items():
            with self.subTest(nome):
                self.assertEqual(na_cd8(codigo), no_python(codigo))

    def test_recusa_o_que_nao_suporta_com_linha(self):
        with self.assertRaises(NaoSuportado) as e:
            compilar("a = 1\nb = [a]")
        self.assertIn("linha 2", str(e.exception))


if __name__ == "__main__":
    unittest.main()
