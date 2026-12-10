"""O(·) empírico: mede t(n) para vários tamanhos n e ajusta uma reta em escala log-log.

Se t(n) ≈ c · n^b, então  log t = log c + b · log n  → uma RETA com inclinação b.
Mínimos quadrados (fórmula fechada, sem bibliotecas):
  b = Σ(x−x̄)(y−ȳ) / Σ(x−x̄)²      a = ȳ − b·x̄        com x = ln n, y = ln t
  R² = 1 − Σ(y−ŷ)² / Σ(y−ȳ)²     (1 = a reta explica toda a variação)
b ≈ 0 → O(1) · b ≈ 1 → O(n) · b ≈ 2 → O(n²) · n log n aparece como b ≈ 1,1.
AVISO (teorema de Rice): nenhum programa decide a complexidade de qualquer código.
Isto é uma MEDIÇÃO nos tamanhos testados, não uma prova.
"""
import builtins
import inspect
import io
import json
import math
import os
import sys
import time

TAMANHOS = [250, 500, 1000, 2000, 4000, 8000]


def ajuste_loglog(ns, ts):
    x = [math.log(n) for n in ns]
    y = [math.log(t) for t in ts]
    mx, my = sum(x) / len(x), sum(y) / len(y)
    sxx = sum((xi - mx) ** 2 for xi in x)
    b = sum((xi - mx) * (yi - my) for xi, yi in zip(x, y)) / sxx
    a = my - b * mx
    ss_tot = sum((yi - my) ** 2 for yi in y)
    ss_res = sum((yi - (a + b * xi)) ** 2 for xi, yi in zip(x, y))
    r2 = 1 - ss_res / ss_tot if ss_tot else 1.0
    return {"b": round(b, 3), "a": round(a, 3), "r2": round(r2, 4), "classe": classificar(b)}


def classificar(b):
    for limite, nome in [(0.3, "O(1)"), (0.8, "O(log n) ou sublinear"), (1.25, "O(n) ou O(n log n)"),
                         (1.7, "entre O(n log n) e O(n²)"), (2.4, "O(n²)"), (3.4, "O(n³)")]:
        if b < limite:
            return nome
    return "polinomial de grau alto ou exponencial"


def entrada(funcao, n):
    """Gera o argumento de tamanho n: lista se o parâmetro pede lista, senão o inteiro n."""
    p = next(iter(inspect.signature(funcao).parameters.values()), None)
    if p is None:
        raise ValueError("a função não recebe argumento: não há 'n' para variar")
    nome, anot = p.name.lower(), p.annotation
    if anot is list or "list" in str(anot) or nome in ("lista", "itens", "dados", "valores", "xs", "arr", "v", "seq"):
        return list(range(n, 0, -1))                  # pior caso comum para ordenação: decrescente
    return n


def medir(codigo, nome_arq, funcao, raiz=".", tamanhos=TAMANHOS, orcamento=8.0):
    if raiz not in sys.path:
        sys.path.insert(0, raiz)
    g = {"__name__": "__codegraph__", "__builtins__": builtins, "__file__": nome_arq}
    antigo = sys.stdout
    sys.stdout = io.StringIO()
    try:
        exec(compile(codigo, nome_arq, "exec"), g)    # __name__ != "__main__": não roda o programa principal
        alvo = g
        for parte in funcao.split("."):
            alvo = alvo[parte] if isinstance(alvo, dict) else getattr(alvo, parte)
        ns, ts, inicio = [], [], time.perf_counter()
        for n in tamanhos:
            arg = entrada(alvo, n)
            reps, t = 0, 0.0
            while t < 0.05 and reps < 1000:           # repete até 50 ms para medir tempos pequenos
                a = list(arg) if isinstance(arg, list) else arg   # cópia: a função pode alterar a lista
                t0 = time.perf_counter(); alvo(a); t += time.perf_counter() - t0; reps += 1
            ns.append(n); ts.append(max(t / reps, 1e-9))
            if time.perf_counter() - inicio > orcamento:
                break                                 # passou do orçamento: para com o que já mediu
    finally:
        sys.stdout = antigo
    if len(ns) < 3:
        return {"erro": "poucos tamanhos medidos (a função é lenta demais para o orçamento)", "ns": ns, "ts": ts}
    r = ajuste_loglog(ns, ts)
    r.update(ns=ns, ts_ms=[round(t * 1000, 4) for t in ts],
             aviso="Medição nos tamanhos testados, não prova (teorema de Rice).")
    return r


if __name__ == "__main__":
    raiz, nome, funcao = sys.argv[1], sys.argv[2], sys.argv[3]
    os.chdir(raiz)
    try:
        sys.__stdout__.write(json.dumps(medir(sys.stdin.read(), nome, funcao, raiz)))
    except Exception as e:
        sys.__stdout__.write(json.dumps({"erro": f"{type(e).__name__}: {e}"}))
