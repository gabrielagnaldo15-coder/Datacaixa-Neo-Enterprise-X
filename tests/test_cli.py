import csv

import pytest

from fabrica import CABECALHO, escrever_xlsx, linha
from romaneio_circuit.cli import main


def romaneio_exemplo(tmp_path):
    arq = tmp_path / "romaneio.xlsx"
    escrever_xlsx(arq, [
        CABECALHO,
        # dois pacotes na mesma coordenada: viram uma parada só
        linha("BR1", "1018, 834, Casa 01", "-26.7119999", "-48.6908989", "1", "23"),
        linha("BR2", "1018, 834, Casa 01", "-26.7119999", "-48.6908989", "2", "23"),
        # endereço que o Circuit geocodifica errado, mas com coordenada boa
        linha("BR3", "rua mil cento e cinquenta e quatro, 70, Casa azul",
              "-26.713487", "-48.690607", "3", "24"),
    ])
    return str(arq)


def test_gera_csv_agrupado(tmp_path, capsys):
    saida = tmp_path / "rota.csv"
    assert main([romaneio_exemplo(tmp_path), "-o", str(saida)]) == 0

    with open(saida, encoding="utf-8-sig") as f:
        linhas = list(csv.reader(f))

    assert len(linhas) == 3  # cabeçalho + 2 paradas para 3 pacotes
    assert linhas[1][0] == "-26.7119999, -48.6908989"
    assert linhas[1][2] == "2"
    assert "Rua 1154, 70" in linhas[2][1]

    erro = capsys.readouterr().err
    assert "pacotes lidos:     3" in erro
    assert "paradas geradas:   2" in erro


def test_escreve_no_stdout_sem_o(tmp_path, capsys):
    assert main([romaneio_exemplo(tmp_path), "-q"]) == 0
    saida = capsys.readouterr()
    assert saida.out.startswith("Address,Notes")
    assert saida.err == ""


def test_modo_texto(tmp_path, capsys):
    assert main([romaneio_exemplo(tmp_path), "-q", "--endereco", "texto"]) == 0
    linhas = list(csv.reader(capsys.readouterr().out.splitlines()))
    assert linhas[1][0].startswith("Rua 1018, 834")


def test_raio_zero_preserva_um_pacote_por_parada(tmp_path, capsys):
    assert main([romaneio_exemplo(tmp_path), "-q", "--raio", "0"]) == 0
    linhas = list(csv.reader(capsys.readouterr().out.splitlines()))
    assert len(linhas) == 4


def test_avisa_sobre_pacote_sem_coordenada(tmp_path, capsys):
    arq = tmp_path / "r.xlsx"
    escrever_xlsx(arq, [CABECALHO, linha("BR9", "Rua Sem Pino, 1", "-", "-", "1", "1")])
    assert main([str(arq)]) == 0
    erro = capsys.readouterr().err
    assert "sem coordenada" in erro
    assert "BR9" in erro


def test_arquivo_inexistente(tmp_path, capsys):
    assert main([str(tmp_path / "nao_existe.xlsx")]) == 1
    assert "erro:" in capsys.readouterr().err


def test_planilha_errada(tmp_path, capsys):
    arq = tmp_path / "outra.xlsx"
    escrever_xlsx(arq, [["Nome", "Valor"], ["a", "1"]])
    assert main([str(arq)]) == 1
    assert "sem as colunas" in capsys.readouterr().err
