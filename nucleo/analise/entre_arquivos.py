"""Nível chamadas com o projeto inteiro à vista: arestas que atravessam arquivos.

Ideia: o grafo de UM arquivo já sabe "quem chama quem" lá dentro. Os nomes que
vêm de `import` eram ignorados. Aqui olhamos cada import que aponta para um
módulo DO PROJETO, abrimos esse módulo (do disco ou do editor, sem salvar) e
perguntamos: o nome chamado existe lá? Se existe → aresta `chama` para
"modulo.nome". Se não existe → `dinamica` com destino "?" (nunca chutamos).
Bibliotecas de fora (json, pandas…) continuam ignoradas neste nível.
"""
import ast
from pathlib import Path

from nucleo.analise.chamadas import MODULO, AnalisadorDeChamadas
from nucleo.analise.definicoes import coletar
from nucleo.analise.modulos import _pacote, _resolver, arquivos_py, nome_do_modulo


def chamadas_com_projeto(raiz, rel, codigo, buffers=None):
    """Retorna (nós, arestas) do arquivo `rel`, ligando chamadas a outros módulos do projeto."""
    raiz, buffers = Path(raiz), dict(buffers or {})
    arquivos = {nome_do_modulo(r): r for r in set(arquivos_py(raiz)) | set(buffers) | {rel}}
    arvore = ast.parse(codigo)                     # SyntaxError sobe: quem chama decide o que mostrar
    defs = coletar(arvore)
    cache = {}

    def definidos(mod):                            # o que o módulo de destino define no nível superior
        if mod not in cache:
            r = arquivos[mod]
            texto = buffers.get(r)
            if texto is None:
                texto = (raiz / r).read_text(encoding="utf-8", errors="replace")
            try:
                d = coletar(ast.parse(texto))
                cache[mod] = d.funcoes | set(d.classes)
            except SyntaxError:
                cache[mod] = set()                 # destino quebrado: nada é "definido" lá
        return cache[mod]

    projeto = {}
    for no in arvore.body:
        if isinstance(no, ast.Import):             # import loja.estoque as e  → e é o módulo
            for a in no.names:
                if a.asname and a.name in arquivos:
                    projeto[a.asname] = ("mod", a.name, definidos(a.name))
                elif not a.asname and _resolver(a.name, arquivos):
                    # import loja.estoque → o nome visível é "loja"; o resto do caminho vem na chamada
                    projeto[a.name.split(".")[0]] = ("raiz", lambda m: definidos(m) if m in arquivos else None)
        elif isinstance(no, ast.ImportFrom):
            if no.level:                           # relativo: cada ponto extra sobe um pacote
                base = _pacote(rel)[: len(_pacote(rel)) - (no.level - 1)]
                prefixo = ".".join(base + ([no.module] if no.module else []))
            else:
                prefixo = no.module or ""
            for a in no.names:
                local = a.asname or a.name
                alvo = f"{prefixo}.{a.name}" if prefixo else a.name
                if alvo in arquivos:                                   # importou um submódulo
                    projeto[local] = ("mod", alvo, definidos(alvo))
                elif prefixo in arquivos and a.name in definidos(prefixo):
                    projeto[local] = ("def", alvo)                     # importou uma função/classe

    analisador = AnalisadorDeChamadas(defs, projeto)
    analisador.visit(arvore)
    externos = {a.destino for a in analisador.arestas if a.destino.count(".") and a.destino not in defs.nos()
                and _resolver(a.destino, arquivos)}
    return defs.nos() | {MODULO} | externos, analisador.arestas
