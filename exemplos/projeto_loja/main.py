import importlib
from loja import pedidos
from loja.servicos.pagamento import cobrar
import json


def rodar(nome_plugin):
    pedidos.criar()
    cobrar(10)
    plugin = importlib.import_module(nome_plugin)
    return json.dumps({}), plugin
