"""ULA (Unidade Lógica e Aritmética) de 8 bits feita só com as portas de portas.py.

Bits em lista, do menos significativo (índice 0) ao mais (índice 7).
Devolve (resultado, Z, N): Z = resultado é zero; N = bit 7 aceso (negativo em complemento de 2).
"""
from . import portas as _p
from .portas import somador_completo

# nomes das operações (texto, para não confundir com as funções-porta de portas.py)
ADD, SUB, AND, OR, XOR = "ADD", "SUB", "AND", "OR", "XOR"


def somar(a, b, vem=0):
    """Somador de 8 bits em cascata ("ripple carry"): o vai-um anda da coluna 0 até a 7."""
    r = []
    for i in range(8):
        s, vem = somador_completo(a[i], b[i], vem)
        r.append(s)
    return r                     # o vai-um final é descartado: aritmética mod 256


def ula(op, a, b):
    if op == ADD:
        r = somar(a, b)
    elif op == SUB:
        # a − b = a + (¬b + 1): inverte os bits de b e entra com vai-um 1 (complemento de 2)
        r = somar(a, [_p.NOT(x) for x in b], 1)
    elif op == AND:
        r = [_p.AND(x, y) for x, y in zip(a, b)]
    elif op == OR:
        r = [_p.OR(x, y) for x, y in zip(a, b)]
    elif op == XOR:
        r = [_p.XOR(x, y) for x, y in zip(a, b)]
    else:
        raise ValueError(f"operação desconhecida: {op}")
    z = 1
    for x in r:
        z = _p.AND(z, _p.NOT(x))  # Z = ¬r0 · ¬r1 · … · ¬r7
    return r, z, r[7]


# ---------- camada "portas e tensão" para o visualizador ----------
# Custo em NANDs (contado em portas.py): NOT=1, AND=2, OR=3, XOR=4
# meio somador = XOR + AND = 6 · somador completo = 2 meios + OR = 15 · 8 bits = 120
NANDS = {ADD: 120, SUB: 128, AND: 16, OR: 24, XOR: 32}
VCC = 3.3                        # MODELO DIDÁTICO: bit 1 = 3,3 V, bit 0 = 0 V (chips reais têm faixas, não valores exatos)


def colunas(op, a, b):
    """Coluna a coluna (bit 0 → 7): entradas, vai-um que entra, saída e vai-um que sai (só ADD/SUB)."""
    if op in (ADD, SUB):
        bb = b if op == ADD else [_p.NOT(x) for x in b]
        vem, r = (0 if op == ADD else 1), []
        for i in range(8):
            s, vai = somador_completo(a[i], bb[i], vem)
            r.append({"a": a[i], "b": bb[i], "vem": vem, "s": s, "vai": vai})
            vem = vai
        return r
    porta = {AND: _p.AND, OR: _p.OR, XOR: _p.XOR}[op]
    return [{"a": a[i], "b": b[i], "s": porta(a[i], b[i])} for i in range(8)]


def tensao(bit):
    return VCC if bit else 0.0
