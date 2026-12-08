#!/usr/bin/env python
"""Tire de la documentation FPR la liste des variables, noms et libellés, SANS AUCUNE VALEUR.

À lancer sur la machine qui détient la livraison, sur le classeur public qu'elle porte :

    PYTHONPATH=src .venv/bin/python scripts/liste_variables_erfs.py \\
        <le Liste_Variables_FPR_2022.xls du dossier Doc de la livraison> \\
        docs/erfs/liste_variables_fpr_2022.json

Le `.xls` demande xlrd (`.venv/bin/pip install xlrd`) ; un export du classeur en `.xlsx`
ou `.csv` se lit sans lui. Le fichier écrit se relit, puis se commite une fois inscrit par
le propriétaire dans `ERFS_NAME_ALLOWED` (D-761), comme le dictionnaire (D-760).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from impots.erfs.factice import confronter
from impots.erfs.liste_variables import analyser, lire_feuilles


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__)
        return 2
    source, out = Path(argv[1]), Path(argv[2])
    contenu = analyser(lire_feuilles(source), source.name)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(contenu, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for t in contenu["tables"]:
        print(f"{t['table']:18} {len(t['variables'])} variables")
    print(f"non classées : {contenu['non_classees']} ; feuilles sans en-tête : "
          f"{contenu['feuilles_sans_entete']}")
    ecarts = confronter(contenu)
    absents = [e for e in ecarts if e["ecart"] == "absent"]
    print(f"noms provisoires de la factice absents de la liste : {len(absents)}")
    for e in absents:
        print(f"  {e['table']:18} {e['nom']:16} {e['detail']}")
    print(f"écrit : {out} (noms et libellés, aucune valeur de ligne)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
