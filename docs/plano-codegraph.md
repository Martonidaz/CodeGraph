# codegraph: pesquisa, decisão de base e proposta de MVP

> Etapa 1 (Plan Mode). Nenhum código foi escrito ainda. Este documento espera sua aprovação.

---

## 0. A teoria de grafos que vamos usar (o mínimo, explicado)

Antes da tabela, vale fixar o vocabulário, porque toda decisão abaixo depende dele.

- **Grafo** é um par `G = (V, E)`. `V` é um conjunto de **nós** (vértices). `E` é um conjunto de **arestas**, cada uma ligando dois nós.
  No nosso caso, um nó é "uma coisa do código que pode ser chamada ou citada": uma função, uma classe, um método, o próprio módulo.
- **Grafo dirigido** (ou *dígrafo*): cada aresta tem sentido. Escrevemos `(u, v)` e lemos "de `u` para `v`". `main → somar` não é o mesmo que `somar → main`. Grafo de chamadas é sempre dirigido: quem chama aponta para quem é chamado.
- **Aresta rotulada (tipada)**: além de origem e destino, a aresta carrega um rótulo. Aqui o rótulo é o tipo: `chama`, `referencia` ou `dinamica`. Formalmente, cada aresta vira uma tupla `(tipo, origem, destino)`.
- **Multigrafo**: quando podem existir duas arestas entre o mesmo par de nós. Se `gerar` chamasse e também referenciasse `dobrar`, teríamos duas arestas `gerar → dobrar` com rótulos diferentes. Como o rótulo faz parte da tupla, o conjunto continua sendo um conjunto (sem repetição), e mesmo assim as duas cabem.
- **Agrupamento e colapso (grafo quociente)**: é a matemática do "zoom". Escolhemos uma função `g` que diz a qual grupo cada nó pertence (ex.: `g(Relatorio.gerar) = Relatorio`, `g(main) = exemplo.py`). O grafo colapsado tem um nó por grupo, e existe aresta `A → B` se **pelo menos uma** aresta do grafo detalhado vai de um membro de `A` para um membro de `B`. Isso garante a honestidade em todos os níveis: uma aresta no nível "módulos" só existe porque existe pelo menos uma aresta real no nível "chamadas", que por sua vez só existe porque existe no código.
- **Grafo de fluxo de controle (CFG)**: outro grafo dirigido, mas dentro de **uma** função. Os nós são comandos (ou blocos de comandos) e as arestas dizem "depois deste, pode vir aquele". Um `if` vira um nó de decisão com duas arestas de saída (`sim` / `não`). Um `for` vira um nó com uma aresta que volta para ele (um **ciclo**).

Resumo dos três níveis com esse vocabulário:

| Nível | Nós | Arestas | Relação com os outros |
|---|---|---|---|
| `modulos` | arquivos `.py` | "algo em A chama/referencia algo em B" | quociente do nível `chamadas` |
| `chamadas` | funções, classes, métodos, `<modulo>` | `chama`, `referencia`, `dinamica` | o grafo "base", vem direto da AST |
| `fluxo` | comandos de uma função | "próximo", "sim", "não", "repete" | expansão de **um** nó do nível `chamadas` |

---

## 1. Pesquisa: ferramentas parecidas

| Ferramenta | Abordagem | Níveis de abstração | Linguagens | Saída | Limitações relevantes para nós |
|---|---|---|---|---|---|
| **Swark** | **IA** (manda os arquivos para o Copilot; o README diz que toda a lógica está no LLM) | Só arquitetura | "Todas" (porque o LLM lê) | Mermaid em `.md` | Estrutura inventada pelo LLM, sem garantia de que cada aresta existe; limite de arquivos e de tokens; exige Copilot |
| **FlowCraft** | Não declarado no README (apresentado como gerador "AI-powered" no artigo do autor) | Fluxo do arquivo/seleção; diagrama de classes | Não declarado | Não declarado | O próprio README chama de "implementação básica" |
| **CodeMap Visualizer** (codemap, jsatyler93) | **Estática** (`ast` da stdlib + Jedi opcional); Copilot só para narração | Grafo do workspace, grafo por arquivo, **fluxograma por função** | Python, JS/TS, IDL | Webview interativo no VS Code | É o mais próximo da nossa ideia. Projeto pequeno (1 estrela, sem releases). Não declara separação `chama`/`referencia` nem marcação de dinâmicas |
| **mermAId** (Microsoft) | **IA** (participante de chat do Copilot) | UML, sequência, "visual outline" | Não declarado | Mermaid | Feito em parte para demonstrar APIs do Copilot; sem garantia estrutural |
| **code2flow** | **Estática** (AST) | Só grafo de chamadas (agrupado por arquivo/classe) | Python, JS, Ruby, PHP | DOT (Graphviz) | Resolve por **heurística** ("se só existe um candidato com esse nome, liga"); ignora lambdas, funções passadas por parâmetro e renomeadas. Explica o que você viu: perdeu `main → somar` e não marca nada como dinâmico |
| **pyflowchart** | **Estática** (`ast`) | Só **fluxo de controle** interno (arquivo ou uma função) | Python | flowchart.js / HTML | Não tem grafo de chamadas; `try/except` em beta. Útil como **referência** para o nosso nível `fluxo` |
| **pyan3** (2.9.0, revivido em 2026) | **Estática** (AST) | Módulos, classes, funções (`--depth`), grafo de imports | Python ≥ 3.10 | DOT, SVG, HTML, texto, API Python | **Não existe aresta "chama" separada**: chamada é um caso de "uses" (qualquer nome lido em contexto `Load`). Explica por que desenhou `gerar → dobrar` e `main → somar` como chamadas |

**Conclusão da pesquisa:** existe uma lacuna real. As ferramentas de IA não garantem a estrutura. As estáticas ou só fazem chamadas (code2flow, pyan3) ou só fazem fluxo (pyflowchart). Nenhuma das que pesquisei distingue `chama` de `referencia` nem declara o que não conseguiu resolver. O codemap é o único que junta níveis, mas é pequeno e não tem essa tipagem.

---

## 2. pyan3 como base, ou `ast` direto?

**Recomendação: escrever direto com `ast`.** Os motivos, um por um:

1. **A distinção que mais importa para nós não existe no modelo do pyan3.** Ele registra "o nome X foi lido dentro de Y" (`uses`). Para separar `chama` de `referencia`, precisaríamos saber **em que posição** da AST o nome apareceu, e o pyan3 joga essa informação fora ao gerar a aresta. Teríamos que modificar o visitor interno dele, ou seja, manter um fork.
2. **Com `ast`, essa distinção é uma pergunta simples sobre a árvore.** Uma chamada em Python é um nó `ast.Call(func=..., args=...)`.
   - Se o nome está em `Call.func`, é **chamada** (`chama`).
   - Se o nome aparece lido (`ast.Load`) em qualquer outro lugar (argumento, valor de dicionário), é **referência** (`referencia`).
   - Se `Call.func` não é algo que conseguimos resolver (um parâmetro, um `Subscript` como `acoes["s"]`, outra `Call` como `getattr(...)`), é **dinâmica** (`dinamica`).
3. **O pyan3 também usa heurísticas para "ajudar"** (ex.: ligar a todos os métodos com o mesmo nome quando não sabe o tipo), o que contradiz o princípio "sem chutar destino".
4. **Dependência zero**, que é um princípio seu.
5. **Valor didático**: escrevendo o visitor nós mesmos, cada regra fica num lugar que você consegue ler e testar.

O que vamos **aprender** do pyan3 (sem usá-lo): a ideia de duas passadas (primeiro coletar definições, depois analisar usos) e a lista de limitações que ele documenta, que vai virar a nossa seção "o que o codegraph não faz".

---

## 3. Revisão das arestas esperadas

Concordo com **todas** as 11 arestas. Tenho **uma discordância de formato** no teste e três observações.

### 3.1 Discordância: duas arestas `dinamica: main -> ?` viram uma só num conjunto

Em Python, `{("dinamica", "main", "?"), ("dinamica", "main", "?")}` tem **um** elemento, porque um conjunto descarta repetidos. Então o teste com igualdade de conjuntos passaria mesmo se o programa detectasse só o `getattr` e esquecesse o `acoes["s"]`. Isso fura justamente a garantia "aresta a menos também é erro".

**Proposta:** cada aresta vira uma tupla de 4 campos `(tipo, origem, destino, detalhe)`.
- Para `chama` e `referencia`, `detalhe = ""`.
- Para `dinamica`, `detalhe` é o **texto da expressão chamada**, obtido com `ast.unparse` (função da stdlib que transforma um nó da AST de volta em código).

Ficaria assim:

```
("dinamica", "aplicar", "?", "f")
("dinamica", "main",    "?", "getattr(r, 'gerar')")
("dinamica", "main",    "?", "acoes['s']")
```

Por que o texto e não o número da linha? Porque o número da linha muda se você adicionar um comentário no exemplo, e o teste quebraria sem que nada no comportamento tivesse mudado. O texto da expressão só muda se o código chamado mudar. (Detalhe: `ast.unparse` normaliza aspas para simples, por isso `'gerar'`.)

No Mermaid, cada dinâmica vira um nó `?` **próprio**, com a expressão no rótulo, em vez de todas apontarem para o mesmo `?`.

### 3.2 Observações (sem mudar o teste)

- **`getattr(r, "gerar")` com string constante** seria, tecnicamente, resolvível (o nome é um literal e o tipo de `r` é conhecido). Mantenho como `dinamica`, como você pediu, e anoto "resolver `getattr` com literal" junto ao item "inferir destino de dinâmicas" nos próximos passos.
- **`f(x)` está dentro de uma list comprehension.** Em Python 3, a comprehension é um escopo próprio, mas vamos atribuir a chamada à função que a contém (`aplicar`), como você esperava. A regra fica explícita no código.
- **`main → Relatorio`** liga ao nó da **classe** (instanciar = chamar a classe). Se no futuro a classe tiver `__init__`, decidimos se adicionamos `Relatorio → Relatorio.__init__`.

---

## 4. Proposta de MVP

### 4.1 Arquivos

```
codegraph/
  codegraph.py          # tudo: análise + saída Mermaid + CLI (argparse)
  exemplos/exemplo.py   # o seu exemplo, sem mudanças
  test_exemplo.py       # teste de aceitação (assert com conjunto de tuplas)
  README.md             # uso + limitações + próximos passos
```

### 4.2 Como o `nivel chamadas` funciona (o coração)

1. **Passada 1, coletar definições.** Percorre o módulo e monta a tabela de símbolos: `{"ler", "dobrar", "somar", "aplicar", "Relatorio", "Relatorio.gerar", "main"}`. Cada nome qualificado é um nó.
2. **Passada 2, analisar cada escopo** com um `ast.NodeVisitor` que mantém uma **pilha de escopos** (`<modulo>` → `main`, `<modulo>` → `Relatorio` → `Relatorio.gerar`). Para cada `ast.Call`, classifica `Call.func`:

| `Call.func` é... | Exemplo | Resultado |
|---|---|---|
| `Name` definido no arquivo | `ler()` | `chama` |
| `Name` builtin | `print(...)` | ignorado |
| `Name` que é parâmetro da função atual | `f(x)` | `dinamica`, detalhe `"f"` |
| `Attribute` sobre variável de tipo conhecido | `r.gerar()` com `r = Relatorio()` | `chama Relatorio.gerar` |
| `Attribute` sobre `self` | `self.x()` | `chama Classe.x` |
| `Call`, `Subscript` ou outro | `getattr(r,"gerar")()`, `acoes["s"](...)` | `dinamica`, detalhe `ast.unparse(func)` |

   Os nomes usados em `Call.func` ficam marcados como "já consumidos". Depois, todo `Name` lido (`ast.Load`) que aponta para uma definição e **não** foi consumido vira `referencia` (`dobrar` em `aplicar(dobrar, ...)`, `somar` em `{"s": somar}`).
3. **Inferência de tipo local mínima:** só `x = Classe(...)` dentro da mesma função, e `self` dentro de métodos. Qualquer coisa além disso (reatribuição, `if` que troca o tipo) **não** é inferida: a chamada vira `dinamica`. Prefiro errar para o lado de "não sei" a inventar.

### 4.3 Os outros dois níveis

- **`--nivel fluxo --funcao nome`:** CFG da função, cobrindo `if/elif/else`, `for`, `while`, `return`, `break`, `continue`. Outros comandos (`try`, `with`) aparecem como um bloco retangular único, marcado como "não expandido". Formato Mermaid: `{decisão}` em losango, `[comando]` em retângulo.
- **`--nivel modulos`:** grafo quociente do nível `chamadas`, agrupando cada nó pelo arquivo. Para uma pasta, resolvemos `import m` e `from m import f` **só entre arquivos da própria pasta**. Com um único arquivo, sai um nó só (correto, ainda que sem graça).
- **Agrupamento visual no `chamadas`:** métodos ficam dentro de um `subgraph Relatorio` do Mermaid.

### 4.4 Estilo das arestas no Mermaid

```
main --> Relatorio_gerar                 %% chama: seta sólida
main -.-> somar                          %% referencia: tracejada
main -- "⚠️ getattr(r, 'gerar')" --> d1(("?"))   %% dinamica: nó ? próprio
```

### 4.5 TDD

O teste de aceitação é exatamente o que você descreveu (um arquivo, um `assert` de igualdade de conjuntos, aresta a mais ou a menos é erro), só com a tupla de 4 campos da seção 3.1. Ele roda com `python test_exemplo.py`, sem pytest, para manter zero dependências.

Para os níveis `fluxo` e `modulos`, sugiro acrescentar no **mesmo** `test_exemplo.py` um teste pequeno cada (ex.: CFG de uma função com um `if` e um `for`, num segundo exemplo). Se preferir manter só o teste de `chamadas` no MVP, eu valido os outros dois abrindo o Mermaid no preview.

---

## 5. Plano em 4 passos (para você editar)

1. **Teste vermelho.** Criar `exemplos/exemplo.py`, `test_exemplo.py` com as 11 arestas esperadas (formato de 4 campos) e um `codegraph.py` vazio. Rodar e ver falhar. Explicação linha a linha do teste.
2. **Nível `chamadas` até o verde.** Passada de definições, visitor com pilha de escopos, tabela de classificação, saída Mermaid. Explicação linha a linha de cada função e da teoria (dígrafo rotulado, por que conjunto).
3. **Nível `fluxo`.** CFG de uma função com `if/for/while/return`, em Mermaid. Explicação de como um `for` vira um ciclo no grafo.
4. **Nível `modulos` e README.** Grafo quociente, CLI completa, README com limitações e os próximos passos fora do MVP (extensão VS Code, tree-sitter, rótulos por LLM, cache do projeto inteiro, inferir destino de `dinamica` com um só candidato, resolver `getattr` com literal).

Após cada passo eu paro, te mostro o resultado e espero seu ok antes do próximo.

---

## 6. O que preciso que você decida

1. Aprova o **formato de 4 campos** `(tipo, origem, destino, detalhe)` no teste?
2. **Onde o código fica?** Opções: uma pasta no seu computador (já tenho acesso ao seu dispositivo nesta conversa), um repositório novo e privado no seu GitHub, ou aqui nos arquivos do projeto para você copiar.
3. **Qual versão do Python** você tem? (`ast.unparse` precisa de 3.9 ou mais nova.)
4. Testes de `fluxo` e `modulos` entram no MVP ou ficam para depois?

---

## Fontes

- Swark: [GitHub](https://github.com/jstuart0/swark), [Marketplace](https://marketplace.visualstudio.com/items?itemName=swark.swark)
- FlowCraft: [GitHub](https://github.com/shagunmistry/FlowCraft-VsCode-Extension), [artigo do autor](https://dev.to/shagun_mistry/i-built-flowcraft-an-ai-powered-diagram-generator-for-vs-code-developers-6ik)
- CodeMap: [GitHub](https://github.com/jsatyler93/codemap)
- mermAId: [GitHub](https://github.com/microsoft/vscode-mermAId)
- pyflowchart: [PyPI](https://pypi.org/project/pyflowchart)
- pyan3: [PyPI](https://pypi.org/project/pyan3/)
- code2flow: [README](https://raw.githubusercontent.com/scottrogowski/code2flow/master/README.md)
