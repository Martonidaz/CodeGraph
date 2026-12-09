"""Testes dos níveis reais: tokens, ast e bytecode.

Rode com:  python tests/test_niveis_reais.py
O bytecode muda entre versões do Python; por isso o teste dele verifica
PROPRIEDADES que valem em qualquer versão 3.10+, e não a lista exata.
"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from nucleo.analise.tokens import tokens_do_codigo
from nucleo.analise.arvore import arvore_do_codigo
from nucleo.analise.bytecode import bytecode_do_codigo

HELLO = 'print("hello world!")\n'


def test_tokens_hello():
    obtido = [(t.tipo, t.texto) for t in tokens_do_codigo(HELLO)]
    esperado = [
        ("NAME", "print"), ("OP", "("), ("STRING", '"hello world!"'),
        ("OP", ")"), ("NEWLINE", "\n"), ("ENDMARKER", ""),
    ]
    assert obtido == esperado, obtido


def test_ast_hello():
    obtido = arvore_do_codigo(HELLO).arestas_por_texto()
    esperado = {
        ("Module", "Expr", "body[0]"),
        ("Expr", "Call", "value"),
        ("Call", "Name: print", "func"),
        ("Call", "Constant: 'hello world!'", "args[0]"),
    }
    assert obtido == esperado, obtido


def test_bytecode_hello():
    instrs = bytecode_do_codigo(HELLO)
    nomes = [i.opname for i in instrs]
    assert all(i.linha in (None, 0, 1) for i in instrs)          # tudo vem da linha 1
    assert any(i.opname.startswith("LOAD_") and i.argrepr == "print" for i in instrs), nomes
    assert any(i.opname == "LOAD_CONST" and i.argrepr == "'hello world!'" for i in instrs), nomes
    assert any(n.startswith("CALL") for n in nomes), nomes
    assert nomes[-1] == "RETURN_VALUE" or "RETURN_CONST" in nomes, nomes


def test_bytecode_inclui_funcoes():
    instrs = bytecode_do_codigo("def f(x):\n    return x + 1\n")
    assert {i.codigo for i in instrs} == {"<modulo>", "f"}
    assert any(i.codigo == "f" and i.opname.startswith("BINARY_") for i in instrs)


if __name__ == "__main__":
    for nome, fn in list(globals().items()):
        if nome.startswith("test_"):
            fn()
    print("OK: níveis reais conferem.")
