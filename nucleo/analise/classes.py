"""Diagrama de classes (UML) do projeto, só com o que está escrito no código.

Nó    = classe do projeto, com nome qualificado "modulo.Classe", atributos e métodos.
Aresta herda  : class B(A)            → B herda de A        (generalização no UML)
Aresta compoe : self.x = A(...) em B  → B tem um A          (composição no UML)
Nomes resolvidos pela mesma regra dos imports: definido no arquivo, ou importado de um
módulo do projeto que o define. Base de fora do projeto (ex.: Exception) vira nó "📦 nome".
"""
import ast
from dataclasses import dataclass, field
from pathlib import Path

from nucleo.analise.modulos import _pacote, arquivos_py, nome_do_modulo

HERDA, COMPOE = "herda", "compoe"


@dataclass
class Classe:
    nome: str
    arquivo: str
    linha: int
    atributos: list = field(default_factory=list)
    metodos: list = field(default_factory=list)


def classes_do_projeto(raiz, buffers=None):
    raiz, buffers = Path(raiz), dict(buffers or {})
    arvores, erros = {}, {}
    for rel in sorted(set(arquivos_py(raiz)) | set(buffers)):
        texto = buffers.get(rel)
        if texto is None:
            texto = (raiz / rel).read_text(encoding="utf-8", errors="replace")
        try:
            arvores[rel] = ast.parse(texto)
        except SyntaxError as e:
            erros[rel] = f"linha {e.lineno}: {e.msg}"
    # passada 1: quem existe
    classes, por_mod = {}, {}
    for rel, arv in arvores.items():
        mod = nome_do_modulo(rel)
        for no in arv.body:
            if isinstance(no, ast.ClassDef):
                c = Classe(f"{mod}.{no.name}", rel, no.lineno)
                c.metodos = [m.name for m in no.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))]
                attrs = {t.id for m in no.body if isinstance(m, ast.Assign) for t in m.targets if isinstance(t, ast.Name)}
                for m in ast.walk(no):                 # self.x = ... em qualquer método
                    if isinstance(m, (ast.Assign, ast.AnnAssign)):
                        for t in (m.targets if isinstance(m, ast.Assign) else [m.target]):
                            if isinstance(t, ast.Attribute) and isinstance(t.value, ast.Name) and t.value.id == "self":
                                attrs.add(t.attr)
                c.atributos = sorted(attrs)
                classes[c.nome] = c
                por_mod.setdefault(mod, set()).add(no.name)
    # passada 2: ligações
    arestas = set()
    for rel, arv in arvores.items():
        mod = nome_do_modulo(rel)
        visiveis = {n: f"{mod}.{n}" for n in por_mod.get(mod, ())}
        for no in arv.body:                            # nomes importados de módulos do projeto
            if isinstance(no, ast.ImportFrom):
                if no.level:
                    base = _pacote(rel)[: len(_pacote(rel)) - (no.level - 1)]
                    pref = ".".join(base + ([no.module] if no.module else []))
                else:
                    pref = no.module or ""
                for a in no.names:
                    if a.name in por_mod.get(pref, ()):
                        visiveis[a.asname or a.name] = f"{pref}.{a.name}"

        def resolver(expr):
            if isinstance(expr, ast.Name):
                return visiveis.get(expr.id)
            return None

        for no in arv.body:
            if not isinstance(no, ast.ClassDef):
                continue
            eu = f"{mod}.{no.name}"
            for b in no.bases:
                alvo = resolver(b)
                if alvo:
                    arestas.add((eu, alvo, HERDA))
                elif isinstance(b, (ast.Name, ast.Attribute)) and ast.unparse(b) != "object":
                    arestas.add((eu, f"📦 {ast.unparse(b)}", HERDA))
            for m in ast.walk(no):
                if (isinstance(m, ast.Assign) and isinstance(m.value, ast.Call)
                        and any(isinstance(t, ast.Attribute) and isinstance(t.value, ast.Name) and t.value.id == "self"
                                for t in m.targets)):
                    alvo = resolver(m.value.func)
                    if alvo and alvo != eu:
                        arestas.add((eu, alvo, COMPOE))
    return classes, arestas, erros
