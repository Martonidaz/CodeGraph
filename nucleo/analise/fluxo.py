"""Nível `fluxo`: grafo de fluxo de controle (CFG) de UMA função (ou do módulo).

Ideia: construímos o grafo comando a comando, carregando uma lista de
"saídas pendentes": pontas de seta que ainda não sabem para onde vão.
Cada pendente é (id_do_no, rotulo). O próximo comando "fecha" todas elas.

  comando simples : liga pendentes -> nó; pendentes = [(nó, "")]
  if              : nó de decisão; ramo 'sim' e ramo 'não'; junta as saídas
  for / while     : nó de decisão; corpo volta para ele (CICLO); saída 'fim'
  break/continue  : saem do loop / voltam ao topo do loop
  return          : vai direto para Fim; nada fica pendente
"""
import ast
from dataclasses import dataclass, field

INICIO, FIM = "Início", "Fim"

INICIO_F, FIM_F, COMANDO, DECISAO, NAO_EXPANDIDO = "inicio", "fim", "comando", "decisao", "nao_expandido"


@dataclass
class No:
    id: int
    forma: str
    texto: str


@dataclass
class GrafoFluxo:
    nos: dict[int, No] = field(default_factory=dict)
    arestas: set[tuple[int, int, str]] = field(default_factory=set)  # (origem, destino, rotulo)

    def novo(self, forma, texto) -> int:
        i = len(self.nos)                 # ids 0, 1, 2... na ordem de criação
        self.nos[i] = No(i, forma, texto)
        return i

    def ligar(self, pendentes, destino):
        for origem, rotulo in pendentes:
            self.arestas.add((origem, destino, rotulo))

    def arestas_por_texto(self) -> set[tuple[str, str, str]]:
        t = lambda i: self.nos[i].texto
        return {(t(o), t(d), r) for o, d, r in self.arestas}


@dataclass
class _Loop:
    topo: int                                   # para onde 'continue' volta
    saidas: list = field(default_factory=list)  # 'break' pendentes


class ConstrutorDeFluxo:
    def __init__(self):
        self.g = GrafoFluxo()
        self.loops: list[_Loop] = []            # pilha de loops (para break/continue)

    def construir(self, comandos) -> GrafoFluxo:
        inicio = self.g.novo(INICIO_F, INICIO)
        fim = self.g.novo(FIM_F, FIM)
        self.fim = fim
        pendentes = self._bloco(comandos, [(inicio, "")])
        self.g.ligar(pendentes, fim)            # cair no fim do corpo = terminar
        return self.g

    def _bloco(self, comandos, pendentes):
        for c in comandos:
            if not pendentes:                   # código depois de return/break: inalcançável
                break
            pendentes = self._comando(c, pendentes)
        return pendentes

    def _simples(self, texto, pendentes, forma=COMANDO):
        n = self.g.novo(forma, texto)
        self.g.ligar(pendentes, n)
        return n

    def _comando(self, c, pendentes):
        if isinstance(c, ast.If):
            d = self._simples(f"if {ast.unparse(c.test)}", pendentes, DECISAO)
            saida_sim = self._bloco(c.body, [(d, "sim")])
            saida_nao = self._bloco(c.orelse, [(d, "não")]) if c.orelse else [(d, "não")]
            return saida_sim + saida_nao

        if isinstance(c, (ast.For, ast.AsyncFor, ast.While)):
            if isinstance(c, ast.While):
                d = self._simples(f"while {ast.unparse(c.test)}", pendentes, DECISAO)
                entra, sai = "sim", "não"
            else:
                d = self._simples(f"for {ast.unparse(c.target)} in {ast.unparse(c.iter)}", pendentes, DECISAO)
                entra, sai = "próximo", "fim"
            loop = _Loop(d)
            self.loops.append(loop)
            fim_corpo = self._bloco(c.body, [(d, entra)])
            self.loops.pop()
            self.g.ligar(fim_corpo, d)          # a seta que volta: o CICLO do loop
            normal = self._bloco(c.orelse, [(d, sai)]) if c.orelse else [(d, sai)]
            return normal + loop.saidas         # 'break' pula o else

        if isinstance(c, ast.Return):
            n = self._simples(ast.unparse(c), pendentes)
            self.g.ligar([(n, "")], self.fim)
            return []

        if isinstance(c, ast.Break):
            n = self._simples("break", pendentes)
            self.loops[-1].saidas.append((n, ""))
            return []

        if isinstance(c, ast.Continue):
            n = self._simples("continue", pendentes)
            self.g.ligar([(n, "")], self.loops[-1].topo)
            return []

        if isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            tipo = "class" if isinstance(c, ast.ClassDef) else "def"
            return [(self._simples(f"{tipo} {c.name}", pendentes), "")]

        if isinstance(c, (ast.Try, ast.With, ast.AsyncWith, ast.Match)) or (
                hasattr(ast, "TryStar") and isinstance(c, ast.TryStar)):
            # Ainda não expandimos: um bloco único, marcado como tal.
            cabecalho = ast.unparse(c).splitlines()[0]
            return [(self._simples(f"{cabecalho} …", pendentes, NAO_EXPANDIDO), "")]

        return [(self._simples(ast.unparse(c), pendentes), "")]   # comando simples


def fluxo_do_arquivo(caminho: str, funcao: str | None = None) -> GrafoFluxo:
    """Sem `funcao`: fluxo do código no nível do módulo. Com ela: da função
    (aceita "nome" ou "Classe.metodo")."""
    with open(caminho, encoding="utf-8") as arq:
        return fluxo_do_codigo(arq.read(), funcao)


def fluxo_do_codigo(codigo: str, funcao: str | None = None) -> GrafoFluxo:
    arvore = ast.parse(codigo)
    if funcao is None:
        return ConstrutorDeFluxo().construir(arvore.body)
    alvo = _achar_funcao(arvore, funcao)
    if alvo is None:
        raise ValueError(f"função '{funcao}' não encontrada")
    return ConstrutorDeFluxo().construir(alvo.body)


def _achar_funcao(arvore, nome):
    classe, _, metodo = nome.rpartition(".")
    corpo = arvore.body
    if classe:
        corpo = next((c.body for c in corpo if isinstance(c, ast.ClassDef) and c.name == classe), [])
    return next((f for f in corpo if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))
                 and f.name == (metodo or nome)), None)
