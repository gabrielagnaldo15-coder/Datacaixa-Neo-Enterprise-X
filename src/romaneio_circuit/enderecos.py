"""Normalização dos endereços digitados pelos destinatários.

O campo "Destination Address" do romaneio é texto livre. Ele quase sempre segue
"logradouro, número, complemento", mas com muita variação:

    Rua 1161, 200, Apartamento 104
    rua mil cento e cinquenta e quatro, 70, Casa azul
    R. Cirino Cabral 672, ap 02, Condomínio Laura
    Rua 1020 Casa 2, 711
    1143 ou Antônio Honório de Souza, 410, Casa 02 de esquina de madeira

O objetivo aqui é só deixar legível e consistente para quem está na porta: a
navegação usa a coordenada do romaneio, não este texto.
"""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass

from .numerais import extenso_para_inteiro, sem_acento

# Número da casa: dígitos com sufixo opcional ("249 A", "1510", "45-B").
_NUMERO = re.compile(r"^\d+\s*[-/]?\s*[A-Za-z]?$")
_NUMERO_FINAL = re.compile(r"\s(\d+\s*[A-Za-z]?)$")

_TIPOS = {
    "r": "Rua", "r.": "Rua", "rua": "Rua",
    "av": "Avenida", "av.": "Avenida", "avenida": "Avenida",
    "tv": "Travessa", "tv.": "Travessa", "trav": "Travessa", "travessa": "Travessa",
    "estr": "Estrada", "estr.": "Estrada", "estrada": "Estrada",
    "rod": "Rodovia", "rod.": "Rodovia", "rodovia": "Rodovia",
    "al": "Alameda", "al.": "Alameda", "alameda": "Alameda",
    "pc": "Praça", "pç": "Praça", "praca": "Praça", "praça": "Praça",
}

# Palavras que marcam o início de um complemento grudado no logradouro.
_COMPLEMENTO = (
    "casa", "apto", "apt", "ap", "apartamento", "bloco", "bl", "fundos",
    "sala", "loja", "cond", "condominio", "condomínio", "qd", "lote", "lt",
)
_COMPLEMENTO_INLINE = re.compile(
    r"\s+((?:" + "|".join(_COMPLEMENTO) + r")\b\.?\s*\S*.*)$",
    re.IGNORECASE,
)

_MINUSCULAS = {"de", "da", "do", "das", "dos", "e", "ou", "a", "o"}


def titulo_pt(texto: str) -> str:
    """Title case que mantém conectivos em minúsculo ("José João de Borba").

    Textos com maiúsculas e minúsculas misturadas são preservados: quem digitou
    "McDonald" ou "AP.201" provavelmente quis aquilo mesmo.
    """
    if texto != texto.lower() and texto != texto.upper():
        return texto
    palavras = texto.split()
    saida = []
    for i, p in enumerate(palavras):
        base = p.lower()
        if i > 0 and base in _MINUSCULAS:
            saida.append(base)
        elif p.isdigit():
            saida.append(p)
        else:
            saida.append(base[:1].upper() + base[1:])
    return " ".join(saida)


def _expandir_tipo(logradouro: str) -> str:
    partes = logradouro.split()
    if partes and partes[0].lower() in _TIPOS:
        return " ".join([_TIPOS[partes[0].lower()]] + partes[1:])
    return logradouro


def _rua_numerada(nome: str) -> str | None:
    """Devolve "Rua 1154" para "1154" e para "mil cento e cinquenta e quatro"."""
    nome = nome.strip(" .,")
    if not nome:
        return None
    if nome.isdigit():
        return f"Rua {nome}"
    sem_tipo = nome
    partes = nome.split(maxsplit=1)
    if partes and partes[0].lower() in _TIPOS and _TIPOS[partes[0].lower()] == "Rua":
        sem_tipo = partes[1] if len(partes) > 1 else ""
    if sem_tipo.isdigit():
        return f"Rua {sem_tipo}"
    valor = extenso_para_inteiro(sem_tipo)
    return f"Rua {valor}" if valor is not None else None


@dataclass(frozen=True)
class EnderecoNormalizado:
    logradouro: str
    numero: str
    complemento: str

    def completo(self) -> str:
        """Logradouro e número, sem complemento — o que vai para o Circuit."""
        return f"{self.logradouro}, {self.numero}" if self.numero else self.logradouro

    def __str__(self) -> str:
        partes = [self.completo()]
        if self.complemento:
            partes.append(self.complemento)
        return ", ".join(partes)


def normalizar_endereco(bruto: str) -> EnderecoNormalizado:
    """Separa logradouro, número e complemento e limpa o logradouro."""
    campos = [c.strip() for c in (bruto or "").split(",")]
    campos = [c for c in campos if c]
    if not campos:
        return EnderecoNormalizado("", "", "")

    logradouro, resto = campos[0], campos[1:]
    extras: list[str] = []

    # Apelido de rua: "1143 ou Antônio Honório de Souza" -> Rua 1143 (+ apelido).
    if re.search(r"\bou\b", logradouro, re.IGNORECASE):
        primeiro, apelido = re.split(r"\bou\b", logradouro, maxsplit=1, flags=re.IGNORECASE)
        if primeiro.strip() and apelido.strip():
            logradouro = primeiro.strip()
            extras.append(f"ou {apelido.strip()}")

    # Apelido entre parênteses: "Claudio Miguel Miksza (1019)".
    parens = re.search(r"\s*\(([^)]*)\)\s*", logradouro)
    if parens:
        extras.append(parens.group(1).strip())
        logradouro = (logradouro[: parens.start()] + " " + logradouro[parens.end():]).strip()

    numero = ""
    if resto and _NUMERO.match(resto[0]):
        numero = re.sub(r"\s+", " ", resto[0]).strip()
        resto = resto[1:]
    else:
        # Número grudado no logradouro: "R. Cirino Cabral 672, ap 02".
        inline = _NUMERO_FINAL.search(logradouro)
        if inline and not _rua_numerada(logradouro):
            numero = re.sub(r"\s+", " ", inline.group(1)).strip()
            logradouro = logradouro[: inline.start()].strip()

    # Complemento grudado no logradouro: "Rua 1020 Casa 2, 711".
    grudado = _COMPLEMENTO_INLINE.search(logradouro)
    if grudado and not _rua_numerada(logradouro):
        extras.insert(0, grudado.group(1).strip())
        logradouro = logradouro[: grudado.start()].strip()

    numerada = _rua_numerada(logradouro)
    logradouro = numerada if numerada else titulo_pt(_expandir_tipo(logradouro.strip(" .,")))

    complemento = ", ".join(p for p in (resto + extras) if p)
    return EnderecoNormalizado(logradouro, numero, complemento)


def normalizar_bairros(valores: list[str]) -> dict[str, str]:
    """Mapeia cada grafia de bairro para uma forma canônica.

    O romaneio traz "Itajuba", "Itajubá", "Itajubá ll", "Itajuba (BV)", "Itajub"
    e até "Irajuba" para o mesmo bairro. Agrupamos por semelhança e elegemos a
    grafia mais frequente de cada grupo, em vez de manter uma lista fixa de
    bairros que só vale para uma cidade.
    """
    contagem: dict[str, int] = {}
    for v in valores:
        limpo = re.sub(r"\s+", " ", (v or "").strip())
        if limpo:
            contagem[limpo] = contagem.get(limpo, 0) + 1

    def chave(texto: str) -> str:
        t = sem_acento(texto).lower()
        t = re.sub(r"\(.*?\)", " ", t)
        t = re.sub(r"\bbairro\b", " ", t)
        t = re.sub(r"\b(i{1,3}|ll|l)\b$", " ", t.strip())  # sufixos "II"/"ll"
        return re.sub(r"[^a-z0-9]+", "", t)

    # Ordena por frequência: a grafia mais usada vira o centro do grupo.
    ordenados = sorted(contagem.items(), key=lambda kv: (-kv[1], kv[0]))
    grupos: list[tuple[str, str]] = []  # (chave do grupo, grafia canônica)
    mapa: dict[str, str] = {}

    for grafia, _ in ordenados:
        k = chave(grafia)
        alvo = None
        for k_grupo, canonica in grupos:
            if k == k_grupo or difflib.SequenceMatcher(None, k, k_grupo).ratio() >= 0.85:
                alvo = canonica
                break
        if alvo is None:
            grupos.append((k, grafia))
            alvo = grafia
        mapa[grafia] = alvo

    return mapa
