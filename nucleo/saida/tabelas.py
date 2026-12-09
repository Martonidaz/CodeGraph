"""Saídas em tabela Markdown (para níveis que são listas, não grafos)."""


def _cel(texto) -> str:
    """Escapa o que quebraria uma célula de tabela Markdown."""
    return "`" + str(texto).replace("|", "\\|").replace("\n", "\\n").replace("`", "'") + "`" if texto != "" else ""


def tokens_para_tabela(tokens) -> str:
    linhas = ["| # | Linha:coluna | Tipo | Texto |", "|---|---|---|---|"]
    for n, t in enumerate(tokens, start=1):
        linhas.append(f"| {n} | {t.linha}:{t.coluna} | {t.tipo} | {_cel(t.texto)} |")
    return "\n".join(linhas)


def bytecode_para_tabela(instrucoes, linhas_fonte: list[str]) -> str:
    """Uma seção por objeto de código; cada linha do fonte antes das suas instruções."""
    partes, codigo_atual, linha_atual = [], None, None
    for i in instrucoes:
        if i.codigo != codigo_atual:
            codigo_atual, linha_atual = i.codigo, None
            partes += ["", f"### Código de `{i.codigo}`", "",
                       "| Linha | Offset | Instrução | Argumento |", "|---|---|---|---|"]
        if i.linha != linha_atual and i.linha:
            linha_atual = i.linha
            fonte = linhas_fonte[i.linha - 1].strip() if i.linha <= len(linhas_fonte) else ""
            partes.append(f"| **{i.linha}** | | **{_cel(fonte)}** | |")
        partes.append(f"| | {i.offset} | {i.opname} | {_cel(i.argrepr)} |")
    return "\n".join(partes).lstrip()
