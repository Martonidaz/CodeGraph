"""Portas lógicas: a menor peça da CPU. Cada uma recebe e devolve bits (0 ou 1).

Só NAND é "primitiva"; as demais são montadas com ela, como num chip real,
para mostrar que tudo pode sair de um único tipo de porta.
"""


def NAND(a, b):
    return 1 - (a & b)          # saída 0 só quando as duas entradas são 1


def NOT(a):
    return NAND(a, a)           # NAND com a mesma entrada nas duas pernas


def AND(a, b):
    return NOT(NAND(a, b))


def OR(a, b):
    return NAND(NOT(a), NOT(b))  # lei de De Morgan: a+b = ¬(¬a·¬b)


def XOR(a, b):
    n = NAND(a, b)               # 4 NANDs: forma clássica do XOR
    return NAND(NAND(a, n), NAND(b, n))


def meio_somador(a, b):
    """Soma 2 bits: soma = XOR, vai-um = AND."""
    return XOR(a, b), AND(a, b)


def somador_completo(a, b, vem):
    """Soma 3 bits (a, b e o vai-um que veio da coluna anterior) com 2 meio-somadores."""
    s1, c1 = meio_somador(a, b)
    s, c2 = meio_somador(s1, vem)
    return s, OR(c1, c2)
