"""Ciclos de dependência via componentes fortemente conexos (algoritmo de Tarjan, 1972).

Componente fortemente conexo (SCC) = conjunto máximo de nós em que todo nó
alcança todos os outros seguindo as setas. Num grafo de imports, um SCC com
2+ módulos (ou um módulo que importa a si mesmo) É um ciclo: mexer em um
obriga a entender todos. Tarjan acha todos os SCCs numa só busca em
profundidade, em O(N + E).

Ideia do algoritmo, por nó v:
  indice[v] = ordem em que a DFS chegou em v
  baixo[v]  = menor índice alcançável a partir de v usando nós ainda na pilha
  se baixo[v] == indice[v], v é a "raiz" de um SCC: desempilha até v.
Versão iterativa (pilha explícita) para não estourar o limite de recursão.
"""


def componentes_fortes(nos, arestas):
    """Lista dos ciclos (SCCs com 2+ nós ou laço próprio), cada um ordenado; lista ordenada."""
    viz = {n: [] for n in nos}
    lacos = set()
    for o, d in arestas:
        viz.setdefault(o, []).append(d)
        viz.setdefault(d, [])
        if o == d:
            lacos.add(o)
    indice, baixo, na_pilha, pilha, sccs = {}, {}, set(), [], []
    contador = 0
    for raiz in sorted(viz):
        if raiz in indice:
            continue
        trabalho = [(raiz, iter(viz[raiz]))]          # (nó, próximos vizinhos a visitar)
        indice[raiz] = baixo[raiz] = contador; contador += 1
        pilha.append(raiz); na_pilha.add(raiz)
        while trabalho:
            v, it = trabalho[-1]
            avancou = False
            for w in it:
                if w not in indice:                   # desce para w
                    indice[w] = baixo[w] = contador; contador += 1
                    pilha.append(w); na_pilha.add(w)
                    trabalho.append((w, iter(viz[w])))
                    avancou = True
                    break
                if w in na_pilha:                     # aresta de volta: w está no caminho atual
                    baixo[v] = min(baixo[v], indice[w])
            if avancou:
                continue
            trabalho.pop()                            # terminou v: sobe e propaga o "baixo"
            if trabalho:
                pai = trabalho[-1][0]
                baixo[pai] = min(baixo[pai], baixo[v])
            if baixo[v] == indice[v]:                 # v é raiz de um SCC
                comp = []
                while True:
                    w = pilha.pop(); na_pilha.discard(w); comp.append(w)
                    if w == v:
                        break
                if len(comp) > 1 or v in lacos:
                    sccs.append(sorted(comp))
    return sorted(sccs)
