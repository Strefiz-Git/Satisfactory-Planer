#!/usr/bin/env python3
"""Extrai dados do jogo (Docs/en-US.json) e prepara icones por FModel.

Uso:
    python scripts/satisfactory_data.py all
    python scripts/satisfactory_data.py build
    python scripts/satisfactory_data.py scrape --delay 4
    python scripts/satisfactory_data.py images
    python scripts/satisfactory_data.py fmodel CAMINHO_DA_EXPORTACAO

Os dados sao gravados em colecoes fragmentadas sob data/ (ver data/README.md).
Nao descarrega imagens de static.satisfactory-calculator.com (robots.txt: Disallow: /);
os icones vem da extracao dos assets do jogo com FModel.
"""

from __future__ import annotations

import argparse
import sys

from sf_build import write_all
from sf_common import log, read_collection
from sf_docs import find_docs_json
from sf_images import import_fmodel_exports, print_fmodel_steps, refresh_missing
from sf_scrape import scrape_site


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=["all", "build", "scrape", "images", "fmodel"])
    ap.add_argument("export_dir", nargs="?", help="Pasta com PNGs exportados pelo FModel")
    ap.add_argument("--docs", help="Caminho para CommunityResources/Docs/en-US.json")
    ap.add_argument("--delay", type=float, default=4.0,
                    help="Pausa entre pedidos HTTP ao site (robots.txt: 4s)")
    ap.add_argument("--limit", type=int, default=0, help="Limite para testes no scrape")
    ap.add_argument("--details-all", action="store_true",
                    help="Scrapear tambem detalhes de arquitetura/estruturas (~500 paginas)")
    ap.add_argument("--dry-run", action="store_true", help="No fmodel: nao copiar ficheiros")
    args = ap.parse_args()

    if args.command in ("all", "scrape"):
        scrape_site(args.delay, args.limit if args.command == "scrape" else 0, args.details_all)
    if args.command in ("all", "build"):
        catalog, _ = read_collection("site_catalog")
        write_all(find_docs_json(args.docs), catalog)
    if args.command == "images":
        refresh_missing()
        print_fmodel_steps()
    if args.command == "fmodel":
        if not args.export_dir:
            print_fmodel_steps()
            return
        import_fmodel_exports(args.export_dir, args.dry_run)
        if not args.dry_run:
            refresh_missing()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log("Interrompido.")
        sys.exit(1)
