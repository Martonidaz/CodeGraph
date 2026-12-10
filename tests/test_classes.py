"""UML de classes: conjuntos exatos de arestas herda/compoe."""
import tempfile
import unittest
from pathlib import Path

from nucleo.analise.classes import classes_do_projeto


class TestClasses(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        r = Path(self.tmp.name)
        (r / "base.py").write_text("class Animal:\n    def falar(self):\n        pass\n")
        (r / "zoo.py").write_text(
            "from base import Animal\n\n"
            "class Coleira:\n    pass\n\n"
            "class Cachorro(Animal):\n    patas = 4\n    def __init__(self):\n"
            "        self.coleira = Coleira()\n        self.nome = 'rex'\n    def latir(self):\n        pass\n\n"
            "class Erro(Exception):\n    pass\n")
        self.raiz = r

    def tearDown(self):
        self.tmp.cleanup()

    def test_arestas_exatas(self):
        _, arestas, _ = classes_do_projeto(self.raiz)
        self.assertEqual(arestas, {
            ("zoo.Cachorro", "base.Animal", "herda"),
            ("zoo.Cachorro", "zoo.Coleira", "compoe"),
            ("zoo.Erro", "📦 Exception", "herda"),
        })

    def test_membros(self):
        c, _, _ = classes_do_projeto(self.raiz)
        self.assertEqual(c["zoo.Cachorro"].atributos, ["coleira", "nome", "patas"])
        self.assertEqual(c["zoo.Cachorro"].metodos, ["__init__", "latir"])

    def test_buffer_nao_salvo(self):
        c, _, _ = classes_do_projeto(self.raiz, {"novo.py": "class X:\n    pass\n"})
        self.assertIn("novo.X", c)


if __name__ == "__main__":
    unittest.main()
