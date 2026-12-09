"""Interface de linha de comando."""
import argparse
import sys
from pathlib import Path

from nucleo.analise.arvore import arvore_do_codigo
from nucleo.analise.bytecode import bytecode_do_codigo
from nucleo.analise.chamadas import grafo_do_arquivo
from nucleo.analise.fluxo import fluxo_do_arquivo
from nucleo.analise.tokens import tokens_do_codigo
from nucleo.saida.mermaid import (arvore_para_mermaid,  chamadas_para_mermaid, fluxo_para_mermaid)
from nucleo.saida.tabelas import bytecode_para_tabela, tokens_para_tabela

NIVEIS = ["modulos", "chamadas", "fluxo", "tokens", "ast", "bytecode"]


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "abrir":            # modo IDE: codegraph abrir [pasta]
        from nucleo.app.servidor import abrir
        a = argparse.ArgumentParser(prog="codegraph abrir", description="Abre a pasta no editor com visões ao vivo.")
        a.add_argument("pasta", nargs="?", default=".")
        a.add_argument("--porta", type=int, default=8765)
        a.add_argument("--sem-navegador", action="store_true")
        a.add_argument("--navegador", action="store_true", help="usar o navegador mesmo com pywebview instalado")
        x = a.parse_args(argv[1:])
        abrir(x.pasta, x.porta, not x.sem_navegador, janela=not (x.navegador or x.sem_navegador))
        return 0
    p = argparse.ArgumentParser(prog="codegraph",
                                description="Gera diagramas a partir de código Python.")
    p.add_argument("alvo", help="arquivo .py")
    p.add_argument("--nivel", choices=NIVEIS, default="chamadas")
    p.add_argument("--funcao", help="nível fluxo: 'nome' ou 'Classe.metodo' (padrão: o módulo)")
    p.add_argument("-o", "--saida", help="arquivo .md de saída (padrão: <alvo>.<nivel>.md)")
    args = p.parse_args(argv)

    alvo = Path(args.alvo)
    if args.nivel == "modulos":
        p.error("nível 'modulos' ainda não implementado")
    if not alvo.is_file():
        p.error("por enquanto só um arquivo .py")
    codigo = alvo.read_text(encoding="utf-8")
    sufixo = args.nivel

    if args.nivel == "chamadas":
        nos, arestas = grafo_do_arquivo(str(alvo))
        corpo = f"```mermaid\n{chamadas_para_mermaid(arestas, nos)}\n```"
        titulo = "chamadas"
    elif args.nivel == "fluxo":
        try:
            grafo = fluxo_do_arquivo(str(alvo), args.funcao)
        except ValueError as e:
            p.error(str(e))
        corpo = f"```mermaid\n{fluxo_para_mermaid(grafo)}\n```"
        titulo = f"fluxo de {args.funcao or '<modulo>'}"
        if args.funcao:
            sufixo = f"fluxo.{args.funcao}"
    elif args.nivel == "tokens":
        corpo, titulo = tokens_para_tabela(tokens_do_codigo(codigo)), "tokens (real: módulo tokenize)"
    elif args.nivel == "ast":
        corpo = f"```mermaid\n{arvore_para_mermaid(arvore_do_codigo(codigo))}\n```"
        titulo = "árvore sintática (real: módulo ast)"
    else:
        versao = ".".join(map(str, sys.version_info[:3]))
        corpo = (f"> Bytecode real do CPython {versao}. Ele muda entre versões do Python.\n\n"
                 + bytecode_para_tabela(bytecode_do_codigo(codigo), codigo.splitlines()))
        titulo = "bytecode (real: módulo dis)"

    saida = Path(args.saida) if args.saida else alvo.with_suffix(f".{sufixo}.md")
    saida.write_text(f"# {alvo.name}: {titulo}\n\n{corpo}\n", encoding="utf-8")
    print(f"Diagrama salvo em {saida}")
    return 0
