"""Nível `chamadas`: grafo dirigido e rotulado (passada 2).

Regra central: o TIPO da aresta depende da POSIÇÃO do nome na AST.
  - nome em Call.func, resolvido      -> chama
  - nome lido (Load) em outro lugar   -> referencia
  - Call.func não resolvível          -> dinamica (destino "?")
"""
import ast
import builtins
from dataclasses import dataclass, field

from nucleo.analise.definicoes import Definicoes, coletar
from nucleo.modelo import Aresta, CHAMA, REFERENCIA, DINAMICA, DESCONHECIDO

BUILTINS = set(dir(builtins))   # print, sum, getattr, ... (ignorados)
MODULO = "<modulo>"


@dataclass
class Escopo:
    """Um 'lugar' onde código roda: o módulo, uma função ou um método."""
    nome: str                                         # "main", "Relatorio.gerar"
    classe: str | None = None                         # classe dona, se for método
    parametros: set[str] = field(default_factory=set)
    tipos: dict[str, str] = field(default_factory=dict)  # variável -> classe


class AnalisadorDeChamadas(ast.NodeVisitor):
    def __init__(self, defs: Definicoes, projeto=None):
        self.defs = defs
        # projeto: nome local -> ("mod", "loja.x") ou ("def", "loja.x.f"), com o que o destino define
        self.projeto = projeto or {}
        self.arestas: set[Aresta] = set()
        self.pilha: list[Escopo] = [Escopo(MODULO)]   # pilha de escopos
        self.consumidos: set[int] = set()             # id() dos nomes já usados como chamada
        self.classe_atual: str | None = None

    @property
    def escopo(self) -> Escopo:
        return self.pilha[-1]                         # topo da pilha = escopo atual

    def _add(self, tipo, destino, detalhe=""):
        self.arestas.add(Aresta(tipo, self.escopo.nome, destino, detalhe))

    # ---------- entrar e sair de escopos ----------
    def visit_ClassDef(self, no: ast.ClassDef):
        anterior, self.classe_atual = self.classe_atual, no.name
        for filho in no.body:
            self.visit(filho)
        self.classe_atual = anterior

    def visit_FunctionDef(self, no: ast.FunctionDef):
        nome = f"{self.classe_atual}.{no.name}" if self.classe_atual else no.name
        a = no.args
        params = {p.arg for p in a.posonlyargs + a.args + a.kwonlyargs}
        params |= {p.arg for p in (a.vararg, a.kwarg) if p}
        esc = Escopo(nome, self.classe_atual, params)
        if self.classe_atual and a.args:              # 1º parâmetro do método = self
            esc.tipos[a.args[0].arg] = self.classe_atual
        self.pilha.append(esc)                        # empilha
        for filho in no.body:
            self.visit(filho)
        self.pilha.pop()                              # desempilha

    visit_AsyncFunctionDef = visit_FunctionDef

    # ---------- inferência de tipo local mínima: x = Classe(...) ----------
    def visit_Assign(self, no: ast.Assign):
        self.visit(no.value)
        v = no.value
        if (len(no.targets) == 1 and isinstance(no.targets[0], ast.Name)
                and isinstance(v, ast.Call) and isinstance(v.func, ast.Name)
                and v.func.id in self.defs.classes):
            self.escopo.tipos[no.targets[0].id] = v.func.id
        else:
            for alvo in no.targets:                   # reatribuição apaga o tipo
                if isinstance(alvo, ast.Name):
                    self.escopo.tipos.pop(alvo.id, None)
        for alvo in no.targets:
            self.visit(alvo)

    # ---------- o coração: classificar cada chamada ----------
    def _sombreado(self, nome: str) -> bool:
        """True se o nome é parâmetro/variável local, escondendo a definição global."""
        return nome in self.escopo.parametros or nome in self.escopo.tipos

    def visit_Call(self, no: ast.Call):
        f = no.func
        if isinstance(f, ast.Name):
            self.consumidos.add(id(f))
            if self.defs.eh_definido(f.id) and not self._sombreado(f.id):
                self._add(CHAMA, f.id)                         # ler()
            elif self.projeto.get(f.id, ("",))[0] == "def" and not self._sombreado(f.id):
                self._add(CHAMA, self.projeto[f.id][1])        # from loja.x import f; f()
            elif f.id in BUILTINS or f.id in self.defs.importados:
                pass                                           # print(), externo
            else:
                self._add(DINAMICA, DESCONHECIDO, f.id)        # f(x)
        elif isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name):
            base = f.value.id
            classe = self.escopo.tipos.get(base)
            self.consumidos.add(id(f.value))
            if classe and f.attr in self.defs.classes.get(classe, ()):
                self._add(CHAMA, f"{classe}.{f.attr}")         # r.gerar()
            elif self.projeto.get(base, ("",))[0] in ("mod", "raiz") and not self._sombreado(base):
                tipo_ = self.projeto[base]
                mod = tipo_[1] if tipo_[0] == "mod" else base
                nomes = tipo_[2] if tipo_[0] == "mod" else (tipo_[1](base) or set())
                if f.attr in nomes:
                    self._add(CHAMA, f"{mod}.{f.attr}")        # from loja import estoque; estoque.f()
                else:                                          # o destino não define: não inventamos
                    self._add(DINAMICA, DESCONHECIDO, ast.unparse(f))
            elif base in self.defs.importados or base in BUILTINS:
                pass                                           # os.getcwd()
            else:
                self._add(DINAMICA, DESCONHECIDO, ast.unparse(f))
        elif (isinstance(f, ast.Attribute) and self._raiz_de(f.value) in self.projeto
                and self.projeto[self._raiz_de(f.value)][0] == "raiz"
                and not self._sombreado(self._raiz_de(f.value))):
            # import loja.estoque  →  loja.estoque.reservar(): o caminho pontuado É o módulo
            mod = ast.unparse(f.value)
            nomes = self.projeto[self._raiz_de(f.value)][1](mod)   # None = não é módulo do projeto
            if nomes is not None and f.attr in nomes:
                self._add(CHAMA, f"{mod}.{f.attr}")
            else:
                self._add(DINAMICA, DESCONHECIDO, ast.unparse(f))
        else:
            # getattr(r, "gerar")(), acoes["s"](...), lambda, etc.
            self._add(DINAMICA, DESCONHECIDO, ast.unparse(f))
            self.visit(f)                                      # analisa o que tem dentro
        for arg in no.args:
            self.visit(arg)
        for kw in no.keywords:
            self.visit(kw.value)

    @staticmethod
    def _raiz_de(no):
        """'loja' em loja.estoque (cadeia só de nomes); None se houver outra coisa no meio."""
        while isinstance(no, ast.Attribute):
            no = no.value
        return no.id if isinstance(no, ast.Name) else None

    def visit_Name(self, no: ast.Name):
        if (isinstance(no.ctx, ast.Load) and id(no) not in self.consumidos
                and self.defs.eh_definido(no.id) and not self._sombreado(no.id)):
            self._add(REFERENCIA, no.id)                       # aplicar(dobrar, ...)


def analisar_codigo(codigo: str) -> set[Aresta]:
    arvore = ast.parse(codigo)
    analisador = AnalisadorDeChamadas(coletar(arvore))
    analisador.visit(arvore)
    return analisador.arestas


def analisar_arquivo(caminho: str) -> set[Aresta]:
    return grafo_do_arquivo(caminho)[1]


def grafo_do_arquivo(caminho: str) -> tuple[set[str], set[Aresta]]:
    """Retorna o grafo completo G = (V, E): nós (inclusive isolados) e arestas."""
    with open(caminho, encoding="utf-8") as arq:
        return grafo_do_codigo(arq.read())


def grafo_do_codigo(codigo: str) -> tuple[set[str], set[Aresta]]:
    """Mesmo que grafo_do_arquivo, mas a partir do texto (ex.: o editor, sem salvar)."""
    arvore = ast.parse(codigo)
    defs = coletar(arvore)
    analisador = AnalisadorDeChamadas(defs)
    analisador.visit(arvore)
    return defs.nos() | {MODULO}, analisador.arestas
