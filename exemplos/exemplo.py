def ler(): return [1, 2, 3]
def dobrar(x): return x * 2
def somar(xs): return sum(xs)

def aplicar(f, xs): return [f(x) for x in xs]   # funcao passada como parametro

class Relatorio:
    def gerar(self): return somar(aplicar(dobrar, ler()))

def main():
    r = Relatorio()
    print(r.gerar())                 # chamada de metodo
    getattr(r, "gerar")()            # chamada dinamica
    acoes = {"s": somar}
    acoes["s"]([1])                  # via dicionario

main()
