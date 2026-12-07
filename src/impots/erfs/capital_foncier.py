"""Le capital, le foncier et les pensions alimentaires reçues de l'ERFS, vers le moteur (D-736).

La population EEC n'a aucun revenu du capital observé : `population.capital` l'impute par
foyer, en dépensant le tableau 2 de DGFiP n° 41 (D-248), et le foncier n'y est pas du tout.
L'ERFS les observe, déclarés, sur les mêmes personnes (`rcapi`, `zfoni`, noms provisoires,
D-731). Ce module les met sous la forme que le moteur lit déjà, sans rien imputer :

* **le capital** en trois cases de la 2042, 2DC (dividendes), 2TR (produits de placement à
  revenu fixe), 2TS (autres revenus distribués), en colonnes par personne
  (`CAPITAL`), puis en assiettes par foyer (`bases_foyers`), au format des
  `capital_bases` de `to_openfisca.build_simulation` (D-248) ;
* **le foncier** en case 4BA (revenus fonciers nets), même chemin ;
* **la pension alimentaire reçue** en `menages.PENSION_PERCUE`, la colonne que
  `to_openfisca._set_menages_inputs` écrit déjà sur `pensions_alimentaires_percues`. Elle
  compte pour le but : l'ASF se règle sur la pension que le parent isolé reçoit, et c'est
  l'une des deux prestations que le modèle sert trois fois trop (D-714).

LES RÈGLES, CHACUNE UNE HYPOTHÈSE QUE LE DICTIONNAIRE OU LA DOCUMENTATION FPR TRANCHERA :

* **la répartition du capital entre les trois cases** suit les parts nationales des
  cases de l'année des revenus (2022), lues par `population.capital.composition` dans les
  déclarations nationales de la DGFiP, et ramenées aux trois cases de revenus de capitaux
  mobiliers. La plus-value (3VG) n'en est pas un, elle reste vide tant qu'une variable de
  plus-values n'est pas confirmée. Chaque personne a donc la composition nationale :
  c'est l'artefact 2 de D-248, et il ne touche que ce qui distingue les cases (l'abattement
  de 40 % des dividendes au barème, le PFU n'y voyant rien) ;
* **le foncier déclaré est un revenu net**, case 4BA : si l'ERFS donnait pour le
  micro-foncier les recettes brutes, il faudrait la case 4BE et son abattement de 30 % ;
* **une perte est nulle**, comme pour les indépendants (D-734) : un déficit foncier (4BB,
  4BC) ou de capitaux n'est pas câblé. Il reste dans les colonnes `*_declare`, compté ;
* **les assiettes sont portées par le foyer de la personne**, sommées par foyer.

CE QUE LA PASSE DEVRA FAIRE. Passer `bases_foyers(...)` en `capital_bases` à
`build_simulation`, et **ne pas lancer l'imputation du capital** du runner
(`impute_capital`) : elle ajouterait l'assiette de DGFiP n° 41 à l'assiette observée.
"""

from __future__ import annotations

import numpy as np
import polars as pl

#: Colonne par personne → case de la 2042 qu'elle alimente.
CAPITAL: dict[str, str] = {
    "capital_2dc_annuel": "f2dc",
    "capital_2tr_annuel": "f2tr",
    "capital_2ts_annuel": "f2ts",
}
FONCIER: dict[str, str] = {"foncier_4ba_annuel": "f4ba"}
#: Les cases de revenus de capitaux mobiliers : celles de `population.capital.CASES`
#: moins la plus-value.
CASES_RCM = tuple(CAPITAL.values())


class CompositionInvalide(ValueError):
    """Des parts qui ne couvrent pas exactement les cases, ou qui ne somment pas à un."""


def composition_rcm(annee: int) -> dict[str, float]:
    """Les parts nationales de 2DC, 2TR et 2TS de `annee`, ramenées à un (DGFiP, 2042)."""
    from impots.population.capital import composition

    parts = composition(year=annee)
    total = sum(parts[c] for c in CASES_RCM)
    return {c: parts[c] / total for c in CASES_RCM}


def attacher_capital_foncier(personnes: pl.DataFrame, composition: dict[str, float]
                             ) -> tuple[pl.DataFrame, dict]:
    """Les colonnes du capital par case, du foncier et de la pension reçue ; (cadre, stats)."""
    from impots.population.menages import PENSION_PERCUE

    if set(composition) != set(CASES_RCM):
        raise CompositionInvalide(f"cases {sorted(composition)}, attendues {CASES_RCM}")
    if abs(sum(composition.values()) - 1.0) > 1e-9 or min(composition.values()) < 0:
        raise CompositionInvalide(f"parts {composition} : positives et de somme un")
    capital = personnes["revenu_capitaux_declare"].to_numpy().astype(np.float64)
    foncier = personnes["revenu_foncier_declare"].to_numpy().astype(np.float64)
    pension = personnes["pension_alimentaire_recue"].to_numpy().astype(np.float64)
    cadre = personnes.with_columns(
        *(pl.Series(colonne, np.clip(capital, 0, None) * composition[case])
          for colonne, case in CAPITAL.items()),
        pl.Series("foncier_4ba_annuel", np.clip(foncier, 0, None)),
        pl.Series(PENSION_PERCUE, np.clip(pension, 0, None)),
    )
    stats = {
        "composition_capital": dict(composition),
        "detenteurs_capital": int((capital > 0).sum()),
        "proprietaires_bailleurs": int((foncier > 0).sum()),
        "pertes_capital": float(-np.clip(capital, None, 0).sum()),
        "deficits_fonciers": int((foncier < 0).sum()),
        "deficit_foncier": float(-np.clip(foncier, None, 0).sum()),
        "pensions_recues": int((pension > 0).sum()),
        "pensions_negatives": int((pension < 0).sum()),
    }
    return cadre, stats


def bases_foyers(personnes: pl.DataFrame) -> dict[str, np.ndarray]:
    """{case: assiette par foyer}, dans l'ordre des `foyer_id` triés : les `capital_bases`
    de `to_openfisca.build_simulation`, qui les écrit sur toute l'histoire (D-248)."""
    colonnes = {**CAPITAL, **FONCIER}
    par_foyer = (personnes.group_by("foyer_id").agg(pl.col(c).sum() for c in colonnes)
                 .sort("foyer_id"))
    return {case: par_foyer[colonne].to_numpy().astype(np.float64)
            for colonne, case in colonnes.items()}
