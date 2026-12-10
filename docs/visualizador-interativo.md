# Visualizador interativo do code_graph: proposta

> Proposta para aprovação. Substitui os `.md` estáticos como **formato padrão** do projeto
> (os `.md` continuam existindo como exportação).

## 1. O que a pesquisa diz (e o que tiramos de cada fonte)

| Fonte | Achado | Decisão no nosso visualizador |
|---|---|---|
| Bret Victor, *Learnable Programming* (2012) | Um **controle deslizante que "esfrega" a execução** deixa o aluno andar no próprio ritmo, inclusive para trás. Cada linha executada deixa uma marca numa linha do tempo, e o padrão (laços!) fica visível. "Eliminar estado oculto": toda ação tem efeito visível. Subir a escada de abstração **um degrau por vez**. | Barra de tempo contínua (não "próximo slide"), com marcas por linha executada. Nada muda sem aparecer na tela. |
| CrossCode (CHI 2023, Hayatpur et al.) | Agrupa os passos de baixo nível em "Passos" por nó da AST, que se **expandem e recolhem**. Laços mostram a 1ª volta inteira e abreviam as outras. Leituras em laranja, escritas em azul. Valores antigos desbotam. Os participantes se sentiram "mais orientados" que no Python Tutor. **Mas** escolher o nível atrasou depurações simples. | Expandir/recolher qualquer elemento para descer de nível **só naquela parte**. Abreviar repetições de laço. Cores fixas para ler/escrever. Um nível padrão sensato, para não obrigar a escolher antes de ver. |
| *From Code to Concept* (arXiv 2025, 811 alunos, 12 semanas) | Visualizações reduziram o esforço mental em relação a só texto (p = 0,016), mas **olhar o diagrama pode deixar o aluno pular o raciocínio**. Várias telas soltas viram "três ferramentas, não uma". | Um **único palco** onde os níveis se transformam um no outro, não painéis separados. Modo opcional **"prever"**: pausa e pergunta o que vai acontecer antes de mostrar. |
| *Essence of Program Semantics Visualizers* (PLATEAU 2020) | Cada passo deve responder três perguntas: **O quê** (o estado da máquina), **Por quê** (qual regra causou o passo) e **Como** (o que foi mantido, movido, criado ou descartado). Animações devem deixar explícita a relação entre as ações. | Legenda fixa com **O quê / Por quê / Como** para o instante atual. As animações mostram **de onde veio** cada coisa (o `print` do código "vira" o `LOAD_NAME print`). |
| Logisim Evolution (riscv.org, 2025) e simuladores de datapath | No nível de CPU, ver o caminho de dados aceso e construir progressivamente funciona bem em sala. | Nos níveis CPU/portas, o **caminho do dado se acende** no ritmo do clock. |

Comparado ao BoscoGraph (Tkinter, uma parte por vez, um passo por clique): aqui o tempo é
**contínuo** e o nível de detalhe é um **segundo eixo**, controlado na mesma tela.

## 2. O conceito: dois eixos, um palco

```
                 PROFUNDIDADE (zoom semântico)
                      código
                      tokens
                      AST
                      bytecode
                      CD-8: asm → registradores/ULA → portas → tensão
   ┌──────────────────────────────────────────────────────────────┐
   │                      PALCO (SVG animado)                      │
   │   o elemento selecionado "abre" no nível de baixo, no lugar   │
   └──────────────────────────────────────────────────────────────┘
   ◀ ▶ ⏸  0.25x 1x 4x   ●──●──●●●●●──●───────────○──────  TEMPO
                        (uma marca por linha executada; laços viram rajadas)
   O quê: ...   Por quê: ...   Como: ...
```

- **Tempo (horizontal)**: arrastar a barra é como arrastar um vídeo. Entre dois estados a
  tela **interpola** (os elementos deslizam e mudam de forma), em vez de trocar de slide.
  Play/pausa, velocidade de 0,25x a 4x, setas do teclado para quadro a quadro, e voltar no tempo funciona.
- **Profundidade (vertical)**: a roda do mouse sobre um elemento **desce** só naquele elemento
  (zoom semântico): a linha `print("hello world!")` se abre nos seus tokens, que se encaixam na
  árvore, que se desdobra no bytecode. Uma **trilha** no topo (código › linha 1 › AST › bytecode)
  sobe de volta. Também dá para trocar o nível da tela inteira de uma vez.
- **Escolher a parte**: clicar numa função, linha ou instrução faz dela o foco, e o resto desbota.
- **Ligação entre níveis**: passar o mouse em qualquer coisa acende o que corresponde a ela nos
  outros níveis (a mesma cor do código até o bytecode, como no Compiler Explorer).
- **Selo de honestidade**: os níveis da CD-8 mostram sempre o selo **"modelo didático"**.

## 3. Arquitetura (mantendo os princípios do projeto)

```
script.py ──► Python (stdlib): tokens, AST, bytecode, fluxo, CD-8 ──► trace.json ──► visualizador.html
```

1. **Python continua fazendo toda a análise.** Ele gera um único **trace**: uma lista de eventos
   no tempo, cada um com o nível, o elemento e a ligação com o elemento do nível de cima.
   É um grafo, de novo: cada evento aponta para o evento "pai" que o gerou.
2. **O visualizador é um único arquivo HTML** com JavaScript puro e SVG. **Sem npm nem
   bibliotecas externas**, funciona offline e abre em qualquer navegador:
   `python codegraph.py script.py --visual` gera o HTML e abre o navegador.
3. **O layout dos grafos é feito em Python**, pelo algoritmo de camadas de Sugiyama (o mesmo
   princípio do Graphviz). Ele também vira conteúdo didático de teoria de grafos: atribuir camadas,
   reduzir cruzamentos de arestas, posicionar os nós.
4. Os `.md` atuais viram uma opção de exportação (`--formato md`).

## 4. Visual

Tema escuro e claro, uma cor por nível (código em azul, AST em verde, bytecode em âmbar,
CD-8 em violeta), tipografia monoespaçada para código e sans-serif para texto, e movimento suave
e curto (200 a 400 ms), respeitando a configuração do sistema "reduzir movimento".

## 5. Ordem dos passos (a CD-8 vem depois)

1. **Protótipo navegável** com o hello world e o `classificar`, usando dados escritos à mão, só
   para validar a *sensação*: o scrub, o zoom semântico, o visual. Você usa, comenta e ajustamos.
2. **Trace real e visualizador v1**: o Python gera o trace dos níveis reais (código, tokens,
   AST, bytecode, fluxo, chamadas) e o HTML passa a ler o trace. Os testes continuam em TDD.
3. **CD-8 dentro do visualizador**: montador, simulador e compilador já entram como níveis do
   palco (asm, registradores/ULA, SO).
4. **Portas e tensão**, com o teste exaustivo das 65.536 somas.

## Fontes

- [Learnable Programming, Bret Victor](https://worrydream.com/LearnableProgramming)
- [CrossCode: Multi-level Visualization of Program Execution (CHI 2023)](https://arxiv.org/html/2304.03445v2)
- [From Code to Concept: Evaluating Multiple Coordinated Views](https://arxiv.org/html/2509.26466v1)
- [The Essence of Program Semantics Visualizers (PLATEAU 2020)](https://pg.ucsd.edu/publications/essence-of-program-semantics-visualizers_PLATEAU-2020.pdf)
- [Learning computer architecture with Logisim Evolution (riscv.org)](https://riscv.org/blog/learning-computer-architecture-with-a-visual-simulation-of-risc-v-processors/)
- [Online Python Tutor (SIGCSE 2013)](https://pg.ucsd.edu/publications/Online-Python-Tutor-web-based-program-visualization_SIGCSE-2013.pdf)

---

# Atualização (09/12): decisões do Marton

## A. Duas visões, escolhidas pelo usuário

| Visão | O que mostra | Base |
|---|---|---|
| **Fluxograma** | `chamadas`, `fluxo` e `modulos`: a *lógica* do programa | análise estática (AST), já implementada |
| **Física** | do código até a tensão: tokens, AST, bytecode, **memória e endereços**, CD-8, portas, tensão | trace de execução + CPU didática |

**Tudo o que está abaixo (layout simulador, endereços, CD-8, portas, tensão) pertence só à
visão Física.** A visão Fluxograma continua com as regras do MVP (arestas tipadas e honestas).
Na interface, um seletor no topo troca entre **Fluxograma** e **Física**.

## B. Layout escolhido: simulador (estilo RoboDK/Gazebo)

`docs/maquete-simulador.png` (arquivos do projeto: `plano/maquete-simulador.png`): hierarquia da cena (esquerda), viewport da máquina (centro),
inspetor (direita) e linha do tempo com uma faixa por nível (embaixo).

## C. Controle total de detalhe, sempre pela intenção do usuário

- **Ocultar/expandir** qualquer nó da hierarquia ou da viewport (ex.: esconder tokens e AST e ir direto ao bytecode).
- **Abstrair**: recolher vários passos num só ("chamada a print" = 1 passo, ou os ~30 ciclos da CD-8).
- **Avançar/retroceder** por *etapa do nível escolhido*: próxima linha, próxima instrução de bytecode, próximo ciclo de clock ou próxima transição de porta.
- **Mais detalhe por passo**: cada passo do inspetor pode abrir um "por dentro" (ex.: o `CALL` mostra o frame novo sendo criado).

## D. Endereços de memória, como ponteiros em C

Objetivo: para **qualquer variável ou estrutura**, mostrar onde ela mora e o que aponta para quê.

- **Nível real (CPython)**: o trace roda o script com `sys.settrace` e, a cada linha, registra
  cada variável com `id(obj)`. No CPython, `id()` **é o endereço de memória do objeto** dentro do
  processo, junto com `type` e `sys.getsizeof`. Também registramos os endereços do próprio
  programa: o objeto de código de cada função e o frame em execução.
  - Honestidade: são **endereços virtuais** do processo. O SO os mapeia para a RAM física por
    paginação, e esse mapeamento não é visível para o programa. O inspetor diz isso.
  - Em Python, a variável é um **nome que aponta** para um objeto. A visão mostra exatamente isso:
    `x → 0x7f3a…10 (int 5, 28 bytes)`. Duas variáveis com o mesmo objeto apontam para o mesmo endereço.
- **Nível modelo (CD-8)**: os endereços de 0x00 a 0xFF da memória didática, com o mapa
  "variável → endereço" que o compilador gerou.
- **Outras linguagens (futuro)**: o mesmo painel, alimentado pelo depurador de cada linguagem
  (ex.: gdb para C, que dá os endereços diretamente). O formato do trace é o mesmo.

## E. Ordem dos passos (revisada)

1. **Protótipo navegável da visão Física** no layout simulador, com o hello world e um script com
   variáveis (para os ponteiros), usando dados escritos à mão, para validar a interação.
2. **Trace real**: `sys.settrace` + tokens/AST/bytecode + endereços → `trace.json`; o visualizador
   lê o trace. Seletor Fluxograma/Física.
3. CD-8 dentro da viewport. 4. Portas e tensão.

---

# Atualização: terceira visão, **Qualidade** (maquete: `plano/maquete-visao-qualidade.png`)

Grafo de chamadas em que **tamanho = tempo**, **cor = métrica escolhida** (tempo, memória,
cobertura, complexidade), **anel = cobertura de testes** e **espessura da seta = nº de chamadas**.
Inspetor com a curva de crescimento e uma tabela de funções ordenada por risco.

| Métrica | Como é obtida | Medida ou estimada? |
|---|---|---|
| Tempo por função, nº de chamadas | `cProfile` (stdlib), várias rodadas, média ± desvio | **medida** |
| Memória alocada (pico) e retida, por linha/função | `tracemalloc` (stdlib) | **medida** |
| Cobertura de linhas e de ramos | `sys.settrace` rodando os testes (stdlib, sem coverage.py) | **medida** |
| Complexidade ciclomática | do CFG que já geramos: **M = E − N + 2** (arestas − nós + 2) | **exata** (estática) |
| Complexidade assintótica (O(n), O(n²)…) | roda com n = 100, 200, 400…, ajusta reta em log(tempo) × log(n); a inclinação k estima n^k, com R² | **estimada** (marcada ◆) |
| Gargalo provável | padrões estáticos conhecidos (ex.: `in` numa `list` dentro de laço) + o tempo medido | **sugestão**, sempre com a linha |

Honestidade: pelo **teorema de Rice**, nenhum programa consegue decidir automaticamente a
complexidade de qualquer código. Por isso o O(·) é sempre uma **estimativa empírica** com R²,
nunca apresentada como prova. A fórmula do risco (tempo × (1 − cobertura) × peso da complexidade)
fica visível, com cada fator separado.

---

# Atualização: visões novas, enriquecimentos e IA

Maquetes em `plano/`: `maquete-visao-integracoes.png`, `maquete-visao-arquitetura.png`,
`maquete-visao-fisica-enriquecida.png`, `maquete-visao-fluxograma-enriquecida.png`,
`maquete-visao-paralelismo.png`, `maquete-visao-infra.png`.

| Visão | Mostra | Fonte (medido / estático / estimado) |
|---|---|---|
| **Integrações** | esquema ER lido do SQL, diagrama de sequência programa → banco → API, plano de execução, alerta N+1, tempo esperando E/S | estático (SQL no código) + medido (interceptar `sqlite3`/DB-API e `http.client`/`urllib`) + `EXPLAIN QUERY PLAN` |
| **Arquitetura** | camadas, ciclos de dependência (componentes fortemente conexas, Tarjan), violações de camada, matriz de dependências, UML de classes, proporção de paradigmas | estático (imports + AST); regras de camada opcionais em `codegraph.toml` |
| **Física + estruturas/algoritmos** | dict como tabela hash (hash → bits → balde), granularidade "operação", barras do algoritmo, contadores de comparações/trocas, custo das operações | medido (trace); o "por dentro" da tabela hash é **modelo didático do CPython**, marcado como tal |
| **Fluxograma + dados** | nº de vezes que cada seta foi percorrida, estado das estruturas por volta de laço, invariante, conta n(n−1)/2 | estrutura estática (AST) + números medidos |
| **Paralelismo** | Gantt por thread, dono do GIL, condição de corrida (com as instruções intercaladas), uso de núcleos, comparação threads × processos × asyncio | medido (`threading.setprofile`, amostragem de CPU) |
| **Infra** | camadas do Dockerfile, containers/rede/volumes do compose, plano do Terraform (+ criar, ~ mudar, − destruir), ligação PID do container → visão Física | estático (Dockerfile, compose.yaml, `terraform plan -json`) + opcional `docker stats` |

## Onde entra a IA (regra única para todas as visões)

**A IA nunca cria estrutura** (nós, setas, tabelas, endereços, tempos). Ela só **explica,
nomeia e sugere**, e tudo o que ela produz aparece num cartão roxo **✦ IA**, separado dos dados.

| Visão | Papel da IA | O que ela NÃO faz |
|---|---|---|
| Fluxograma | rótulos em linguagem simples; reconhecer padrões ("parece bubble sort") como sugestão | criar arestas ou nós |
| Física | responder "por quê?" usando o estado exato do passo atual | inventar endereços ou valores |
| Qualidade | explicar o gargalo e propor refatoração | apresentar ganho sem medir de novo |
| Integrações | descrever tabelas; propor JOIN/índice | executar SQL que altere dados |
| Arquitetura | resumir a responsabilidade de cada módulo | desenhar dependências |
| Paralelismo | explicar o resultado e propor experimentos | estimar tempos |
| Infra | traduzir o plano do Terraform e destacar o irreversível | rodar `apply` ou mudar infraestrutura |

Toda sugestão de código da IA que prometa melhoria é **rodada e medida** antes de ser exibida
como melhoria (ciclo: sugerir → aplicar numa cópia → testes → medir → mostrar o antes/depois).

## Atualização F: conceitos antes de ferramentas, Dependências, NoSQL e Dados

Regra: cada visão desenha o **conceito**. As ferramentas são adaptadores que alimentam o desenho.

| Visão | Conceitos | Exemplos (adaptadores) | IA ✦ |
|---|---|---|---|
| Ambientes (antes "Infra") | processo → container → VM → orquestração → nuvem (IaaS/PaaS/SaaS/serverless) → IaC | Docker, Podman, KVM, Kubernetes, Nomad, AWS/GCP/Azure, Terraform, OpenTofu, Pulumi | explica o plano e marca o irreversível; nunca aplica |
| Dependências (nova) | manifesto, resolução (SAT), lockfile, isolamento (venv), DAG de dependências, CVEs | pip, uv, poetry, conda, npm, pnpm, cargo, maven, apt | explica pacotes e conflitos; nunca atualiza |
| Integrações + NoSQL | relacional, documento, chave-valor, colunar, grafo; travessia BFS comparada com JOIN | PostgreSQL, MongoDB, Redis, Cassandra, Neo4j (Cypher) | traduz consultas e sugere o modelo; só lê |
| Dados (nova) | log de eventos/partições/offsets, processamento distribuído (stages, shuffle, skew), transformação SQL com linhagem, orquestração | Kafka, Redpanda, Spark, Flink, dbt, SQLMesh, Airflow, Dagster | explica gargalos; sugestão só vale depois de medida |

Na visão Dados, as arestas também vêm só do código: `ref()` no SQL do dbt, chamadas na AST do PySpark e `producer.send("ordens")` com literal. Um tópico vindo de variável vira aresta dinâmica com destino "?".
