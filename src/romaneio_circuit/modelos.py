"""Estruturas de dados do romaneio."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Pacote:
    """Uma linha do romaneio: um pacote a entregar."""

    tn: str
    """Código de rastreio do pacote (coluna "SPX TN"), ex. BR262696037339A."""

    endereco_bruto: str
    """Endereço como veio do app, sem tratamento."""

    bairro_bruto: str
    cidade: str
    cep: str
    latitude: float | None
    longitude: float | None
    sequencia: int | None
    """Coluna "Sequence" do romaneio; None quando o SPX ainda não sequenciou."""

    parada_spx: int | None
    """Coluna "Stop" do romaneio: o agrupamento que o próprio SPX já fez."""

    at_id: str = ""
    """Identificador do romaneio, ex. AT202609139QAXY."""

    @property
    def tem_coordenada(self) -> bool:
        return self.latitude is not None and self.longitude is not None


@dataclass
class Parada:
    """Um local de entrega: um ou mais pacotes no mesmo ponto."""

    pacotes: list[Pacote] = field(default_factory=list)

    endereco: str = ""
    """Endereço normalizado, sem o complemento."""

    complementos: list[str] = field(default_factory=list)
    """Complementos distintos dos pacotes ("Casa 2", "Apto 104", "portão branco")."""

    bairro: str = ""
    latitude: float | None = None
    longitude: float | None = None

    @property
    def quantidade(self) -> int:
        return len(self.pacotes)

    @property
    def sequencias(self) -> list[int]:
        return sorted(p.sequencia for p in self.pacotes if p.sequencia is not None)

    @property
    def paradas_spx(self) -> list[int]:
        return sorted({p.parada_spx for p in self.pacotes if p.parada_spx is not None})

    @property
    def codigos(self) -> list[str]:
        return [p.tn for p in self.pacotes]
