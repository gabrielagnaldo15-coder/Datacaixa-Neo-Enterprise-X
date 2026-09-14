"""Escrita do CSV que o Circuit importa.

O campo de endereço aceita coordenadas ("-26.708704, -48.683712"), e é assim
que o arquivo sai por padrão: o romaneio já traz a coordenada conferida pelo
SPX, enquanto o texto do endereço é digitado pelo destinatário e faz o Circuit
geocodificar errado — "1016" e "rua mil cento e cinquenta e quatro" viram pinos
em qualquer lugar da cidade.

O endereço legível não se perde: ele vai para as notas, que o app mostra logo
abaixo da parada.
"""

from __future__ import annotations

import csv
from typing import Iterable, TextIO

from .geo import formatar
from .modelos import Parada

CABECALHO = ["Address", "Notes", "Package count", "Order ID", "Latitude", "Longitude"]

MODO_COORDENADA = "coord"
MODO_TEXTO = "texto"


def endereco_legivel(parada: Parada, com_bairro: bool = True) -> str:
    partes = [parada.endereco]
    if com_bairro and parada.bairro:
        partes.append(parada.bairro)
    primeiro = parada.pacotes[0]
    if primeiro.cidade:
        partes.append(primeiro.cidade)
    return ", ".join(p for p in partes if p)


def _referencias(parada: Parada) -> str:
    """Mantém a anotação que o motorista já fazia à mão: "116; 76;"."""
    seqs = ", ".join(str(s) for s in parada.sequencias)
    stops = ", ".join(str(s) for s in parada.paradas_spx)
    if not seqs and not stops:
        return ""
    return f"{seqs or '-'}; {stops or '-'};"


def montar_notas(parada: Parada, com_codigos: bool = False) -> str:
    blocos = [endereco_legivel(parada)]

    if parada.complementos:
        blocos.append(" / ".join(parada.complementos))

    referencias = _referencias(parada)
    if referencias:
        blocos.append(referencias)

    if parada.quantidade > 1:
        blocos.append(f"{parada.quantidade} pacotes")

    if com_codigos:
        blocos.append(" ".join(parada.codigos))

    return " • ".join(b for b in blocos if b)


def _endereco(parada: Parada, modo: str) -> str:
    if modo == MODO_COORDENADA and parada.latitude is not None:
        return formatar(parada.latitude, parada.longitude)
    return endereco_legivel(parada)


def linhas_csv(
    paradas: Iterable[Parada],
    modo: str = MODO_COORDENADA,
    com_codigos: bool = False,
) -> list[list[str]]:
    linhas = [CABECALHO]
    for parada in paradas:
        linhas.append(
            [
                _endereco(parada, modo),
                montar_notas(parada, com_codigos),
                str(parada.quantidade),
                parada.codigos[0],
                f"{parada.latitude:.7f}" if parada.latitude is not None else "",
                f"{parada.longitude:.7f}" if parada.longitude is not None else "",
            ]
        )
    return linhas


def escrever_csv(
    destino: TextIO,
    paradas: Iterable[Parada],
    modo: str = MODO_COORDENADA,
    com_codigos: bool = False,
) -> int:
    linhas = linhas_csv(paradas, modo, com_codigos)
    escritor = csv.writer(destino, lineterminator="\n")
    escritor.writerows(linhas)
    return len(linhas) - 1
