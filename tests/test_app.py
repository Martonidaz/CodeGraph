"""App local: API e servidor HTTP."""
import json
import threading
import unittest
import urllib.request
from pathlib import Path

from nucleo.app.api import ForaDoProjeto, Projeto
from nucleo.app.servidor import criar_servidor

RAIZ = Path(__file__).resolve().parents[1] / "exemplos" / "projeto_loja"


class TestAPI(unittest.TestCase):
    def setUp(self):
        self.p = Projeto(RAIZ)

    def test_lista_arquivos(self):
        self.assertIn("loja/servicos/pagamento.py", self.p.listar()["arquivos"])

    def test_bloqueia_saida_da_pasta(self):
        with self.assertRaises(ForaDoProjeto):
            self.p.ler("../../README.md")

    def test_chamadas_do_texto_nao_salvo(self):
        r = self.p.analisar("chamadas", "novo.py", "def a():\n    b()\ndef b():\n    pass\n")
        self.assertIn({"origem": "a", "destino": "b", "tipo": "chama", "detalhe": ""}, r["arestas"])
        self.assertTrue(all("x" in n and "y" in n for n in r["nos"]))

    def test_chamadas_atravessam_arquivos(self):
        r = self.p.analisar("chamadas", "main.py")
        self.assertIn({"origem": "rodar", "destino": "loja.servicos.pagamento.cobrar", "tipo": "chama", "detalhe": ""},
                      r["arestas"])

    def test_codigo_incompleto_vira_erro_e_nao_excecao(self):
        r = self.p.analisar("chamadas", "x.py", "def a(:\n")
        self.assertEqual(r["nos"], [])
        self.assertIn("linha 1", r["erros"]["x.py"])

    def test_modulos_com_dinamica_em_no_proprio(self):
        r = self.p.analisar("modulos")
        din = [a for a in r["arestas"] if a["tipo"] == "dinamica"]
        self.assertEqual(len(din), 1)
        destino = next(n for n in r["nos"] if n["id"] == din[0]["destino"])
        self.assertEqual(destino["rotulo"], "?")

    def test_simbolos_com_linha(self):
        r = self.p.simbolos({"x.py": "class A:\n    def m(self):\n        pass\ndef f():\n    pass\n", "y.py": "def (:"})
        self.assertEqual([i["nome"] for i in r["x.py"]], ["A", "f"])
        self.assertEqual(r["x.py"][0]["filhos"][0], {"nome": "A.m", "tipo": "metodo", "linha": 2, "filhos": []})
        self.assertIsNone(r["y.py"])

    def test_bibliotecas_de_fora_viram_nos(self):
        r = self.p.analisar("modulos")
        self.assertIn("📦 json", {n["id"] for n in r["nos"]})
        self.assertIn({"origem": "main", "destino": "📦 json", "tipo": "externo", "detalhe": ""}, r["arestas"])

    def test_rastrear_em_processo_separado(self):
        r = self.p.rastrear("teste.py", "x = [1]\nx.append(2)\nprint(x)\n")
        self.assertIsNone(r["erro"])
        t = self.p.traces[r["id"]]
        self.assertTrue(t["real"]) ; self.assertEqual(t["passos"][-1]["saida"], "[1, 2]")

    def test_rastrear_importa_modulos_do_projeto(self):
        r = self.p.rastrear("main.py", "from loja import estoque\nprint(estoque.reservar())\n")
        self.assertEqual(self.p.traces[r["id"]]["passos"][-1]["saida"], "True")

    def test_fluxo(self):
        r = self.p.analisar("fluxo", "f.py", "if x:\n    y()\n")
        self.assertTrue(any(a["detalhe"] == "sim" for a in r["arestas"]))


class TestServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = criar_servidor(RAIZ, 0)
        cls.url = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown(); cls.srv.server_close()

    def _post(self, rota, dados, origem=None):
        req = urllib.request.Request(self.url + rota, json.dumps(dados).encode(),
                                     {"Content-Type": "application/json", **({"Origin": origem} if origem else {})})
        return json.load(urllib.request.urlopen(req))

    def test_pagina_e_api(self):
        self.assertIn(b"code_graph", urllib.request.urlopen(self.url + "/").read())
        self.assertIn("main.py", json.load(urllib.request.urlopen(self.url + "/api/projeto"))["arquivos"])
        self.assertTrue(self._post("/api/analisar", {"nivel": "modulos"})["arestas"])

    def test_recusa_outra_origem(self):
        with self.assertRaises(urllib.error.HTTPError) as e:
            self._post("/api/salvar", {"caminho": "x.py", "texto": ""}, origem="https://mal.example")
        self.assertEqual(e.exception.code, 403)


if __name__ == "__main__":
    unittest.main()
