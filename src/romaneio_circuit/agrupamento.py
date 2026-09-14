"""Agrupa os pacotes do romaneio em paradas.

Duas forças puxam em sentidos opostos:

* juntar pacotes demais economiza paradas, mas o pino passa a cair no meio do
  quarteirão, longe da porta de pelo menos um destinatário;
* não juntar nada devolve o problema original — 123 paradas para 85 lugares.

Por isso o agrupamento é feito por proximidade com um raio explícito, e não
pela coluna "Stop" do SPX: ela chega a juntar pacotes a 58 m de distância, em
ruas diferentes. O "Stop" continua sendo transportado para as notas, porque é
por ele que o motorista confere a carga.
"""

from __future__ import annotations

from .enderecos import EnderecoNormalizado, normalizar_endereco
from .geo import distancia_m
from .modelos import Pacote, Parada

RAIO_PADRAO_M = 20.0


def _chave_ordem(p: Pacote) -> tuple:
    """Ordem estável: sequência do SPX quando existe, senão o código."""
    return (p.sequencia if p.sequencia is not None else 10**9, p.tn)


def _aglomerar(pacotes: list[Pacote], raio_m: float) -> list[list[Pacote]]:
    """Agrupa por líder: cada grupo tem uma âncora e admite quem está no raio.

    Diferente do encadeamento simples (single linkage), isto limita o diâmetro
    do grupo a 2x o raio — uma rua inteira não vira uma parada só por haver
    casas encostadas uma na outra ao longo dela.
    """
    if raio_m <= 0:
        return [[p] for p in sorted(pacotes, key=_chave_ordem)]

    grupos: list[list[Pacote]] = []
    ancoras: list[tuple[float, float]] = []

    for p in sorted(pacotes, key=_chave_ordem):
        if not p.tem_coordenada:
            grupos.append([p])
            ancoras.append(None)
            continue

        ponto = (p.latitude, p.longitude)
        melhor, menor = None, None
        for i, ancora in enumerate(ancoras):
            if ancora is None:
                continue
            d = distancia_m(ponto, ancora)
            if d <= raio_m and (menor is None or d < menor):
                melhor, menor = i, d

        if melhor is None:
            grupos.append([p])
            ancoras.append(ponto)
        else:
            grupos[melhor].append(p)

    return grupos


def _montar_parada(pacotes: list[Pacote], mapa_bairros: dict[str, str]) -> Parada:
    principal = min(pacotes, key=_chave_ordem)
    enderecos = [normalizar_endereco(p.endereco_bruto) for p in pacotes]
    base: EnderecoNormalizado = normalizar_endereco(principal.endereco_bruto)

    # Complementos distintos, preservando a ordem em que aparecem.
    complementos: list[str] = []
    for e in enderecos:
        if e.complemento and e.complemento not in complementos:
            complementos.append(e.complemento)

    # Quando os pacotes do grupo estão em endereços diferentes (casas vizinhas),
    # os demais viram complemento para o motorista não tocar na campainha errada.
    for e in enderecos:
        outro = e.completo()
        if outro and outro != base.completo() and outro not in complementos:
            complementos.append(outro)

    com_coord = [p for p in pacotes if p.tem_coordenada]
    if com_coord:
        lat = sum(p.latitude for p in com_coord) / len(com_coord)
        lon = sum(p.longitude for p in com_coord) / len(com_coord)
    else:
        lat = lon = None

    return Parada(
        pacotes=sorted(pacotes, key=_chave_ordem),
        endereco=base.completo(),
        complementos=complementos,
        bairro=mapa_bairros.get(principal.bairro_bruto.strip(), principal.bairro_bruto.strip()),
        latitude=lat,
        longitude=lon,
    )


def agrupar(
    pacotes: list[Pacote],
    mapa_bairros: dict[str, str] | None = None,
    raio_m: float = RAIO_PADRAO_M,
) -> list[Parada]:
    """Devolve as paradas na ordem de sequência do romaneio."""
    mapa_bairros = mapa_bairros or {}
    paradas = [_montar_parada(g, mapa_bairros) for g in _aglomerar(pacotes, raio_m)]
    return sorted(paradas, key=lambda pa: _chave_ordem(pa.pacotes[0]))


def diametro_m(parada: Parada) -> float:
    """Maior distância entre dois pacotes da parada — 0 quando há coordenada única."""
    pontos = [(p.latitude, p.longitude) for p in parada.pacotes if p.tem_coordenada]
    if len(pontos) < 2:
        return 0.0
    return max(distancia_m(a, b) for a in pontos for b in pontos)
