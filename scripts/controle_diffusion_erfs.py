#!/usr/bin/env python
"""Le contrôle de la diffusion de l'ERFS sur la liste des sorties (D-755).

Prouve, sur le dépôt, que chaque canal qui publie lit sa population dans le dépôt (où la
population ERFS n'est jamais écrite), qu'aucun parquet du dépôt ne porte la provenance
ERFS, et que tout fichier marqué ERFS porte un tampon de diffusion valide. Sort à 1 sur la
première faute, avec la liste ; à 0 sinon. Ne lit aucune donnée ERFS.

Usage : `PYTHONPATH=src .venv/bin/python scripts/controle_diffusion_erfs.py`
"""

from __future__ import annotations

import sys

from impots.erfs.diffusion import SORTIES, controler


def main() -> int:
    fautes = controler()
    for s in SORTIES:
        print(f"  {s.nom:14} {s.garde}")
    if fautes:
        print(f"\n{len(fautes)} faute(s) de diffusion :", file=sys.stderr)
        for f in fautes:
            print(f"  - {f}", file=sys.stderr)
        return 1
    print(f"\nDiffusion contrôlée : {len(SORTIES)} sorties, aucune faute.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
