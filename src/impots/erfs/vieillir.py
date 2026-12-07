"""Le vieillissement de la population ERFS, de 2022 à 2024, par les indices constatés (D-735).

L'ERFS 2022 porte les revenus de 2022 ; le moteur chiffre la loi de 2024. Ce module fait
passer les montants d'une année à l'autre **par la mécanique du projet**, rien de neuf :
`uprating.UPRATED` dit quelle colonne vieillit sur quel indice (les salaires, le chômage et
le revenu des indépendants sur le salaire moyen par tête, les retraites sur la
revalorisation des pensions, les loyers sur les prix), `uprating.Uprating` enchaîne les
taux année par année, et `hypotheses.vieillissement_menages("insee_constate", 2022, 2024)`
les lit dans les sources manifestées (D-362, D-738) : le salaire par tête, D11 sur l'emploi
salarié des comptes nationaux ; les prix, l'IPC hors tabac ; les pensions, la
revalorisation des pensions liquidées de la Drees, en moyenne annuelle.

L'ORDRE : ON VIEILLIT LES BRUTS. Le déclaré de 2022 est d'abord inversé au barème de 2022
(D-733), puis le brut est vieilli. L'inverse, vieillir le déclaré puis l'inverser au barème
de 2024, appliquerait au net imposable un indice mesuré sur le brut (D11 compte les
salaires bruts) : la différence est la variation des cotisations entre les deux années, et
elle n'a pas de raison d'être dans l'indice. C'est aussi la convention de la population EEC.

CE QUI NE BOUGE PAS, comme dans `uprating` et pour les mêmes raisons : les lignes, la
structure, les âges, les poids. C'est la France de 2022 avec l'argent de 2024 ; la phrase
d'`uprating.caveat` voyage avec le cadre (`stats["vieillissement"]["avertissement"]`).
Ne vieillissent pas non plus :

* les colonnes `*_declare`, qui restent le déclaré de 2022, ce que l'ERFS observe ;
* les prestations observées et le revenu disponible des ménages, qui sont des
  comparateurs de 2022 et se comparent en 2022 (ou se vieillissent avec le juge qui les
  lit, pas ici).

UNE COLONNE MONÉTAIRE ABSENTE N'EST PAS SAUTÉE EN SILENCE. `uprating.uprate` refuse un cadre
auquel il manque une colonne d'`UPRATED`. Le cadre ERFS en manque une par construction, le
loyer, encore à brancher (D-732) : elle est admise **parce que** le registre la dit à
brancher, et nommée dans `stats`. Toute autre absence lève. Le loyer sera vieilli dès qu'il
sera là, sans toucher à ce module.
"""

from __future__ import annotations

from dataclasses import replace

import polars as pl

from impots import uprating as up
from impots.erfs.capital_foncier import CAPITAL, FONCIER
from impots.erfs.construire import ANNEE_REVENUS, PopulationErfs, a_brancher
from impots.population.menages import INDICES as INDICES_MENAGES
from impots.population.menages import PENSION_PERCUE

#: Les montants du cadre ERFS hors du contrat d'`uprating`, et leur indice (D-736) : le
#: capital sur le salaire par tête, comme l'assiette imputée de la population EEC
#: (`capital_index`, D-249) ; le foncier sur les prix, comme le loyer ; la pension
#: alimentaire reçue sur l'indice que lui donne `menages.INDICES`.
AUTRES_MONTANTS: dict[str, str] = {
    **dict.fromkeys(CAPITAL, "wage"),
    **dict.fromkeys(FONCIER, "price"),
    PENSION_PERCUE: INDICES_MENAGES[PENSION_PERCUE],
}


class VieillissementRefuse(RuntimeError):
    """Le vieillissement demandé déformerait la population sans le dire."""


def vieillir(population: PopulationErfs, annee: int, uprating: up.Uprating
             ) -> PopulationErfs:
    """La population ERFS aux montants de `annee`, sur les indices déclarés de `uprating`."""
    depart = population.stats.get("annee_des_montants", ANNEE_REVENUS)
    if uprating.base_year != depart:
        raise VieillissementRefuse(
            f"des indices partant de {uprating.base_year} pour des montants de {depart}")
    personnes = population.personnes
    attendues = a_brancher()
    absentes = [c for c in up.UPRATED if c not in personnes.columns]
    inexpliquees = [c for c in absentes if c not in attendues]
    if inexpliquees:
        raise VieillissementRefuse(
            f"colonnes monétaires absentes et non inscrites à brancher : {inexpliquees}")
    facteurs = {kind: uprating.factor(kind, annee) for kind in up.KINDS}
    manquants = [c for c in AUTRES_MONTANTS if c not in personnes.columns]
    if manquants:
        raise VieillissementRefuse(f"montants du cadre ERFS absents : {manquants}")
    vieillies = {c: k for c, k in up.UPRATED.items() if c in personnes.columns}
    vieillies |= AUTRES_MONTANTS
    personnes = personnes.with_columns(
        (pl.col(c) * facteurs[k]).alias(c) for c, k in vieillies.items())
    stats = dict(population.stats)
    stats["annee_des_montants"] = annee
    stats["vieillissement"] = {
        "de": depart, "vers": annee, "source": uprating.source,
        "facteur_salaires": facteurs["wage"], "facteur_prix": facteurs["price"],
        "facteur_pensions": facteurs["pension"],
        "colonnes": vieillies,
        "a_brancher_non_vieillies": absentes,
        "restent_de": {"*_declare": depart, "menages": depart},
        "avertissement": up.caveat(annee, uprating),
    }
    return replace(population, personnes=personnes, stats=stats)


def vieillir_insee(population: PopulationErfs, annee: int = 2024) -> PopulationErfs:
    """Le vieillissement aux indices constatés, lus dans les sources manifestées : ceux de
    l'Insee pour les salaires et les prix, celui de la Drees pour les retraites (D-738)."""
    from impots.hypotheses import vieillissement_menages

    depart = population.stats.get("annee_des_montants", ANNEE_REVENUS)
    uprating, _ = vieillissement_menages("insee_constate", depart, annee)
    if uprating is None:
        return population
    return vieillir(population, annee, uprating)
