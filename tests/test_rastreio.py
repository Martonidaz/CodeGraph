"""Trace real (sys.settrace): propriedades que precisam valer em qualquer versão do Python."""
import unittest

from nucleo.execucao.rastreio import rastrear


class TestRastreio(unittest.TestCase):
    def test_listas_mesmo_endereco_e_saida(self):
        t = rastrear("a = [1, 2]\nb = a\nb.append(3)\nprint(a)\n", "listas.py")
        self.assertTrue(t["real"]) ; self.assertIsNone(t["erro"])
        depois_b = next(p for p in t["passos"] if p["instr"].startswith("STORE_NAME b"))
        self.assertEqual(depois_b["vars"]["a"], depois_b["vars"]["b"])     # id(a) == id(b)
        self.assertEqual(t["passos"][-1]["saida"], "[1, 2, 3]")
        self.assertTrue(any(p.get("novo") == 2 for p in t["passos"]))     # slot [2] criado pelo append
        self.assertEqual({p["linha"] for p in t["passos"]}, {1, 2, 3, 4})

    def test_funcao_ganha_frame_proprio(self):
        t = rastrear("def dobro(x):\n    return x * 2\nprint(dobro(4))\n")
        self.assertIn("dobro", {p["frame"] for p in t["passos"]})
        self.assertEqual(t["passos"][-1]["saida"], "8")

    def test_laco_infinito_e_cortado(self):
        t = rastrear("while True:\n    pass\n", max_passos=200)
        self.assertTrue(t["cortado"]) ; self.assertEqual(len(t["passos"]), 200)

    def test_erro_vira_passo_final(self):
        t = rastrear("x = 1\ny = x / 0\n")
        self.assertIn("ZeroDivisionError", t["erro"])
        self.assertIn("ZeroDivisionError", t["passos"][-1]["saida"])

    def test_cada_passo_tem_explicacao_e_objetos_conhecidos(self):
        t = rastrear("n = [10]\nn.append(20)\n")
        for p in t["passos"]:
            self.assertTrue(p["oque"] and p["porque"] and p["como"])
            for itens in p["heap"].values():
                self.assertTrue(all(a in t["objetos"] for a in itens))


class TestCamadasEstaticas(unittest.TestCase):
    def test_tokens_ast_e_cd8_por_linha(self):
        from nucleo.execucao.rastreio import camadas_estaticas
        r = camadas_estaticas("a = 2\nb = a + 3\nprint(b)\n")
        self.assertEqual(r["tokens_por_linha"]["2"], [["NAME", "b"], ["OP", "="], ["NAME", "a"], ["OP", "+"], ["NUMBER", "3"]])
        self.assertEqual(r["ast_por_linha"]["2"][0], "Assign")
        self.assertTrue(r["cd8"]["suportado"])
        self.assertEqual({p["linha"] for p in r["cd8"]["passos"]} - {None}, {1, 2, 3})
        self.assertEqual(r["cd8"]["passos"][-1]["saida"], "5\n")

    def test_cd8_recusa_com_motivo(self):
        from nucleo.execucao.rastreio import camadas_estaticas
        r = camadas_estaticas("a = [1, 2]\n")
        self.assertFalse(r["cd8"]["suportado"]) ; self.assertIn("linha 1", r["cd8"]["motivo"])


if __name__ == "__main__":
    unittest.main()
