"""Nível módulos: quem importa quem dentro de um projeto (pasta)."""
import unittest
from pathlib import Path

from nucleo.analise.modulos import modulos_do_projeto
from nucleo.modelo import Aresta, IMPORTA, DINAMICA

RAIZ = Path(__file__).resolve().parents[1] / "exemplos" / "projeto_loja"


class TestModulos(unittest.TestCase):
    def test_arestas_exatas(self):
        g = modulos_do_projeto(RAIZ)
        esperado = {
            Aresta(IMPORTA, "main", "loja.pedidos"),
            Aresta(IMPORTA, "main", "loja.servicos.pagamento"),
            Aresta(IMPORTA, "loja.pedidos", "loja.servicos.pagamento"),
            Aresta(IMPORTA, "loja.pedidos", "loja.estoque"),
            Aresta(IMPORTA, "loja.servicos.pagamento", "loja.estoque"),
            Aresta(DINAMICA, "main", "?", "importlib.import_module(nome_plugin)"),
        }
        self.assertEqual(g.arestas, esperado)

    def test_nos_e_externos(self):
        g = modulos_do_projeto(RAIZ)
        self.assertEqual(g.nos, {"main", "loja", "loja.pedidos", "loja.estoque",
                                 "loja.servicos", "loja.servicos.pagamento"})
        self.assertEqual(g.externos, {"main": {"importlib", "json"}})

    def test_arquivo_com_erro_de_sintaxe_nao_derruba_o_projeto(self):
        g = modulos_do_projeto(RAIZ, sobrescritos={"loja/estoque.py": "def x(:\n"})
        self.assertIn("loja/estoque.py", g.erros)
        self.assertIn(Aresta(IMPORTA, "main", "loja.pedidos"), g.arestas)

    def test_buffer_do_editor_sobrescreve_o_disco(self):
        g = modulos_do_projeto(RAIZ, sobrescritos={"loja/estoque.py": "import loja.pedidos\n"})
        self.assertIn(Aresta(IMPORTA, "loja.estoque", "loja.pedidos"), g.arestas)


if __name__ == "__main__":
    unittest.main()
