# Níveis reais explicados: `tokens`, `ast` e `bytecode`

Estes três níveis mostram etapas que **o próprio Python executa** toda vez que roda
o seu script. Nada aqui é modelo: usamos os mesmos módulos da stdlib que o interpretador usa.

```
texto  --tokenize-->  tokens  --parser-->  AST  --compilador-->  bytecode  --interpretador-->  execução
```

---

## 1. Tokens (`nucleo/analise/tokens.py`)

### A teoria
Um **token** é a menor unidade com significado, como uma palavra numa frase.
O tokenizador lê caractere por caractere e agrupa: `print` vira um token `NAME`,
`(` vira `OP`, `"hello world!"` vira `STRING`. Ele é, na prática, um **autômato finito**:
uma máquina com poucos estados ("lendo um nome", "dentro de uma string", ...) que muda
de estado conforme o próximo caractere.

### O código, linha a linha
```python
IGNORAR = {tokenize.ENCODING, tokenize.NL, tokenize.COMMENT}
```
Tokens que existem, mas não mudam o que o programa faz. `ENCODING` diz só a codificação
do arquivo, `NL` é uma quebra de linha que não encerra um comando (como uma linha em branco)
e `COMMENT` é um comentário. Usamos um **conjunto** porque `x in conjunto` é rápido.

```python
class Token(NamedTuple):
    tipo: str; texto: str; linha: int; coluna: int
```
Igual à `Aresta`: uma tupla imutável com nomes nos campos. Linha e coluna dizem onde o token
começa. A coluna conta a partir de **0**, e a linha a partir de **1**: é a convenção do Python.

```python
leitor = io.StringIO(codigo).readline
```
O `tokenize` não recebe o texto inteiro. Ele recebe uma **função** que devolve uma linha
por vez (assim ele funciona até com arquivos gigantes). `io.StringIO` faz uma string se
comportar como um arquivo, e `.readline` (sem parênteses!) é a própria função, entregue
para o `tokenize` chamar quando quiser.

```python
for t in tokenize.generate_tokens(leitor):
```
`generate_tokens` é um **gerador**: produz um token por vez, sob demanda, em vez de montar
uma lista inteira na memória.

```python
saida.append(Token(token.tok_name[t.type], t.string, t.start[0], t.start[1]))
```
`t.type` é um número (ex.: 1). `token.tok_name` é um dicionário que traduz o número para o
nome legível (`1 → "NAME"`). `t.start` é a tupla `(linha, coluna)`.

### Resultado do hello world
`NAME print`, `OP (`, `STRING "hello world!"`, `OP )`, `NEWLINE`, `ENDMARKER`.
O `ENDMARKER` marca o fim do arquivo, e aparece na linha 2 porque o arquivo termina com `\n`.

---

## 2. AST (`nucleo/analise/arvore.py`)

### A teoria
O parser pega a sequência de tokens e verifica se ela obedece à **gramática** do Python,
montando uma **árvore**. Na teoria de grafos, uma árvore é um grafo:
- **dirigido** (de pai para filho),
- **conexo** (todos os nós alcançáveis a partir da raiz),
- **acíclico** (sem ciclos),
- em que cada nó, exceto a raiz, tem **exatamente um pai**.

Uma propriedade útil: uma árvore com *n* nós tem exatamente *n − 1* arestas
(cada nó, menos a raiz, contribui com a aresta que o liga ao pai). No hello world: 5 nós, 4 arestas.

### O código, linha a linha
```python
OMITIR = (ast.expr_context,)
```
Todo `Name` tem um filho `ctx` (`Load`, `Store` ou `Del`). Ele dobraria o tamanho do diagrama
sem informação nova, então é omitido. A vírgula em `(x,)` cria uma tupla de um elemento,
que é o formato que o `isinstance` aceita para vários tipos.

```python
def _rotulo(no):
```
Escolhe o texto de cada nó: o tipo (`Call`) e, quando existe, o dado mais importante
(`Name: print`, `Constant: 'hello world!'`). `{no.value!r}` usa `repr()`, que mostra as aspas
da string, distinguindo o texto `'5'` do número `5`.

```python
def visitar(no) -> int:
    i = len(arv.rotulos)
```
Cada nó recebe um número na ordem em que é visitado. Como a numeração acontece **antes**
de visitar os filhos, isso é um percurso em **pré-ordem** (pai, depois filhos), que segue
a ordem em que o código foi escrito.

```python
for campo, valor in ast.iter_fields(no):
```
Percorre os campos do nó. Num `Call`, os campos são `func`, `args` e `keywords`.

```python
filhos = valor if isinstance(valor, list) else [valor]
```
Alguns campos guardam **um** nó (`func`) e outros guardam uma **lista** (`args`, `body`).
Aqui transformamos tudo em lista, para tratar os dois casos com o mesmo laço.

```python
nome = f"{campo}[{k}]" if isinstance(valor, list) else campo
arv.arestas.append((i, visitar(filho), nome))
```
O rótulo da aresta é o **papel** do filho: `args[0]` é o primeiro argumento.
`visitar(filho)` é uma chamada **recursiva**: a função chama a si mesma para o filho e devolve
o número dele. A recursão para nas folhas (nós sem filhos, como `Constant`).

---

## 3. Bytecode (`nucleo/analise/bytecode.py`)

### A teoria
O compilador do CPython transforma a AST em **bytecode**: instruções simples para uma
**máquina de pilha** virtual. Uma pilha é como uma pilha de pratos: só se mexe no topo.
O hello world em bytecode (Python 3.10):

| Instrução | Pilha depois |
|---|---|
| `LOAD_NAME print` | `[print]` |
| `LOAD_CONST 'hello world!'` | `[print, 'hello world!']` |
| `CALL_FUNCTION 1` | `[None]` (chama print com 1 argumento; o retorno fica na pilha) |
| `POP_TOP` | `[]` (descarta o retorno, que ninguém usa) |
| `LOAD_CONST None` | `[None]` |
| `RETURN_VALUE` | o módulo termina devolvendo `None` |

Repare que as duas últimas instruções **não estão no seu código**: todo módulo devolve `None`
implicitamente, e o compilador acrescenta isso. É o tipo de detalhe que só este nível mostra.

### O código, linha a linha
```python
class Instrucao(NamedTuple):
    codigo: str; linha: int | None; offset: int; opname: str; argrepr: str
```
- `codigo`: em qual objeto de código a instrução está (`<modulo>` ou uma função).
- `linha`: a linha do fonte que a gerou. É isso que liga este nível ao seu código.
- `offset`: a posição, em **bytes**, dentro do bytecode. Cada instrução ocupa 2 bytes
  (1 de opcode e 1 de argumento), por isso os offsets andam de 2 em 2.

```python
def _linha(i):
    pos = getattr(i, "positions", None)
    ...
    return getattr(i, "line_number", None) or i.starts_line
```
O `dis` mudou entre versões: o 3.11 criou `positions`, o 3.13 criou `line_number` e o 3.10
só tem `starts_line`. `getattr(obj, "nome", padrão)` lê um atributo **se ele existir**,
senão devolve o padrão. Assim o mesmo código roda do 3.10 ao 3.14 (testado em todos).

```python
if i.opname in ("CACHE", "EXTENDED_ARG"):
    continue
```
Do 3.11 em diante existem instruções `CACHE`, que são espaço reservado para otimizações
internas do interpretador e não fazem nada visível. Elas são omitidas.

```python
if isinstance(i.argval, types.CodeType):
    arg = f"<código de {i.argval.co_name}>"
```
Quando o módulo define uma função, o argumento é o objeto de código dela, e o `repr` padrão
traz o **endereço de memória** (`0x750c...`), que muda a cada execução. Trocamos por um texto
estável, para que a mesma entrada gere sempre a mesma saída.

```python
for c in code.co_consts:
    if isinstance(c, types.CodeType):
        _percorrer(c, ..., saida)
```
O corpo de cada função é compilado num objeto de código **separado**, guardado nas
constantes de quem o define. Percorremos esses objetos recursivamente, formando outra
árvore: módulo → funções → funções internas.

### Por que o teste do bytecode é diferente
Os testes de `chamadas` e `fluxo` comparam o resultado **exato**. O de bytecode não pode,
porque o próprio CPython muda as instruções a cada versão (`CALL_FUNCTION` no 3.10 virou
`CALL` no 3.11; `BINARY_ADD` virou `BINARY_OP`). Então o teste verifica **propriedades**
que valem em qualquer versão: existe um `LOAD_` de `print`, um `LOAD_CONST` do texto, um
`CALL...` e um retorno. A saída gerada informa a versão do Python usada.
