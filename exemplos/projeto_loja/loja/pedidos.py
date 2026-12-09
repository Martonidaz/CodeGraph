from .servicos import pagamento
from . import estoque


def criar():
    estoque.reservar()
    pagamento.cobrar(1)
