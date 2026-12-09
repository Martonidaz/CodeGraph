"""CD-8: portas lógicas e ULA. Teste exaustivo: 256 × 256 = 65.536 pares para cada operação."""
import unittest

from nucleo.cd8 import portas
from nucleo.cd8.ula import ula, ADD, SUB, AND, OR, XOR


def bits(n):
    """Inteiro 0..255 → lista de 8 bits, do menos significativo (bit 0) ao mais."""
    return [(n >> i) & 1 for i in range(8)]


def inteiro(b):
    return sum(bit << i for i, bit in enumerate(b))


class TestPortas(unittest.TestCase):
    def test_tabelas_verdade(self):
        for a in (0, 1):
            self.assertEqual(portas.NOT(a), 1 - a)
            for b in (0, 1):
                self.assertEqual(portas.AND(a, b), a & b)
                self.assertEqual(portas.OR(a, b), a | b)
                self.assertEqual(portas.XOR(a, b), a ^ b)

    def test_somador_completo(self):
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    s, vai = portas.somador_completo(a, b, c)
                    self.assertEqual(s + 2 * vai, a + b + c)


class TestULAExaustiva(unittest.TestCase):
    def test_todas_as_combinacoes(self):
        esperado = {ADD: lambda a, b: a + b, SUB: lambda a, b: a - b,
                    AND: lambda a, b: a & b, OR: lambda a, b: a | b, XOR: lambda a, b: a ^ b}
        for op, f in esperado.items():
            for a in range(256):
                for b in range(256):
                    r, z, n = ula(op, bits(a), bits(b))
                    v = f(a, b) % 256          # 8 bits: o resultado "dá a volta" (mod 256)
                    self.assertEqual(inteiro(r), v, (op, a, b))
                    self.assertEqual(z, int(v == 0))
                    self.assertEqual(n, v >> 7)   # bit 7 = sinal no complemento de 2


if __name__ == "__main__":
    unittest.main()
