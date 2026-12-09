"""Interface de linha de comando."""
import argparse
from pathlib import Path

from nucleo.analise.chamadas import analisar_arquivo
from nucleo.saida.mermaid import chamadas_para_mermaid, em_markdown


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="codegraph",
                                description="Gera diagramas Mermaid a partir de código Python.")
    p.add_argument("alvo", help="arquivo .py (pasta: em breve)")
    p.add_argument("--nivel", choices=["modulos", "chamadas", "fluxo"], default="chamadas")
    p.add_argument("--funcao", help="função para o nível fluxo")
    p.add_argument("-o", "--saida", help="arquivo .md de saída (padrão: <alvo>.<nivel>.md)")
    args = p.parse_args(argv)

    alvo = Path(args.alvo)
    if args.nivel != "chamadas":
        p.error(f"nível '{args.nivel}' ainda não implementado")
    if not alvo.is_file():
        p.error("por enquanto só um arquivo .py")

    texto = em_markdown(f"{alvo.name}: chamadas", chamadas_para_mermaid(analisar_arquivo(str(alvo))))
    saida = Path(args.saida) if args.saida else alvo.with_suffix(f".{args.nivel}.md")
    saida.write_text(texto, encoding="utf-8")
    print(f"Diagrama salvo em {saida}")
    return 0
