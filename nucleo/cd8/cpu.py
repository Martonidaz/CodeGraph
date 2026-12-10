"""CPU CD-8: o ciclo busca → decodifica → executa, usando a ULA feita de portas."""
from .isa import NOMES, decodificar, desmontar
from .ula import ula, colunas, NANDS, ADD, SUB


def _bits(n):
    return [(n >> i) & 1 for i in range(8)]


def _int(b):
    return sum(x << i for i, x in enumerate(b))


def _com_sinal(v):
    return v - 256 if v >= 128 else v              # complemento de 2: 255 → −1


class CPU:
    def __init__(self, programa):
        self.mem = list(programa) + [0] * (256 - len(programa))   # 256 bytes
        self.reg = [0, 0, 0, 0]                    # R0..R3
        self.pc = 0                                # contador de programa
        self.z = self.n = 0                        # flags: zero e negativo
        self.parada = False
        self.saida = ""
        self.trace = []                            # um registro por instrução, para o visualizador

    def _alu(self, op, a, b):
        self.ultima_ula = {"op": op, "a": a, "b": b, "colunas": colunas(op, _bits(a), _bits(b)), "nands": NANDS[op]}
        r, self.z, self.n = ula(op, _bits(a), _bits(b))
        return _int(r)

    def passo(self):
        pc = self.pc
        op, rd, rs, imm = decodificar(self.mem[pc], self.mem[(pc + 1) % 256])   # BUSCA + DECODIFICA
        self.pc = (pc + 2) % 256
        nome = NOMES.get(op)                       # EXECUTA
        self.ultima_ula = None
        if nome == "HALT":
            self.parada = True
        elif nome == "LDI":
            self.reg[rd] = imm
        elif nome == "LOAD":
            self.reg[rd] = self.mem[imm]
        elif nome == "STORE":
            self.mem[imm] = self.reg[rd]
        elif nome in ("ADD", "SUB"):
            self.reg[rd] = self._alu(ADD if nome == "ADD" else SUB, self.reg[rd], self.reg[rs])
        elif nome == "CMP":
            self._alu(SUB, self.reg[rd], self.reg[rs])
        elif nome == "JMP" or (nome == "JZ" and self.z) or (nome == "JNZ" and not self.z) \
                or (nome == "JN" and self.n):
            self.pc = imm
        elif nome == "SYS":
            if imm == 0:
                self.saida += f"{_com_sinal(self.reg[0])}\n"
            elif imm == 1:
                i, txt = self.reg[0], ""
                while self.mem[i]:
                    txt += chr(self.mem[i]); i = (i + 1) % 256
                self.saida += txt + "\n"
        elif nome is None:
            raise RuntimeError(f"opcode inválido {op} no endereço {pc}")
        self.trace.append({"pc": pc, "instrucao": desmontar(op, rd, rs, imm),
                           "reg": list(self.reg), "z": self.z, "n": self.n, "saida": self.saida,
                           "ula": self.ultima_ula})

    def rodar(self, limite=1000):
        while not self.parada and len(self.trace) < limite:
            self.passo()
        return self
