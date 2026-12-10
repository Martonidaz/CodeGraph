"""Testes automatizados de UI/UX do visualizador (visão Física).

Requisitos (só para estes testes; a ferramenta em si continua sem dependências):
    pip install playwright
    python -m playwright install chromium
Rode com:
    python tests/ui/test_visualizador.py
Variável opcional: CODEGRAPH_CHROMIUM=<caminho do executável do Chromium>.
Capturas de tela vão para tests/ui/capturas/.
"""
import os
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parents[2]
URL = (RAIZ / "web" / "index.html").as_uri()
CAPTURAS = Path(__file__).parent / "capturas"
TOTAL = 15   # passos do trace de exemplo


# ---------- utilidades ----------
def _luminancia(rgb):
    """Luminância relativa (WCAG 2.x): cada canal é linearizado e ponderado."""
    def canal(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (canal(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(c1, c2):
    """Razão de contraste WCAG: (L_clara + 0,05) / (L_escura + 0,05). Vai de 1 a 21."""
    l1, l2 = sorted((_luminancia(c1), _luminancia(c2)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def rgb(texto):
    return tuple(int(x) for x in re.findall(r"\d+", texto)[:3])


def passo(pagina):
    return pagina.evaluate("window.__codegraph.i")


# ---------- testes ----------
def test_carrega_sem_erros(pg, erros):
    assert pg.title() == "code_graph · visualizador"
    assert pg.get_attribute("#aba-fisica", "aria-selected") == "true"
    assert pg.is_visible("#aviso-exemplo"), "dados de exemplo devem ser sinalizados"
    assert erros == [], erros


def test_botoes_avancam_e_voltam(pg, erros):
    assert passo(pg) == 0
    pg.click("#proximo"); pg.click("#proximo")
    assert passo(pg) == 2
    assert "passo 3 de 15" in pg.text_content("#contador")
    pg.click("#anterior")
    assert passo(pg) == 1
    pg.click("#fim"); assert passo(pg) == TOTAL - 1
    pg.click("#inicio"); assert passo(pg) == 0


def test_teclado(pg, erros):
    pg.keyboard.press("ArrowRight"); pg.keyboard.press("ArrowRight")
    assert passo(pg) == 2
    pg.keyboard.press("ArrowLeft"); assert passo(pg) == 1
    pg.keyboard.press("End"); assert passo(pg) == TOTAL - 1
    pg.keyboard.press("Home"); assert passo(pg) == 0


def test_granularidade_por_linha(pg, erros):
    pg.click('[data-gran="linha"]')
    assert pg.get_attribute('[data-gran="linha"]', "aria-checked") == "true"
    assert "linha" in pg.inner_text("#proximo")
    linhas = []
    for _ in range(4):
        linhas.append(pg.inner_text("#codigo li.atual"))
        pg.click("#proximo")
    assert linhas == ["a = [1, 2]", "b = a", "b.append(3)", "print(a)"], linhas
    pg.click("#anterior")
    assert pg.inner_text("#codigo li.atual") == "b.append(3)"
    assert pg.inner_text("#bytecode li.atual") == "LOAD_NAME b", "volta ao início da linha anterior"


def test_agulha_como_video(pg, erros):
    pg.fill("#agulha", str(TOTAL - 2))   # arrastar a agulha
    assert passo(pg) == TOTAL - 2
    assert pg.inner_text("#saida") == "[1, 2, 3]"
    pg.fill("#agulha", "3")
    assert pg.inner_text("#saida") == ""


def test_ponteiros_mesmo_endereco(pg, erros):
    pg.fill("#agulha", "5")              # depois de STORE_NAME b
    a = pg.get_attribute('[data-var="a"]', "data-addr")
    b = pg.get_attribute('[data-var="b"]', "data-addr")
    assert a == b, "a e b devem apontar para o mesmo objeto"
    assert pg.locator(f'path.seta[data-para="{a}"]').count() == 2
    assert "mesmo endereço que a" in pg.inner_text('[data-ponteiro="b"]')


def test_append_cria_slot_novo(pg, erros):
    pg.fill("#agulha", "8")
    assert pg.locator("[data-slot]").count() == 2
    pg.keyboard.press("ArrowRight")      # CALL 1 (append)
    assert pg.locator("[data-slot]").count() == 3
    assert "novo" in pg.text_content('[data-slot="2"]')


def test_ocultar_e_mostrar_niveis(pg, erros):
    pg.uncheck('[data-nivel="bytecode"]')
    assert not pg.is_visible("#bytecode")
    assert not pg.is_visible('.trilho[data-faixa="bytecode"]')
    pg.uncheck('[data-nivel="memoria"]')
    assert pg.locator("[data-var]").count() == 0 and pg.locator("[data-obj]").count() == 0
    pg.check('[data-nivel="bytecode"]'); pg.check('[data-nivel="memoria"]')
    assert pg.is_visible("#bytecode")


def test_tocar_e_pausar(pg, erros):
    pg.click('[data-vel="4"]')
    pg.click("#tocar")
    assert pg.get_attribute("#tocar", "aria-pressed") == "true"
    pg.wait_for_function("window.__codegraph.i >= 3", timeout=3000)
    pg.keyboard.press(" ")
    parado = passo(pg)
    pg.wait_for_timeout(700)
    assert passo(pg) == parado, "pausa deve parar a reprodução"


def test_clicar_no_codigo_e_na_faixa(pg, erros):
    pg.click("#codigo li:nth-child(3)")
    assert pg.inner_text("#bytecode li.atual") == "LOAD_NAME b"
    pg.locator('.trilho[data-faixa="codigo"] .bloco').nth(3).click()
    assert pg.inner_text("#codigo li.atual") == "print(a)"


def test_alternar_visao(pg, erros):
    pg.click("#aba-fluxograma")
    assert pg.is_visible("#visao-fluxograma") and not pg.is_visible("#visao-fisica")
    assert not pg.is_visible("#tempo")
    pg.click("#aba-fisica")
    assert pg.is_visible("#visao-fisica")


def test_acessibilidade_nomes(pg, erros):
    sem_nome = pg.evaluate("""() => [...document.querySelectorAll('button,input')]
        .filter(e => !(e.getAttribute('aria-label') || e.textContent.trim() || e.labels?.length))
        .map(e => e.outerHTML)""")
    assert sem_nome == [], sem_nome


def test_contraste_wcag(pg, erros):
    """Texto principal e secundário com contraste mínimo AA (4,5:1), nos dois temas."""
    for tema in ("escuro", "claro"):
        if tema == "claro":
            pg.click("#tema")
        fundo = rgb(pg.evaluate("getComputedStyle(document.querySelector('.painel')).backgroundColor"))
        for seletor in ("#oque", ".painel h2", ".nota"):
            cor = rgb(pg.evaluate(f"getComputedStyle(document.querySelector('{seletor}')).color"))
            r = contraste(cor, fundo)
            assert r >= 4.5, f"{tema}: {seletor} contraste {r:.2f} < 4.5"


def test_movimento_reduzido(pg, erros):
    pg.emulate_media(reduced_motion="reduce")
    dur = pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--dur').trim()")
    assert dur == "0ms", dur


def test_sem_rolagem_horizontal_em_1280(pg, erros):
    pg.set_viewport_size({"width": 1280, "height": 720})
    largura = pg.evaluate("document.documentElement.scrollWidth")
    assert largura <= 1280, largura


def test_ajuda_de_atalhos(pg, erros):
    pg.keyboard.press("?")
    assert pg.is_visible("#painel-ajuda")
    assert pg.get_attribute("#ajuda", "aria-expanded") == "true"


def test_foco_visivel_com_tab(pg, erros):
    """Navegando só com Tab, todo controle focado precisa mostrar um contorno."""
    sem_contorno = []
    for _ in range(25):
        pg.keyboard.press("Tab")
        info = pg.evaluate("""() => { const e = document.activeElement;
            if (!e || e === document.body) return null;
            const s = getComputedStyle(e);
            return [e.id || e.tagName, s.outlineStyle, parseFloat(s.outlineWidth)]; }""")
        if info and (info[1] == "none" or info[2] < 1):
            sem_contorno.append(info[0])
    assert sem_contorno == [], sem_contorno


def test_paineis_visiveis_em_varias_telas(pg, erros):
    """Hierarquia, viewport, inspetor e timeline cabem sem rolagem de 1280 a 1920 px."""
    for w, h in ((1280, 720), (1440, 900), (1920, 1080)):
        pg.set_viewport_size({"width": w, "height": h})
        assert pg.evaluate("document.documentElement.scrollWidth") <= w, w
        for sel in ("#tocar", "#proximo", "#agulha", "#oque"):
            caixa = pg.locator(sel).bounding_box()
            assert caixa and caixa["x"] >= 0 and caixa["x"] + caixa["width"] <= w, f"{sel} fora em {w}"


def visivel(pg, nivel):
    return pg.evaluate(f"!window.__codegraph.ocultos.has('{nivel}')")


def test_modo_enxuto_padrao(pg, erros):
    assert pg.get_attribute('#modos [data-modo="enxuto"]', "aria-checked") == "true"
    assert visivel(pg, "memoria") and visivel(pg, "saida") and not visivel(pg, "bytecode")
    assert pg.is_visible("#niveis"), "no enxuto a pessoa ainda liga o que quiser"


def test_modo_elevador_uma_camada_por_vez(pg, erros):
    pg.click('#modos [data-modo="elevador"]')
    assert [visivel(pg, n) for n in ("codigo", "bytecode", "memoria")] == [True, False, False]
    pg.click('#elevador [data-camada="bytecode"]')
    assert [visivel(pg, n) for n in ("codigo", "bytecode", "memoria")] == [False, True, False]
    pg.keyboard.press("ArrowDown")
    assert visivel(pg, "pilha") and not visivel(pg, "bytecode")
    assert pg.is_hidden("#codigo")


def test_modo_progressivo_revela_uma_por_vez(pg, erros):
    pg.click('#modos [data-modo="progressivo"]')
    assert visivel(pg, "codigo") and not visivel(pg, "tokens") and not visivel(pg, "memoria")
    pg.click("#prog-mais")
    assert visivel(pg, "tokens") and not visivel(pg, "ast")
    for _ in range(4):                                  # ast, bytecode, pilha, memória
        pg.click("#prog-mais")
    assert visivel(pg, "memoria") and not visivel(pg, "cd8")
    pg.click("#prog-mais")
    assert visivel(pg, "cd8") and not visivel(pg, "portas")
    pg.click("#prog-mais")
    assert visivel(pg, "portas") and pg.is_disabled("#prog-mais")
    pg.click("#prog-menos")
    assert not visivel(pg, "portas")


def test_modo_mergulho_desce_na_linha(pg, erros):
    pg.click('#modos [data-modo="mergulho"]')
    pg.click("#codigo li:nth-child(3)")                 # b.append(3)
    assert pg.is_visible("#mergulho") and "b.append(3)" in pg.text_content("#mergulho .trilha")
    pg.click("#mergulho li:first-child")
    assert "Como" in pg.text_content("#mergulho")
    pg.click("#mergulho .botao")                        # ver na memória
    assert pg.is_hidden("#mergulho") and visivel(pg, "memoria")
    assert erros == [], erros



def test_enxuto_inspetor_recolhido_e_player_discreto(pg, erros):
    pg.evaluate("localStorage.removeItem('cg.fisica.ui')"); pg.reload()
    assert pg.is_hidden("#corpo-inspetor") and pg.is_hidden("#faixas")
    pg.click("#tocar"); pg.click("#tocar")
    pg.fill("#agulha-mini", "4")
    assert passo(pg) == 4
    pg.click("#detalhes-player"); assert pg.is_visible("#faixas")
    pg.click("#dobra-inspetor"); assert pg.is_visible("#oque")


# ---------- executor simples (sem pytest) ----------
def main():
    exe = os.environ.get("CODEGRAPH_CHROMIUM")
    testes = [(n, f) for n, f in globals().items() if n.startswith("test_")]
    CAPTURAS.mkdir(exist_ok=True)
    falhas = 0
    with sync_playwright() as p:
        nav = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        for nome, fn in testes:
            pg = nav.new_page(viewport={"width": 1600, "height": 900})
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            pg.on("console", lambda m: m.type == "error" and erros.append(m.text))
            pg.goto(URL); pg.evaluate("localStorage.clear(); localStorage.setItem('cg.fisica.ui', JSON.stringify({inspetor: true, detalhes: true}))"); pg.reload()
            try:
                fn(pg, erros)
                print(f"  ok   {nome}")
            except Exception as e:
                falhas += 1
                print(f"  FALHA {nome}: {e}")
                pg.screenshot(path=str(CAPTURAS / f"{nome}.png"))
            pg.close()
        pg = nav.new_page(viewport={"width": 1600, "height": 900})
        pg.goto(URL); pg.evaluate("localStorage.setItem('cg.fisica.ui', JSON.stringify({inspetor: true, detalhes: true}))"); pg.reload(); pg.fill("#agulha", "9")
        pg.screenshot(path=str(CAPTURAS / "visao_fisica.png"))
        nav.close()
    print(f"{len(testes) - falhas}/{len(testes)} testes de UI passaram.")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
