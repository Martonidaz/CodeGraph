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
    assert "json" in pg.text_content("#externos")


def test_digitar_atualiza_chamadas_sem_salvar(pg):
    pg.click("[data-nivel=chamadas]")
    pg.wait_for_function("document.querySelector('#estado').textContent.includes('arestas')")
    pg.click("#codigo"); pg.keyboard.press("Control+End")
    pg.keyboard.type("\n\ndef extra():\n    rodar('x')\n")
    pg.wait_for_function("[...document.querySelectorAll('#grafo path.ar title')].some(t => t.textContent.startsWith('chama: extra → rodar'))")
    assert pg.is_visible("#sujo"), "deve marcar o arquivo como não salvo"


def test_erro_de_sintaxe_aparece_sem_travar(pg):
    pg.click("[data-nivel=chamadas]")
    pg.click("#codigo"); pg.keyboard.press("Control+End"); pg.keyboard.type("\ndef quebrado(:\n")
    pg.wait_for_function("document.querySelector('#erros').textContent.includes('linha')")


def test_clicar_no_modulo_abre_o_arquivo(pg):
    pg.wait_for_selector('#grafo .no[data-id="loja.estoque"]')
    pg.click('#grafo .no[data-id="loja.estoque"]')
    pg.wait_for_function("document.querySelector('#aberto').textContent === 'loja/estoque.py'")
    assert "def reservar" in pg.input_value("#codigo")


def test_salvar_grava_no_disco(pg, pasta):
    pg.click('#arquivos li[data-caminho="loja/estoque.py"]')
    pg.wait_for_function("document.querySelector('#aberto').textContent === 'loja/estoque.py'")
    pg.click("#codigo"); pg.keyboard.press("Control+End"); pg.keyboard.type("\n# salvo\n")
    pg.keyboard.press("Control+s")
    pg.wait_for_function("document.querySelector('#estado').textContent.startsWith('salvo')")
    assert "# salvo" in (pasta / "loja" / "estoque.py").read_text(encoding="utf-8")


def test_fluxo_com_funcao(pg):
    pg.click("[data-nivel=fluxo]"); pg.fill("#funcao", "rodar")
    pg.wait_for_function("[...document.querySelectorAll('#grafo .no title')].some(t => t.textContent.includes('pedidos.criar()'))")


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
            pg.goto(f"http://127.0.0.1:{srv.server_address[1]}/")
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
