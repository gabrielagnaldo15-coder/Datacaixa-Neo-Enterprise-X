"""Números por extenso em português para dígitos.

Em Barra Velha boa parte das ruas é numerada, e o destinatário às vezes digita
o nome por extenso: "rua mil cento e cinquenta e quatro" é a Rua 1154. O
Circuit não geocodifica isso, então convertemos antes de exportar.
"""

from __future__ import annotations

import re
import unicodedata

_UNIDADES = {
    "zero": 0, "um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "quatro": 4,
    "cinco": 5, "seis": 6, "sete": 7, "oito": 8, "nove": 9, "dez": 10,
    "onze": 11, "doze": 12, "treze": 13, "catorze": 14, "quatorze": 14,
    "quinze": 15, "dezesseis": 16, "dezasseis": 16, "dezessete": 17,
    "dezassete": 17, "dezoito": 18, "dezenove": 19, "dezanove": 19,
}
_DEZENAS = {
    "vinte": 20, "trinta": 30, "quarenta": 40, "cinquenta": 50, "sessenta": 60,
    "setenta": 70, "oitenta": 80, "noventa": 90,
}
_CENTENAS = {
    "cem": 100, "cento": 100, "duzentos": 200, "trezentos": 300,
    "quatrocentos": 400, "quinhentos": 500, "seiscentos": 600,
    "setecentos": 700, "oitocentos": 800, "novecentos": 900,
}
_MULTIPLICADORES = {"mil": 1000}

_PALAVRAS = {**_UNIDADES, **_DEZENAS, **_CENTENAS, **_MULTIPLICADORES}
_LIGACAO = {"e"}


def sem_acento(texto: str) -> str:
    """Remove acentos, preservando o resto do texto."""
    decomposto = unicodedata.normalize("NFD", texto)
    return "".join(c for c in decomposto if unicodedata.category(c) != "Mn")


def eh_palavra_numeral(palavra: str) -> bool:
    return sem_acento(palavra).lower() in _PALAVRAS


def _tokens(texto: str) -> list[str]:
    return [t for t in re.split(r"[\s\-]+", sem_acento(texto).lower().strip()) if t]


def extenso_para_inteiro(texto: str) -> int | None:
    """Converte "um mil e vinte" em 1020.

    Devolve None se o texto não for composto exclusivamente por numerais e
    conectivos ("e"), ou se não houver nenhum numeral.
    """
    tokens = _tokens(texto)
    if not tokens:
        return None

    total = 0
    parcial = 0
    viu_numeral = False

    for token in tokens:
        if token in _LIGACAO:
            continue
        if token in _MULTIPLICADORES:
            # "mil" sozinho vale 1000; "dois mil" vale 2000.
            parcial = (parcial or 1) * _MULTIPLICADORES[token]
            total += parcial
            parcial = 0
            viu_numeral = True
            continue
        if token in _PALAVRAS:
            parcial += _PALAVRAS[token]
            viu_numeral = True
            continue
        return None  # há algo que não é numeral: não é um nome de rua numerado

    return total + parcial if viu_numeral else None
