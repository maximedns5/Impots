#!/usr/bin/env python
"""Écrit le dictionnaire des deux tables FPR (noms, types, libellés), SANS AUCUNE VALEUR.

À lancer sur la machine qui détient la livraison (D-134 : rien d'autre ne la lit) :

    PYTHONPATH=src .venv/bin/python scripts/schema_erfs.py docs/erfs/dictionnaire_fpr_2022.json

Avec `--partiel`, le script écrit les tables présentes et nomme les absentes dans le
fichier (`tables_absentes`), au lieu de refuser : la livraison du propriétaire a perdu sa
table des individus (D-761). Un dictionnaire partiel se complète, il ne se prend pas pour
un dictionnaire entier.

Le fichier écrit ne porte que de la métadonnée publique (D-760) : il se relit, puis se
commite, une fois inscrit par le propriétaire dans `ERFS_NAME_ALLOWED` de
`scripts/check_no_data_committed.py`, qui refuse sinon tout chemin au nom ERFS. Le nombre d'observations de chaque table y figure, comme dans D-135. Sans
`IMPOTS_ERFS_DIR`, le script sort à 0 avec un message : opt-in, hors CI.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from impots.erfs.config import TABLES, ErfsNotConfigured, erfs_dir
from impots.erfs.schema import dictionary


def main(argv: list[str]) -> int:
    partiel = "--partiel" in argv
    argv = [a for a in argv if a != "--partiel"]
    if len(argv) != 2:
        print(__doc__)
        return 2
    try:
        csv_dir = erfs_dir()
        presentes = list(TABLES)
    except ErfsNotConfigured as exc:
        if not partiel:
            print(f"ERFS non lisible en entier, rien à écrire. ({exc})")
            return 0
        presentes = []
        for name in TABLES:
            try:
                csv_dir = erfs_dir((name,))
            except ErfsNotConfigured:
                continue
            presentes.append(name)
        if not presentes:
            print(f"Aucune table FPR lisible, rien à écrire. ({exc})")
            return 0
    stata_dir = csv_dir.parent.parent / "lil-1696.dta" / "Stata"
    tables = []
    for name in presentes:
        stem = Path(name).stem
        tables.append(dictionary(csv_dir / name, stata_dir / f"{stem}.dta"))
    absentes = [Path(n).stem for n in TABLES if n not in presentes]
    contenu = {"livraison": "ERFS 2022 FPR, lil-1696", "tables": tables}
    if absentes:
        contenu["tables_absentes"] = absentes
    out = Path(argv[1])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(contenu, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    for t in tables:
        print(f"{t['table']:18} {len(t['variables'])} variables, {t['observations']} obs")
    for stem in absentes:
        print(f"{stem:18} ABSENTE de la livraison : dictionnaire partiel")
    print(f"écrit : {out} (aucune valeur de ligne)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
