"""Nível módulos: o grafo "quem importa quem" de um projeto inteiro (uma pasta).

Nó  = um módulo do projeto, com nome pontuado derivado do caminho (loja/servicos/pagamento.py → loja.servicos.pagamento).
Aresta IMPORTA = existe um `import` ou `from … import` que aponta para outro módulo DO PROJETO.
Bibliotecas de fora (json, pandas…) não viram nós: vão para `externos`, por módulo.
importlib.import_module(x) / __import__(x) com argumento não literal → aresta DINAMICA com destino "?".
"""
import ast
from dataclasses import dataclass, field
from pathlib import Path

from nucleo.modelo import Aresta, DESCONHECIDO, DINAMICA, IMPORTA

IGNORAR = {".git", ".venv", "venv", "__pycache__", "node_modules", ".tox", "build", "dist"}


@dataclass
class GrafoModulos:
    nos: set = field(default_factory=set)
    arestas: set = field(default_factory=set)
    externos: dict = field(default_factory=dict)   # módulo → {bibliotecas de fora}
    erros: dict = field(default_factory=dict)      # caminho relativo → mensagem
    arquivos: dict = field(default_factory=dict)   # módulo → caminho relativo


def arquivos_py(raiz):
    """Todos os .py da pasta, ignorando ambientes virtuais e afins. Caminhos relativos com '/'."""
    raiz = Path(raiz)
    for p in sorted(raiz.rglob("*.py")):
        if not IGNORAR & set(p.relative_to(raiz).parts):
            yield p.relative_to(raiz).as_posix()


def nome_do_modulo(rel):
    partes = rel[:-3].split("/")
    if partes[-1] == "__init__":
        partes = partes[:-1]
    return ".".join(partes)


def _pacote(rel):
    """Pacote ao qual o arquivo pertence (base para imports relativos)."""
    partes = rel[:-3].split("/")
    return partes[:-1]                       # __init__.py também: o pacote é a própria pasta


def _resolver(nome, nos):
    """Maior prefixo de `nome` que é módulo do projeto: 'loja.pedidos.criar' → 'loja.pedidos'."""
    partes = nome.split(".")
    for i in range(len(partes), 0, -1):
        candidato = ".".join(partes[:i])
        if candidato in nos:
            return candidato
    return None


def modulos_do_projeto(raiz, sobrescritos=None):
    """`sobrescritos`: {caminho relativo: texto} vindo do editor, ainda não salvo."""
    raiz, sobrescritos = Path(raiz), dict(sobrescritos or {})
    g = GrafoModulos()
    rels = sorted(set(arquivos_py(raiz)) | set(sobrescritos))
    for rel in rels:
        g.arquivos[nome_do_modulo(rel)] = rel
    g.nos = set(g.arquivos)

    for mod, rel in g.arquivos.items():
        texto = sobrescritos.get(rel)
        if texto is None:
            texto = (raiz / rel).read_text(encoding="utf-8", errors="replace")
        try:
            arvore = ast.parse(texto)
        except SyntaxError as e:
            g.erros[rel] = f"linha {e.lineno}: {e.msg}"
            continue
        for no in ast.walk(arvore):
            alvos = []
            if isinstance(no, ast.Import):
                alvos = [a.name for a in no.names]
            elif isinstance(no, ast.ImportFrom):
                if no.level:                                   # relativo: . sobe 0, .. sobe 1
                    base = _pacote(rel)[: len(_pacote(rel)) - (no.level - 1)]
                    prefixo = ".".join(base + ([no.module] if no.module else []))
                else:
                    prefixo = no.module or ""
                # "from pacote import x": x pode ser submódulo ou só um nome dentro do pacote
                alvos = [f"{prefixo}.{a.name}" if prefixo else a.name for a in no.names]
            elif isinstance(no, ast.Call) and _eh_import_dinamico(no):
                arg = no.args[0] if no.args else None
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    alvos = [arg.value]
                else:
                    g.arestas.add(Aresta(DINAMICA, mod, DESCONHECIDO, ast.unparse(no)))
            for alvo in alvos:
                destino = _resolver(alvo, g.nos)
                if destino and destino != mod:
                    g.arestas.add(Aresta(IMPORTA, mod, destino))
                elif destino is None:
                    g.externos.setdefault(mod, set()).add(alvo.split(".")[0])
    return g


def _eh_import_dinamico(no):
    f = no.func
    return ((isinstance(f, ast.Attribute) and f.attr == "import_module")
            or (isinstance(f, ast.Name) and f.id in ("__import__", "import_module")))
