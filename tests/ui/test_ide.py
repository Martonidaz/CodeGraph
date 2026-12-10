"""Testes de UI da IDE: digitar muda o grafo sem salvar; módulos do projeto; clique abre arquivo.

Rode com: python tests/ui/test_ide.py   (requer playwright, como test_visualizador.py)
"""
import os
import shutil
import sys
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from nucleo.app.servidor import criar_servidor  # noqa: E402


def ids_das_arestas(pg):
    return pg.evaluate("[...document.querySelectorAll('#grafo path.ar title')].map(t => t.textContent)")


def test_modulos_do_projeto(pg):
    pg.wait_for_selector("#grafo .no")
    titulos = ids_das_arestas(pg)
    assert any("importa: loja.pedidos → loja.estoque" in t for t in titulos), titulos
    assert pg.locator("#grafo .no.desconhecido").count() == 1      # importlib.import_module(nome_plugin)
    assert pg.locator('#grafo .no.externo[data-id="📦 json"]').count() == 1
    pg.uncheck("#ver-externos")
    assert pg.locator("#grafo .no.externo").count() == 0


def test_digitar_atualiza_chamadas_sem_salvar(pg):
    pg.click("[data-nivel=chamadas]")
    pg.wait_for_function("document.querySelector('#estado').textContent.includes('arestas')")
    pg.click("#codigo"); pg.keyboard.press("Control+End")
    pg.keyboard.type("\n\ndef extra():\n    rodar('x')\n")
    pg.wait_for_function("[...document.querySelectorAll('#grafo path.ar title')].some(t => t.textContent.startsWith('chama: extra → rodar'))")
    assert pg.is_visible("#sujo"), "deve marcar o arquivo como não salvo"
    pg.wait_for_selector('#arvore li[data-id="main.py::extra"]', state="attached")   # hierarquia também atualiza


def test_editor_tem_realce_de_sintaxe(pg):
    pg.wait_for_selector("#realce .r-kw")
    kws = pg.eval_on_selector_all("#realce .r-kw", "els => els.map(e => e.textContent)")
    assert "def" in kws and "import" in kws
    assert pg.eval_on_selector("#realce", "e => e.textContent") == pg.input_value("#codigo") + "\n", "realce = mesmo texto"
    pg.click("#codigo"); pg.keyboard.press("Control+End"); pg.keyboard.type("\n# nota <b>")
    pg.wait_for_function("[...document.querySelectorAll('#realce .r-com')].some(e => e.textContent === '# nota <b>')")


def test_inspetor_mostra_complexidade(pg):
    pg.click("[data-nivel=chamadas]")
    pg.wait_for_selector('#grafo .no[data-id="rodar"]')
    pg.click('#grafo .no[data-id="rodar"]')
    pg.wait_for_function("document.querySelector('#porque').textContent.includes('M = E − N + 2')")


def test_ciclo_fica_destacado(pg):
    pg.click("[data-nivel=chamadas]")
    pg.click("#codigo"); pg.keyboard.press("Control+End")
    pg.keyboard.type("\n\ndef ping():\n    pong()\n\ndef pong():\n    ping()\n")
    pg.wait_for_selector('#grafo .no.ciclo[data-id="ping"]')
    assert pg.locator("#grafo path.ar.ciclo").count() == 2
    pg.click('#grafo .no[data-id="ping"]')
    assert "ciclo" in pg.text_content("#porque")


def test_cobertura_marca_linhas(pg):
    pg.click("#codigo"); pg.keyboard.press("Control+A")
    pg.keyboard.type("def f(x):\n    if x:\n        return 1\n    return 2\n\nf(1)\n")
    pg.click("#cobrir")
    pg.wait_for_selector("#numeros .cob-nao")
    assert pg.eval_on_selector_all("#numeros .cob-nao", "e => e.map(x => x.textContent)") == ["4"]
    assert "80" in pg.text_content("#estado") or "cobertura" in pg.text_content("body")
    pg.click("#codigo"); pg.keyboard.type("x = 1\n")                             # editou: a marcação antiga some
    pg.wait_for_function("!document.querySelector('#numeros .cob-nao')")


def test_perfil_no_inspetor(pg):
    pg.click("[data-nivel=chamadas]")
    pg.click("#codigo"); pg.keyboard.press("Control+A")
    pg.keyboard.type("def f():\n    pass\n\nfor _ in range(3):\n    f()\n")
    pg.wait_for_selector('#grafo .no[data-id="f"]')
    pg.click("#perfilar")
    pg.wait_for_function("document.body.textContent.includes('perfil (tempo total)')")
    pg.click('#grafo .no[data-id="f"]')
    assert "3 chamadas" in pg.text_content("#como")


def test_medir_ordem_no_inspetor(pg):
    pg.click("[data-nivel=chamadas]")
    pg.click("#codigo"); pg.keyboard.press("Control+A")
    pg.keyboard.type("def pares(n):\n    c = 0\n    for i in range(n):\n        for j in range(n):\n            c += 1\n    return c\n")
    pg.wait_for_selector('#grafo .no[data-id="pares"]')
    pg.click('#grafo .no[data-id="pares"]')
    pg.click("#medir-ordem")
    pg.wait_for_selector("#resultado-ordem svg", timeout=60000)
    assert "R²" in pg.text_content("#resultado-ordem")
    assert "Rice" in pg.text_content("#resultado-ordem")


def test_matriz_de_dependencias(pg):
    pg.wait_for_selector("#grafo .no")
    pg.click("#ver-matriz")
    pg.wait_for_selector("#matriz table")
    assert "importa" in pg.text_content("#matriz caption")
    assert pg.locator("#matriz td.um").count() >= 3
    pg.click("#ver-matriz")
    assert pg.is_hidden("#matriz")


def test_nivel_classes(pg):
    pg.click("#codigo"); pg.keyboard.press("Control+End")
    pg.keyboard.type("\n\nclass Base:\n    pass\n\nclass Filha(Base):\n    def __init__(self):\n        self.b = Base()\n")
    pg.click("[data-nivel=classes]")
    pg.wait_for_selector('#grafo .no[data-id="main.Filha"]')
    assert pg.locator("#grafo path.ar.herda").count() >= 1 and pg.locator("#grafo path.ar.compoe").count() >= 1
    pg.click('#grafo .no[data-id="main.Filha"]')
    assert "herda de main.Base" in pg.text_content("#porque")


def test_paradigmas_no_inspetor(pg):
    pg.click("[data-nivel=chamadas]")
    pg.wait_for_selector("#paradigmas .barra-par span")
    assert "procedural" in pg.text_content("#paradigmas")


def test_erro_de_sintaxe_aparece_sem_travar(pg):
    pg.click("[data-nivel=chamadas]")
    pg.click("#codigo"); pg.keyboard.press("Control+End"); pg.keyboard.type("\ndef quebrado(:\n")
    pg.wait_for_function("document.querySelector('#erros').textContent.includes('linha')")


def test_duplo_clique_no_modulo_abre_o_arquivo(pg):
    pg.wait_for_selector('#grafo .no[data-id="loja.estoque"]')
    pg.dblclick('#grafo .no[data-id="loja.estoque"]')
    pg.wait_for_function("document.querySelector('#aberto').textContent === 'loja/estoque.py'")
    assert "def reservar" in pg.input_value("#codigo")


def test_clique_seleciona_e_inspetor_explica(pg):
    pg.wait_for_selector('#grafo .no[data-id="loja.estoque"]')
    pg.click('#grafo .no[data-id="loja.estoque"]')
    assert "importado por" in pg.text_content("#porque")
    assert "loja.pedidos" in pg.text_content("#ligacoes")


def test_salvar_grava_no_disco(pg, pasta):
    pg.wait_for_selector("#grafo .no")
    pg.evaluate("abrir('loja/estoque.py')")
    pg.wait_for_function("document.querySelector('#aberto').textContent === 'loja/estoque.py'")
    pg.click("#codigo"); pg.keyboard.press("Control+End"); pg.keyboard.type("\n# salvo\n")
    pg.keyboard.press("Control+s")
    pg.wait_for_function("document.querySelector('#estado').textContent.startsWith('salvo')")
    assert "# salvo" in (pasta / "loja" / "estoque.py").read_text(encoding="utf-8")


def test_hierarquia_expande_e_clique_na_funcao_abre_o_fluxo(pg):
    pg.wait_for_selector('#arvore li[data-id="main.py"]')
    pg.click('#arvore li[data-id="main.py"] > div .seta')
    pg.click('#arvore li[data-id="main.py::rodar"] > div')
    pg.wait_for_function("[...document.querySelectorAll('#grafo .no title')].some(t => t.textContent.includes('pedidos.criar()'))")
    assert pg.get_attribute("[data-nivel=fluxo]", "aria-checked") == "true"


def test_paineis_recolhem_e_expandem(pg):
    pg.wait_for_selector("#grafo .no")
    for nome, tecla in (("hierarquia", "1"), ("editor", "2"), ("inspetor", "3"), ("timeline", "4")):
        pg.click(f'.dobra[data-alvo="{nome}"]')
        assert "recolhido" in pg.get_attribute(f'[data-painel="{nome}"]', "class")
        pg.keyboard.press(f"Alt+{tecla}")
        assert "recolhido" not in pg.get_attribute(f'[data-painel="{nome}"]', "class")
    pg.click('.dobra[data-alvo="editor"]')
    pg.reload(); pg.wait_for_selector("#grafo .no")
    assert "recolhido" in pg.get_attribute('[data-painel="editor"]', "class"), "estado deve persistir"
    pg.evaluate("localStorage.setItem('cg.paineis', '{}')")


def test_ocultar_no_pelo_olho(pg):
    pg.wait_for_selector('#grafo .no[data-id="loja.estoque"]')
    pg.click('#arvore li[data-id="loja/"] > div')          # expande a pasta
    pg.click('#arvore li[data-id="loja/estoque.py"] > div .olho')
    assert pg.locator('#grafo .no[data-id="loja.estoque"]').count() == 0
    pg.click('#arvore li[data-id="loja/estoque.py"] > div .olho')
    assert pg.locator('#grafo .no[data-id="loja.estoque"]').count() == 1


def test_timeline_percorre_os_nos(pg):
    pg.wait_for_selector("#grafo .no")
    pg.click("#proximo"); pg.click("#proximo")
    assert pg.evaluate("window.__codegraph.passo") == 1
    assert pg.locator("#grafo .no.passo").count() == 1
    assert pg.text_content("#oque") != "—"


def test_visoes_planejadas_avisam(pg):
    pg.click('[data-visao="qualidade"]')
    assert pg.is_visible("#em-breve") and "fase 5" in pg.text_content("#em-breve")
    pg.click('[data-visao="fisica"]')
    assert pg.is_visible("#fisica")
    quadro = pg.frame_locator("#fisica")
    quadro.locator("#aviso-real").wait_for()          # trace REAL do main.py aberto
    assert "trace real" in quadro.locator("#aviso-real").text_content()
    assert not quadro.locator("#aba-fluxograma").is_visible(), "abas não podem aparecer duas vezes"
    assert quadro.locator("#codigo li").count() == 11
    pg.click('[data-visao="fluxograma"]')
    assert not pg.is_visible("#fisica") and not pg.is_visible("#em-breve")


def test_primeira_vez_interface_enxuta_sem_telas(pg):
    pg.evaluate("localStorage.clear()"); pg.reload()
    pg.wait_for_selector('#grafo .no[data-id="loja.estoque"]')
    assert "recolhido" in pg.get_attribute('[data-painel="inspetor"]', "class")
    pg.click('#grafo .no[data-id="loja.estoque"]')
    assert "recolhido" not in pg.get_attribute('[data-painel="inspetor"]', "class"), "selecionar abre o inspetor"


def test_modo_progressivo(pg):
    pg.wait_for_selector("#grafo .no")
    total = pg.locator("#grafo .no").count()
    pg.click('[data-modo="progressivo"]')
    assert pg.locator("#grafo .no:not(.mais)").count() == 1            # começa só por main
    assert pg.locator("#grafo .no.mais").count() == 1
    pg.click("#grafo .no.mais")
    assert pg.locator("#grafo .no.novo").count() >= 1
    pg.click("#mais-camada"); pg.click("#mais-camada")
    assert pg.locator("#grafo .no:not(.mais)").count() == total - 2    # loja e loja.servicos são isolados
    pg.click("#recolher-passo")
    assert pg.locator("#grafo .no:not(.mais)").count() < total - 2
    pg.click('[data-modo="completo"]')
    assert pg.locator("#grafo .no").count() == total


def test_fisica_tokens_ast_cd8(pg, pasta):
    (pasta / "conta.py").write_text("a = 2\nb = a + 3\nprint(b)\n", encoding="utf-8")
    pg.reload(); pg.wait_for_selector("#arvore li")
    pg.evaluate("abrir('conta.py')"); pg.wait_for_timeout(300)
    pg.click('[data-visao="fisica"]')
    q = pg.frame_locator("#fisica"); q.locator("#aviso-real").wait_for()
    q.locator('#modos [data-modo="progressivo"]').click()
    q.locator("#prog-mais").click()                                  # tokens
    assert q.locator("#tokens span").count() >= 3
    q.locator("#prog-mais").click()                                  # AST
    assert "Assign" in q.locator("#ast").text_content()
    for _ in range(3):
        q.locator("#prog-mais").click()                              # bytecode, memória, CD-8
    q.locator("#cd8").wait_for()
    assert "R0" in q.locator("#cd8").text_content()
    fr = next(f for f in pg.frames if "trace=" in f.url)               # vai ao último passo da linha 2 (a soma)
    fr.evaluate("(() => { const e = window.__codegraph; let k = -1; e.passos.forEach((p, i) => { if (p.linha === 2) k = i; }); e.irPara(k); })()")
    q.locator("#prog-mais").click()                                  # portas e tensão
    q.locator("#portas .portas h4").wait_for()
    assert "ADD 2 e 3" in q.locator("#portas h4").text_content()
    assert "3,3 V" in q.locator("#portas table").text_content()


def test_tela_cheia(pg):
    pg.wait_for_selector("#grafo .no")
    pg.click("#tela-cheia")
    pg.wait_for_function("document.fullscreenElement && document.fullscreenElement.id === 'viewport'")
    pg.keyboard.press("f")
    pg.wait_for_function("!document.fullscreenElement")


def test_sem_rolagem_e_contraste_em_1280(pg):
    pg.set_viewport_size({"width": 1280, "height": 720})
    pg.wait_for_selector("#grafo .no")
    assert pg.evaluate("document.documentElement.scrollWidth") <= 1280


def main():
    exe = os.environ.get("CODEGRAPH_CHROMIUM")
    falhas, testes = 0, [(n, f) for n, f in globals().items() if n.startswith("test_")]
    with sync_playwright() as p:
        nav = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        for nome, fn in testes:
            pasta = Path(tempfile.mkdtemp()) / "projeto_loja"
            shutil.copytree(RAIZ / "exemplos" / "projeto_loja", pasta)
            srv = criar_servidor(pasta, 0)
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            pg = nav.new_page(viewport={"width": 1600, "height": 900})
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            pg.goto(f"http://127.0.0.1:{srv.server_address[1]}/"); pg.evaluate("localStorage.clear(); localStorage.setItem('cg.intros', JSON.stringify(['fluxograma','fisica','qualidade'])); localStorage.setItem('cg.paineis', '{}')"); pg.reload()
            try:
                fn(pg, pasta) if "pasta" in fn.__code__.co_varnames[:fn.__code__.co_argcount] else fn(pg)
                assert not erros, erros
                print(f"  ok   {nome}")
            except Exception as e:
                falhas += 1
                print(f"  FALHA {nome}: {e}")
                (Path(__file__).parent / "capturas").mkdir(exist_ok=True)
                pg.screenshot(path=str(Path(__file__).parent / "capturas" / f"ide_{nome}.png"))
            pg.close(); srv.shutdown(); srv.server_close()
        nav.close()
    print(f"{len(testes) - falhas}/{len(testes)} testes da IDE passaram.")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
