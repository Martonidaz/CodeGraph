"""Converte um conjunto de arestas em texto Mermaid (flowchart).

Estilos:  chama  -->   (sólida)
          referencia  -.->  (tracejada)
          dinamica  --"⚠️ expr"-->  nó (("?")) próprio para cada uma
"""
import re

from nucleo.modelo import Aresta, CHAMA, REFERENCIA, DINAMICA


def _id(nome: str) -> str:
    """Mermaid só aceita ids simples: troca tudo que não é letra/dígito por _."""
    return "n_" + re.sub(r"\W", "_", nome)


def _rotulo(texto: str) -> str:
    # Aspas e < > quebrariam o rótulo (Mermaid trata < > como HTML).
    return texto.replace('"', "#quot;").replace("<", "#lt;").replace(">", "#gt;")


def chamadas_para_mermaid(arestas: set[Aresta], nos_isolados: set[str] = frozenset()) -> str:
    linhas = ["flowchart LR"]
    # Um nó sem arestas continua sendo nó de V: também aparece no diagrama.
    nos = set(nos_isolados) | {a.origem for a in arestas} | {a.destino for a in arestas if a.tipo != DINAMICA}

    # Agrupamento: métodos "Classe.m" ficam num subgraph da classe.
    grupos: dict[str, list[str]] = {}
    soltos = []
    for n in sorted(nos):
        if "." in n:
            grupos.setdefault(n.split(".")[0], []).append(n)
        else:
            soltos.append(n)
    for n in soltos:
        linhas.append(f'    {_id(n)}["{_rotulo(n)}"]')
    for classe, membros in sorted(grupos.items()):
        linhas.append(f'    subgraph sg_{classe}["classe {classe}"]')
        for m in membros:
            linhas.append(f'        {_id(m)}["{_rotulo(m.split(".", 1)[1])}"]')
        linhas.append("    end")

    # Ordenar torna a saída determinística (mesma entrada -> mesmo texto).
    for i, a in enumerate(sorted(arestas), start=1):
        o = _id(a.origem)
        if a.tipo == CHAMA:
            linhas.append(f"    {o} --> {_id(a.destino)}")
        elif a.tipo == REFERENCIA:
            linhas.append(f"    {o} -.-> {_id(a.destino)}")
        else:
            d = f"din{i}"
            linhas.append(f'    {d}(("?")):::dinamica')
            linhas.append(f'    {o} -- "⚠️ {_rotulo(a.detalhe)}" --> {d}')
    linhas.append("    classDef dinamica fill:#fff3cd,stroke:#d39e00")
    return "\n".join(linhas)



# ---------------- nível fluxo ----------------
_FORMAS = {  # forma do nó no Mermaid: abre, fecha
    "inicio": ('(["', '"])'),         # estádio (pílula)
    "fim": ('(["', '"])'),
    "comando": ('["', '"]'),          # retângulo
    "decisao": ('{"', '"}'),          # losango
    "nao_expandido": ('[/"', '"/]'),  # paralelogramo: bloco não expandido
}


def fluxo_para_mermaid(grafo) -> str:
    linhas = ["flowchart TD"]
    for no in grafo.nos.values():
        abre, fecha = _FORMAS[no.forma]
        linhas.append(f"    f{no.id}{abre}{_rotulo(no.texto)}{fecha}")
    for o, d, r in sorted(grafo.arestas):
        seta = f'-- "{r}" -->' if r else "-->"
        linhas.append(f"    f{o} {seta} f{d}")
    return "\n".join(linhas)


# ---------------- nível ast ----------------
def arvore_para_mermaid(arvore) -> str:
    linhas = ["flowchart TD"]
    for i, r in arvore.rotulos.items():
        linhas.append(f'    a{i}["{_rotulo(r)}"]')
    for p, f, campo in sorted(arvore.arestas, key=lambda a: a[1]):  # ordem do código
        linhas.append(f'    a{p} -- "{campo}" --> a{f}')
    return "\n".join(linhas)
