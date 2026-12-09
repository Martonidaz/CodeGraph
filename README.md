# code_graph

Gera diagramas Mermaid de código Python com nível de abstração ajustável
(módulos → chamadas → fluxo de controle). A estrutura vem só de análise
estática (`ast`); toda aresta existe no código.

## Estrutura
- `codegraph.py`: CLI
- `nucleo/modelo.py`: o que é uma aresta
- `nucleo/analise/`: um analisador por nível
- `nucleo/saida/`: geração de Mermaid
- `exemplos/`, `tests/`

## Testes
    python tests/test_exemplo.py
