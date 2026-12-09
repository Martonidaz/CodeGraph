"""Layout em camadas (versão simplificada do método de Sugiyama) para desenhar grafos dirigidos.

1. Quebrar ciclos: arestas de "volta" encontradas na busca em profundidade (DFS) são ignoradas no cálculo.
2. Camada de cada nó = comprimento do maior caminho que chega nele (raízes ficam na camada 0).
3. Ordem dentro da camada: média das posições dos pais (heurística do baricentro), para cruzar menos arestas.
Devolve {no: (x, y)} em pixels.
"""
from collections import defaultdict


def camadas(nos, arestas):
    filhos = defaultdict(list)
    for o, d in arestas:
        if o != d:
            filhos[o].append(d)
    # 1. DFS iterativa marcando arestas de volta (o → ancestral na pilha)
    estado, volta = {}, set()
    for raiz in sorted(nos):
        if raiz in estado:
            continue
        pilha = [(raiz, iter(sorted(filhos[raiz])))]
        estado[raiz] = "aberto"
        while pilha:
            no, it = pilha[-1]
            prox = next(it, None)
            if prox is None:
                estado[no] = "fechado"; pilha.pop()
            elif estado.get(prox) == "aberto":
                volta.add((no, prox))
            elif prox not in estado:
                estado[prox] = "aberto"; pilha.append((prox, iter(sorted(filhos[prox]))))
    # 2. maior caminho em um grafo acíclico: relaxamento em ordem topológica (algoritmo de Kahn)
    dag = [(o, d) for o, d in arestas if o != d and (o, d) not in volta and o in nos and d in nos]
    grau = {n: 0 for n in nos}
    for _, d in dag:
        grau[d] += 1
    nivel = {n: 0 for n in nos}
    fila = sorted(n for n in nos if grau[n] == 0)
    saidas = defaultdict(list)
    for o, d in dag:
        saidas[o].append(d)
    while fila:
        n = fila.pop(0)
        for d in saidas[n]:
            nivel[d] = max(nivel[d], nivel[n] + 1)
            grau[d] -= 1
            if grau[d] == 0:
                fila.append(d)
    return nivel, dag


def posicoes(nos, arestas, dx=190, dy=84):
    nivel, dag = camadas(set(nos), arestas)
    por_camada = defaultdict(list)
    for n in sorted(nos):
        por_camada[nivel[n]].append(n)
    pais = defaultdict(list)
    for o, d in dag:
        pais[d].append(o)
    pos = {}
    for c in sorted(por_camada):
        if c > 0:   # 3. baricentro: ordena pela média x dos pais já posicionados
            por_camada[c].sort(key=lambda n: sum(pos[p][0] for p in pais[n] if p in pos)
                               / max(1, len([p for p in pais[n] if p in pos])))
        for i, n in enumerate(por_camada[c]):
            pos[n] = (40 + i * dx, 40 + c * dy)
    return pos
