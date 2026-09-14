"""Linha de comando: romaneio .xlsx -> CSV do Circuit."""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .agrupamento import RAIO_PADRAO_M, agrupar, diametro_m
from .circuit import MODO_COORDENADA, MODO_TEXTO, escrever_csv
from .enderecos import normalizar_bairros
from .romaneio import RomaneioInvalido, ler_romaneio


def _argumentos(argv: list[str] | None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="romaneio-circuit",
        description="Converte o romaneio do SPX em um CSV para importar no Circuit.",
    )
    p.add_argument("romaneio", help="planilha .xlsx baixada no app SPX")
    p.add_argument("-o", "--saida", help="arquivo CSV de saída (padrão: stdout)")
    p.add_argument(
        "--endereco",
        choices=[MODO_COORDENADA, MODO_TEXTO],
        default=MODO_COORDENADA,
        help=(
            "o que vai na coluna de endereço: 'coord' usa a coordenada do romaneio "
            "e o pino cai no lugar certo (padrão); 'texto' usa o endereço escrito, "
            "que o Circuit precisa geocodificar"
        ),
    )
    p.add_argument(
        "--raio",
        type=float,
        default=RAIO_PADRAO_M,
        help=(
            f"distância máxima, em metros, para dois pacotes virarem a mesma parada "
            f"(padrão: {RAIO_PADRAO_M:.0f}). Use 0 para não agrupar nada."
        ),
    )
    p.add_argument(
        "--com-codigos",
        action="store_true",
        help="inclui os códigos de rastreio nas notas",
    )
    p.add_argument("-q", "--silencioso", action="store_true", help="não imprime o resumo")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p.parse_args(argv)


def _resumo(pacotes, paradas, raio: float) -> str:
    sem_coord = [p for p in pacotes if not p.tem_coordenada]
    espalhadas = [p for p in paradas if diametro_m(p) > raio]
    linhas = [
        f"pacotes lidos:     {len(pacotes)}",
        f"paradas geradas:   {len(paradas)}",
        f"paradas poupadas:  {len(pacotes) - len(paradas)}",
    ]
    if sem_coord:
        linhas.append(
            f"ATENÇÃO: {len(sem_coord)} pacote(s) sem coordenada no romaneio; "
            "o Circuit vai geocodificar o endereço escrito:"
        )
        linhas += [f"  - {p.tn}: {p.endereco_bruto}" for p in sem_coord]
    if espalhadas:
        linhas.append(f"paradas com pacotes a mais de {raio:.0f} m entre si: {len(espalhadas)}")
    return "\n".join(linhas)


def main(argv: list[str] | None = None) -> int:
    args = _argumentos(argv)

    try:
        pacotes = ler_romaneio(args.romaneio)
    except (RomaneioInvalido, OSError) as erro:
        print(f"erro: {erro}", file=sys.stderr)
        return 1

    mapa = normalizar_bairros([p.bairro_bruto for p in pacotes])
    paradas = agrupar(pacotes, mapa, raio_m=args.raio)

    if args.saida:
        with open(args.saida, "w", encoding="utf-8-sig", newline="") as f:
            escrever_csv(f, paradas, args.endereco, args.com_codigos)
    else:
        escrever_csv(sys.stdout, paradas, args.endereco, args.com_codigos)

    if not args.silencioso:
        print(_resumo(pacotes, paradas, args.raio), file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
