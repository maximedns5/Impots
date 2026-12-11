"""Compléter la population FACTICE pour que le moteur tourne dessus, et elle seule (D-749).

Le constructeur laisse quinze colonnes du contrat à brancher (D-732), et `verifier_pret`
refuse le moteur tant qu'il en manque une. Sur l'ERFS, elles attendent le dictionnaire.
Sur la factice, le code de la mesure doit pourtant tourner de bout en bout dans la CI.
Cette fonction les remplit, **sur la factice seulement**, de valeurs d'essai déclarées
ici, une par colonne. Elle refuse une population dont la livraison ne porte pas le
marqueur `factice.MARQUEUR`, que seule `factice.ecrire_livraison` écrit : la vraie
livraison ne le porte pas, et une valeur d'essai ne s'y substitue jamais à une variable
non branchée.
"""

from __future__ import annotations

from dataclasses import replace

import polars as pl

from impots.erfs.construire import PopulationErfs, a_brancher


class EssaiRefuse(RuntimeError):
    """Une valeur d'essai allait remplir une population qui n'est pas la factice."""


#: Les valeurs d'essai, colonne par colonne : arbitraires, choisies pour que le moteur
#: tourne, sans prétention de réalisme.
VALEURS: dict[str, object] = {
    "region": "metropole",
    "statut_occupation": "locataire_vide",
    "zone_apl": "zone_2",
    "departement": None,
    "pcs": "employe",
    "secteur_public": False,
    "fonction_publique": None,
    "titulaire": False,
    "particulier_employeur": False,
    "quotite_travail": 1.0,
    "loyer_mensuel": 600.0,
    "part_salaire_exoneree": 0.0,
    "part_salaire_hors_assiette_cotisations": 0.0,
    "mois_travailles": 4095,
}
#: Le secteur d'un indépendant au réel, par régime : une ligne de l'Insee qui a la bonne
#: nature (BIC ou BNC), pour la catégorie de cotisant de `to_openfisca`.
SECTEUR_PAR_REGIME = {"reel_bic": "industrie", "reel_bnc": "conseil",
                      "reel_ba": "agriculture"}


def completer_pour_essai(population: PopulationErfs) -> PopulationErfs:
    """La population factice, ses colonnes à brancher remplies de valeurs d'essai."""
    if population.stats.get("factice") is not True:
        raise EssaiRefuse(
            "population sans le marqueur de la factice : une valeur d'essai ne remplit "
            "jamais une population réelle, ses colonnes attendent le dictionnaire (D-732)")
    manquantes = [c for c in a_brancher() if c not in population.personnes.columns]
    connues = set(VALEURS) | {"secteur_non_salarie"}
    if set(manquantes) - connues:
        raise EssaiRefuse(f"pas de valeur d'essai pour {sorted(set(manquantes) - connues)}")
    personnes = population.personnes.with_columns(
        pl.lit(VALEURS[c]).alias(c) for c in manquantes if c in VALEURS)
    if "secteur_non_salarie" in manquantes:
        personnes = personnes.with_columns(
            pl.col("regime_non_salarie").replace_strict(SECTEUR_PAR_REGIME, default=None,
                                                         return_dtype=pl.String)
            .alias("secteur_non_salarie"))
    from impots.population.build import SCHEMA

    personnes = personnes.with_columns(
        pl.col(c).cast(t) for c, t in SCHEMA.items() if c in personnes.columns)
    stats = {**population.stats, "complete_pour_essai": sorted(manquantes)}
    return replace(population, personnes=personnes, stats=stats)
