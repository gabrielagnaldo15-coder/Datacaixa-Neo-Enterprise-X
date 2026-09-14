import pytest

from fabrica import CABECALHO, escrever_xlsx, linha
from romaneio_circuit.romaneio import RomaneioInvalido, ler_romaneio


def test_le_o_formato_do_spx(tmp_path):
    arq = tmp_path / "romaneio.xlsx"
    escrever_xlsx(arq, [
        CABECALHO,
        linha("BR123", "Rua Blumenau, 79, Casa 2", "-26.708704", "-48.683712", "5", "3"),
        linha("BR456", "1016, 88", "-26.710596", "-48.683575"),
    ])

    pacotes = ler_romaneio(str(arq))

    assert [p.tn for p in pacotes] == ["BR123", "BR456"]
    assert pacotes[0].sequencia == 5
    assert pacotes[0].parada_spx == 3
    assert pacotes[0].latitude == pytest.approx(-26.708704)
    assert pacotes[0].cidade == "Barra Velha"
    assert pacotes[0].at_id == "AT202609139QAXY"
    # "-" é ausência de dado, não o texto "-"
    assert pacotes[1].sequencia is None
    assert pacotes[1].parada_spx is None


def test_ignora_linhas_sem_codigo(tmp_path):
    arq = tmp_path / "r.xlsx"
    escrever_xlsx(arq, [
        CABECALHO,
        linha("BR123", "Rua Blumenau, 79", "-26.70", "-48.68"),
        ["", "", "", "", "", "", "", "", "", ""],
        linha("-", "rodapé", "", ""),
    ])
    assert len(ler_romaneio(str(arq))) == 1


def test_pacote_sem_coordenada(tmp_path):
    arq = tmp_path / "r.xlsx"
    escrever_xlsx(arq, [CABECALHO, linha("BR1", "Rua X, 1", "-", "")])
    pacote = ler_romaneio(str(arq))[0]
    assert pacote.latitude is None
    assert pacote.tem_coordenada is False


def test_planilha_que_nao_e_romaneio(tmp_path):
    arq = tmp_path / "outra.xlsx"
    escrever_xlsx(arq, [["Nome", "Valor"], ["a", "1"]])
    with pytest.raises(RomaneioInvalido, match="sem as colunas"):
        ler_romaneio(str(arq))


def test_romaneio_so_com_cabecalho(tmp_path):
    arq = tmp_path / "vazio.xlsx"
    escrever_xlsx(arq, [CABECALHO])
    with pytest.raises(RomaneioInvalido, match="nenhum pacote"):
        ler_romaneio(str(arq))
