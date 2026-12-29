# CodeGraph

Desenha programas em Python como grafos, do projeto inteiro até o bytecode.

Toda linha do desenho existe no código. Quando uma chamada só se resolve durante a execução, o
CodeGraph a mostra com destino `?`, em vez de adivinhar.

![O CodeGraph aberto num projeto](docs/tela.jpg)

## Como usar

Requer Python 3.10 ou mais novo. Não precisa instalar nenhuma biblioteca.

**Na tela**, com editor e desenho lado a lado:

```
python codegraph.py abrir exemplos/projeto_loja
```

O endereço é `http://127.0.0.1:8765` e só funciona no seu computador.

**No terminal**, para gerar um diagrama Mermaid num arquivo `.md`:

```
python codegraph.py exemplos/exemplo.py --nivel chamadas
python codegraph.py exemplos/fluxo.py --nivel fluxo --funcao classificar
```

## O que dá para ver

| Nível | Mostra | Onde |
|---|---|---|
| Projeto | quem importa quem | tela |
| Classes | diagrama UML | tela |
| `chamadas` | quem chama quem num arquivo | tela e terminal |
| `fluxo` | os caminhos dentro de uma função | tela e terminal |
| `tokens`, `ast`, `bytecode` | como o Python lê o código | terminal |

Nas chamadas, linha cheia é chamada direta, linha tracejada é um nome só citado, e ⚠️ é o que só se
sabe durante a execução.

A tela também mede tempo por função, cobertura e crescimento do custo, O(·). Essas medidas e a
visão Física executam o seu código; os grafos, não.

## Testes

```
pip install pytest
python -m pytest tests --ignore=tests/ui
```

## Para ler mais

- [O que já foi feito e o que falta](docs/ROADMAP.md)
- [Os níveis reais, linha a linha](docs/explicacao-niveis-reais.md)
- [A CPU didática de 8 bits](docs/cpu-cd8.md)
