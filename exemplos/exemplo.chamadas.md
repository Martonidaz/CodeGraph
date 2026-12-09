# exemplo.py: chamadas

```mermaid
flowchart LR
    n__modulo_["#lt;modulo#gt;"]
    n_Relatorio["Relatorio"]
    n_aplicar["aplicar"]
    n_dobrar["dobrar"]
    n_ler["ler"]
    n_main["main"]
    n_somar["somar"]
    subgraph sg_Relatorio["classe Relatorio"]
        n_Relatorio_gerar["gerar"]
    end
    n__modulo_ --> n_main
    n_Relatorio_gerar --> n_aplicar
    n_Relatorio_gerar --> n_ler
    n_Relatorio_gerar --> n_somar
    n_main --> n_Relatorio
    n_main --> n_Relatorio_gerar
    din7(("?")):::dinamica
    n_aplicar -- "⚠️ f" --> din7
    din8(("?")):::dinamica
    n_main -- "⚠️ acoes['s']" --> din8
    din9(("?")):::dinamica
    n_main -- "⚠️ getattr(r, 'gerar')" --> din9
    n_Relatorio_gerar -.-> n_dobrar
    n_main -.-> n_somar
    classDef dinamica fill:#fff3cd,stroke:#d39e00
```
