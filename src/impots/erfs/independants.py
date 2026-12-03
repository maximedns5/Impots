"""Les indépendants de l'ERFS : le revenu et le régime, lus du déclaré (D-734).

Au squelette EEC, l'indépendant est tiré : son secteur sur la NAF, micro ou classique aux
parts publiées, son revenu sur les quantiles de l'Insee, puis calé sur la masse publiée
(`incomes.attach_self_employment`). L'ERFS **observe** son revenu, par catégorie fiscale :
bénéfices agricoles (`zragi`), industriels et commerciaux (`zrici`), non commerciaux
(`zrnci`), noms provisoires (D-731). Ce module en fait les deux colonnes du contrat que le
moteur lit : `revenu_non_salarie_annuel` et `regime_non_salarie`. Rien n'est tiré, rien
n'est calé.

LES RÈGLES, CHACUNE DITE :

* **est indépendant** qui déclare un montant non nul dans une des trois catégories, perte
  comprise ;
* **le régime suit la catégorie** du plus grand montant en valeur absolue (à égalité :
  agricole, puis BIC, puis BNC) ; une personne en déclare-t-elle deux, elle est comptée
  (`plusieurs_categories`) et tout son revenu va dans la case de la première ;
* **le régime est le réel**, `reel_ba`, `reel_bic` ou `reel_bnc` : le dictionnaire ne dit
  pas encore si l'ERFS porte le régime fiscal. C'est l'hypothèse qui touche le moins
  l'impôt sur le revenu, à une condition à vérifier dans la documentation FPR : que le
  montant d'un micro-entrepreneur y soit **après** l'abattement forfaitaire. Le moteur
  impose alors le même revenu. Les cotisations et la CSG, elles, diffèrent : un
  micro-entrepreneur cotise sur son chiffre d'affaires, et le versement libératoire
  n'est pas vu ;
* **une perte est un revenu nul**, comme au squelette (« no deficit is set against other
  income ») : le revenu est la somme des montants positifs. Les pertes restent dans les
  colonnes `*_declare` et sont comptées (`deficitaires`, `pertes`) ;
* **aucun gérant majoritaire** : sa rémunération se déclare en salaire (art. 62 du CGI,
  case 1GB), donc l'ERFS la porte déjà dans le salaire déclaré, inversé en brut par
  `brut.py`. La conversion que fait le squelette EEC n'a pas lieu d'être.

LE SECTEUR reste à brancher pour le BIC et le BNC : `to_openfisca` en tire la catégorie de
cotisant d'un réel (artisan, commerçant, profession libérale), et il lui faut la NAF et la
PCS, que `incomes._sector_cells` lira dès que le dictionnaire les aura nommées. Faute du
secteur, le cadre n'est pas prêt pour le moteur (`construire.verifier_pret`).
"""

from __future__ import annotations

import numpy as np
import polars as pl

#: Colonne du déclaré → régime réel, dans l'ordre qui tranche les égalités.
CATEGORIES: tuple[tuple[str, str], ...] = (
    ("benefice_agricole_declare", "reel_ba"),
    ("bic_declare", "reel_bic"),
    ("bnc_declare", "reel_bnc"),
)


def attacher_independants(personnes: pl.DataFrame) -> tuple[pl.DataFrame, dict]:
    """`revenu_non_salarie_annuel` et `regime_non_salarie`, lus du déclaré ; (cadre, stats)."""
    montants = np.column_stack([personnes[c].to_numpy().astype(np.float64)
                                for c, _ in CATEGORIES])
    independant = (montants != 0).any(axis=1)
    rang = np.argmax(np.abs(montants), axis=1)       # argmax rend le premier à égalité
    regimes = np.array([r for _, r in CATEGORIES], dtype=object)
    regime = np.where(independant, regimes[rang], None)
    revenu = np.clip(montants, 0.0, None).sum(axis=1)
    pertes = np.clip(montants, None, 0.0).sum(axis=1)

    cadre = personnes.with_columns(
        pl.Series("revenu_non_salarie_annuel", revenu, dtype=pl.Float64),
        pl.Series("regime_non_salarie", regime.tolist(), dtype=pl.String),
    )
    stats = {
        "independants": int(independant.sum()),
        "par_regime": {r: int((regime == r).sum()) for _, r in CATEGORIES},
        "plusieurs_categories": int(((montants != 0).sum(axis=1) > 1).sum()),
        "deficitaires": int((pertes < 0).sum()),
        "pertes": float(-pertes.sum()),
        "revenu_nul": int((independant & (revenu == 0)).sum()),
    }
    return cadre, stats
