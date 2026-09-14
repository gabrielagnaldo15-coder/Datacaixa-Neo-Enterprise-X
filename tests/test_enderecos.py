import pytest

from romaneio_circuit.enderecos import (
    normalizar_bairros,
    normalizar_endereco,
    titulo_pt,
)


def partes(bruto):
    e = normalizar_endereco(bruto)
    return e.logradouro, e.numero, e.complemento


@pytest.mark.parametrize(
    "bruto, esperado",
    [
        ("Rua Blumenau, 79, Casa 2", ("Rua Blumenau", "79", "Casa 2")),
        ("Rua 1161, 200, Apartamento 104", ("Rua 1161", "200", "Apartamento 104")),
        # rua numerada escrita por extenso
        ("rua mil cento e cinquenta e quatro, 70, Casa azul", ("Rua 1154", "70", "Casa azul")),
        ("Um Mil E Vinte, 925", ("Rua 1020", "925", "")),
        # rua numerada sem a palavra "rua"
        ("1016, 88, Casa 2", ("Rua 1016", "88", "Casa 2")),
        ("1010, 781", ("Rua 1010", "781", "")),
        # número grudado no logradouro, porque o campo seguinte não é número
        ("R. Cirino Cabral 672, ap 02, Condomínio Laura",
         ("Rua Cirino Cabral", "672", "ap 02, Condomínio Laura")),
        # complemento grudado no logradouro, com o número depois
        ("Rua 1020 Casa 2, 711", ("Rua 1020", "711", "Casa 2")),
        # número com sufixo de letra
        ("1146, 249 A, Tem um ET na frente da casa",
         ("Rua 1146", "249 A", "Tem um ET na frente da casa")),
        # abreviação de tipo de logradouro
        ("Av Simas, 295", ("Avenida Simas", "295", "")),
    ],
)
def test_separa_e_limpa(bruto, esperado):
    assert partes(bruto) == esperado


def test_apelido_com_ou_vira_complemento():
    logradouro, numero, complemento = partes(
        "1143 ou Antônio Honório de Souza, 410, Casa 02 de esquina de madeira"
    )
    assert (logradouro, numero) == ("Rua 1143", "410")
    assert "ou Antônio Honório de Souza" in complemento
    assert "Casa 02 de esquina de madeira" in complemento


def test_apelido_entre_parenteses_vira_complemento():
    logradouro, numero, complemento = partes(
        "Claudio Miguel Miksza (1019), 712, Cond. Residencial Orion AP302"
    )
    assert (logradouro, numero) == ("Claudio Miguel Miksza", "712")
    assert "1019" in complemento


def test_ou_dentro_de_palavra_nao_e_apelido():
    assert partes("Rua Ouro Preto, 50, Casa") == ("Rua Ouro Preto", "50", "Casa")


def test_endereco_vazio_nao_quebra():
    assert partes("") == ("", "", "")
    assert partes(", , ") == ("", "", "")


def test_completo_omite_complemento():
    e = normalizar_endereco("Rua Blumenau, 79, Casa 2")
    assert e.completo() == "Rua Blumenau, 79"
    assert str(e) == "Rua Blumenau, 79, Casa 2"


@pytest.mark.parametrize(
    "bruto, esperado",
    [
        ("josé joão de borba", "José João de Borba"),
        ("RUA DAS BROMELIAS", "Rua das Bromelias"),
        ("McDonald Souza", "McDonald Souza"),  # caixa mista é preservada
        ("AP.201", "Ap.201"),  # tudo maiúsculo é normalizado
        ("San blass residence", "San blass residence"),
    ],
)
def test_titulo_pt(bruto, esperado):
    assert titulo_pt(bruto) == esperado


def test_bairros_do_romaneio_real_convergem():
    # todas as grafias que aparecem no romaneio AT202609139QAXY
    grafias = (
        ["Itajuba"] * 92
        + ["Itajubá"] * 21
        + ["Itajubá II", "Itajuba II", "Itajub", "Itajuba ", "Bairro itajuba", "Irajuba"]
        + ["Itajubá ll"] * 2
        + ["Itajuba (BV)"] * 2
    )
    mapa = normalizar_bairros(grafias)
    assert len(set(mapa.values())) == 1
    assert mapa["Itajuba"] == "Itajuba"  # a grafia mais frequente vence


def test_bairros_diferentes_nao_se_misturam():
    mapa = normalizar_bairros(["Itajuba", "Itajuba", "Centro", "Tabuleiro"])
    assert mapa["Centro"] == "Centro"
    assert mapa["Tabuleiro"] == "Tabuleiro"
    assert mapa["Itajuba"] == "Itajuba"
    assert len(set(mapa.values())) == 3
