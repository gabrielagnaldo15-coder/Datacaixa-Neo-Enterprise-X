"""Descobre o nome atual da rua a partir da coordenada.

Em Barra Velha o nome da rua não é uma âncora confiável: a mesma via troca de
nome para número e de número para nome, e o destinatário escreve o nome que
conhece — às vezes o antigo. O romaneio, porém, traz a coordenada conferida
pelo SPX. Então o caminho é o inverso do usual: em vez de procurar a rua pelo
nome escrito, descobrimos o nome pela coordenada.

São duas perguntas independentes:

* **qual rua** — resolvida pela geometria das vias do OpenStreetMap, que guarda
  `old_name` e `alt_name` e por isso reconhece também o nome antigo;
* **qual município** — resolvida pelo limite oficial da malha municipal do
  IBGE, o que importa na divisa com Balneário Piçarras.

A base fica num arquivo JSON gerado por `scripts/gerar_base_ruas.py`.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from .numerais import sem_acento

CAMINHO_PADRAO = Path(__file__).parent / "dados" / "ruas-barra-velha.json"

# Acima disto, a via mais próxima não diz nada útil sobre o endereço.
DISTANCIA_MAXIMA_M = 60.0


def _projetar(lon: float, lat: float, lat_ref: float) -> tuple[float, float]:
    """Graus para metros, plano local — barato e exato na escala de uma quadra."""
    k = math.cos(math.radians(lat_ref))
    return lon * k * 111320.0, lat * 110540.0


def _distancia_ponto_segmento(
    p: tuple[float, float], a: tuple[float, float], b: tuple[float, float]
) -> float:
    ax, ay = a
    bx, by = b
    px, py = p
    dx, dy = bx - ax, by - ay
    if dx == 0.0 and dy == 0.0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


@dataclass(frozen=True)
class Rua:
    nome: str
    """Nome atual, como está na base."""

    antigos: tuple[str, ...] = ()
    """Nomes anteriores (`old_name`) — o que o morador costuma dizer."""

    alternativos: tuple[str, ...] = ()
    """Outras grafias em uso (`alt_name`), incluindo o número quando a rua tem os dois."""

    municipio: str = ""

    def apelidos(self) -> tuple[str, ...]:
        return self.antigos + self.alternativos

    def responde_por(self, escrito: str) -> bool:
        """O nome escrito corresponde a esta rua, mesmo que pelo nome antigo?"""
        alvo = _comparavel(escrito)
        if not alvo:
            return False
        return any(_comparavel(n) == alvo for n in (self.nome,) + self.apelidos())


def _comparavel(nome: str) -> str:
    t = sem_acento(nome or "").lower()
    for tipo in ("rua ", "r. ", "avenida ", "av. ", "av ", "travessa ", "tv "):
        if t.startswith(tipo):
            t = t[len(tipo):]
            break
    return "".join(ch for ch in t if ch.isalnum())


@dataclass
class Municipio:
    codigo: str
    nome: str
    aneis: list[list[tuple[float, float]]] = field(default_factory=list)

    def contem(self, lon: float, lat: float) -> bool:
        dentro = False
        for anel in self.aneis:
            n = len(anel)
            j = n - 1
            for i in range(n):
                xi, yi = anel[i]
                xj, yj = anel[j]
                if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / (yj - yi) + xi:
                    dentro = not dentro
                j = i
        return dentro


@dataclass(frozen=True)
class Achado:
    rua: Rua
    distancia_m: float


class BaseRuas:
    """Índice de vias e limites municipais para consulta por coordenada."""

    def __init__(self, dados: dict):
        self.gerado_em: str = dados.get("gerado_em", "")
        self.fontes: dict = dados.get("fontes", {})

        self.municipios = [
            Municipio(
                codigo=m["codigo"],
                nome=m["nome"],
                aneis=[[(p[0], p[1]) for p in anel] for anel in m["aneis"]],
            )
            for m in dados.get("municipios", [])
        ]

        self._ruas: list[Rua] = []
        self._linhas: list[list[tuple[float, float]]] = []
        self._de_qual_rua: list[int] = []
        for r in dados.get("ruas", []):
            rua = Rua(
                nome=r["nome"],
                antigos=tuple(r.get("antigos", ())),
                alternativos=tuple(r.get("alt", ())),
                municipio=r.get("municipio", ""),
            )
            self._ruas.append(rua)
            for linha in r["linhas"]:
                self._linhas.append([(p[0], p[1]) for p in linha])  # (lon, lat)
                self._de_qual_rua.append(len(self._ruas) - 1)

    def __len__(self) -> int:
        return len(self._ruas)

    @property
    def total_linhas(self) -> int:
        return len(self._linhas)

    def municipio_de(self, lat: float, lon: float) -> Municipio | None:
        for m in self.municipios:
            if m.contem(lon, lat):
                return m
        return None

    def mais_proxima(self, lat: float, lon: float) -> Achado | None:
        """A via mais próxima da coordenada, ou None se nenhuma estiver perto."""
        alvo = _projetar(lon, lat, lat)
        melhor_d = float("inf")
        melhor_i = -1

        for i, linha in enumerate(self._linhas):
            for k in range(len(linha) - 1):
                a = _projetar(linha[k][0], linha[k][1], lat)
                b = _projetar(linha[k + 1][0], linha[k + 1][1], lat)
                d = _distancia_ponto_segmento(alvo, a, b)
                if d < melhor_d:
                    melhor_d, melhor_i = d, i

        if melhor_i < 0 or melhor_d > DISTANCIA_MAXIMA_M:
            return None
        return Achado(self._ruas[self._de_qual_rua[melhor_i]], melhor_d)


def carregar(caminho: str | Path | None = None) -> BaseRuas | None:
    """Carrega a base; devolve None quando o arquivo não foi gerado ainda."""
    p = Path(caminho) if caminho else CAMINHO_PADRAO
    if not p.exists():
        return None
    with open(p, encoding="utf-8") as f:
        return BaseRuas(json.load(f))


@lru_cache(maxsize=1)
def base_padrao() -> BaseRuas | None:
    return carregar()
