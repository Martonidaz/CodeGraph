# fluxo.py: fluxo de classificar

```mermaid
flowchart TD
    f0(["Início"])
    f1(["Fim"])
    f2["total = 0"]
    f3{"for x in xs"}
    f4{"if x #lt; 0"}
    f5["continue"]
    f6{"if x #gt; 100"}
    f7["break"]
    f8["total += x"]
    f9["return total"]
    f0 --> f2
    f2 --> f3
    f3 -- "próximo" --> f4
    f3 -- "fim" --> f9
    f4 -- "sim" --> f5
    f4 -- "não" --> f6
    f5 --> f3
    f6 -- "sim" --> f7
    f6 -- "não" --> f8
    f7 --> f9
    f8 --> f3
    f9 --> f1
```
