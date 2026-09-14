"""Leitura do romaneio exportado pelo app SPX Motorista Parceiro."""

from __future__ import annotations

import re

from .modelos import Pacote
from .numerais import sem_acento
from .xlsx import ler_linhas

# Cabeçalho -> nome interno. A comparação ignora acento, caixa e espaços.
_COLUNAS = {
    "atid": "at_id",
    "sequence": "sequencia",
    "stop": "parada_spx",
    "spxtn": "tn",
    "destinationaddress": "endereco",
    "bairro": "bairro",
    "city": "cidade",
    "zipcodepostalcode": "cep",
    "latitude": "latitude",
    "longitude": "longitude",
}

_OBRIGATORIAS = {"tn", "endereco"}


class RomaneioInvalido(ValueError):
    """A planilha não tem a cara de um romaneio do SPX."""


def _chave(cabecalho: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", sem_acento(cabecalho).lower())


def _inteiro(valor: str) -> int | None:
    valor = (valor or "").strip()
    return int(valor) if valor.isdigit() else None


def _decimal(valor: str) -> float | None:
    valor = (valor or "").strip().replace(",", ".")
    try:
        return float(valor)
    except ValueError:
        return None


def ler_romaneio(caminho: str) -> list[Pacote]:
    """Lê o .xlsx do romaneio e devolve um Pacote por linha.

    Campos ausentes no SPX vêm como "-"; eles viram None, não a string "-".
    """
    linhas = ler_linhas(caminho)
    if not linhas:
        raise RomaneioInvalido("planilha vazia")

    indices = {}
    for i, titulo in enumerate(linhas[0]):
        nome = _COLUNAS.get(_chave(titulo))
        if nome and nome not in indices:
            indices[nome] = i

    faltando = _OBRIGATORIAS - indices.keys()
    if faltando:
        raise RomaneioInvalido(
            "romaneio sem as colunas "
            + ", ".join(sorted(faltando))
            + f" (cabeçalho lido: {', '.join(t for t in linhas[0] if t)})"
        )

    def campo(linha: list[str], nome: str) -> str:
        i = indices.get(nome)
        return linha[i].strip() if i is not None and i < len(linha) else ""

    pacotes: list[Pacote] = []
    for linha in linhas[1:]:
        tn = campo(linha, "tn")
        if not tn or tn == "-":
            continue  # linha em branco ou rodapé
        pacotes.append(
            Pacote(
                tn=tn,
                endereco_bruto=campo(linha, "endereco"),
                bairro_bruto=campo(linha, "bairro"),
                cidade=campo(linha, "cidade"),
                cep=campo(linha, "cep"),
                latitude=_decimal(campo(linha, "latitude")),
                longitude=_decimal(campo(linha, "longitude")),
                sequencia=_inteiro(campo(linha, "sequencia")),
                parada_spx=_inteiro(campo(linha, "parada_spx")),
                at_id=campo(linha, "at_id"),
            )
        )

    if not pacotes:
        raise RomaneioInvalido("nenhum pacote encontrado na planilha")
    return pacotes
