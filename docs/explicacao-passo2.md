# Passo 2 explicado linha a linha: o nível `chamadas`

Este documento explica **por que** cada linha existe. Leia com o código aberto ao lado.
Os números de linha (`L12`) se referem a `nucleo/analise/chamadas.py`, a não ser que o texto diga outro arquivo.

---

## 1. A ideia em uma frase

Transformamos o texto do programa numa **árvore** (AST), andamos por ela e, a cada chamada de função encontrada, anotamos uma **aresta** `(tipo, origem, destino, detalhe)` num **conjunto**. O conjunto de arestas mais o conjunto de nós formam o grafo `G = (V, E)`.

---

## 2. O que é uma AST (e por que ela resolve o problema)

AST significa *Abstract Syntax Tree*, árvore sintática abstrata. Uma **árvore** é um grafo especial: cada nó tem exatamente um "pai" (menos a raiz) e não existem ciclos. O Python já sabe montar essa árvore com `ast.parse`.

Veja o hello world:

```python
>>> import ast
>>> print(ast.dump(ast.parse('print("hello world!")'), indent=2))
Module(
  body=[
    Expr(
      value=Call(
        func=Name(id='print', ctx=Load()),
        args=[Constant(value='hello world!')],
        keywords=[])) ])
```

Leitura:
- `Module` é a raiz (o arquivo).
- `body` é a lista de comandos. Aqui há um só: `Expr` (uma expressão solta).
- `Call` é uma chamada. Ela tem dois campos importantes:
  - `func`: **o que** está sendo chamado, aqui `Name(id='print')`.
  - `args`: os argumentos, aqui uma `Constant`.
- `ctx=Load()` diz que o nome `print` está sendo **lido** (e não recebendo um valor, que seria `Store()`).

**Por que isso resolve a separação `chama` x `referencia`?** Em `aplicar(dobrar, ler())`, a árvore é:

```
Call(func=Name('aplicar'), args=[ Name('dobrar'), Call(func=Name('ler')) ])
```

`aplicar` e `ler` estão na posição `func` de um `Call`, logo são **chamados**. `dobrar` está em `args`, logo é **referenciado**. A diferença não é uma heurística: é a posição do nó na árvore. Foi exatamente isso que o pyan3 perdeu, porque ele só registra "o nome foi lido".

---

## 3. `nucleo/modelo.py`: o que é uma aresta

```python
class Aresta(NamedTuple):
    tipo: str
    origem: str
    destino: str
    detalhe: str = ""
```

- `NamedTuple` é uma tupla com nomes nos campos. `a.tipo` é o mesmo que `a[0]`.
- Tuplas são **imutáveis**, e por isso são *hashable*, ou seja, o Python consegue calcular um número de identificação (hash) para cada uma. **Só objetos hashable podem entrar num `set`.**
- Por que `set`? Na matemática, `E` é um **conjunto**: não tem ordem nem repetição. Se `gerar` chamar `somar` duas vezes, a aresta é uma só. E dois conjuntos são iguais (`==`) quando têm exatamente os mesmos elementos, que é o critério do seu teste de aceitação.
- `detalhe` resolve o problema das duas `dinamica: main -> ?`, que sem ele seriam a mesma tupla e o conjunto guardaria só uma.

---

## 4. `nucleo/analise/definicoes.py`: passada 1, os nós

Por que **duas passadas**? Porque o Python permite chamar uma função que é definida **mais abaixo** no arquivo. `Relatorio.gerar` chama `somar`, que está definida antes. Mas `main` poderia chamar algo definido depois. Então primeiro listamos tudo o que existe (V) e só depois analisamos as chamadas (E).

```python
for no in arvore.body:
```
Só o **nível de cima** do arquivo. Funções dentro de funções ficam fora do MVP.

```python
if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef)):
    d.funcoes.add(no.name)
```
`isinstance(x, T)` pergunta "x é do tipo T?". Uma `def` vira `FunctionDef`, e guardamos o nome.

```python
elif isinstance(no, ast.ClassDef):
    d.classes[no.name] = {m.name for m in no.body if isinstance(m, (ast.FunctionDef, ...))}
```
Para classes, guardamos um **dicionário** `classe -> conjunto de métodos`. A expressão `{... for m in ...}` é uma *set comprehension*: monta um conjunto percorrendo `no.body`.

```python
elif isinstance(no, ast.Import):
    d.importados |= {(a.asname or a.name).split(".")[0] for a in no.names}
```
- `|=` é **união de conjuntos** (A ∪ B) guardada de volta em `d.importados`.
- `a.asname or a.name`: em `import numpy as np` o nome visível é `np`. O `or` devolve o primeiro valor "verdadeiro", e `asname` é `None` quando não há `as`.
- `.split(".")[0]`: em `import os.path` o nome visível é `os`.

Guardamos os importados para **ignorar** chamadas a código externo (`os.getcwd()`): elas existem, mas estão fora do grafo que estamos desenhando.

```python
def nos(self):
    metodos = {f"{c}.{m}" for c, ms in self.classes.items() for m in ms}
    return self.funcoes | set(self.classes) | metodos
```
O conjunto V completo: funções ∪ classes ∪ métodos qualificados (`"Relatorio.gerar"`). O nome qualificado evita confundir dois métodos `gerar` de classes diferentes.

---

## 5. `nucleo/analise/chamadas.py`: passada 2, as arestas

### 5.1 Topo do arquivo (L8 a L16)

- **L8 `import ast`**: o módulo da stdlib que monta e percorre a árvore.
- **L9 `import builtins`**: o módulo que contém `print`, `sum`, `getattr`...
- **L15 `BUILTINS = set(dir(builtins))`**: `dir(x)` lista os nomes dentro de `x`, e transformamos em conjunto porque `nome in conjunto` é muito rápido (tempo constante, em média). Essa é a lista do que **ignorar**, como você pediu.
- **L16 `MODULO = "<modulo>"`**: o nome do nó que representa o código solto no arquivo (o `main()` da última linha). Os sinais `< >` garantem que nunca vai colidir com um nome de função real, já que `<` não é válido em identificadores Python.

### 5.2 `Escopo` (L19 a L25)

Um **escopo** é "onde o código está rodando agora". Ele guarda:
- `nome`: a origem das arestas que nascerem aqui.
- `parametros`: os nomes que chegam de fora. Quando `f` é parâmetro, não sabemos o que ele é, então `f(x)` é `dinamica`.
- `tipos`: a inferência mínima, por exemplo `{"r": "Relatorio"}`.

`@dataclass` gera automaticamente o `__init__`. `field(default_factory=set)` cria um conjunto **novo** para cada escopo. Se escrevêssemos `= set()` direto, todos os escopos dividiriam o mesmo conjunto, um bug clássico de Python.

### 5.3 `AnalisadorDeChamadas` e a pilha (L28 a L41)

`ast.NodeVisitor` é uma classe da stdlib que implementa o **padrão Visitor**. Você chama `visitor.visit(no)` e ele procura um método chamado `visit_<TipoDoNo>`. Para um `Call`, chama `visit_Call`. Se não existir, usa `generic_visit`, que simplesmente visita todos os filhos. Isso é um **percurso em profundidade** (DFS) na árvore.

- **L32 `self.pilha = [Escopo(MODULO)]`**: uma **pilha** é uma lista em que só mexemos no fim: `append` empilha e `pop` desempilha (LIFO: o último a entrar é o primeiro a sair). Começa com o módulo.
- **L33 `self.consumidos`**: guarda o `id()` (endereço de memória) de cada `Name` que já virou chamada. Assim, quando o visitor passar de novo por esse mesmo nó em `visit_Name`, ele não o conta também como referência. Usamos `id()` e não o texto porque o mesmo nome pode aparecer chamado numa linha e referenciado em outra.
- **L36 a L38 `escopo`**: `@property` permite escrever `self.escopo` sem parênteses. `pilha[-1]` é o último elemento, ou seja, o **topo**.
- **L40 a L41 `_add`**: toda aresta nasce no escopo do topo. É aqui que a pilha "responde" quem é a origem.

### 5.4 Entrar e sair de escopos (L44 a L63)

**`visit_ClassDef`**
- L45: `anterior, self.classe_atual = self.classe_atual, no.name` é uma **atribuição múltipla**. Guarda a classe anterior e marca a nova numa linha só.
- L46 a L47: visita o corpo da classe.
- L48: restaura. (Classes não empilham escopo: o código dentro de uma classe, fora dos métodos, ainda é considerado do módulo.)

**`visit_FunctionDef`**
- L51: se estamos dentro de uma classe, o nome vira `"Relatorio.gerar"`. É um *if* em forma de expressão: `A if condição else B`.
- L53 a L54: coleta **todos** os tipos de parâmetro do Python: posicionais, `*args`, `**kwargs` e só-nomeados.
- L56 a L57: num método, o primeiro parâmetro (`self`) tem o tipo da própria classe. Isso permite resolver `self.outro_metodo()`.
- L58: **empilha**. A partir daqui, toda aresta tem esta função como origem.
- L59 a L60: visita o corpo.
- L61: **desempilha**, e a origem volta a ser quem estava antes.

Exemplo com o arquivo de teste:
```
pilha = [<modulo>]                         # início
pilha = [<modulo>, Relatorio.gerar]        # entrou em gerar
pilha = [<modulo>]                         # saiu
pilha = [<modulo>, main]                   # entrou em main
pilha = [<modulo>]                         # saiu; agora vem a linha `main()`
```

### 5.5 Inferência de tipo mínima (L66 a L78)

- L67: visita **primeiro o lado direito** (`Relatorio()`), porque é ele que é executado primeiro. Isso gera `chama main -> Relatorio`.
- L69 a L72: se o comando é exatamente `nome = Classe(...)`, anotamos `tipos["r"] = "Relatorio"`.
- L73 a L76: qualquer outra atribuição a `r` **apaga** o tipo. Se depois de `r = Relatorio()` viesse `r = 5`, não podemos continuar achando que `r.gerar()` é `Relatorio.gerar`. Preferimos "não sei" (dinâmica) a um chute.

### 5.6 O coração: `visit_Call` (L85 a L112)

`f = no.func` é **o que** está sendo chamado. São três casos, pela forma de `f` na árvore:

**Caso 1, `f` é um `Name` (L87 a L94)**: chamadas como `ler()`, `print()`, `f(x)`.
- L88: marca como consumido, porque esse nome já foi tratado como chamada.
- L89 a L90: se é uma definição do arquivo e não está escondida por um parâmetro de mesmo nome, é `chama`.
- L91 a L92: builtin ou importado: ignora.
- L93 a L94: qualquer outra coisa, como o parâmetro `f`, é `dinamica`, com detalhe `"f"`.

**Caso 2, `f` é `algo.metodo` (L95 a L104)**: chamadas como `r.gerar()`.
- L97: consulta a inferência: qual o tipo de `r` neste escopo?
- L99 a L100: se o tipo é conhecido **e** a classe tem esse método, é `chama Relatorio.gerar`.
- L101 a L102: `os.getcwd()` é externo, ignora.
- L103 a L104: tipo desconhecido, é `dinamica`.

**Caso 3, qualquer outra forma (L105 a L108)**: `getattr(r, "gerar")()`, onde `f` é um `Call`, e `acoes["s"](...)`, onde `f` é um `Subscript`.
- L107: `dinamica`, com `ast.unparse(f)` (a árvore convertida de volta em texto) no detalhe.
- L108: visita **dentro** de `f`, porque pode haver referências ali. Por exemplo, em `getattr(r, ...)` o `getattr` é builtin e é ignorado.

**L109 a L112**: visita os argumentos. É aqui que `dobrar` em `aplicar(dobrar, ...)` é encontrado e vira referência.

### 5.7 `visit_Name` (L114 a L117)

Todo nome lido que (1) não foi consumido como chamada, (2) é uma definição do arquivo e (3) não está escondido por um nome local vira `referencia`. É assim que `{"s": somar}` gera `referencia main -> somar`.

### 5.8 Funções de entrada (L120 a L138)

`grafo_do_arquivo` devolve a tupla `(V, E)`, ou seja, o grafo completo. V inclui **nós isolados** (sem nenhuma aresta), porque um nó sem arestas continua sendo um nó do grafo. Foi isso que corrigi depois de rodar o seu hello world: antes, o diagrama saía vazio.

---

## 6. `nucleo/saida/mermaid.py`

- `_id`: o Mermaid só aceita identificadores simples. `re.sub(r"\W", "_", nome)` troca tudo que não é letra, dígito ou `_` (`\W` em expressão regular) por `_`. `"Relatorio.gerar"` vira `n_Relatorio_gerar`.
- `_rotulo`: escapa `"`, `<` e `>`, que o Mermaid interpretaria como HTML.
- **Agrupamento**: nós com `.` no nome vão para um `subgraph` da classe. É o primeiro uso da ideia de **agrupar nós** (a partição que, no passo 4, vira o grafo quociente).
- `sorted(arestas)`: o conjunto não tem ordem, e a ordenação garante que a mesma entrada gere sempre o mesmo texto (saída **determinística**, o que facilita comparar versões no git).
- Cada `dinamica` ganha um nó `din<i>` próprio, para não fingir que todas vão para o mesmo lugar.

---

## 7. Rastreando o hello world do começo ao fim

Arquivo: `print("hello world!")`

1. `ast.parse` gera `Module(body=[Expr(Call(func=Name('print'), args=[Constant]))])`.
2. **Passada 1**: `body` não tem `def`, `class` nem `import`, então V = `{<modulo>}`.
3. **Passada 2**: a pilha é `[<modulo>]`. O visitor chega no `Call`. `f` é `Name('print')`, então é o caso 1. `print` está em `BUILTINS`, então é **ignorado** (L91). O argumento é uma `Constant`, que não é nome nem chamada. E = `∅` (conjunto vazio).
4. **Saída**: um único nó `<modulo>`, sem setas.

O diagrama de **chamadas** desse arquivo é trivial **por definição**, já que não existe nenhuma chamada entre definições do próprio arquivo. O nível **fluxo** (passo 3) vai mostrar `Início → print("hello world!") → Fim`, que é o que se espera ver para esse script.

---

## 8. Limitações conhecidas (honestas)

- Funções aninhadas e lambdas não viram nós.
- `metodo` sobre valor de tipo desconhecido (`"a".join(...)`) vira `dinamica`.
- Inferência de tipo só cobre `x = Classe(...)` e `self`.
- Herança não é considerada: `self.m()` onde `m` está na classe-mãe vira `dinamica`.
