"""Interface de linha de comando."""
import argparse
from pathlib import Path

from nucleo.analise.chamadas import grafo_do_arquivo
from nucleo.analise.fluxo import fluxo_do_arquivo
from nucleo.saida.mermaid import chamadas_para_mermaid, fluxo_para_mermaid, em_markdown


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="codegraph",
                                description="Gera diagramas Mermaid a partir de código Python.")
    p.add_argument("alvo", help="arquivo .py (pasta: em breve)")
    p.add_argument("--nivel", choices=["modulos", "chamadas", "fluxo"], default="chamadas")
    p.add_argument("--funcao", help="nível fluxo: 'nome' ou 'Classe.metodo' (padrão: o módulo)")
    p.add_argument("-o", "--saida", help="arquivo .md de saída (padrão: <alvo>.<nivel>.md)")
    args = p.parse_args(argv)

    alvo = Path(args.alvo)
    if args.nivel == "modulos":
        p.error("nível 'modulos' ainda não implementado (passo 4)")
    if not alvo.is_file():
        p.error("por enquanto só um arquivo .py")

    if args.nivel == "chamadas":
        nos, arestas = grafo_do_arquivo(str(alvo))
        titulo, mermaid = f"{alvo.name}: chamadas", chamadas_para_mermaid(arestas, nos)
        sufixo = "chamadas"
    else:
        try:
            grafo = fluxo_do_arquivo(str(alvo), args.funcao)
        except ValueError as e:
            p.error(str(e))
        quem = args.funcao or "<modulo>"
        titulo, mermaid = f"{alvo.name}: fluxo de {quem}", fluxo_para_mermaid(grafo)
        sufixo = f"fluxo.{args.funcao}" if args.funcao else "fluxo"

    saida = Path(args.saida) if args.saida else alvo.with_suffix(f".{sufixo}.md")
    saida.write_text(em_markdown(titulo, mermaid), encoding="utf-8")
    print(f"Diagrama salvo em {saida}")
    return 0
