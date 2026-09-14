"""Gera um .xlsx no formato do romaneio do SPX, para os testes."""

from __future__ import annotations

import zipfile
from xml.sax.saxutils import escape

CABECALHO = [
    "AT ID", "Sequence", "Stop", "SPX TN", "Destination Address",
    "Bairro", "City", "Zipcode/Postal code", "Latitude", "Longitude",
]

_CT = """<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="xml" ContentType="application/xml"/>
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
</Types>"""

_RELS = """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>"""

_WB = """<?xml version="1.0" encoding="UTF-8"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
 xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
<sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets></workbook>"""

_WB_RELS = """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
</Relationships>"""


def _coluna(i: int) -> str:
    nome = ""
    i += 1
    while i:
        i, resto = divmod(i - 1, 26)
        nome = chr(65 + resto) + nome
    return nome


def escrever_xlsx(caminho, linhas) -> None:
    """Grava as linhas como texto puro (inlineStr), sem sharedStrings."""
    xml = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>',
    ]
    for n, linha in enumerate(linhas, 1):
        xml.append(f'<row r="{n}">')
        for i, valor in enumerate(linha):
            if valor == "":
                continue
            ref = f"{_coluna(i)}{n}"
            xml.append(f'<c r="{ref}" t="inlineStr"><is><t>{escape(str(valor))}</t></is></c>')
        xml.append("</row>")
    xml.append("</sheetData></worksheet>")

    with zipfile.ZipFile(caminho, "w") as z:
        z.writestr("[Content_Types].xml", _CT)
        z.writestr("_rels/.rels", _RELS)
        z.writestr("xl/workbook.xml", _WB)
        z.writestr("xl/_rels/workbook.xml.rels", _WB_RELS)
        z.writestr("xl/worksheets/sheet1.xml", "".join(xml))


def linha(tn, endereco, lat, lon, sequencia="-", parada="-", bairro="Itajuba"):
    return [
        "AT202609139QAXY", sequencia, parada, tn, endereco,
        bairro, "Barra Velha", "88390-000", lat, lon,
    ]
