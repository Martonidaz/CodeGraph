"""Trace REAL de execução para a visão Física.

Roda o código do usuário com sys.settrace, parando em CADA instrução de bytecode
(frame.f_trace_opcodes = True), e grava depois de cada uma:
  - a linha e a instrução (via dis);
  - as variáveis do frame atual e o endereço de cada valor (id(obj) no CPython);
  - as listas alcançáveis (o "heap" desenhado) com os endereços dos itens;
  - o que já foi impresso.

Limites honestos:
  - a pilha de avaliação do CPython não é acessível pelo Python: sai vazia e marcada (pilha_real = False);
  - só o arquivo analisado é rastreado (bibliotecas e outros módulos rodam sem gravar passos);
  - para evitar laços infinitos há um teto de passos; passando dele, o trace é cortado e marcado.

Uso (o app chama em um processo separado, para o código do usuário não afetar o servidor):
    python -m nucleo.execucao.rastreio <pasta_do_projeto> <nome_do_arquivo> < codigo.py  > trace.json
"""
import ast
import builtins
import dis
import io
import json
import os
import sys
import types

MAX_PASSOS = 3000


class _Teto(Exception):
    pass


def _instrucoes(co, mapa):
    """{code object: {offset: Instruction}}, incluindo funções e classes definidas no arquivo."""
    mapa[co] = {i.offset: i for i in dis.get_instructions(co)}
    for c in co.co_consts:
        if isinstance(c, types.CodeType):
            _instrucoes(c, mapa)
    return mapa


def _curto(v, n=24):
    try:
        r = repr(v)
    except Exception:
        r = "?"
    return r if len(r) <= n else r[: n - 1] + "…"


def _explicar(ins, linha, codigo_linha, vars_, endereco):
    """O quê / Por quê / Como de cada instrução: textos fixos por família de opcode (sem IA)."""
    op, arg = ins.opname, ins.argrepr
    onde = f"linha {linha}: {codigo_linha.strip()}"
    if op == "LOAD_CONST" or op == "RETURN_CONST":
        return (f"A constante {arg} vai para a pilha de avaliação.", f"Valor escrito no código ({onde}).",
                "Constantes ficam guardadas junto do bytecode (co_consts); a instrução só empilha uma referência.")
    if op.startswith("LOAD_") and op not in ("LOAD_ATTR", "LOAD_METHOD"):
        alvo = arg.split(" ")[-1] if arg else "?"
        return (f"O valor guardado em {alvo} vai para a pilha.", f"O nome {alvo} é usado em {onde}.",
                f"Procura {alvo} no frame (local), depois no módulo (global) e por fim em builtins.")
    if op in ("LOAD_ATTR", "LOAD_METHOD"):
        return (f"Busca o atributo {arg} do objeto no topo da pilha.", onde,
                "Procura no objeto e depois no tipo dele; um método vem já ligado ao objeto (self).")
    if op.startswith("STORE_"):
        a = endereco(vars_.get(arg)) if arg in vars_ else "?"
        return (f"O nome {arg} passa a apontar para {a}.", f"Atribuição em {onde}.",
                "Atribuir guarda só o ENDEREÇO do objeto no frame; o objeto não é copiado.")
    if op.startswith("BUILD_"):
        return (f"Cria um objeto novo ({op[6:].lower()}) com os itens da pilha.", onde,
                "Tira os itens da pilha, aloca o objeto no heap e guarda nele os endereços dos itens.")
    if op.startswith("CALL") or op == "PRECALL":
        return ("Chama a função que está na pilha com os argumentos acima dela.", onde,
                "Cria um frame novo (variáveis locais) se for função Python; builtins rodam em C.")
    if op in ("BINARY_OP",) or op.startswith("BINARY_") or op.startswith("INPLACE_"):
        return (f"Operação {arg or op} com os dois valores do topo da pilha.", onde,
                "Tira 2 valores, chama o método do tipo (ex.: __add__) e empilha o resultado.")
    if op == "COMPARE_OP":
        return (f"Compara os dois valores do topo ({arg}).", onde, "O resultado (True/False) volta para a pilha.")
    if "JUMP" in op:
        return ("Decide para onde o programa vai (salto).", f"Controle de fluxo em {onde}.",
                "Se a condição pedir, o interpretador muda o endereço da próxima instrução.")
    if op.startswith("RETURN"):
        return ("Devolve o valor do topo e encerra o frame atual.", onde, "O frame é descartado e o controle volta a quem chamou.")
    if op == "POP_TOP":
        return ("Descarta o valor do topo da pilha.", f"O resultado de {onde} não é usado.", "Pilha: tira 1 item.")
    if op in ("RESUME", "NOP", "CACHE", "PUSH_NULL", "COPY_FREE_VARS", "MAKE_CELL"):
        return (f"{op}: instrução interna do interpretador.", "Preparação do frame ou da chamada.", "Não muda variáveis nem memória.")
    return (f"Executa {op} {arg}".strip() + ".", onde, "Instrução do bytecode do CPython (veja a documentação do módulo dis).")


def rastrear(codigo, nome="programa.py", raiz=None, max_passos=MAX_PASSOS):
    if raiz:
        sys.path.insert(0, raiz)
        os.chdir(raiz)
    co = compile(codigo, nome, "exec")
    mapa = _instrucoes(co, {})
    linhas = codigo.splitlines()
    objetos, passos = {}, []
    saida = io.StringIO()
    pendente = []                                   # instrução que acabou de começar (estado gravado na próxima)
    ultimo_heap = {}

    def endereco(v):
        a = hex(id(v))
        if a not in objetos:
            t = type(v).__name__
            rot = t if isinstance(v, (list, dict, tuple, set)) else f"{t} {_curto(v, 16)}"
            if callable(v):
                rot = f"{'função' if isinstance(v, types.FunctionType) else t} {getattr(v, '__name__', '')}"
            try:
                tam = sys.getsizeof(v)
            except Exception:
                tam = 0
            objetos[a] = {"tipo": t, "rotulo": rot, "bytes": tam}
        return a

    def fotografar(frame):
        nonlocal ultimo_heap
        ins, linha = pendente.pop()
        vars_ = {k: v for k, v in frame.f_locals.items()
                 if not (k.startswith("__") and k.endswith("__")) and not isinstance(v, types.ModuleType)}
        heap = {}
        for v in vars_.values():                     # listas alcançáveis pelas variáveis (1 nível)
            if isinstance(v, list) and len(heap) < 12:
                heap[endereco(v)] = [endereco(x) for x in v[:16]]
        p = {"linha": linha, "instr": f"{ins.opname} {ins.argrepr}".strip(), "pilha": [],
             "vars": {k: endereco(v) for k, v in vars_.items()}, "heap": heap,
             "frame": frame.f_code.co_name}
        p["oque"], p["porque"], p["como"] = _explicar(ins, linha, linhas[linha - 1] if 0 < linha <= len(linhas) else "",
                                                      vars_, endereco)
        if heap != ultimo_heap:
            p["mem"] = True
            for a, itens in heap.items():            # slot novo numa lista existente: destacar
                antes = ultimo_heap.get(a)
                if antes is not None and len(itens) == len(antes) + 1:
                    p["novo"] = len(itens) - 1
        ultimo_heap = heap
        if saida.getvalue():
            p["saida"] = saida.getvalue().rstrip("\n")
        passos.append(p)

    def tracer(frame, evento, arg):
        if frame.f_code not in mapa:
            return None                              # outro arquivo/biblioteca: não grava
        frame.f_trace_opcodes = True
        if evento in ("opcode", "return"):
            if pendente:
                fotografar(frame)
            if evento == "opcode":
                ins = mapa[frame.f_code].get(frame.f_lasti)
                if ins is not None and ins.opname not in ("CACHE", "EXTENDED_ARG"):
                    if len(passos) >= max_passos:
                        raise _Teto()
                    linha = ins.positions.lineno if getattr(ins, "positions", None) and ins.positions.lineno else (ins.starts_line or 0)
                    if not linha and passos:
                        linha = passos[-1]["linha"]
                    pendente.append((ins, linha))
        return tracer

    g = {"__name__": "__main__", "__builtins__": builtins, "__file__": nome}
    erro, cortado = None, False
    antigo_out, antigo_in = sys.stdout, sys.stdin
    sys.stdout, sys.stdin = saida, io.StringIO("")
    sys.settrace(tracer)
    try:
        exec(co, g)
    except _Teto:
        cortado = True
    except BaseException as e:                       # inclui SystemExit: o programa terminou "por conta própria"
        erro = f"{type(e).__name__}: {e}"
    finally:
        sys.settrace(None)
        sys.stdout, sys.stdin = antigo_out, antigo_in
    if erro and passos:
        passos[-1]["oque"] = "O programa parou com um erro: " + erro
        passos[-1]["saida"] = (saida.getvalue() + "\n" + erro).strip()
    return {"arquivo": nome, "exemplo": False, "real": True, "pilha_real": False, "codigo": linhas,
            "objetos": objetos, "passos": passos, "cortado": cortado, "erro": erro, "max_passos": max_passos}


def camadas_estaticas(codigo):
    """Tokens, árvore (AST) e CD-8 de cada linha. Ficam fora do settrace: não dependem da execução."""
    from nucleo.analise.tokens import tokens_do_codigo
    from nucleo.analise.arvore import _rotulo, OMITIR
    r = {"tokens_por_linha": {}, "ast_por_linha": {}}
    try:
        for t in tokens_do_codigo(codigo):
            if t.tipo not in ("NEWLINE", "INDENT", "DEDENT", "ENDMARKER"):
                r["tokens_por_linha"].setdefault(str(t.linha), []).append([t.tipo, t.texto])
        arvore = ast.parse(codigo)
    except (SyntaxError, Exception):
        return r

    def esboco(no, nivel, saida):                 # árvore em texto indentado, com limite de tamanho
        if len(saida) >= 24:
            return
        saida.append("  " * nivel + _rotulo(no))
        for campo, valor in ast.iter_fields(no):
            for filho in (valor if isinstance(valor, list) else [valor]):
                if isinstance(filho, ast.AST) and not isinstance(filho, OMITIR) and not isinstance(filho, ast.stmt):
                    esboco(filho, nivel + 1, saida)

    for no in ast.walk(arvore):
        if isinstance(no, ast.stmt):
            linhas = []
            esboco(no, 0, linhas)
            r["ast_por_linha"].setdefault(str(no.lineno), linhas)

    from nucleo.cd8.compilador import NaoSuportado, compilar_com_linhas
    from nucleo.cd8.cpu import CPU
    from nucleo.cd8.montador import ErroDeMontagem, montar
    try:
        asm, origem = compilar_com_linhas(codigo)
        cpu = CPU(montar(asm)).rodar(2000)
        r["cd8"] = {"suportado": True, "asm": asm.splitlines(),
                    "passos": [dict(p, linha=origem[p["pc"] // 2] if p["pc"] // 2 < len(origem) else None)
                               for p in cpu.trace]}
    except (NaoSuportado, ErroDeMontagem, RuntimeError, ValueError) as e:
        r["cd8"] = {"suportado": False, "motivo": str(e)}
    return r


if __name__ == "__main__":
    raiz, nome = sys.argv[1], sys.argv[2]
    codigo = sys.stdin.read()
    resultado = rastrear(codigo, nome, raiz)
    resultado.update(camadas_estaticas(codigo))
    sys.__stdout__.write(json.dumps(resultado, ensure_ascii=False))
