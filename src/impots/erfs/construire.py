"""Le constructeur de la population sur l'ERFS 2022, premier pas : lire et structurer (D-732).

Le volet 1 du but 31 (`erfs-pop`) : un constructeur neuf, à côté de `skeleton.py` et
d'`incomes.py` qui restent pour l'EEC, qui lit les deux tables FPR et en fait des personnes
au contrat de `population.build.SCHEMA`. Il s'écrit et se teste sur la factice
(`impots.erfs.factice`, D-731) ; il tourne sur l'ERFS chez le propriétaire seulement.

CE PREMIER PAS FAIT TROIS CHOSES.

1. **Lire**, par les noms provisoires de `factice.SCHEMA`, retrouvés à la casse près par
   `factice.colonne()` (D-135), en ne chargeant que les colonnes utiles. Les incohérences
   lèvent : un ménage en double, un individu sans ménage, un ménage sans individu, zéro ou
   deux personnes de référence, deux conjoints, un poids nul ou négatif, un identifiant,
   un âge ou un sexe vide. Un montant vide est lu comme zéro, et **compté** dans
   `stats["montants_vides"]` : sur la vraie table, ce compte se lit avant toute passe.
2. **Structurer** avec les règles mêmes du squelette EEC, pour que les deux populations
   aient les mêmes ménages, foyers et familles : `skeleton._assign_units` (une unité pour la
   référence, son conjoint et les enfants rattachables, une par autre adulte, D-013 ; le
   cas T), puis `logement.lodging`. Ce que l'EEC devait inférer, l'ERFS le donne : le lien
   à la personne de référence (`lprm`) dit qui est conjoint et qui est enfant, l'âge est
   exact. Un enfant est rattachable comme au squelette (moins de 21 ans, ou moins de 25 et
   sans emploi).
3. **Tenir le registre** `BRANCHEMENTS` : chaque colonne de `build.SCHEMA` y est « lue »
   (une variable ERFS, directement), « construite » (une règle sur des variables lues), ou
   « à brancher », avec sa raison. **Aucune colonne à brancher n'est remplie d'une valeur
   par défaut** : elle manque au cadre, et `verifier_pret()` refuse de le passer au moteur
   tant qu'il en manque une. C'est la règle du projet, pas de valeur substituée.

LES BRUTS (D-733). Le salaire et le chômage déclarés sont inversés par le barème de 2022
(`brut.attacher_bruts`), avec les hypothèses que ce module énumère.

LES INDÉPENDANTS (D-734). Leur revenu et leur régime sont lus du déclaré
(`independants.attacher_independants`) ; leur secteur attend la NAF.

CE QUE CE PAS NE FAIT PAS, ET QUI SUIT. Le secteur des indépendants ; le logement et la région, dont les variables FPR sont à
confirmer par le dictionnaire ; les foyers déclarés, si l'ERFS porte l'identifiant des
déclarations (ici, le foyer suit la règle du squelette, sans tirage : pas d'union libre
séparée, tout enfant rattachable est rattaché) ; le vieillissement de 2022 à 2024 par des
indices observés ; le câblage du capital et du foncier (`revenus_capitaux_*`, colonne A4).
Les montants déclarés sont gardés à part (`*_declare`) pour ces pas-là.

LES PRESTATIONS OBSERVÉES ne vont pas aux personnes : le moteur les calcule. Elles restent
au ménage, dans `PopulationErfs.menages`, avec le revenu disponible : ce sont les
comparateurs du but (J4, l'ASF ; J5, l'Aspa ; D-714, D-719).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import polars as pl

from impots.erfs import factice
from impots.erfs.brut import attacher_bruts
from impots.erfs.capital_foncier import attacher_capital_foncier, composition_rcm
from impots.erfs.config import TABLES, erfs_dir
from impots.erfs.independants import attacher_independants
from impots.erfs.schema import csv_names

#: Les catégories de revenus déclarés, nom ERFS provisoire → colonne gardée à part.
DECLARES: dict[str, str] = {
    "zsali": "salaire_declare",
    "zchoi": "chomage_declare",
    "zrsti": "retraite_declaree",
    "zalri": "pension_alimentaire_recue",
    "zragi": "benefice_agricole_declare",
    "zrici": "bic_declare",
    "zrnci": "bnc_declare",
    "zfoni": "revenu_foncier_declare",
    "rcapi": "revenu_capitaux_declare",
}

#: Les colonnes que `brut.attacher_bruts` ajoute après la structure.
BRUTS = ("salaire_brut_annuel", "chomage_annuel")
#: Celles que `independants.attacher_independants` ajoute (D-734).
INDEPENDANTS = ("revenu_non_salarie_annuel", "regime_non_salarie")

#: Le statut d'activité : les codes de la factice, ceux du squelette EEC (`ACTEU`).
ACTIVITE = {1: "employed", 2: "unemployed", 3: "inactive"}
SEXE = {1: "male", 2: "female"}
#: Comme au squelette : un enfant de moins de 15 ans est « student ».
AGE_ELEVE = 15
#: L'année des revenus de l'ERFS 2022, dont le barème inverse le déclaré (D-733).
ANNEE_REVENUS = 2022
#: La catégorie de salarié de l'inversion, la même pour tous tant que la PCS et
#: l'employeur public ne sont pas branchés (D-733).
CATEGORIE_SALARIE = "prive_non_cadre"
#: Le rattachement au foyer, les bornes du squelette (art. 196 B CGI).
RATTACHEMENT_AGE, RATTACHEMENT_MAX_AGE = 21, 25


@dataclass(frozen=True)
class Branchement:
    colonne: str
    etat: str        # lue, construite, à brancher
    source: str
    raison: str = ""


_L, _C, _B = "lue", "construite", "à brancher"

BRANCHEMENTS: tuple[Branchement, ...] = (
    Branchement("person_id", _C, "noindiv", "l'identifiant de l'individu, entier"),
    Branchement("household_id", _C, "ident", "l'identifiant du ménage, en texte"),
    Branchement("foyer_id", _C, "lprm, âge, statut", "règle du squelette (_assign_units)"),
    Branchement("famille_id", _C, "lprm, âge, statut", "règle du squelette (_assign_units)"),
    Branchement("weight", _L, "wpri"),
    Branchement("age", _L, "age"),
    Branchement("sex", _L, "sexe"),
    Branchement("region", _B, "", "variable FPR de la région à confirmer"),
    Branchement("role_menage", _C, "lprm", "1 référence, 2 conjoint, 3 enfant rattachable"),
    Branchement("role_foyer", _C, "lprm", "règle du squelette"),
    Branchement("role_famille", _C, "lprm", "règle du squelette"),
    Branchement("statut_activite", _L, "acteu", "moins de 15 ans : student"),
    Branchement("statut_occupation", _B, "", "statut d'occupation du logement à confirmer"),
    Branchement("zone_apl", _B, "", "tirée au squelette ; à lire ou tirer, à décider"),
    Branchement("departement", _B, "", "variable FPR à confirmer"),
    Branchement("aide_logement_heberge", _C, "unités, typmen", "logement.lodging"),
    Branchement("colocation", _C, "unités, typmen", "logement.lodging"),
    Branchement("is_salarie", _C, "acteu, zsali",
                "occupé et un salaire déclaré ; le statut d'emploi FPR est à confirmer"),
    Branchement("pcs", _B, "", "variable FPR de la PCS à confirmer"),
    Branchement("secteur_public", _B, "", "employeur public : variable FPR à confirmer"),
    Branchement("fonction_publique", _B, "", "versant de la fonction publique à confirmer"),
    Branchement("titulaire", _B, "", "statut détaillé à confirmer"),
    Branchement("particulier_employeur", _B, "", "nature de l'employeur à confirmer"),
    Branchement("quotite_travail", _B, "", "temps partiel à confirmer"),
    Branchement("parent_isole", _C, "foyer, couple", "le cas T du squelette"),
    Branchement("synthetic", _C, "", "personne de l'enquête : faux pour tous"),
    Branchement("salaire_brut_annuel", _C, "zsali",
                "le net imposable déclaré, inversé par le barème de 2022 (brut.py, D-733)"),
    Branchement("pension_annuelle", _L, "zrsti",
                "la colonne est déclarée par construction (D-176) : lue telle quelle"),
    Branchement("chomage_annuel", _C, "zchoi",
                "l'imposable déclaré, inversé par le barème de 2022 (brut.py, D-733)"),
    Branchement("loyer_mensuel", _B, "", "loyer FPR à confirmer"),
    Branchement("revenu_non_salarie_annuel", _C, "zragi, zrici, zrnci",
                "la somme des montants positifs ; une perte est nulle (independants.py)"),
    Branchement("regime_non_salarie", _C, "zragi, zrici, zrnci",
                "le réel de la catégorie du plus grand montant (independants.py, D-734)"),
    Branchement("secteur_non_salarie", _B, "",
                "la NAF et la PCS FPR à confirmer ; incomes._sector_cells les lira"),
    Branchement("part_salaire_exoneree", _B, "", "règle de l'EEC à reprendre ou non"),
    Branchement("part_salaire_hors_assiette_cotisations", _B, "", "idem, D-499"),
    Branchement("mois_travailles", _B, "", "calendrier d'activité FPR à confirmer"),
)


class ErfsIncoherente(ValueError):
    """Les tables lues se contredisent. Rien n'est construit sur elles."""


@dataclass(frozen=True)
class PopulationErfs:
    personnes: pl.DataFrame
    menages: pl.DataFrame
    stats: dict


def a_brancher() -> list[str]:
    return [b.colonne for b in BRANCHEMENTS if b.etat == _B]


def verifier_pret(population: PopulationErfs) -> None:
    """Refuse un cadre auquel il manque une colonne du contrat : rien n'est rempli par défaut."""
    from impots.population.build import SCHEMA

    manque = [c for c in SCHEMA if c not in population.personnes.columns]
    if manque:
        raise ErfsIncoherente(f"{len(manque)} colonne(s) du contrat encore à brancher : "
                              f"{manque}")


# ------------------------------------------------------------------------------ la lecture

_TYPES = {"byte": pl.Int64, "int": pl.Int64, "long": pl.Int64, "double": pl.Float64}


def _lire_table(chemin: Path, table: str) -> tuple[pl.DataFrame, int]:
    """Les variables de `factice.SCHEMA` d'une table, par leur nom CSV ; (cadre, montants vides)."""
    entete = csv_names(chemin)
    vars_ = factice.variables(table)
    noms = {factice.colonne(entete, v.nom): v for v in vars_}
    brut = pl.read_csv(chemin, separator=";", encoding="latin1", columns=list(noms),
                       infer_schema_length=0)
    cadre = brut.select(pl.col(n).alias(v.nom) for n, v in noms.items())
    montants = [v.nom for v in vars_ if v.type == "double"
                and v.nom not in ("wprm", "wpri", "noindiv")]
    vides = int(sum(cadre[c].is_null().sum() for c in montants))
    cadre = cadre.with_columns(
        pl.col(v.nom).str.strip_chars().cast(_TYPES[v.type], strict=True)
         for v in vars_ if v.type in _TYPES)
    cadre = cadre.with_columns(pl.col(c).fill_null(0.0) for c in montants)
    obligatoires = [v.nom for v in vars_ if v.nom not in montants]
    for c in obligatoires:
        if cadre[c].is_null().any():
            raise ErfsIncoherente(f"{chemin.name} : « {c} » vide sur "
                                  f"{int(cadre[c].is_null().sum())} ligne(s)")
    return cadre, vides


def lire(csv_dir: Path | None = None) -> tuple[pl.DataFrame, pl.DataFrame, int]:
    """(ménages, individus, montants vides), contrôlés. Sans argument, `config.erfs_dir()`."""
    csv_dir = csv_dir if csv_dir is not None else erfs_dir()
    menages, v1 = _lire_table(csv_dir / TABLES[0], factice.MENAGE)
    individus, v2 = _lire_table(csv_dir / TABLES[1], factice.INDIV)
    _controler(menages, individus)
    return menages, individus, v1 + v2


def _controler(menages: pl.DataFrame, individus: pl.DataFrame) -> None:
    def refuser(condition: bool, message: str) -> None:
        if condition:
            raise ErfsIncoherente(message)

    refuser(menages["ident"].n_unique() != menages.height, "un ménage figure deux fois")
    refuser(individus["noindiv"].n_unique() != individus.height,
            "un individu figure deux fois")
    connus, presents = set(menages["ident"]), set(individus["ident"])
    refuser(bool(presents - connus), f"{len(presents - connus)} ménage(s) d'individus absents "
                                     f"de la table des ménages")
    refuser(bool(connus - presents), f"{len(connus - presents)} ménage(s) sans individu")
    par = individus.group_by("ident").agg((pl.col("lprm") == 1).sum().alias("ref"),
                                          (pl.col("lprm") == 2).sum().alias("conj"))
    refuser((par["ref"] != 1).any(),
            f"{int((par['ref'] != 1).sum())} ménage(s) sans exactement une personne de "
            f"référence")
    refuser((par["conj"] > 1).any(), f"{int((par['conj'] > 1).sum())} ménage(s) à deux "
                                     f"conjoints")
    refuser((menages["wprm"] <= 0).any(), "un poids de ménage nul ou négatif")
    refuser((individus["wpri"] <= 0).any(), "un poids d'individu nul ou négatif")
    inconnus = set(individus["sexe"]) - set(SEXE)
    refuser(bool(inconnus), f"codes de sexe inconnus : {sorted(inconnus)}")


# ---------------------------------------------------------------------------- la structure


def construire(csv_dir: Path | None = None, system=None,
               composition: dict[str, float] | None = None) -> PopulationErfs:
    """Les personnes au contrat de `build.SCHEMA`, moins les colonnes à brancher.

    `system` est le système openfisca de l'inversion des bruts ; à défaut, `baseline()`.
    """
    from impots.population import logement
    from impots.population.skeleton import _assign_units

    csv_dir = csv_dir if csv_dir is not None else erfs_dir()
    menages, individus, vides = lire(csv_dir)
    typmen = menages.select("ident", pl.col("typmen").cast(pl.String).alias("hh_type"))
    gens = individus.join(typmen, on="ident", how="left", maintain_order="left")
    occupe = pl.col("acteu") == 1
    gens = gens.with_columns(
        pl.col("ident").cast(pl.String).alias("household_id"),
        pl.col("noindiv").cast(pl.Int64, strict=True).alias("person_id"),
        pl.col("wpri").alias("weight"),
        pl.col("sexe").replace_strict(SEXE).alias("sex"),
        pl.when(pl.col("age") < AGE_ELEVE).then(pl.lit("student"))
          .otherwise(pl.col("acteu").replace_strict(ACTIVITE, default=None))
          .alias("statut_activite"),
        (pl.col("lprm") == 1).alias("is_reference"),
        (pl.col("lprm") == 2).alias("is_conjoint"),
        pl.when(pl.col("couple") == 1).then(pl.lit("1")).otherwise(pl.lit("2"))
          .alias("couple_flag"),
        (occupe & (pl.col("zsali") > 0)).alias("is_salarie"),
        pl.lit(False).alias("synthetic"),
    )
    if gens["statut_activite"].is_null().any():
        inconnus = sorted(set(gens.filter(pl.col("statut_activite").is_null())["acteu"]))
        raise ErfsIncoherente(f"codes d'activité inconnus après 15 ans : {inconnus}")
    rattachable = (pl.col("age") < RATTACHEMENT_AGE) | (
        (pl.col("age") < RATTACHEMENT_MAX_AGE) & (pl.col("statut_activite") != "employed"))
    gens = gens.with_columns(
        ((pl.col("lprm") == 3) & rattachable).alias("is_child"),
    ).with_columns(
        (~pl.col("is_reference") & ~pl.col("is_conjoint") & ~pl.col("is_child"))
        .alias("is_extra"),
    )
    gens = logement.lodging(_assign_units(gens))
    gens = gens.with_columns(pl.col(i).alias(c) for i, c in DECLARES.items())
    gens = gens.with_columns(pl.col("zrsti").alias("pension_annuelle"))

    lues = [b.colonne for b in BRANCHEMENTS
            if b.etat != _B and b.colonne not in BRUTS + INDEPENDANTS]
    personnes = gens.select(*lues, *DECLARES.values()).sort("household_id", "person_id")
    personnes, stats_bruts = attacher_bruts(personnes, ANNEE_REVENUS, CATEGORIE_SALARIE,
                                            system)
    personnes, stats_independants = attacher_independants(personnes)
    if composition is None:
        composition = composition_rcm(ANNEE_REVENUS)
    personnes, stats_capital = attacher_capital_foncier(personnes, composition)

    comparateurs = [nom for nom, _ in factice.PRESTATIONS] + ["revdisp"]
    observes = menages.select(
        pl.col("ident").cast(pl.String).alias("household_id"),
        pl.col("wprm").alias("weight"),
        pl.col("typmen"),
        *comparateurs,
    ).sort("household_id")

    stats = {
        "menages": observes.height,
        "personnes": personnes.height,
        "foyers": personnes["foyer_id"].n_unique(),
        "familles": personnes["famille_id"].n_unique(),
        "adultes_hors_unite_principale": int(gens["is_extra"].sum()),
        "conjoints_sans_marque_couple": int(
            gens.filter(pl.col("is_conjoint") & (pl.col("couple") != 1)).height),
        "annee_des_montants": ANNEE_REVENUS,
        "factice": (csv_dir / factice.MARQUEUR).exists(),
        "montants_vides": vides,
        "bruts": stats_bruts,
        "independants": stats_independants,
        "capital_foncier": stats_capital,
        "a_brancher": a_brancher(),
    }
    return PopulationErfs(personnes, observes, stats)
