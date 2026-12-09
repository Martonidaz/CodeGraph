# Plano: do script até a tensão elétrica

> Decisão tomada: níveis **reais** até o bytecode; abaixo dele, uma **CPU didática** (modelo).
> Status: proposta, aguardando aprovação. Nenhum código destes níveis foi escrito.

## 1. A escada de níveis

| # | Nível (`--nivel`) | Real ou modelo? | Fonte | O que o usuário vê |
|---|---|---|---|---|
| 1 | `chamadas` / `fluxo` | real | `ast` | já existe |
| 2 | `tokens` | real | `tokenize` (stdlib) | tabela: tipo, texto, linha/coluna |
| 3 | `ast` | real | `ast` | árvore em Mermaid |
| 4 | `bytecode` | real | `dis` (stdlib) | instruções do CPython, por linha do código |
| 5 | `asm` | **modelo** | nosso compilador | assembly da CPU didática, por linha do código |
| 6 | `binario` | **modelo** | nosso montador | cada instrução em bits, campo por campo |
| 7 | `execucao` | **modelo** | nosso simulador | tabela ciclo a ciclo: PC, instrução, R0–R3, flags, memória alterada |
| 8 | `so` | **modelo** | simulador | diagrama de sequência: programa → SO (chamada de sistema) → terminal |
| 9 | `portas` | **modelo** | ULA feita de portas | somador completo e somador de 8 bits em portas AND/OR/XOR |
| 10 | `tensao` | **modelo** | simulador | bits como 0 V / 3,3 V ao longo dos ciclos de clock |

Regra de honestidade: todo diagrama dos níveis 5–10 leva o aviso
**"Modelo didático: não é o que o seu computador executa."**
A ligação entre os níveis é exata *dentro do modelo*: cada instrução de `asm`
aponta para a linha de código que a gerou, cada `ADD` da execução foi calculado
pelas portas do nível 9, e cada tensão do nível 10 é um bit real de um registrador do nível 7.

## 2. A CPU didática ("CD-8")

Escolhas pensadas para caber numa explicação, não para desempenho.

- **Palavra de 8 bits**: inteiros de -128 a 127 em **complemento de dois**. Isso
  ensina overflow (127 + 1 = -128) e por que subtrair é somar o complemento.
- **4 registradores** `R0`–`R3`, mais `PC` (contador de programa) e flags `Z` (zero) e `N` (negativo).
- **Memória**: 256 bytes, com programa e dados juntos (arquitetura de Von Neumann).
- **Instrução de 16 bits**: `opcode(4) | rd(2) | rs(2) | imediato(8)`.

| Opcode | Instrução | Efeito |
|---|---|---|
| 0000 | `HALT` | para |
| 0001 | `LDI rd, imm` | rd ← imm |
| 0010 | `LOAD rd, [imm]` | rd ← mem[imm] |
| 0011 | `STORE rs, [imm]` | mem[imm] ← rs |
| 0100 | `ADD rd, rs` | rd ← rd + rs (pela ULA de portas) |
| 0101 | `SUB rd, rs` | rd ← rd − rs (rd + ¬rs + 1) |
| 0110 | `CMP rd, rs` | só atualiza Z e N com rd − rs |
| 0111 | `JMP imm` | PC ← imm |
| 1000 | `JZ imm` | se Z: PC ← imm |
| 1001 | `JNZ imm` | se não Z: PC ← imm |
| 1010 | `JN imm` | se N: PC ← imm |
| 1011 | `SYS imm` | chamada de sistema: 0 = imprimir inteiro de R0, 1 = imprimir texto no endereço R0 |

## 3. Subconjunto de Python aceito pelo compilador

Inteiros, variáveis, `+`, `-`, comparações (`<`, `>`, `==`, `!=`, `<=`, `>=`)
em `if`/`while`, `print(inteiro)` e `print("texto")`.
Qualquer coisa fora disso gera um erro claro ("fora do subconjunto da CD-8: …"),
nunca uma tradução aproximada. O `print("hello world!")` funciona: o texto vai
para a memória como bytes ASCII (o nível `binario` mostra `h` = 01101000)
e o `SYS 1` entrega ao "SO".

## 4. Passos (cada um com teste vermelho → verde e explicação linha a linha)

1. **Níveis reais**: `tokens`, `ast` e `bytecode`. Teste: o hello world e o `exemplo.py`.
2. **CD-8**: especificação, montador (asm ↔ binário) e simulador com trace.
   Teste: programas em assembly escritos à mão, com resultado conhecido.
3. **Compilador** do subconjunto para asm, níveis `asm`, `binario`, `execucao` e `so`.
   Teste: hello world e um laço que soma 1 a 10.
4. **Portas e tensão**: ULA montada com AND/OR/XOR/NOT, usada de verdade pelo simulador,
   e níveis `portas` e `tensao`. Teste **exaustivo**: o somador de portas comparado com
   o `+` do Python em **todas** as 256 × 256 = 65.536 combinações de 8 bits.

O nível `modulos` (grafo quociente, antigo passo 4) continua pendente e pode entrar em qualquer ponto.

## 5. Próximo passo futuro: ponte real (x86 verdadeiro, parcial)

Um nível `x86` marcado como **"real, mas parcial"**, com duas opções:
- **Interpretador:** o assembly real do trecho do CPython que trata uma instrução
  de bytecode (ex.: `BINARY_OP`), desmontado do binário do Python instalado.
- **Equivalente compilado:** o mesmo algoritmo do subconjunto traduzido para C e
  compilado com `gcc -S`, mostrando o x86 real gerado por um compilador de verdade.

Por que não "exatamente o que o PC faz": o script é interpretado (não vira x86 próprio),
executa milhões de instruções, a microarquitetura é proprietária e fora de ordem,
o SO intercala processos e tensão não é legível por software.

## 6. O que fica explicitamente fora

Pipeline, cache, memória virtual, interrupções reais, ponto flutuante,
x86/ARM de verdade e física dos transistores (só mostramos o nível lógico da tensão: alto/baixo).
