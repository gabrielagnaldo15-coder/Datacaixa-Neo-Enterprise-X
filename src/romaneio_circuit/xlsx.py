"""Leitor mínimo de .xlsx usando só a biblioteca padrão.

O romaneio do SPX é um xlsx simples (uma aba, texto em sharedStrings, sem
fórmulas), então não vale a pena depender de openpyxl/pandas para lê-lo.
"""

from __future__ import annotations

import re
import zipfile
from xml.etree import ElementTree as ET

_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_REF = re.compile(r"([A-Z]+)")


def _indice_coluna(ref: str) -> int:
    """Converte a referência de uma célula ("C7") no índice da coluna (2)."""
    letras = _REF.match(ref)
    if letras is None:
        raise ValueError(f"referência de célula inválida: {ref!r}")
    n = 0
    for ch in letras.group(1):
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def _textos_compartilhados(z: zipfile.ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in z.namelist():
        return []
    raiz = ET.fromstring(z.read("xl/sharedStrings.xml"))
    return [
        "".join(t.text or "" for t in si.iter(f"{_NS}t"))
        for si in raiz.findall(f"{_NS}si")
    ]


def _caminho_primeira_aba(z: zipfile.ZipFile) -> str:
    nomes = sorted(n for n in z.namelist() if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n))
    if not nomes:
        raise ValueError("planilha sem abas legíveis")
    # sheet1 < sheet2 < ... < sheet10 exige ordenação numérica, não alfabética.
    nomes.sort(key=lambda n: int(re.search(r"(\d+)", n).group(1)))
    return nomes[0]


def ler_linhas(caminho: str) -> list[list[str]]:
    """Lê a primeira aba e devolve as linhas como listas de strings.

    Células vazias viram "" e as linhas são preenchidas até a largura da linha
    mais longa, para que o índice de uma coluna seja o mesmo em todas.
    """
    with zipfile.ZipFile(caminho) as z:
        compartilhados = _textos_compartilhados(z)
        raiz = ET.fromstring(z.read(_caminho_primeira_aba(z)))

        linhas: list[list[str]] = []
        for linha in raiz.iter(f"{_NS}row"):
            celulas: dict[int, str] = {}
            for c in linha.findall(f"{_NS}c"):
                tipo = c.get("t")
                v = c.find(f"{_NS}v")
                if tipo == "s":
                    valor = compartilhados[int(v.text)] if v is not None else ""
                elif tipo == "inlineStr":
                    bloco = c.find(f"{_NS}is")
                    valor = (
                        "".join(t.text or "" for t in bloco.iter(f"{_NS}t"))
                        if bloco is not None
                        else ""
                    )
                else:
                    valor = v.text if v is not None else ""
                celulas[_indice_coluna(c.get("r"))] = valor
            largura = max(celulas) + 1 if celulas else 0
            linhas.append([celulas.get(i, "") for i in range(largura)])

    largura = max((len(l) for l in linhas), default=0)
    return [l + [""] * (largura - len(l)) for l in linhas]
