import json

import pytest

from romaneio_circuit.ruas import (
    DISTANCIA_MAXIMA_M,
    BaseRuas,
    Municipio,
    Rua,
    _comparavel,
    carregar,
)

# ~0,00009 grau de latitude ~ 10 m; em lon, nesta latitude, ~0,0001 grau ~ 10 m.
LAT = -26.7134
LON = -48.6906


def base_exemplo():
    return BaseRuas({
        "gerado_em": "2026-09-14",
        "fontes": {"ruas": "OpenStreetMap", "limites": "IBGE"},
        "municipios": [
            {"codigo": "4202107", "nome": "Barra Velha",
             "aneis": [[[-48.70, -26.72], [-48.68, -26.72], [-48.68, -26.70], [-48.70, -26.70], [-48.70, -26.72]]]},
            {"codigo": "4212809", "nome": "Balneário Piçarras",
             "aneis": [[[-48.70, -26.76], [-48.68, -26.76], [-48.68, -26.74], [-48.70, -26.74], [-48.70, -26.76]]]},
        ],
        "ruas": [
            {"nome": "Rua 1154", "antigos": ["Rua Emerson Luiz Metelski"], "alt": ["1154"],
             "municipio": "4202107",
             "linhas": [[[LON, LAT], [LON + 0.002, LAT]]]},
            {"nome": "Avenida Simas", "antigos": [], "alt": [], "municipio": "4202107",
             "linhas": [[[LON, LAT - 0.01], [LON + 0.002, LAT - 0.01]]]},
        ],
    })


@pytest.mark.parametrize(
    "a, b",
    [
        ("Rua 1154", "1154"),
        ("R. Cirino Cabral", "Cirino Cabral"),
        ("Avenida Itajuba", "Av Itajubá"),
        ("José da Veiga", "jose da veiga"),
    ],
)
def test_comparavel_ignora_tipo_acento_e_caixa(a, b):
    assert _comparavel(a) == _comparavel(b)


def test_comparavel_distingue_ruas_diferentes():
    assert _comparavel("Rua Blumenau") != _comparavel("Rua Botafogo")


def test_rua_reconhece_nome_antigo_e_alternativo():
    r = Rua("Rua 1154", antigos=("Rua Emerson Luiz Metelski",), alternativos=("1154",))
    assert r.responde_por("Rua 1154")
    assert r.responde_por("Emerson Luiz Metelski")  # o morador ainda usa o antigo
    assert r.responde_por("1154")
    assert not r.responde_por("Rua Blumenau")
    assert not r.responde_por("")


def test_municipio_contem():
    m = Municipio("1", "Quadrado",
                  [[(-48.70, -26.72), (-48.68, -26.72), (-48.68, -26.70), (-48.70, -26.70), (-48.70, -26.72)]])
    assert m.contem(-48.69, -26.71)
    assert not m.contem(-48.60, -26.71)
    assert not m.contem(-48.69, -26.80)


def test_municipio_de_coordenada():
    base = base_exemplo()
    assert base.municipio_de(-26.71, -48.69).nome == "Barra Velha"
    assert base.municipio_de(-26.75, -48.69).nome == "Balneário Piçarras"
    assert base.municipio_de(-26.50, -48.69) is None


def test_rua_mais_proxima_do_ponto():
    achado = base_exemplo().mais_proxima(LAT + 0.00009, LON + 0.0005)
    assert achado is not None
    assert achado.rua.nome == "Rua 1154"
    assert achado.distancia_m < 15


def test_escolhe_a_via_realmente_mais_perto():
    # ponto colado na Avenida Simas, 1 km ao sul da Rua 1154
    achado = base_exemplo().mais_proxima(LAT - 0.01, LON + 0.0005)
    assert achado.rua.nome == "Avenida Simas"


def test_ponto_longe_de_tudo_nao_inventa_rua():
    assert base_exemplo().mais_proxima(LAT + 0.02, LON + 0.02) is None


def test_limite_da_distancia_maxima():
    base = base_exemplo()
    # ~40 m ao norte da via: dentro do limite
    assert base.mais_proxima(LAT + 0.00036, LON + 0.0005) is not None
    # ~90 m ao norte: fora
    assert base.mais_proxima(LAT + 0.00081, LON + 0.0005) is None
    assert DISTANCIA_MAXIMA_M == 60.0


def test_contagens_da_base():
    base = base_exemplo()
    assert len(base) == 2
    assert base.total_linhas == 2
    assert base.gerado_em == "2026-09-14"


def test_base_ausente_devolve_none(tmp_path):
    assert carregar(tmp_path / "nao-existe.json") is None


def test_carregar_de_arquivo(tmp_path):
    arq = tmp_path / "ruas.json"
    arq.write_text(json.dumps({
        "gerado_em": "2026-09-14",
        "municipios": [],
        "ruas": [{"nome": "Rua 1018", "linhas": [[[LON, LAT], [LON + 0.001, LAT]]]}],
    }), encoding="utf-8")
    base = carregar(arq)
    assert len(base) == 1
    assert base.mais_proxima(LAT, LON + 0.0005).rua.nome == "Rua 1018"
    assert base.municipio_de(LAT, LON) is None
