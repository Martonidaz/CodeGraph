# code_graph

Gera diagramas Mermaid de código Python com nível de abstração ajustável
(módulos → chamadas → fluxo de controle). A estrutura vem só de análise
estática (`ast`): toda aresta existe no código. Requer Python 3.10+.

## Uso
    python codegraph.py exemplos/exemplo.py --nivel chamadas
    python codegraph.py exemplos/fluxo.py --nivel fluxo --funcao classificar
    python codegraph.py exemplos/hello.py --nivel fluxo        # fluxo do módulo
    python codegraph.py exemplos/hello.py --nivel tokens       # também: ast, bytecode

Gera um `.md` ao lado do arquivo; abra no VS Code com Ctrl+Shift+V.

## Arestas do nível `chamadas`
- `chama` (sólida): chamada direta resolvida estaticamente
- `referencia` (tracejada): nome usado, mas não chamado ali
- `dinamica` (⚠️ para um nó `?`): só se resolve em execução; o destino não é chutado

## Estrutura
- `codegraph.py`: ponto de entrada
- `nucleo/modelo.py`: o que é uma aresta
- `nucleo/analise/`: `definicoes.py` (nós), `chamadas.py`, `fluxo.py`, `tokens.py`, `arvore.py`, `bytecode.py`
- `nucleo/saida/`: `mermaid.py` (diagramas) e `tabelas.py` (tokens, bytecode)
- `nucleo/cli.py`: argumentos da linha de comando
- `docs/`: explicações linha a linha
- `exemplos/`, `tests/`

## Testes
    python tests/test_exemplo.py
    python tests/test_fluxo.py
    python tests/test_niveis_reais.py

## Próximos passos (fora do MVP)
- Nível `modulos` (grafo quociente) e análise de pastas
- Extensão VS Code com webview
- tree-sitter para outras linguagens
- Explicações/rótulos por LLM (nunca a estrutura)
- Projeto inteiro com cache
- Inferir destino de `dinamica` quando há um só candidato; resolver `getattr` com literal
