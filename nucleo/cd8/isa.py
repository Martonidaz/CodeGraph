"""Conjunto de instruções (ISA) da CD-8.

Cada instrução ocupa 16 bits = 2 bytes na memória:
    bits 15..12  opcode (qual operação, 0..15)
    bits 11..10  rd     (registrador de destino, R0..R3)
    bits  9..8   rs     (registrador de origem)
    bits  7..0   imm    (número imediato ou endereço, 0..255)
"""
# nome: (opcode, formato). Formato diz quais campos o assembly escreve.
OPCODES = {
    "HALT":  (0, ""),      # para a CPU
    "LDI":   (1, "ri"),    # rd ← imm
    "LOAD":  (2, "ri"),    # rd ← mem[imm]
    "STORE": (3, "ri"),    # mem[imm] ← rd
    "ADD":   (4, "rr"),    # rd ← rd + rs
    "SUB":   (5, "rr"),    # rd ← rd − rs
    "CMP":   (6, "rr"),    # só atualiza Z e N com rd − rs
    "JMP":   (7, "i"),     # pc ← imm
    "JZ":    (8, "i"),     # se Z: pc ← imm
    "JNZ":   (9, "i"),     # se não Z
    "JN":    (10, "i"),    # se N (negativo)
    "SYS":   (11, "i"),    # chamada ao "sistema": 0 imprime R0 como inteiro, 1 imprime texto em mem[R0..]
}
NOMES = {op: nome for nome, (op, _) in OPCODES.items()}


def codificar(op, rd=0, rs=0, imm=0):
    palavra = (op << 12) | (rd << 10) | (rs << 8) | (imm & 0xFF)
    return [palavra >> 8, palavra & 0xFF]          # byte alto primeiro (big-endian)


def decodificar(alto, baixo):
    palavra = (alto << 8) | baixo
    return palavra >> 12, (palavra >> 10) & 3, (palavra >> 8) & 3, palavra & 0xFF


def desmontar(op, rd, rs, imm):
    nome = NOMES.get(op, f"?{op}")
    fmt = OPCODES.get(nome, (0, ""))[1]
    if fmt == "ri":
        return f"{nome} R{rd}, {imm}"
    if fmt == "rr":
        return f"{nome} R{rd}, R{rs}"
    if fmt == "i":
        return f"{nome} {imm}"
    return nome
