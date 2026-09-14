import io

from romaneio_circuit.agrupamento import agrupar, diametro_m
from romaneio_circuit.circuit import CABECALHO, escrever_csv, linhas_csv, montar_notas
from romaneio_circuit.geo import distancia_m
from romaneio_circuit.modelos import Pacote

# ~1 grau de latitude = 111 km, então 0,00009 grau ~ 10 m.
GRAU_10M = 0.00009


def pacote(tn, endereco, lat, lon, sequencia=None, parada=None):
    return Pacote(
        tn=tn, endereco_bruto=endereco, bairro_bruto="Itajuba", cidade="Barra Velha",
        cep="88390-000", latitude=lat, longitude=lon,
        sequencia=sequencia, parada_spx=parada,
    )


def test_coordenadas_identicas_viram_uma_parada():
    pacotes = [
        pacote("BR1", "1018, 834, Casa 01", -26.7119999, -48.6908989, 1, 23),
        pacote("BR2", "1018, 834, Casa 01", -26.7119999, -48.6908989, 2, 23),
        pacote("BR3", "1018, 834, Casa 01", -26.7119999, -48.6908989, 3, 23),
    ]
    paradas = agrupar(pacotes)
    assert len(paradas) == 1
    assert paradas[0].quantidade == 3
    assert paradas[0].endereco == "Rua 1018, 834"


def test_casas_distantes_continuam_separadas():
    pacotes = [
        pacote("BR1", "Rua A, 1", -26.7100000, -48.6900000, 1),
        pacote("BR2", "Rua A, 200", -26.7100000 + GRAU_10M * 6, -48.6900000, 2),
    ]
    assert len(agrupar(pacotes, raio_m=20)) == 2


def test_raio_zero_nao_agrupa_nada():
    pacotes = [
        pacote("BR1", "Rua A, 1", -26.71, -48.69, 1),
        pacote("BR2", "Rua A, 1", -26.71, -48.69, 2),
    ]
    assert len(agrupar(pacotes, raio_m=0)) == 2


def test_nenhuma_parada_excede_o_dobro_do_raio():
    # cinco pacotes em fila, 10 m entre vizinhos: sem encadeamento, a parada
    # não pode engolir a rua inteira.
    pacotes = [
        pacote(f"BR{i}", f"Rua A, {i}", -26.71 + GRAU_10M * i, -48.69, i)
        for i in range(5)
    ]
    paradas = agrupar(pacotes, raio_m=20)
    assert all(diametro_m(p) <= 2 * 20 for p in paradas)
    assert len(paradas) > 1


def test_nenhum_pacote_se_perde_nem_duplica():
    pacotes = [
        pacote(f"BR{i}", f"Rua A, {i}", -26.71 + GRAU_10M * (i % 7), -48.69, i)
        for i in range(30)
    ]
    paradas = agrupar(pacotes)
    codigos = [c for p in paradas for c in p.codigos]
    assert sorted(codigos) == sorted(p.tn for p in pacotes)
    assert len(codigos) == len(set(codigos))


def test_pacote_sem_coordenada_vira_parada_propria():
    pacotes = [
        pacote("BR1", "Rua A, 1", -26.71, -48.69, 1),
        pacote("BR2", "Rua A, 1", None, None, 2),
    ]
    paradas = agrupar(pacotes)
    assert len(paradas) == 2
    assert any(p.latitude is None for p in paradas)


def test_paradas_saem_na_ordem_do_romaneio():
    pacotes = [
        pacote("BR3", "Rua C, 3", -26.7130, -48.69, 30),
        pacote("BR1", "Rua A, 1", -26.7110, -48.69, 10),
        pacote("BR2", "Rua B, 2", -26.7120, -48.69, 20),
    ]
    assert [p.endereco for p in agrupar(pacotes)] == ["Rua A, 1", "Rua B, 2", "Rua C, 3"]


def test_enderecos_vizinhos_viram_complemento():
    pacotes = [
        pacote("BR1", "Rua 1141, 150, Rua lateral da Cirino Cabral", -26.711565, -48.6979866, 5, 5),
        pacote("BR2", "Rua 1141, 177, Casa 02", -26.7113991, -48.6980019, 6, 5),
    ]
    parada = agrupar(pacotes)[0]
    assert parada.endereco == "Rua 1141, 150"
    # o número do vizinho não pode sumir: o motorista entrega nos dois
    assert "Rua 1141, 177" in " / ".join(parada.complementos)


def test_notas_mantem_a_anotacao_sequencia_parada():
    pacotes = [
        pacote("BR1", "Rua Blumenau, 79, Casa 2", -26.7087, -48.6853, 116, 76),
        pacote("BR2", "Rua Blumenau, 79, Casa 2", -26.7087, -48.6853, 117, 76),
    ]
    notas = montar_notas(agrupar(pacotes)[0])
    assert "116, 117; 76;" in notas
    assert "Rua Blumenau, 79" in notas
    assert "2 pacotes" in notas


def test_notas_de_pacote_sem_sequencia():
    # sem Sequence nem Stop no romaneio, a nota não ganha um bloco vazio
    parada = agrupar([pacote("BR1", "Rua A, 1", -26.71, -48.69)])[0]
    assert montar_notas(parada) == "Rua A, 1, Itajuba, Barra Velha"


def test_notas_com_apenas_uma_das_referencias():
    parada = agrupar([pacote("BR1", "Rua A, 1", -26.71, -48.69, sequencia=42)])[0]
    assert "42; -;" in montar_notas(parada)


def test_csv_usa_coordenada_como_endereco_por_padrao():
    parada = agrupar([pacote("BR1", "1016, 88", -26.7105960, -48.6835750, 1, 1)])[0]
    linhas = linhas_csv([parada])
    assert linhas[0] == CABECALHO
    assert linhas[1][0] == "-26.7105960, -48.6835750"
    # o endereço legível não se perde
    assert "Rua 1016, 88" in linhas[1][1]
    assert linhas[1][2] == "1"
    assert linhas[1][3] == "BR1"


def test_csv_em_modo_texto():
    parada = agrupar([pacote("BR1", "1016, 88", -26.71, -48.68, 1, 1)])[0]
    endereco = linhas_csv([parada], modo="texto")[1][0]
    assert endereco.startswith("Rua 1016, 88")
    assert "Barra Velha" in endereco


def test_csv_com_codigos_de_rastreio():
    parada = agrupar([pacote("BR269374893692E", "Rua A, 1", -26.71, -48.68, 1, 1)])[0]
    assert "BR269374893692E" in linhas_csv([parada], com_codigos=True)[1][1]


def test_escrever_csv_devolve_a_contagem():
    pacotes = [pacote(f"BR{i}", f"Rua A, {i}", -26.71 + GRAU_10M * i * 3, -48.69, i) for i in range(4)]
    buffer = io.StringIO()
    total = escrever_csv(buffer, agrupar(pacotes))
    assert total == 4
    assert len(buffer.getvalue().strip().splitlines()) == 5  # cabeçalho + 4


def test_distancia_confere_com_a_escala_conhecida():
    assert distancia_m((-26.71, -48.69), (-26.71 + GRAU_10M, -48.69)) == \
        __import__("pytest").approx(10, abs=0.5)
