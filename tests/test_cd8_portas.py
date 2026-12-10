"""Camada de portas e tensão: colunas do somador exatas."""
import unittest

from nucleo.cd8.cpu import CPU
from nucleo.cd8.montador import montar
from nucleo.cd8.ula import ADD, SUB, colunas, tensao


def bits(n):
    return [(n >> i) & 1 for i in range(8)]


class TestPortas(unittest.TestCase):
    def test_3_mais_5(self):
        c = colunas(ADD, bits(3), bits(5))       # 011 + 101 = 1000
        self.assertEqual([x["s"] for x in c], bits(8))
        self.assertEqual([x["vai"] for x in c[:4]], [1, 1, 1, 0])   # o vai-um "anda" 3 colunas

    def test_sub_entra_com_vai_um_e_b_invertido(self):
        c = colunas(SUB, bits(5), bits(3))
        self.assertEqual(c[0]["vem"], 1)
        self.assertEqual([x["b"] for x in c], bits(255 - 3))
        self.assertEqual([x["s"] for x in c], bits(2))

    def test_tensao_modelo(self):
        self.assertEqual((tensao(0), tensao(1)), (0.0, 3.3))

    def test_cpu_registra_ula_so_nas_contas(self):
        cpu = CPU(montar("LDI R0, 3\nLDI R1, 5\nADD R0, R1\nHALT")).rodar()
        self.assertIsNone(cpu.trace[0]["ula"])
        self.assertEqual((cpu.trace[2]["ula"]["a"], cpu.trace[2]["ula"]["b"], cpu.trace[2]["ula"]["nands"]), (3, 5, 120))


if __name__ == "__main__":
    unittest.main()
