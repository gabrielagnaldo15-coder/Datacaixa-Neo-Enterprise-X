"""Converte o romaneio do SPX Motorista Parceiro em uma rota pronta para o Circuit.

O romaneio sai do app como uma planilha .xlsx com uma linha por pacote. Importar
esse arquivo direto no Circuit cria uma parada por pacote, o que infla a rota:
no romaneio AT202609139QAXY foram 123 paradas para 85 lugares reais.

Este pacote agrupa os pacotes por local, limpa os endereços e escreve um CSV
com as colunas que o Circuit entende.
"""

__version__ = "0.1.0"

from .modelos import Pacote, Parada

__all__ = ["Pacote", "Parada", "__version__"]
