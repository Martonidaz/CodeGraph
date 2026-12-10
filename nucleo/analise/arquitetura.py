"""Camadas de arquitetura e matriz de dependências (DSM), a partir do grafo de imports.

1) Condensação: cada ciclo (SCC de Tarjan) vira UM nó → o grafo fica acíclico (DAG).
2) Camada de um módulo = 0 se não importa nada do projeto; senão 1 + maior camada do que ele importa.
   Camada 0 = base (usada por todos); a maior camada = topo (ponto de entrada).
3) DSM: tabela N×N com 1 em [linha i][coluna j] se o módulo i importa o j. Ordenando pelas camadas
   (base primeiro), toda dependência "saudável" fica ABAIXO da diagonal; uma marca ACIMA da diagonal
   só aparece dentro de um ciclo — é assim que a matriz deixa o problema visível.
"""
from nucleo.analise.ciclos import componentes_fortes


def camadas_de_arquitetura(nos, arestas):
    nos = set(nos)
    grupo = {n: (n,) for n in nos}
    for c in componentes_fortes(nos, arestas):
        g = tuple(c)
        for n in c:
            grupo[n] = g
    deps = {g: set() for g in grupo.values()}
    for o, d in arestas:
        if o in nos and d in nos and grupo[o] != grupo[d]:
            deps[grupo[o]].add(grupo[d])
    nivel = {}
    def calc(g):                                       # iterativo: pilha explícita (DAG, então termina)
        pilha = [g]
        while pilha:
            v = pilha[-1]
            pend = [w for w in deps[v] if w not in nivel]
            if pend:
                pilha.extend(pend); continue
            pilha.pop()
            nivel[v] = 1 + max((nivel[w] for w in deps[v]), default=-1)
    for g in sorted(deps):
        if g not in nivel:
            calc(g)
    return {n: nivel[grupo[n]] for n in nos}


def matriz_de_dependencias(nos, arestas):
    camada = camadas_de_arquitetura(nos, arestas)
    ordem = sorted(camada, key=lambda n: (camada[n], n))
    idx = {n: i for i, n in enumerate(ordem)}
    m = [[0] * len(ordem) for _ in ordem]
    for o, d in arestas:
        if o in idx and d in idx and o != d:
            m[idx[o]][idx[d]] = 1
    acima = [(ordem[i], ordem[j]) for i in range(len(ordem)) for j in range(i + 1, len(ordem)) if m[i][j]]
    return {"ordem": ordem, "camadas": [camada[n] for n in ordem], "matriz": m, "acima_da_diagonal": acima}
