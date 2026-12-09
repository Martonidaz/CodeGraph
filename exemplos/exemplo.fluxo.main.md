# exemplo.py: fluxo de main

```mermaid
flowchart TD
    f0(["Início"])
    f1(["Fim"])
    f2["r = Relatorio()"]
    f3["print(r.gerar())"]
    f4["getattr(r, 'gerar')()"]
    f5["acoes = {'s': somar}"]
    f6["acoes['s']([1])"]
    f0 --> f2
    f2 --> f3
    f3 --> f4
    f4 --> f5
    f5 --> f6
    f6 --> f1
```
