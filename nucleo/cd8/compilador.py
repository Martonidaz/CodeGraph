"""Compilador didático: um subconjunto pequeno de Python → assembly da CD-8.

Suportado: inteiros (8 bits, −128..127), variáveis, + e −, print(expr) ou print("texto"),
if/else e while com uma comparação (==, !=, <, >).
O resto é recusado com a linha do problema: nunca "chutamos" uma tradução.

Convenção: cada variável mora num byte fixo da memória (a partir de 0xC0);
expressões são calculadas em R0, com R1 como auxiliar.
"""
import ast

BASE_VARS = 0xC0


class NaoSuportado(ValueError):
    pass


class _Gerador:
    def __init__(self):
        self.asm, self.textos, self.vars, self.n = [], [], {}, 0
        self.origem = {}                      # índice em asm → linha do Python que o gerou

    def rotulo(self, base):
        self.n += 1
        return f"{base}{self.n}"

    def erro(self, no, oque):
        raise NaoSuportado(f"linha {no.lineno}: {oque} não é suportado na CD-8")

    def end(self, nome):
        if nome not in self.vars:
            self.vars[nome] = BASE_VARS + len(self.vars)
        return self.vars[nome]

    # ---- expressões: resultado em R<reg> ----
    def atomo(self, no, reg):
        if isinstance(no, ast.Constant) and type(no.value) is int:
            if not -128 <= no.value <= 127:
                self.erro(no, f"o número {no.value} (fora de 8 bits)")
            self.asm.append(f"LDI R{reg}, {no.value}")
        elif isinstance(no, ast.Name):
            if no.id not in self.vars:
                raise NaoSuportado(f"linha {no.lineno}: variável '{no.id}' usada antes de receber valor")
            self.asm.append(f"LOAD R{reg}, {self.vars[no.id]}")
        else:
            self.erro(no, type(no).__name__)

    def expr(self, no):
        if isinstance(no, ast.BinOp) and isinstance(no.op, (ast.Add, ast.Sub)):
            self.atomo(no.left, 0)
            self.atomo(no.right, 1)
            self.asm.append(("ADD" if isinstance(no.op, ast.Add) else "SUB") + " R0, R1")
        elif isinstance(no, ast.UnaryOp) and isinstance(no.op, ast.USub) and isinstance(no.operand, ast.Constant):
            self.atomo(ast.copy_location(ast.Constant(-no.operand.value), no), 0)
        else:
            self.atomo(no, 0)

    def condicao(self, no, falso):
        """Gera o teste e salta para `falso` quando a condição NÃO vale."""
        if not (isinstance(no, ast.Compare) and len(no.ops) == 1):
            self.erro(no, "condição que não é uma comparação simples")
        op, dir_ = no.ops[0], no.comparators[0]
        esq = no.left
        if isinstance(op, ast.Gt):                 # a > b  ≡  b < a
            op, esq, dir_ = ast.Lt(), dir_, esq
        self.atomo(esq, 0)
        self.atomo(dir_, 1)
        self.asm.append("CMP R0, R1")              # flags de R0 − R1
        if isinstance(op, ast.Eq):
            self.asm.append(f"JNZ {falso}")
        elif isinstance(op, ast.NotEq):
            self.asm.append(f"JZ {falso}")
        elif isinstance(op, ast.Lt):               # a < b ⇔ a − b negativo (sem overflow)
            verdade = self.rotulo("v")
            self.asm += [f"JN {verdade}", f"JMP {falso}", f"{verdade}:"]
        else:
            self.erro(no, type(op).__name__)

    # ---- comandos ----
    def bloco(self, corpo):
        for no in corpo:
            self.comando(no)

    def comando(self, no):
        inicio = len(self.asm)
        self._comando(no)
        for i in range(inicio, len(self.asm)):   # comandos internos (corpo do while) já marcaram as suas
            self.origem.setdefault(i, no.lineno)

    def _comando(self, no):
        if isinstance(no, ast.Assign) and len(no.targets) == 1 and isinstance(no.targets[0], ast.Name):
            self.expr(no.value)
            self.asm.append(f"STORE R0, {self.end(no.targets[0].id)}")
        elif (isinstance(no, ast.Expr) and isinstance(no.value, ast.Call)
              and isinstance(no.value.func, ast.Name) and no.value.func.id == "print"
              and len(no.value.args) == 1 and not no.value.keywords):
            arg = no.value.args[0]
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                r = self.rotulo("txt")
                self.textos.append(f'{r}: .str "{arg.value}"')
                self.asm += [f"LDI R0, {r}", "SYS 1"]
            else:
                self.expr(arg)
                self.asm.append("SYS 0")
        elif isinstance(no, ast.While) and not no.orelse:
            ini, fim = self.rotulo("enquanto"), self.rotulo("fim")
            self.asm.append(f"{ini}:")
            self.condicao(no.test, fim)
            self.bloco(no.body)
            self.asm += [f"JMP {ini}", f"{fim}:"]
        elif isinstance(no, ast.If):
            senao, fim = self.rotulo("senao"), self.rotulo("fimse")
            self.condicao(no.test, senao)
            self.bloco(no.body)
            self.asm += [f"JMP {fim}", f"{senao}:"]
            self.bloco(no.orelse)
            self.asm.append(f"{fim}:")
        else:
            self.erro(no, type(no).__name__)


def compilar(codigo):
    return compilar_com_linhas(codigo)[0]


def compilar_com_linhas(codigo):
    """Devolve (assembly, linha_de_instrucao): linha_de_instrucao[k] = linha do Python que gerou
    a k-ésima instrução (que fica no endereço 2·k da memória da CD-8)."""
    g = _Gerador()
    g.bloco(ast.parse(codigo).body)
    linhas, pendentes, origem = [], [], []
    itens = [(it, g.origem.get(i)) for i, it in enumerate(g.asm)] + [("HALT", None)] + [(t, None) for t in g.textos]
    for item, lin in itens:                    # rótulo sozinho cola na próxima instrução
        if item.endswith(":"):
            pendentes.append(item)
        else:
            linhas.append(" ".join(pendentes + [item])); pendentes = []
            if not item.lstrip().split(" ")[-2:-1] == [".str"] and ".str" not in item:
                origem.append(lin)
    if pendentes:
        linhas.append(" ".join(pendentes) + " HALT"); origem.append(None)
    return "\n".join(linhas), origem
