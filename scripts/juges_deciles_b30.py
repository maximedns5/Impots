"""Les juges par décile de l'Insee (but 30, D-709) : l'outil qui les chiffre.

Quatre mesures préenregistrées dans D-709, avant toute passe et toute lecture d'un
résultat de *France, portrait social* :

* J1, la majoration exceptionnelle de l'ARS de 2020 (décret n° 2020-985) : la loi de 2020
  contre la même loi, `ars_maj.taux_majoration_exceptionnelle` remis à zéro du 2020-08-06
  au 2020-12-31 ;
* J3, la revalorisation anticipée du 1er juillet 2022 (loi n° 2022-1158, art. 9) : la loi
  de 2022 contre la même loi, chaque révision du 2022-07-01 retirée jusqu'à la date
  habituelle (le 2022-12-31 ; le 2022-09-30 pour les aides au logement) ;
* J4, l'ASF relevée de 50 % au 1er novembre 2022, en année pleine : les taux de
  `asf.montant_asf` à leur valeur du 2022-11-01 sur toute l'année, contre leur valeur
  d'avant sur toute l'année ;
* J5, la revalorisation exceptionnelle de l'Aspa de 2020 (CSS, art. D. 815-1, décret
  n° 2018-227) : la loi de 2020 contre la même loi, le montant et le plafond de l'Aspa
  ramenés à leur valeur de 2019 revalorisée au taux légal, lu dans un texte
  (`ASPA_2020`, 1,010, l'art. L. 161-25 dont l'art. 81 de la LFSS 2020 exclut l'Aspa,
  D-718).

Chaque passe : la population de 2024 ramenée par `insee_constate` à l'année de D-709
(2021 pour les mesures de 2020, la situation que l'Insee retient ; `--alternative` la
ramène à 2020, rapportée, non notée), 20 000 ménages, la passe de référence (la loi,
avec la mesure) contre la réforme (sans), par le miroir daté `engine.miroir`. Avant la
passe, un cas type par juge (les témoins) doit voir la mesure bouger son montant : un
miroir qui change un paramètre qu'aucune formule ne lit refuse ici, pas dans un zéro.

`rapport` lit les passes et écrit, par juge, `reports/verification/juges_deciles_b30/
<juge>.json` : le gain moyen par personne sur le niveau de vie, par dixième du niveau de
vie contrefactuel (sans la mesure), au champ de l'Insee, le servi (recours en espérance,
noté) et le droit à côté, le champ complet à côté ; puis le verdict de D-709 contre les
chiffres de `docs/triage_retro/juges_deciles_publies.json`, s'ils sont remplis.

    PYTHONPATH=src python scripts/juges_deciles_b30.py j1|j3|j4|j5 [--alternative]
    PYTHONPATH=src python scripts/juges_deciles_b30.py rapport

Les ménages de chaque passe vont hors git (`JUGES30_SORTIE`).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import juges_passe_b28 as j28  # noqa: E402
from impots.engine import miroir  # noqa: E402

SORTIE = Path(os.environ.get("JUGES30_SORTIE", "/tmp/claude-0/juges_deciles_b30/passes"))
RAPPORT = ROOT / "reports" / "verification" / "juges_deciles_b30"
PUBLIES = ROOT / "docs" / "triage_retro" / "juges_deciles_publies.json"
MENAGES = j28.MENAGES

# --------------------------------------------------------------------------- #
# les constructions (D-709 ; le brouillon, § 5)
# --------------------------------------------------------------------------- #
_PF = "prestations_sociales.prestations_familiales"
_EPP = f"{_PF}.education_presence_parentale"
_MINIMA = "prestations_sociales.solidarite_insertion.minima_sociaux"
_ASPA = "prestations_sociales.solidarite_insertion.minimum_vieillesse.aspa"
_INVALIDITE = "prestations_sociales.prestations_etat_de_sante.invalidite"
_AL = "prestations_sociales.aides_logement.allocations_logement"
ARS_MAJ = f"{_EPP}.ars.ars_maj.taux_majoration_exceptionnelle"
ASF = tuple(f"{_EPP}.asf.montant_asf.{k}"
            for k in ("orphelin_assimile_seul_parent", "orphelin_assimile_deux_parents"))
ASPA = tuple(f"{_ASPA}.{n}.{w}" for n in ("montant_maximum_annuel", "plafond_ressources")
             for w in ("personnes_seules", "couples"))
#: J3 : les révisions du 2022-07-01 que la note 1 des figures nomme (prime d'activité, RSA,
#: BMAF et avec elle AF, ASF, ARS, prime à la naissance ; Aspa ; AAH, Asi, AEEH, nulles
#: dans la population), retirées jusqu'au 2022-12-31 (prochaine révision en avril 2023,
#: en janvier pour l'Aspa). Les aides au logement à part (`_AL`), jusqu'au 2022-09-30.
J3_JUILLET = "2022-07-01"
J3_FIN = "2022-12-31"
J3_FIN_AL = "2022-09-30"
J3_FEUILLES = (
    f"{_MINIMA}.ppa.pa_m.montant_de_base",
    f"{_MINIMA}.rsa.rsa_m.montant_de_base_du_rsa",
    f"{_PF}.bmaf.bmaf",
    *ASPA,
    f"{_INVALIDITE}.aah.montant",
    f"{_INVALIDITE}.asi.plafond_ressource_seul",
    f"{_INVALIDITE}.asi.plafond_ressource_couple",
    f"{_EPP}.aeeh.complement_allocation.categorie_6",
)
#: Le plafond des personnes à charge des aides au logement est 1,25 fois l'Aspa d'une
#: personne seule (lu dans l'arbre, en 2022 et en 2023) : il suit l'Aspa.
J3_AL_COMME_ASPA = (f"{_AL}.ressources.personnes_a_charge.plaf_de_ressources_pac_autres",)
#: J5 : le coefficient légal de 2020 appliqué aux montants de 2019, et le texte où il est
#: lu (D-718). L'art. 81 de la LFSS 2020 (loi n° 2019-1446, texte définitif, AN T.A.
#: n° 360) revalorise de 0,3 % les prestations de l'art. L. 161-25 du CSS, et en exclut
#: l'Aspa (5°) : sans la mesure, l'Aspa suit L. 161-25, la moyenne des douze derniers
#: indices des prix hors tabac publiés, de novembre 2018 à octobre 2019, sur celle des
#: douze précédents. Calculée sur la série 001763852 de l'Insee : 1,01013 ; 1,010 est
#: retenu, au millième, et l'écart de 0,013 % sur l'Aspa est dit dans D-718.
ASPA_2020: dict[str, Any] = {
    "coefficient": 1.010,
    "source": "LFSS 2020, art. 81, 5° (AN T.A. n° 360) ; CSS, art. L. 161-25 ; Insee, "
              "IPC hors tabac, série 001763852, nov. 2018-oct. 2019 sur nov. 2017-oct. 2018 "
              "(1,01013) ; data/raw/an_lfss2020_ta0360_texte_definitif.pdf, "
              "insee_bdm_001763852_ipc_hors_tabac_2017_2020.xml (D-718)"}


def j1_surcharges(parametres: Any) -> list[Any]:
    """La majoration remise à zéro de sa date d'effet à la fin de l'année."""
    return [miroir.Surcharge(ARS_MAJ, "2020-08-06", "2020-12-31", valeur=0.0)]


def j3_surcharges(parametres: Any) -> list[Any]:
    # Une feuille créée le 2022-07-01, sans valeur d'avant, n'est pas une revalorisation :
    # les neuf de Saint-Pierre-et-Miquelon (lues dans l'arbre), hors de la population.
    al = [p for p in miroir.revisions(parametres, _AL, J3_JUILLET)
          if miroir.valeur(parametres, p, "2022-06-30") is not None]
    feuilles = (*J3_FEUILLES, *(p for p in al if p not in J3_FEUILLES))
    sortie = []
    for p in feuilles:
        if J3_JUILLET not in {v.instant_str for v in miroir.feuille(parametres, p).values_list}:
            raise miroir.MiroirError(f"{p} : aucune révision au {J3_JUILLET} dans l'arbre")
        fin = J3_FIN_AL if p.startswith(_AL) and p not in J3_AL_COMME_ASPA else J3_FIN
        sortie.append(miroir.avant(p, J3_JUILLET, fin))
    return sortie


def j4_reference(parametres: Any) -> list[Any]:
    """La mesure en année pleine : les taux du 2022-11-01 sur toute l'année."""
    return [miroir.annee_pleine(c, 2022, "2022-11-01") for c in ASF]


def j4_surcharges(parametres: Any) -> list[Any]:
    """Sans la mesure : les taux d'avant sur toute l'année."""
    return [miroir.annee_pleine(c, 2022, "2022-10-31") for c in ASF]


def j5_surcharges(parametres: Any) -> list[Any]:
    c, source = ASPA_2020["coefficient"], ASPA_2020["source"]
    if c is None or not source:
        raise miroir.MiroirError(
            "J5 : le coefficient légal de revalorisation de l'Aspa en 2020 n'est pas lu "
            "(`ASPA_2020`) ; il se lit dans un texte, pas dans le dossier de l'Insee")
    return [miroir.Surcharge(p, "2020-01-01", "2020-12-31",
                             valeur=round(miroir.valeur(parametres, p, "2019-12-31") * c, 2))
            for p in ASPA]


@dataclass(frozen=True)
class Temoin:
    """Un ménage où la mesure doit bouger `variable` dans l'année de la loi."""

    menage: dict[str, Any]
    variable: str


@dataclass(frozen=True)
class Juge:
    cle: str
    mesure: str
    figure: str
    annee: int
    population: int
    reforme: Callable[[Any], list[Any]]
    reference: Callable[[Any], list[Any]] = lambda p: []
    alternative: int | None = None
    temoins: tuple[Temoin, ...] = ()
    #: Les montants des ménages gardés avec la passe, pour lire où la mesure tombe.
    variables: tuple[str, ...] = field(default=())


_SANS_EMPLOI = {"adults": [{"salaire_brut_annuel": 0, "annee_naissance": 1985}]}


def _famille(annee: int) -> dict[str, Any]:
    """Un adulte sans revenu, un enfant de 8 ans et un de 13 ans en décembre."""
    return {"adults": [{"salaire_brut_annuel": 0, "annee_naissance": 1985}],
            "children": [{"annee_naissance": annee - 8}, {"annee_naissance": annee - 13}]}


def _retraite(annee: int) -> dict[str, Any]:
    return {"adults": [{"salaire_brut_annuel": 0, "pension_annuelle": 3000,
                        "annee_naissance": annee - 75}]}


JUGES: dict[str, Juge] = {
    "j1": Juge("j1", "majoration exceptionnelle de l'ARS, 2020", "PFS 2022, fig. 6",
               2020, 2021,
               reforme=j1_surcharges,
               alternative=2020, temoins=(Temoin(_famille(2020), "ars"),),
               variables=("ars",)),
    "j3": Juge("j3", "revalorisation anticipée du 1er juillet 2022", "PFS 2023, fig. 3a",
               2022, 2022, reforme=j3_surcharges,
               temoins=(Temoin(_SANS_EMPLOI, "rsa"), Temoin(_famille(2022), "af"),
                        Temoin(_retraite(2022), "aspa")),
               variables=("ppa", "rsa", "af", "cf", "asf", "ars", "paje", "aspa",
                          "aide_logement", "aah", "aeeh", "asi")),
    "j4": Juge("j4", "ASF relevée de 50 % au 1er novembre 2022, année pleine",
               "PFS 2023, fig. 3a", 2022, 2022,
               reference=j4_reference, reforme=j4_surcharges,
               temoins=(Temoin({**_famille(2022), "parent_isole": True}, "asf"),),
               variables=("asf", "rsa", "ppa", "aide_logement")),
    "j5": Juge("j5", "revalorisation exceptionnelle de l'Aspa, 2020", "PFS 2022, fig. 7",
               2020, 2021, reforme=j5_surcharges, alternative=2020,
               temoins=(Temoin(_retraite(2020), "aspa"),),
               variables=("aspa", "aide_logement")),
}

# --------------------------------------------------------------------------- #
# les systèmes et les témoins
# --------------------------------------------------------------------------- #


def systemes(juge: Juge) -> tuple[Any, Any, dict[str, Any]]:
    """La loi de la passe de référence, celle de la réforme, et ce qui est posé."""
    from impots.engine.system import baseline

    base = baseline()
    ref_s, ref_r = juge.reference(base.parameters), juge.reforme(base.parameters)
    reference = miroir.systeme(base, ref_s, "Reference") if ref_s else base
    reforme = miroir.systeme(base, ref_r, "Reforme")

    def decrire(surcharges: list[Any]) -> list[dict[str, Any]]:
        return [{"chemin": s.chemin, "debut": s.debut, "fin": s.fin, "pose": v,
                 "origine_au_debut": miroir.valeur(base.parameters, s.chemin, s.debut)}
                for s, v in miroir.cibles(base.parameters, tuple(surcharges))]

    return reference, reforme, {"reference": decrire(ref_s) if ref_s else [],
                                "reforme": decrire(ref_r)}


def temoins(juge: Juge, reference: Any, reforme: Any) -> list[dict[str, Any]]:
    """Chaque cas type, calculé dans les deux lois : la mesure doit y bouger le montant."""
    from impots.api.schemas import HouseholdInput
    from impots.engine import situations
    from impots.engine.compute import _build

    sortie = []
    for t in juge.temoins:
        h = HouseholdInput.model_validate(t.menage)
        montants = []
        for s in (reference, reforme):
            sim = _build(s, situations.build_situation(h, juge.annee), juge.annee, "full")
            montants.append(float(sim.calculate_add(t.variable, str(juge.annee)).sum()))
        sortie.append({"menage": t.menage, "variable": t.variable,
                       "reference": montants[0], "reforme": montants[1]})
        if abs(montants[0] - montants[1]) < 0.01:
            raise miroir.MiroirError(
                f"{juge.cle} : témoin inerte, « {t.variable} » vaut {montants[0]:.2f} dans "
                f"les deux lois ({t.menage}) ; le miroir change un paramètre que la formule "
                f"de l'année ne lit pas")
    return sortie

# --------------------------------------------------------------------------- #
# la passe
# --------------------------------------------------------------------------- #


def attributs_menages(frame: Any) -> Any:
    """Par ménage, ce que le champ de l'Insee lit dans la population : la région de la
    personne de référence, et si elle est étudiante probable (voir `champ`)."""
    import polars as pl

    from impots.population.menages import AGES_ETUDIANT, SALAIRE_ETUDIANT_MAX

    bas, haut = AGES_ETUDIANT
    pr = frame.filter(pl.col("role_menage") == "personne_de_reference")
    if pr["household_id"].n_unique() != frame["household_id"].n_unique() or (
            pr.height != pr["household_id"].n_unique()):
        raise ValueError("un ménage sans personne de référence, ou avec deux")
    statut = pl.col("statut_activite")
    return pr.select(
        pl.col("household_id").cast(pl.Utf8),
        (pl.col("region") == "metropole").alias("metropole"),
        (pl.col("age").is_between(bas, haut)
         & ((statut == "inactive") | (statut == "student")
            | ((statut == "employed")
               & (pl.col("salaire_brut_annuel").fill_null(0.0) < SALAIRE_ETUDIANT_MAX))))
        .alias("pr_etudiante_probable"),
    ).sort("household_id")


COLONNES = ("household_id", "weight", "n_persons", "n_aged_14_plus", "n_children_under_14",
            "salaire_brut", "revenus_non_salaries")


def passe(cle: str, alternative: bool = False, menages: int | None = MENAGES,
          sortie: Path | None = None, frame: Any = None, nom: str | None = None,
          vieillissement: dict[str, Any] | None = None, lots: int = 1) -> Path:
    """La passe d'un juge. `frame`, s'il est donné, est la population déjà à l'année du
    juge (la mesure de l'ERFS, D-745, D-749) : elle n'est pas lue sur disque, et `menages`
    à None la garde entière. `lots` la passe par groupes de ménages
    (`runner.households_par_lots`), pour qu'une population entière tienne en mémoire
    (D-751) ; à 1, la passe d'un seul tenant, celle du but 30."""
    import polars as pl

    from impots.api.schemas import ReformSpec
    from impots.engine import incremental
    from impots.population import runner

    juge = JUGES[cle]
    if alternative and juge.alternative is None:
        raise SystemExit(f"{cle} : pas d'alternative dans D-709")
    nom = nom or (f"{cle}_alternative" if alternative else cle)
    sortie = sortie or SORTIE
    t0 = time.perf_counter()
    reference, reforme, poses = systemes(juge)
    controle = temoins(juge, reference, reforme)
    annee_pop = juge.alternative if alternative else juge.population
    if frame is None:
        frame, rec = j28.population(annee_pop)
    else:
        rec = vieillissement or {}
    if menages is not None:
        frame = runner.subsample(frame, menages)
    frame = frame.sort("person_id")
    # La passe du moteur, pas le moteur rapide (sa référence lue sur disque est la loi
    # sans miroir, D-462).
    os.environ.pop(incremental.ENV, None)
    # Le bouton n'est lu par personne : `reformed_for` rend la loi de la réforme. Il est
    # là parce que `run` ne fait la passe de réforme que pour une réforme non vide.
    bonif = (reforme.parameters(f"{juge.annee}-01-01").prestations_sociales
             .solidarite_insertion.minima_sociaux.ppa.pa_m.bonification
             .taux_bonification_max)
    spec = ReformSpec(ppa_bonification_taux_max=float(bonif))
    garde = runner.baseline, runner.reformed_for
    runner.baseline = lambda: reference
    runner.reformed_for = lambda _spec, _year: reforme
    try:
        h = runner.households_par_lots(frame, lots, year=juge.annee, reform=spec,
                                       tier="full")
    finally:
        runner.baseline, runner.reformed_for = garde
    lues = {*COLONNES, "revenu_disponible", *juge.variables}
    garder = [c for c in h.columns
              if c.removesuffix("_reform").removesuffix("_droit") in lues]
    h = (h.select(garder).with_columns(pl.col("household_id").cast(pl.Utf8))
         .join(attributs_menages(frame), on="household_id", how="left", validate="1:1"))
    if h["metropole"].null_count():
        raise ValueError("un ménage de la passe sans attributs")
    w = h["weight"].to_numpy().astype(float)
    totaux = {v: {"reference_md": float((h[v].to_numpy() * w).sum()) / 1e9,
                  "reforme_md": float((h[f"{v}_reform"].to_numpy() * w).sum()) / 1e9}
              for v in (*juge.variables, "revenu_disponible", "revenu_disponible_droit")
              if v in h.columns and f"{v}_reform" in h.columns}
    sortie.mkdir(parents=True, exist_ok=True)
    h.write_parquet(sortie / f"{nom}.parquet")
    meta = {"commit": j28.commit(), "juge": cle, "mesure": juge.mesure,
            "figure": juge.figure, "annee_loi": juge.annee, "annee_population": annee_pop,
            "alternative": alternative, "vieillissement": rec, "menages": menages,
            "lots": lots,
            "surcharges": poses, "temoins": controle, "totaux": totaux,
            "duree_s": round(time.perf_counter() - t0, 1),
            "sens": "gain = revenu_disponible − revenu_disponible_reform (la loi avec la "
                    "mesure, moins la loi sans)"}
    (sortie / f"{nom}.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1,
                                                   default=float) + "\n", encoding="utf-8")
    print(sortie / f"{nom}.parquet", flush=True)
    return sortie / f"{nom}.parquet"

# --------------------------------------------------------------------------- #
# le champ de l'Insee et l'indicateur
# --------------------------------------------------------------------------- #


def champ(h: Any, etudiants: bool = True) -> np.ndarray:
    """Le champ de l'Insee, par ménage : France métropolitaine (la région de la personne
    de référence), hors personne de référence étudiante probable (si `etudiants`), hors
    revenu primaire (salaires bruts et revenus non salariés) ou revenu disponible
    contrefactuel strictement négatif. Les logements ordinaires sont le champ de
    l'enquête Emploi, d'où vient la population : rien à filtrer."""
    primaire = (h["salaire_brut_reform"].to_numpy().astype(float)
                + h["revenus_non_salaries_reform"].to_numpy().astype(float))
    rd = h["revenu_disponible_reform"].to_numpy().astype(float)
    garde = h["metropole"].to_numpy().astype(bool) & (primaire >= 0) & (rd >= 0)
    if etudiants:
        garde &= ~h["pr_etudiante_probable"].to_numpy().astype(bool)
    return garde


GROUPES = (("D1-D3", 0, 3), ("D4-D7", 3, 7), ("D8-D10", 7, 10))


def parts(deciles: list[float] | np.ndarray) -> dict[str, float | None]:
    d = np.asarray(deciles, dtype=float)
    total = d.sum()
    return {g: (float(d[a:b].sum() / total) if total > 0 else None) for g, a, b in GROUPES}


def mesurer(h: Any, garde: np.ndarray, suffixe: str = "") -> dict[str, Any]:
    """Le gain moyen par personne sur le niveau de vie, par dixième de personnes rangées
    sur le niveau de vie contrefactuel, sur les ménages `garde` ; `suffixe` « _droit » lit
    le droit au lieu du servi (rangé sur son propre contrefactuel)."""
    from impots.population.aggregate import consumption_units

    h = h.filter(garde) if not isinstance(garde, slice) else h
    w = h["weight"].to_numpy().astype(float)
    wp = w * h["n_persons"].to_numpy().astype(float)
    uc = consumption_units(h["n_aged_14_plus"].to_numpy(), h["n_children_under_14"].to_numpy())
    avec = h[f"revenu_disponible{suffixe}"].to_numpy().astype(float) / uc
    sans = h[f"revenu_disponible{suffixe}_reform"].to_numpy().astype(float) / uc
    gain = avec - sans
    o = np.argsort(sans, kind="stable")
    cum = np.cumsum(wp[o]) / wp.sum()
    d = np.empty(sans.size, dtype=int)
    d[o] = np.minimum((cum * 10).astype(int), 9)
    par_decile = [float((gain * wp)[d == k].sum() / wp[d == k].sum()) for k in range(10)]
    nv_decile = [float((sans * wp)[d == k].sum() / wp[d == k].sum()) for k in range(10)]
    return {
        "menages": int(h.height), "personnes": float(wp.sum()),
        "ensemble": float((gain * wp).sum() / wp.sum()),
        "deciles": par_decile,
        "parts": parts(par_decile),
        "decile_max": int(np.argmax(par_decile)) + 1,
        "pct_niveau_de_vie": [100.0 * g / n if n else None
                              for g, n in zip(par_decile, nv_decile, strict=True)],
        "niveau_de_vie_contrefactuel_moyen": nv_decile,
        "cout_md": float((gain * uc * w).sum() / 1e9),
        "gagnants_menages": float(w[gain > 1.0].sum()),
        # Les ménages non pondérés de chaque dixième : l'effectif que la diffusion lit
        # (D-752). Une clé de plus, aucun nombre changé.
        "effectifs_deciles": [int((d == k).sum()) for k in range(10)],
    }


# --------------------------------------------------------------------------- #
# le verdict (D-709, exactement)
# --------------------------------------------------------------------------- #
#: Les tolérances de D-709 : aucune ne se modifie après le premier calcul.
G1_RELATIF, G1_PLANCHER = 0.30, 5.0
G2_RELATIF, G2_PLANCHER, G2_DECILES = 0.35, 10.0, 7
G3_POINTS = 10.0
G4_DECILES = 1
_EPS = 1e-9


def verdict(modele: dict[str, Any], juge: dict[str, Any]) -> dict[str, Any]:
    """G1 à G4 du modèle (`ensemble`, `deciles`) contre le juge (les mêmes clés)."""
    me, je = float(modele["ensemble"]), float(juge["ensemble"])
    md = np.asarray(modele["deciles"], dtype=float)
    jd = np.asarray(juge["deciles"], dtype=float)
    if md.size != 10 or jd.size != 10:
        raise ValueError("dix déciles de chaque côté")
    tol1 = max(G1_RELATIF * abs(je), G1_PLANCHER)
    g1 = {"modele": me, "juge": je, "ecart": me - je, "tolerance": tol1,
          "tient": abs(me - je) <= tol1 + _EPS}
    tol2 = np.maximum(G2_PLANCHER, G2_RELATIF * np.abs(jd))
    dans = np.abs(md - jd) <= tol2 + _EPS
    g2 = {"modele": md.tolist(), "juge": jd.tolist(), "tolerance": tol2.tolist(),
          "dans": dans.tolist(), "deciles_dans": int(dans.sum()),
          "tient": int(dans.sum()) >= G2_DECILES}
    pm, pj = parts(md), parts(jd)
    g3: dict[str, Any] = {"tolerance_points": G3_POINTS, "groupes": {}}
    for g, _, _ in GROUPES:
        ok = pm[g] is not None and pj[g] is not None
        ecart = 100.0 * (pm[g] - pj[g]) if ok else None
        g3["groupes"][g] = {"modele": pm[g], "juge": pj[g], "ecart_points": ecart,
                            "tient": ok and abs(ecart) <= G3_POINTS + _EPS}
    g3["tient"] = all(v["tient"] for v in g3["groupes"].values())
    dm = int(np.argmax(md)) + 1
    # Le juge est arrondi à la dizaine : deux déciles peuvent y être ex aequo au plus haut.
    # G4 tient si le décile du modèle est à un décile au plus de l'un d'eux.
    dj = [k + 1 for k in range(10) if jd[k] == jd.max()]
    g4 = {"modele": dm, "juge": dj, "tient": min(abs(dm - k) for k in dj) <= G4_DECILES}
    return {"G1": g1, "G2": g2, "G3": g3, "G4": g4,
            "tient": bool(g1["tient"] and g2["tient"] and g3["tient"] and g4["tient"])}


def juge_lu(publies: dict[str, Any], cle: str) -> dict[str, Any] | None:
    """Les chiffres publiés du juge, s'ils sont tous remplis ; sinon rien."""
    j = (publies.get("juges") or {}).get(cle) or {}
    deciles = j.get("deciles") or []
    if j.get("ensemble") is None or len(deciles) != 10 or any(x is None for x in deciles):
        return None
    return j

# --------------------------------------------------------------------------- #
# le rapport
# --------------------------------------------------------------------------- #


def rapport(sortie: Path | None = None, publies: Path = PUBLIES,
            dest: Path = RAPPORT) -> list[Path]:
    import polars as pl

    sortie = sortie or SORTIE
    lus = json.loads(publies.read_text(encoding="utf-8"))
    ecrits = []
    for cle in JUGES:
        for alternative in (False, True):
            nom = f"{cle}_alternative" if alternative else cle
            if not (sortie / f"{nom}.parquet").exists():
                continue
            h = pl.read_parquet(sortie / f"{nom}.parquet")
            meta = json.loads((sortie / f"{nom}.json").read_text(encoding="utf-8"))
            tout = np.ones(h.height, dtype=bool)
            au_champ = champ(h)
            out = {
                **meta, "decisions": ["D-709"],
                "note": "noté : `servi_au_champ` ; le reste est rapporté, non noté"
                        + (" (l'alternative de D-709 n'est pas notée)" if alternative
                           else ""),
                "servi_au_champ": mesurer(h, au_champ),
                "droit_au_champ": mesurer(h, au_champ, "_droit"),
                "servi_au_champ_avec_les_etudiants": mesurer(h, champ(h, etudiants=False)),
                "servi_champ_complet": mesurer(h, tout),
                "hors_champ_menages": {
                    "dom": int((~h["metropole"].to_numpy()).sum()),
                    "pr_etudiante_probable": int(h["pr_etudiante_probable"].sum()),
                    "revenu_negatif": int((~champ(h, etudiants=False)
                                           & h["metropole"].to_numpy()).sum())},
            }
            j = juge_lu(lus, cle)
            if alternative:
                out["verdict"] = "non noté (l'alternative)"
            elif j is None:
                out["verdict"] = "juge non lu : `juges_deciles_publies.json` est vide"
            else:
                out["juge"] = j
                out["verdict"] = verdict(out["servi_au_champ"], j)
            dest.mkdir(parents=True, exist_ok=True)
            chemin = dest / f"{nom}.json"
            chemin.write_text(json.dumps(out, ensure_ascii=False, indent=1, default=float)
                              + "\n", encoding="utf-8")
            print(chemin, flush=True)
            ecrits.append(chemin)
    return ecrits


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("commande", choices=[*JUGES, "rapport"])
    p.add_argument("--alternative", action="store_true",
                   help="J1 et J5 : la population ramenée à 2020, rapportée, non notée")
    p.add_argument("--menages", type=int, default=MENAGES,
                   help="un essai seulement ; D-709 fixe 20 000")
    p.add_argument("--sortie", type=Path, default=None)
    p.add_argument("--rapport", type=Path, default=None,
                   help="où écrire les rapports ; une révision ne réécrit pas les rapports "
                        "notés (D-739)")
    a = p.parse_args(argv)
    if a.commande == "rapport":
        rapport(a.sortie, dest=a.rapport or RAPPORT)
    else:
        passe(a.commande, a.alternative, a.menages, a.sortie)


if __name__ == "__main__":
    main()
