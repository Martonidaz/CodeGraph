"""CD-8: montador e CPU (ciclo busca → decodifica → executa)."""
import unittest

from nucleo.cd8.montador import montar, ErroDeMontagem
from nucleo.cd8.cpu import CPU


def rodar(fonte, passos=1000):
    cpu = CPU(montar(fonte))
    cpu.rodar(passos)
    return cpu


class TestMontador(unittest.TestCase):
    def test_codificacao(self):
        # LDI R1, 5 → opcode 1 | rd 01 | rs 00 | imm 00000101 = 0001 01 00 00000101
        self.assertEqual(montar("LDI R1, 5")[:2], [0b00010100, 5])

    def test_rotulos(self):
        m = montar("ini: JMP fim\nHALT\nfim: HALT")
        self.assertEqual(m[1], 4)   # fim está no byte 4

    def test_erro_com_linha(self):
        with self.assertRaises(ErroDeMontagem) as e:
            montar("LDI R1, 5\nVOAR R2")
        self.assertIn("linha 2", str(e.exception))


class TestCPU(unittest.TestCase):
    def test_soma_e_print(self):
        cpu = rodar("LDI R0, 2\nLDI R1, 3\nADD R0, R1\nSYS 0\nHALT")
        self.assertEqual(cpu.saida, "5\n")

    def test_negativo_complemento_de_2(self):
        cpu = rodar("LDI R0, 2\nLDI R1, 3\nSUB R0, R1\nSYS 0\nHALT")
        self.assertEqual(cpu.saida, "-1\n")
        self.assertEqual(cpu.reg[0], 255)
        self.assertEqual(cpu.n, 1)

    def test_laco_contagem(self):
        fonte = """
            LDI R0, 3
            LDI R1, 1
        laco: SYS 0
            SUB R0, R1
            JNZ laco
            HALT"""
        self.assertEqual(rodar(fonte).saida, "3\n2\n1\n")

    def test_load_store(self):
        cpu = rodar("LDI R2, 42\nSTORE R2, 200\nLOAD R0, 200\nSYS 0\nHALT")
        self.assertEqual(cpu.mem[200], 42)
        self.assertEqual(cpu.saida, "42\n")

    def test_hello_world(self):
        fonte = 'LDI R0, txt\nSYS 1\nHALT\ntxt: .str "hello world!"'
        self.assertEqual(rodar(fonte).saida, "hello world!\n")

    def test_trace_registra_cada_passo(self):
        cpu = rodar("LDI R0, 7\nHALT")
        self.assertEqual([p["instrucao"] for p in cpu.trace], ["LDI R0, 7", "HALT"])
        self.assertEqual(cpu.trace[0]["pc"], 0)
        self.assertEqual(cpu.trace[0]["reg"][0], 7)

    def test_limite_de_passos(self):
        cpu = rodar("x: JMP x", passos=50)
        self.assertFalse(cpu.parada)
        self.assertEqual(len(cpu.trace), 50)


if __name__ == "__main__":
    unittest.main()
