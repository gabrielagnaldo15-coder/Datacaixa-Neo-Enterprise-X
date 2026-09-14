# romaneio-circuit

Converte o romaneio do **SPX Motorista Parceiro** em um CSV pronto para importar
no **Circuit**.

## O problema

Importar o romaneio direto no Circuit dá errado de duas formas ao mesmo tempo.

**1. Os pinos caem no lugar errado.** O campo de endereço do romaneio é digitado
pelo destinatário, e em Barra Velha muita rua é numerada. Chegam coisas assim:

    1016, 88, Casa 2
    rua mil cento e cinquenta e quatro, 70, Casa azul
    1143 ou Antônio Honório de Souza, 410, Casa 02 de esquina de madeira

O Circuit não tem como geocodificar isso e chuta o pino. Mas o romaneio já traz
`Latitude` e `Longitude` conferidas pelo SPX — a coordenada certa estava no
arquivo o tempo todo, sem ninguém usar.

**2. Sobram paradas.** Cada linha do romaneio é um pacote, não um endereço. No
romaneio `AT202609139QAXY` isso virou 123 paradas no Circuit para 88 lugares
reais: cinco pacotes na Rua 1018, 834 eram cinco paradas, e o app somava tempo
de entrega em cada uma.

## O que a ferramenta faz

- usa a **coordenada do romaneio** como endereço, então o pino cai onde o SPX
  mandou (o endereço escrito vai para as notas, para ler na porta);
- **agrupa por proximidade** os pacotes do mesmo lugar, com raio explícito;
- **normaliza o endereço** para as notas: `mil cento e cinquenta e quatro` vira
  `Rua 1154`, `1016` vira `Rua 1016`, apelidos de rua viram complemento;
- mantém nas notas a anotação `sequência; parada;` — a mesma que se fazia à mão;
- unifica as grafias do bairro (`Itajuba`, `Itajubá ll`, `Irajuba`...).

## Uso

```bash
python -m romaneio_circuit 14-09-2026_FULANO.xlsx -o rota.csv
```

```
pacotes lidos:     123
paradas geradas:   88
paradas poupadas:  35
```

Depois é só importar `rota.csv` no Circuit e mandar otimizar.

### Opções

| Opção | Para quê |
|---|---|
| `-o, --saida` | arquivo de saída (sem isso, sai na tela) |
| `--endereco coord` | coordenada no campo de endereço — **padrão**, é o que acerta o pino |
| `--endereco texto` | endereço escrito; só use se preferir que o Circuit geocodifique |
| `--raio N` | metros para dois pacotes virarem a mesma parada (padrão: 20; `0` não agrupa) |
| `--com-codigos` | inclui os códigos de rastreio nas notas |
| `-q, --silencioso` | não imprime o resumo |

### Sobre o `--raio`

O padrão de 20 m junta o que é o mesmo portão e separa o que não é. O
agrupamento é por **âncora**, não por encadeamento: o diâmetro de uma parada
nunca passa de 2× o raio, então uma rua com casas encostadas não vira uma parada
só.

Aumentar o raio economiza paradas e afasta o pino da porta. Vale notar que a
coluna `Stop` do próprio SPX chega a juntar pacotes a 58 m de distância, em ruas
diferentes — por isso ela não é usada para agrupar, só é transportada para as
notas.

## Colunas geradas

`Address`, `Notes`, `Package count`, `Order ID`, `Latitude`, `Longitude`.

## Formato do romaneio

A planilha é lida pelo cabeçalho, não por posição de coluna (a comparação ignora
acento e caixa). São obrigatórias `SPX TN` e `Destination Address`; as demais
(`Sequence`, `Stop`, `Bairro`, `City`, `Zipcode/Postal code`, `Latitude`,
`Longitude`, `AT ID`) entram quando existem. Células com `-` contam como vazias.

O leitor de `.xlsx` é próprio, feito com a biblioteca padrão — **o projeto não
tem dependências** para rodar.

## Testes

```bash
python -m pytest
```
