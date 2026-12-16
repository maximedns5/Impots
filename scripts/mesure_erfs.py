#!/usr/bin/env python
"""La mesure de D-745, sur la machine du propriétaire : l'EEC et l'ERFS au même commit.

    PYTHONPATH=src .venv/bin/python scripts/mesure_erfs.py acceptation <dossier hors dépôt>
    PYTHONPATH=src .venv/bin/python scripts/mesure_erfs.py tout <dossier hors dépôt>
    PYTHONPATH=src .venv/bin/python scripts/mesure_erfs.py publier <résultat.json> D-<n>

`acceptation` d'abord, seule : son résultat entre dans sa D-entrée (D-747) avant toute
autre mesure (D-745, `docs/PHASE1C_ERFS.md` § 6). Puis `tout`. Le dossier reçoit le
résultat et les passes des juges ; il est refusé dans le dépôt (D-755). La population ERFS
est construite par `erfs.construire` sur la livraison configurée (`IMPOTS_ERFS_DIR`), et
refusée tant qu'une colonne du contrat est à brancher. Une passe à la fois, détachée
(`setsid nohup … &`). Rien n'est publié par ces deux étapes.

`publier` (D-752) lit un résultat et passe chacun de ses tableaux par `diffusion.liberer`,
sous la décision de publication D-<n> du propriétaire, au plancher de D-745 : les tableaux
libérés s'écrivent dans `reports/erfs/`, les autres sont retenus entiers et leur raison
s'affiche ici, sans s'écrire. Sans décision inscrite dans `DECISIONS_DE_PUBLICATION`, tout
est retenu.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from impots.erfs import construire, mesure


def publier(resultat: Path, decision: str) -> int:
    r = json.loads(resultat.read_text(encoding="utf-8"))
    pub = mesure.publier(r, decision, mesure.ROOT / "reports" / "erfs")
    for chemin in pub["ecrits"]:
        print(f"libéré : {chemin}")
    for x in pub["retenus"]:
        print(f"retenu : {x['tableau']} — {x['raison']}")
    return 0 if pub["ecrits"] else 1


def main(argv: list[str]) -> int:
    if len(argv) == 4 and argv[1] == "publier":
        return publier(Path(argv[2]).expanduser().resolve(), argv[3])
    if len(argv) != 3 or argv[1] not in ("acceptation", "tout"):
        print(__doc__)
        return 2
    etape, dossier = argv[1], Path(argv[2]).expanduser().resolve()
    t0 = time.perf_counter()
    population = construire.construire()
    construire.verifier_pret(population)
    sources = [mesure.source_eec(), mesure.source_erfs(population)]
    observe = None if etape == "acceptation" else mesure.observe_erfs(population)
    resultat = mesure.mesurer(sources, observe, dossier / "passes",
                              acceptation_seule=etape == "acceptation")
    chemin = mesure.ecrire_local(resultat, dossier / f"mesure_d745_{etape}.json")
    print(f"écrit : {chemin} ({time.perf_counter() - t0:.0f} s) — sur cette machine "
          f"seulement ; rien n'en sort que par `diffusion.liberer` (D-755)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
