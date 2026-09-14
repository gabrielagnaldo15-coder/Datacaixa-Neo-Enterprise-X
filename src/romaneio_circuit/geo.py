"""Distância entre coordenadas, no tamanho de quadra."""

from __future__ import annotations

import math

RAIO_TERRA_M = 6_371_000.0


def distancia_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Distância aproximada em metros entre dois pares (lat, lon).

    Usa a projeção equiretangular: o erro é desprezível nas dezenas de metros
    que separam duas casas, e é muito mais barata que Haversine.
    """
    lat1, lon1 = math.radians(a[0]), math.radians(a[1])
    lat2, lon2 = math.radians(b[0]), math.radians(b[1])
    x = (lon2 - lon1) * math.cos((lat1 + lat2) / 2)
    y = lat2 - lat1
    return math.hypot(x, y) * RAIO_TERRA_M


def formatar(lat: float, lon: float, casas: int = 7) -> str:
    """Formata "lat, lon" como o Circuit aceita no campo de endereço."""
    return f"{lat:.{casas}f}, {lon:.{casas}f}"
