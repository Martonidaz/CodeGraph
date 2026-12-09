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
