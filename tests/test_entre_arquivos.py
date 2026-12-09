"""Chamadas que atravessam arquivos: `from loja.x import f; f()` vira aresta para "loja.x.f"."""
import unittest
from pathlib import Path

from nucleo.analise.entre_arquivos import chamadas_com_projeto
from nucleo.modelo import Aresta, CHAMA, DINAMICA, DESCONHECIDO

RAIZ = Path(__file__).resolve().parents[1] / "exemplos" / "projeto_loja"


def ler(rel):
    return (RAIZ / rel).read_text(encoding="utf-8")


class TestEntreArquivos(unittest.TestCase):
    def test_main_liga_funcoes_de_outros_modulos(self):
        nos, arestas = chamadas_com_projeto(RAIZ, "main.py", ler("main.py"))
        self.assertEqual(arestas, {
            Aresta(CHAMA, "rodar", "loja.pedidos.criar"),              # import de módulo + atributo
            Aresta(CHAMA, "rodar", "loja.servicos.pagamento.cobrar"),  # from ... import função
        })
        self.assertIn("loja.pedidos.criar", nos)

    def test_import_relativo(self):
        _, arestas = chamadas_com_projeto(RAIZ, "loja/pedidos.py", ler("loja/pedidos.py"))
        self.assertEqual(arestas, {
            Aresta(CHAMA, "criar", "loja.estoque.reservar"),
            Aresta(CHAMA, "criar", "loja.servicos.pagamento.cobrar"),
        })

    def test_nome_inexistente_no_destino_nao_e_inventado(self):
        codigo = "from loja import estoque\n\ndef f():\n    estoque.nao_existe()\n"
        _, arestas = chamadas_com_projeto(RAIZ, "novo.py", codigo)
        self.assertEqual(arestas, {Aresta(DINAMICA, "f", DESCONHECIDO, "estoque.nao_existe")})

    def test_buffer_nao_salvo_do_destino_vale(self):
        codigo = "from loja import estoque\n\ndef f():\n    estoque.nova()\n"
        buf = {"loja/estoque.py": "def nova():\n    pass\n"}
        _, arestas = chamadas_com_projeto(RAIZ, "novo.py", codigo, buf)
        self.assertEqual(arestas, {Aresta(CHAMA, "f", "loja.estoque.nova")})

    def test_import_pontuado_sem_as(self):
        codigo = "import loja.estoque\n\ndef f():\n    loja.estoque.reservar()\n    loja.estoque.sumiu()\n"
        _, arestas = chamadas_com_projeto(RAIZ, "novo.py", codigo)
        self.assertEqual(arestas, {Aresta(CHAMA, "f", "loja.estoque.reservar"),
                                   Aresta(DINAMICA, "f", DESCONHECIDO, "loja.estoque.sumiu")})

    def test_import_as_de_modulo(self):
        codigo = "import loja.estoque as e\n\ndef f():\n    e.reservar()\n"
        _, arestas = chamadas_com_projeto(RAIZ, "novo.py", codigo)
        self.assertEqual(arestas, {Aresta(CHAMA, "f", "loja.estoque.reservar")})


if __name__ == "__main__":
    unittest.main()
