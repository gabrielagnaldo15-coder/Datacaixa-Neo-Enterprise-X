import pytest

from romaneio_circuit.numerais import extenso_para_inteiro


@pytest.mark.parametrize(
    "texto, esperado",
    [
        ("mil cento e cinquenta e quatro", 1154),  # como veio no romaneio real
        ("Rua Mil Cento E Cinquenta E Tres", None),  # "rua" não é numeral
        ("Mil Cento E Quarenta", 1140),
        ("Um Mil E Vinte", 1020),
        ("mil", 1000),
        ("dois mil e dez", 2010),
        ("mil e cem", 1100),
        ("cento e cinquenta", 150),
        ("setenta", 70),
        ("quinze", 15),
        ("dezasseis", 16),  # grafia de Portugal
        ("quatorze", 14),
        ("catorze", 14),
    ],
)
def test_converte_numerais(texto, esperado):
    assert extenso_para_inteiro(texto) == esperado


@pytest.mark.parametrize(
    "texto",
    [
        "",
        "   ",
        "Blumenau",
        "Sete de Setembro",  # nome de rua, não número: "de" não é numeral
        "Quinze de Novembro",
        "Mil cento e quareta final da rua Blumenau",  # erro de digitação: não adivinha
        "Dois Irmãos",
    ],
)
def test_recusa_o_que_nao_e_numero(texto):
    assert extenso_para_inteiro(texto) is None
