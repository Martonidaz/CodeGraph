# code_graph · Roadmap (to-do list)

Legenda: [x] feito · [ ] a fazer · (MVP) entra no MVP

Regras que valem para todas as fases:
- A estrutura vem só da análise estática. Toda aresta existe no código.
- Os tipos de aresta são chama, referencia e dinamica. A dinâmica tem destino "?" e nunca é adivinhada.
- A IA só explica, nomeia e sugere (card roxo ✦). Ela não cria estrutura e não executa nada que altere dados. Uma sugestão só vira "melhoria" depois de medida.
- TDD: o teste vem antes do código. O teste de aceitação compara conjuntos de arestas exatamente.
- Cada conceito vem antes da ferramenta: as ferramentas são adaptadores.
- Cada etapa ganha uma explicação linha a linha em docs/.

## Fase 0 · Base (concluída)
- [x] Repositório modular, CLI `codegraph.py`, saída em Mermaid
- [x] Nível chamadas (chama/referencia/dinamica) + test_exemplo.py (11 arestas)
- [x] Nível fluxo (CFG) + test_fluxo.py
- [x] Níveis reais: tokens, AST, bytecode (Python 3.10–3.14)
- [x] Protótipo do visualizador (web/) + 16 testes Playwright
- [x] Maquetes de todas as visões (/plano/maquete-*.png)
- [x] Copiar a proposta e as maquetes para docs/ no repositório

## Fase 1 · Testes de UI/UX do visualizador (MVP)
- [ ] Checklist de usabilidade: teclado, foco visível, contraste WCAG AA, tema claro/escuro, telas de 1280 a 1920 px
- [ ] Teste de cada controle: play/pause, passo ±, granularidade, ocultar/expandir, timeline
- [ ] Testes de regressão visual (screenshots comparadas)
- [ ] Sessão de teste manual sua + lista de ajustes
- [ ] Aplicar os ajustes e repetir

## Fase 2 · CPU didática CD-8 (MVP)
- [x] Especificação: 8 bits, complemento de 2, R0–R3, PC, flags Z/N, 256 B de memória, instrução de 16 bits
- [x] Portas lógicas (AND, OR, NOT, XOR) → meio somador → somador completo → somador de 8 bits
- [x] ULA a partir das portas + teste exaustivo dos 65.536 casos
- [x] Registradores, memória, ciclo busca → decodifica → executa
- [x] Montador (assembly → binário) com testes
- [x] Simulador passo a passo, que gera um trace
- [x] Compilador de um subconjunto de Python (int, + −, if, while, print) → CD-8
- [x] Hello world e exemplos/listas.py rodando na CD-8
- [x] Camada de tensão: bits → níveis alto/baixo (rotulado como "modelo didático")
- [x] Doc: explicação linha a linha da CPU

## Fase 3 · Visão Física com trace real (MVP, PRIORIDADE: qualquer arquivo .py do usuário)
- [x] `sys.settrace` + tokens + AST + bytecode + endereços via `id()` → trace.json
- [x] Visualizador lê o trace.json (substitui o exemplo escrito à mão)
- [ ] Trilhas: código → tokens → AST → bytecode → memória → CD-8 → portas → tensão
- [x] Captions "O quê / Por quê / Como" por passo
- [x] Seletor Fluxograma ↔ Física
- [ ] Enriquecimento com estruturas de dados (lista, dict, pilha, heap)

## Fase 4 · Visão Fluxograma interativa (MVP)
- [ ] CFG no visualizador com execução animada
- [ ] Enriquecimento de algoritmos (laço, recursão, contador de passos)
- [x] Nível módulos (imports entre arquivos)

## Fase 5 · Qualidade
- [x] cProfile (tempo por função), tracemalloc (memória)
- [x] Cobertura via settrace
- [x] Complexidade ciclomática M = E − N + 2
- [x] O(·) empírico: ajuste log-log com R², com o aviso de Rice

## Fase 6 · Integrações
- [ ] Bancos relacionais: diagrama ER, diagrama de sequência, detector de N+1, EXPLAIN
- [ ] NoSQL: documento, chave-valor, colunar, grafo (travessia BFS e Cypher comparados com SQL)
- [ ] Chamadas de API (HTTP) com diagrama de sequência

## Fase 7 · Arquitetura
- [x] Camadas, ciclos (Tarjan SCC), matriz de dependências
- [x] UML de classes, participação de cada paradigma

## Fase 8 · Dependências
- [ ] Ler lockfiles (uv, poetry, pip, npm) → DAG
- [ ] Resolução de versões explicada, avisos de CVE e de versões sem fixar
- [ ] Mapa "no disco" (venv, cache)

## Fase 9 · Paralelismo
- [ ] Gantt por thread, GIL, condições de corrida
- [ ] Comparar threads, processos e asyncio

## Fase 10 · Ambientes
- [ ] Camadas: processo → container → VM → orquestração → nuvem → IaC
- [ ] Adaptadores: Dockerfile/compose, manifests k8s, terraform plan

## Fase 11 · Dados
- [ ] Streaming: partições e offsets (Kafka e similares)
- [ ] Processamento distribuído: DAG de stages, shuffle, skew (Spark e similares)
- [ ] Linhagem em SQL: grafo de ref() (dbt), ordem topológica, testes
- [ ] Orquestração (Airflow, Dagster)

## Fase 12 · Ponte real
- [ ] x86 de um handler do CPython (símbolos de debug)
- [ ] `gcc -S` de um programa C equivalente, rotulado "real, mas parcial"

## Fase 13 · IA (só explicação)
- [ ] Card ✦ em cada visão: rótulos e explicações, nunca estrutura
- [ ] Sugestões passam por medição antes de aparecerem

## Decisão em aberto
- [ ] Separar as visões Ambientes, Dependências e Dados num projeto irmão? Por ora ficam aqui; reavaliar ao fim da Fase 4.

## Fase 14 · Distribuição e feedback
- [ ] Pacote Python instalável (`pip install codegraph` / `pipx`), com o comando `codegraph`
- [ ] Executável para Windows (PyInstaller) + instalador (Inno Setup), com ícone e atalho no menu Iniciar
- [ ] Versões para macOS e Linux (AppImage), geradas por CI no GitHub Actions a cada tag
- [ ] Caixa "Enviar sugestão / dúvida" no visualizador:
  - [ ] Formulário com tipo (sugestão, dúvida, erro), texto e, se a pessoa quiser, um e-mail
  - [ ] Envio sem servidor próprio: abre uma issue pré-preenchida no GitHub (ou um formulário) com versão e visão atual
  - [ ] Nada de código do usuário é enviado sem consentimento explícito
- [ ] Página de download com um guia de primeiros passos

## Fase 15 · Outras linguagens
- [ ] Interface de "adaptador de linguagem" que devolve o mesmo modelo de arestas
- [ ] Estrutura via tree-sitter (dependência opcional): JavaScript/TypeScript, Java, C/C++, Go…
- [ ] Execução real por linguagem: Node inspector (JS), JDI (Java), gdb/lldb (C/C++)
- [ ] Mesmo teste de aceitação (conjunto exato de arestas) para cada linguagem
