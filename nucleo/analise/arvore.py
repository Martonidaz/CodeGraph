"""Nível `ast` (real): a árvore sintática que o Python monta do seu código.

Uma árvore é um grafo dirigido sem ciclos em que cada nó tem um único pai.
Aresta = (pai, filho, campo): o campo diz QUAL papel o filho tem no pai
(ex.: em Call, `func` é o que é chamado e `args[0]` o primeiro argumento).
"""
import ast
from dataclasses import dataclass, field

OMITIR = (ast.expr_context,)   # Load/Store/Del: informação já mostrada no rótulo


def _rotulo(no: ast.AST) -> str:
    nome = type(no).__name__
    if isinstance(no, ast.Name):
        return f"{nome}: {no.id}"
    if isinstance(no, ast.Constant):
        return f"{nome}: {no.value!r}"
    if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return f"{nome}: {no.name}"
    if isinstance(no, ast.Attribute):
        return f"{nome}: .{no.attr}"
    if isinstance(no, ast.arg):
        return f"{nome}: {no.arg}"
    if isinstance(no, (ast.BinOp, ast.UnaryOp, ast.BoolOp)):
        return f"{nome}: {type(no.op).__name__}"
    return nome


@dataclass
class Arvore:
    rotulos: dict[int, str] = field(default_factory=dict)          # id -> rótulo
    arestas: list[tuple[int, int, str]] = field(default_factory=list)  # (pai, filho, campo)

    def arestas_por_texto(self) -> set[tuple[str, str, str]]:
        r = self.rotulos
        return {(r[p], r[f], c) for p, f, c in self.arestas}


def arvore_do_codigo(codigo: str) -> Arvore:
    arv = Arvore()

    def visitar(no: ast.AST) -> int:
        i = len(arv.rotulos)                       # ids na ordem de visita (pré-ordem)
        arv.rotulos[i] = _rotulo(no)
        for campo, valor in ast.iter_fields(no):   # cada campo do nó (body, func, args...)
            filhos = valor if isinstance(valor, list) else [valor]
            for k, filho in enumerate(filhos):
                if isinstance(filho, ast.AST) and not isinstance(filho, OMITIR):
                    nome = f"{campo}[{k}]" if isinstance(valor, list) else campo
                    arv.arestas.append((i, visitar(filho), nome))
        return i

    visitar(ast.parse(codigo))
    return arv
