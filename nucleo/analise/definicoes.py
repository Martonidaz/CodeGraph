"""Passada 1: coletar as DEFINIÇÕES do arquivo (os nós do grafo).

Antes de saber "quem chama quem", precisamos saber "quem existe".
Isso vira o conjunto de nós V do grafo G = (V, E).
"""
import ast
from dataclasses import dataclass, field


@dataclass
class Definicoes:
    funcoes: set[str] = field(default_factory=set)          # {"ler", "main", ...}
    classes: dict[str, set[str]] = field(default_factory=dict)  # {"Relatorio": {"gerar"}}
    importados: set[str] = field(default_factory=set)       # nomes vindos de import

    def nos(self) -> set[str]:
        """Todos os nós qualificados: funções, classes e 'Classe.metodo'."""
        metodos = {f"{c}.{m}" for c, ms in self.classes.items() for m in ms}
        return self.funcoes | set(self.classes) | metodos

    def eh_definido(self, nome: str) -> bool:
        return nome in self.funcoes or nome in self.classes


def coletar(arvore: ast.Module) -> Definicoes:
    d = Definicoes()
    # Só olhamos o NÍVEL SUPERIOR do módulo (arvore.body), não funções aninhadas.
    for no in arvore.body:
        if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef)):
            d.funcoes.add(no.name)
        elif isinstance(no, ast.ClassDef):
            # Métodos = funções definidas diretamente no corpo da classe.
            d.classes[no.name] = {
                m.name for m in no.body
                if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))
            }
        elif isinstance(no, ast.Import):
            # import os.path  -> o nome visível é "os"
            d.importados |= {(a.asname or a.name).split(".")[0] for a in no.names}
        elif isinstance(no, ast.ImportFrom):
            d.importados |= {a.asname or a.name for a in no.names}
    return d
