# CPU didática CD-8, explicada linha a linha

A CD-8 é uma CPU de 8 bits **inventada para ensinar**. Ela não é a CPU do seu computador. Mesmo assim, ela segue as mesmas ideias, numa escala em que cabe ver tudo:

```
seu código Python ──compilador──► assembly ──montador──► bytes na memória
                                                            │
                         CPU: busca → decodifica → executa ◄┘
                                          │
                                ULA (contas) feita só de portas NAND
```

Os arquivos ficam em `nucleo/cd8/`. A leitura vai de baixo para cima: primeiro as peças pequenas, depois as que as usam.

| Arquivo | Papel | Usa |
|---|---|---|
| `portas.py` | portas lógicas a partir de NAND | — |
| `ula.py` | somador de 8 bits e ULA | portas |
| `isa.py` | formato das instruções | — |
| `montador.py` | assembly → bytes | isa |
| `cpu.py` | ciclo busca/decodifica/executa | isa, ula |
| `compilador.py` | Python (subconjunto) → assembly | ast |

---

## 0. Matemática de base (o mínimo necessário)

**Binário.** Um número em binário é uma soma de potências de 2. Cada bit `bᵢ` vale `bᵢ · 2ⁱ`:

```
0000 0101 = 0·128 + 0·64 + 0·32 + 0·16 + 0·8 + 1·4 + 0·2 + 1·1 = 5
```

No código, os bits ficam numa lista **do menos significativo para o mais significativo**: `5 → [1,0,1,0,0,0,0,0]`. Assim o índice `i` da lista é o expoente `i`. É isso que fazem `_bits` e `_int` em `cpu.py`:

```python
def _bits(n):
    return [(n >> i) & 1 for i in range(8)]   # desloca n i casas para a direita e pega o último bit
def _int(b):
    return sum(x << i for i, x in enumerate(b))   # soma bᵢ·2ⁱ  (x << i = x·2ⁱ)
```

- `n >> i` divide `n` por `2ⁱ` e descarta o resto.
- `& 1` fica só com o último bit, o resto da divisão por 2.

**Complemento de 2 (números negativos).** Com 8 bits existem 256 padrões. A convenção usada pela CD-8 e por quase todas as CPUs é a seguinte:
- de `0` a `127`, o número é ele mesmo;
- de `128` a `255`, o número representa `valor − 256`. Assim, `255` vale −1 e `128` vale −128.

```python
def _com_sinal(v):
    return v - 256 if v >= 128 else v
```

A vantagem é que **a mesma soma** funciona para números com e sem sinal. Por exemplo, `3 + 255 = 258`. Como só cabem 8 bits, sobra `258 − 256 = 2`, que é exatamente `3 + (−1)`. Isso é a aritmética **mod 256**.

**Por consequência, o bit 7 aceso significa negativo.** Esse bit é a flag **N**.

---

## 1. `portas.py`: tudo a partir de NAND

```python
def NAND(a, b):
    return 1 - (a & b)
```

- `a & b` vale 1 só quando os dois bits são 1.
- `1 − (...)` inverte o resultado.

Tabela-verdade:

| a | b | a&b | NAND |
|---|---|---|---|
| 0 | 0 | 0 | 1 |
| 0 | 1 | 0 | 1 |
| 1 | 0 | 0 | 1 |
| 1 | 1 | 1 | **0** |

NAND é **funcionalmente completa**: qualquer outra porta pode ser montada só com ela. Por isso ela é a única porta "primitiva" do projeto.

```python
def NOT(a):    return NAND(a, a)               # 1 NAND
def AND(a, b): return NOT(NAND(a, b))          # 2 NANDs: NAND invertido
def OR(a, b):  return NAND(NOT(a), NOT(b))     # 3 NANDs
```

A linha do **OR** usa a lei de De Morgan, `a + b = ¬(¬a · ¬b)`. Em palavras: "a ou b" é o mesmo que "não é verdade que nem a nem b".

```python
def XOR(a, b):
    n = NAND(a, b)
    return NAND(NAND(a, n), NAND(b, n))        # 4 NANDs
```

XOR vale 1 quando os bits são **diferentes**. Ele é a "soma sem vai-um": `1 + 1 = 10₂`, o dígito fica 0 e vai 1.

**Meio somador.** Soma dois bits:

```python
def meio_somador(a, b):
    return XOR(a, b), AND(a, b)                # (dígito, vai-um)
```

**Somador completo.** Soma três bits: a, b e o vai-um que veio da coluna da direita.

```python
def somador_completo(a, b, vem):
    s1, c1 = meio_somador(a, b)                # primeiro a + b
    s, c2 = meio_somador(s1, vem)              # depois + vem
    return s, OR(c1, c2)                       # vai-um se qualquer das duas somas gerou
```

As fórmulas resultantes são `s = a ⊕ b ⊕ vem` e `vai = a·b + vem·(a ⊕ b)`.

**Quantas portas NAND são usadas:**
- meio somador = XOR (4) + AND (2) = **6**;
- somador completo = 2 × 6 + OR (3) = **15**.

---

## 2. `ula.py`: a Unidade Lógica e Aritmética

```python
def somar(a, b, vem=0):
    r = []
    for i in range(8):                         # coluna 0 (direita) até 7 (esquerda)
        s, vem = somador_completo(a[i], b[i], vem)
        r.append(s)
    return r                                   # vai-um final descartado → mod 256
```

Esse é o **somador em cascata** (*ripple carry*): o vai-um "anda" de coluna em coluna, como na soma feita à mão. Usa 8 × 15 = **120 NANDs**.

**Exemplo: 3 + 5**

```
vai-um:   0 0 0 0 1 1 1 0
   A  =   0 0 0 0 0 0 1 1    (3)
   B  =   0 0 0 0 0 1 0 1    (5)
          ---------------
   S  =   0 0 0 0 1 0 0 0    (8)
```

**Subtração sem circuito novo.** Em complemento de 2, `a − b = a + (¬b + 1)`:

```python
elif op == SUB:
    r = somar(a, [_p.NOT(x) for x in b], 1)    # inverte b e entra com vai-um 1
```

O "+1" entra de graça como vai-um da coluna 0. O custo é 120 + 8 NOT = 128 NANDs.

**As flags:**

```python
z = 1
for x in r:
    z = _p.AND(z, _p.NOT(x))                   # Z = ¬r0 · ¬r1 · … · ¬r7
return r, z, r[7]                              # N = bit 7 (sinal)
```

- **Z** (zero) vale 1 só se todos os bits do resultado forem 0.
- **N** (negativo) é o bit de sinal, o bit 7.

**Camada "portas e tensão"** (`colunas` e `tensao`). Ela devolve, coluna a coluna, as entradas, o vai-um que entra, a saída e o vai-um que sai. É isso que a aba Física mostra no item ⚡. A tensão usa um **modelo didático**: 1 → 3,3 V e 0 → 0 V. Chips reais trabalham com faixas, por exemplo "acima de 2 V conta como 1".

---

## 3. `isa.py`: o formato das instruções

Cada instrução ocupa **16 bits = 2 bytes**:

```
 15  14  13  12 | 11  10 | 9   8 | 7  6  5  4  3  2  1  0
    opcode      |   rd   |  rs   |        imm (0..255)
```

- **opcode** (4 bits): qual operação, de 0 a 15.
- **rd** e **rs** (2 bits cada): quais registradores, R0 a R3.
- **imm** (8 bits): um número ou um endereço.

```python
def codificar(op, rd=0, rs=0, imm=0):
    palavra = (op << 12) | (rd << 10) | (rs << 8) | (imm & 0xFF)
    return [palavra >> 8, palavra & 0xFF]      # byte alto primeiro (big-endian)
```

- `op << 12` empurra o opcode para os bits 15..12. Deslocar à esquerda é multiplicar por `2¹²`.
- `|` (OU bit a bit) junta os campos, que não se sobrepõem.
- `palavra >> 8` dá o byte alto, e `& 0xFF` dá o byte baixo.

```python
def decodificar(alto, baixo):
    palavra = (alto << 8) | baixo
    return palavra >> 12, (palavra >> 10) & 3, (palavra >> 8) & 3, palavra & 0xFF
```

É a operação inversa: desloca para a direita e usa uma máscara. Por exemplo, `& 3` (binário `11`) fica com 2 bits.

**Exemplo: `ADD R0, R1`**

O opcode é 4, rd = 0 e rs = 1. A palavra é `0100 00 01 00000000`, que dá os bytes `0x41 0x00`.

---

## 4. `montador.py`: assembly → bytes, em duas passagens

O problema é que `JMP fim` pode aparecer **antes** da linha `fim:`. Na hora de codificar o salto, o montador ainda não sabe o endereço de `fim`.

A solução é ler o programa duas vezes.
- **1ª passagem:** percorre as linhas somando os tamanhos, de 2 bytes por instrução e `len+1` por texto, e anota `rotulos[nome] = endereço`.
- **2ª passagem:** codifica as instruções, agora com todos os endereços conhecidos.

```python
while (m := re.match(r"([A-Za-z_]\w*):\s*(.*)", linha)):
```

Esse laço aceita vários rótulos na mesma linha, como em `a: b: HALT`. O operador `:=` atribui e testa ao mesmo tempo.

```python
if not -128 <= v <= 255: ...
return v & 0xFF                                # −1 & 0xFF = 255 (complemento de 2)
```

Os números negativos do assembly viram o padrão de bits em complemento de 2.

---

## 5. `cpu.py`: o ciclo da máquina

**O estado da CPU:**
- `mem`: 256 bytes de memória;
- `reg`: os registradores R0 a R3;
- `pc`: o endereço da próxima instrução;
- `z` e `n`: as flags.

Cada `passo()` faz um ciclo:

```python
op, rd, rs, imm = decodificar(self.mem[pc], self.mem[(pc + 1) % 256])   # BUSCA + DECODIFICA
self.pc = (pc + 2) % 256                                                 # aponta para a próxima
```

Depois vem o **EXECUTA**, com um ramo por instrução:
- `LDI`: `reg[rd] = imm`;
- `LOAD` e `STORE`: copiam entre registrador e memória;
- `ADD`, `SUB` e `CMP`: passam pela ULA de portas, via `_alu`. O `CMP` só atualiza as flags;
- `JMP`, `JZ`, `JNZ` e `JN`: trocam o `pc`, ou seja, **desviam** o fluxo. É assim que `if` e `while` existem em hardware;
- `SYS 0` imprime R0, e `SYS 1` imprime o texto que começa em `mem[R0]`, até o byte 0. É a "chamada ao sistema operacional".

No fim do passo, uma linha vai para `self.trace` com o pc, a instrução, os registradores, as flags, a saída e a conta da ULA. É esse trace que o visualizador desenha.

---

## 6. `compilador.py`: Python → assembly

O compilador lê a **AST** do Python e gera instruções. As convenções são:
- cada variável ganha um byte fixo a partir de `0xC0` (192);
- as contas são feitas em R0, com R1 como auxiliar.

| Python | Assembly gerado |
|---|---|
| `x = 2` | `LDI R0, 2` · `STORE R0, 192` |
| `a + b` | `LOAD R0, a` · `LOAD R1, b` · `ADD R0, R1` |
| `print(x)` | `LOAD R0, x` · `SYS 0` |
| `if a < b:` | `CMP R0, R1` · `JN verdade` · `JMP senão` · `verdade:` … |
| `while c:` | `inicio:` teste → `J… fim` · corpo · `JMP inicio` · `fim:` |

Por que `a < b` vira `CMP` seguido de `JN`? Porque `a < b` ⇔ `a − b < 0` ⇔ o bit de sinal do resultado é 1, ou seja, `N = 1`. Essa equivalência vale enquanto a subtração não estoura os 8 bits.

Qualquer coisa fora do subconjunto (`float`, listas, funções…) gera `NaoSuportado` com a linha do problema. **Nunca há uma tradução chutada.**

---

## 7. Do começo ao fim: `a = 2; b = a + 3; print(b)`

| End. | Assembly | Bytes | Bits | R0 | R1 | Efeito |
|---|---|---|---|---|---|---|
| 0 | `LDI R0, 2` | 10 02 | 0001 00 00 · 00000010 | 2 | 0 | |
| 2 | `STORE R0, 192` | 30 C0 | 0011 00 00 · 11000000 | 2 | 0 | mem[192] = 2 (a) |
| 4 | `LOAD R0, 192` | 20 C0 | 0010 00 00 · 11000000 | 2 | 0 | |
| 6 | `LDI R1, 3` | 14 03 | 0001 01 00 · 00000011 | 2 | 3 | |
| 8 | `ADD R0, R1` | 41 00 | 0100 00 01 · 00000000 | **5** | 3 | 120 NANDs |
| 10 | `STORE R0, 193` | 30 C1 | | 5 | 3 | mem[193] = 5 (b) |
| 12 | `LOAD R0, 193` | 20 C1 | | 5 | 3 | |
| 14 | `SYS 0` | B0 00 | | 5 | 3 | imprime `5` |
| 16 | `HALT` | 00 00 | | | | para |

A tabela foi gerada rodando o próprio código do projeto, não escrita à mão.

## Como verificar

```
python -m unittest tests.test_cd8_ula tests.test_cd8_cpu tests.test_cd8_compilador tests.test_cd8_portas
```

O teste da ULA é **exaustivo**: cobre as 5 operações × 65.536 pares (a, b). Isso não é uma amostra, é a prova completa para 8 bits.
