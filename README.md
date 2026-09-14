# Datacaixa-Neo-Enterprise-X

ERP Inteligente com IA para Gestão Empresarial

## Módulos

### [`romaneio-circuit`](src/romaneio_circuit/) — logística de última milha

Converte o romaneio do app SPX Motorista Parceiro em uma rota para o Circuit:
usa a coordenada que o romaneio já traz (para o pino não cair no lugar errado) e
agrupa os pacotes de um mesmo endereço em uma parada só.

```bash
python -m romaneio_circuit romaneio.xlsx -o rota.csv
```

## Desenvolvimento

```bash
python -m pytest
```
