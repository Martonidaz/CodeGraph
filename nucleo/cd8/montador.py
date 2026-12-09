"""Montador: texto assembly → bytes. Duas passagens, como o analisador de chamadas:
1ª calcula o endereço de cada rótulo; 2ª codifica as instruções já sabendo os endereços."""
import re

from .isa import OPCODES, codificar


class ErroDeMontagem(ValueError):
    pass


def _linhas(fonte):
    for n, linha in enumerate(fonte.splitlines(), 1):
        linha = linha.split(";")[0].strip()        # ';' inicia comentário
        rotulos = []                               # uma linha pode ter vários rótulos: "a: b: HALT"
        while (m := re.match(r"([A-Za-z_]\w*):\s*(.*)", linha)):
            rotulos.append(m.group(1))
            linha = m.group(2).strip()
        yield n, rotulos, linha


def _tamanho(linha):
    if not linha:
        return 0
    if linha.startswith(".str"):
        return len(_texto(linha)) + 1              # +1 para o byte 0 que marca o fim
    return 2


def _texto(linha):
    m = re.match(r'\.str\s+"(.*)"$', linha)
    if not m:
        raise ValueError("use .str \"texto\"")
    return m.group(1).encode("ascii")


def montar(fonte):
    rotulos, endereco = {}, 0
    for n, nomes, linha in _linhas(fonte):         # 1ª passagem
        for nome in nomes:
            rotulos[nome] = endereco
        try:
            endereco += _tamanho(linha)
        except ValueError as e:
            raise ErroDeMontagem(f"linha {n}: {e}") from None
    if endereco > 256:
        raise ErroDeMontagem(f"programa com {endereco} bytes não cabe em 256")

    def valor(tok, n):
        if tok in rotulos:
            return rotulos[tok]
        try:
            v = int(tok, 0)
        except ValueError:
            raise ErroDeMontagem(f"linha {n}: valor ou rótulo inválido '{tok}'") from None
        if not -128 <= v <= 255:
            raise ErroDeMontagem(f"linha {n}: {v} não cabe em 8 bits")
        return v & 0xFF                            # −1 vira 255 (complemento de 2)

    def reg(tok, n):
        if not re.fullmatch(r"R[0-3]", tok):
            raise ErroDeMontagem(f"linha {n}: registrador inválido '{tok}' (use R0..R3)")
        return int(tok[1])

    saida = []
    for n, _, linha in _linhas(fonte):             # 2ª passagem
        if not linha:
            continue
        if linha.startswith(".str"):
            saida += list(_texto(linha)) + [0]
            continue
        partes = linha.replace(",", " ").split()
        nome, args = partes[0].upper(), partes[1:]
        if nome not in OPCODES:
            raise ErroDeMontagem(f"linha {n}: instrução desconhecida '{nome}'")
        op, fmt = OPCODES[nome]
        if len(args) != len(fmt):
            raise ErroDeMontagem(f"linha {n}: {nome} espera {len(fmt)} operando(s)")
        rd = rs = imm = 0
        if fmt == "ri":
            rd, imm = reg(args[0], n), valor(args[1], n)
        elif fmt == "rr":
            rd, rs = reg(args[0], n), reg(args[1], n)
        elif fmt == "i":
            imm = valor(args[0], n)
        saida += codificar(op, rd, rs, imm)
    return saida
