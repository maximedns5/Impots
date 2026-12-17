"""La mesure de la population ERFS contre ce que le projet sait noter (D-745, D-749).

Le code de ce que D-745 a préenregistré, et rien d'autre : les mêmes juges, les mêmes
tolérances, les mêmes années, sur deux populations au même commit. Les deux sont des
`Source` : la population EEC de `data/processed` (`source_eec`), la population ERFS du
constructeur (`source_erfs`), ou, dans les tests, la population factice complétée
(`essai.completer_pour_essai`). Le code ne sait pas laquelle il mesure : il mesure.

LES CINQ MESURES, DANS L'ORDRE DE D-745.

1. `acceptation` : le cas `ir_bareme_indexation_lfi2024` de la suite rétrospective, sa bande
   unilatérale. `mesurer(..., acceptation_seule=True)` s'arrête là : son résultat entre
   dans sa D-entrée avant toute autre mesure (D-747).
2. `grille` : les lignes de validation de la grille de D-371 qui lisent la population des
   ménages, sur 2022, 2023 et 2024, notées par `verification.noter`. Les lignes de la
   couche entreprises sont le témoin, et ne sont pas mesurées ici.
3. `cas` : les 11 cas de ménages du but 30, chiffrés sur la population de l'année de leurs
   montants, notés par `preregistration.grade` à leur tolérance enregistrée.
4. `juges` : les juges par décile (J4 et J5 d'abord), par `scripts/juges_deciles_b30.py`,
   son champ, ses grandeurs et son verdict ; l'alternative de J5 rapportée.
5. `e2` : les axes A1 à A4 de D-136, le modèle sur la source contre l'ERFS observée, à la
   loi de 2022.

ET, À CÔTÉ, DANS UNE NOTE À PART : `calage`, les lignes C1 à C6 que D-740 a préenregistrées,
ce que l'EEC dépense et que l'ERFS observe (pensions, salaires, chômage, ménages, statuts
d'occupation, enfants). Elles ne changent rien à la note de D-745.

LES INTERVALLES (D-745). Un bootstrap des ménages, 1 000 tirages, graine 31 : chaque tirage
repondère les ménages par leur nombre de tirages, et refait la statistique sur le cadre de
ménages de la passe, sans relancer le moteur (`intervalle`). Chaque note a son intervalle
de Wilson (`loi_erreur.wilson`).

CE QUI SORT. `ecrire_local` écrit le résultat HORS du dépôt, et le refuse dedans : il
dérive de l'ERFS et reste sur la machine du propriétaire. Ce qui en est publié passe par
`diffusion.liberer`, après sa décision de publication (D-755).

UNE MESURE QUI NE PEUT PAS TOURNER EST DITE, PAS SAUTÉE. Un juge, un cas ou une ligne que le
moteur refuse sur une source est inscrit avec la raison du refus, et ne compte ni dans le
numérateur ni dans le dénominateur de la note : la note dit sur combien elle porte.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl

ROOT = Path(__file__).resolve().parents[3]
POPULATION_EEC = ROOT / "data" / "processed" / "population_2024.parquet"
BASE_EEC = 2024
JEU_CONSTATE = "insee_constate"

#: D-745 : les intervalles.
TIRAGES, GRAINE, NIVEAU = 1000, 31, 0.95
#: D-751 : la population ERFS entière passe par huit lots. D'un seul tenant, la passe de
#: l'acceptation tenait 12,8 Go sur la factice de 43 684 ménages, et celle des cas manquait
#: de mémoire vers 14 Go.
LOTS_ERFS = 8
#: D-745, la mesure 1.
ACCEPTATION = "ir_bareme_indexation_lfi2024"
#: D-745, la mesure 2 : les années, et le témoin des entreprises.
ANNEES_GRILLE = (2022, 2023, 2024)
LIGNES_ENTREPRISES = frozenset({"is", "contribution_sociale_is", "c3s", "cvae"})
#: D-745, la mesure 3 : les 11 cas de ménages de la loi d'erreur (D-708).
CAS_MENAGES = (
    "plf2021_art_2", "plf2024_art_2", "plf2025_art_2_budget2025", "plf2027_art_2_base2027",
    "plf2027_art_2_ij_ald", "plf2027_art_2_ij_atmp", "plf2027_art_3",
    "plf2027_art_74_apl", "plf2027_art_74_ppa", "plf2027_art_2_csg_ij", "plfss2025_art_6",
)
#: D-745, la mesure 4 : J4 et J5 d'abord.
JUGES = ("j4", "j5", "j1", "j3")
#: D-745, la mesure 5 : les tolérances de D-136.
TOLERANCE_A1, TOLERANCE_A2, TOLERANCE_A3 = 0.10, 0.15, 0.20
ANNEE_E2 = 2022
#: Le panier de D-138, tel quel. Côté modèle, les colonnes du cadre de ménages ; côté
#: ERFS observée, les prestations du ménage du constructeur, noms provisoires de la factice
#: (D-731) que le dictionnaire confirmera.
PANIER_MODELE = ("ppa", "rsa", "aide_logement", "af")
PANIER_OBSERVE = ("ppa", "minima_autres", "prest_log", "prest_fam", "prest_asf")
COMPOSITIONS = ("seul", "monoparental", "couple_sans_enfant", "couple_avec_enfants", "autre")
#: Les codes `typmen` de la factice, ceux du squelette EEC (TYPLOG5).
TYPMEN = {1: "seul", 2: "monoparental", 3: "couple_sans_enfant", 4: "couple_avec_enfants",
          5: "autre"}


class MesureRefusee(RuntimeError):
    """La mesure ne peut pas se faire comme D-745 l'a fixée."""


# ---------------------------------------------------------------------------- les sources


@dataclass(frozen=True)
class Source:
    """Une population mesurée : son cadre à une année de montants, et son protocole."""

    nom: str
    cadre: Callable[[int, str | None], tuple[pl.DataFrame, dict[str, Any]]]
    echantillon: int | None
    """Les ménages des cas, du cas d'acceptation et des juges ; None : la population
    entière (l'ERFS, D-745)."""
    lots: int
    """Les lots des passes (D-362) : la grille, et, pour une source entière, l'acceptation,
    les cas, les juges et E2 (D-751)."""
    calee: bool = False
    """Une population calée sur les cibles des lignes de D-740 (l'EEC) : ses lignes du
    calage sont un témoin, pas une note."""
    essai: frozenset[str] = frozenset()
    """Les colonnes remplies de valeurs d'essai (`essai.completer_pour_essai`) : une ligne
    qui les lit n'est pas mesurée."""


def source_eec(chemin: Path = POPULATION_EEC, echantillon: int | None = 20_000,
               lots: int = 4) -> Source:
    """La population EEC, telle que les études la voient, à l'échantillon de son protocole."""
    from impots import hypotheses
    from impots import uprating as up

    def cadre(annee: int, jeu: str | None) -> tuple[pl.DataFrame, dict[str, Any]]:
        frame = pl.read_parquet(chemin)
        if annee == BASE_EEC:
            return frame, {"de": BASE_EEC, "vers": annee}
        nom = JEU_CONSTATE if annee < BASE_EEC else jeu
        if nom is None:
            raise MesureRefusee(f"vieillir l'EEC vers {annee} demande un jeu d'hypothèses")
        u, record = hypotheses.vieillissement_menages(nom, BASE_EEC, annee)
        return up.uprate(frame, annee, u), record

    return Source("eec", cadre, echantillon, lots, calee=True)


def source_erfs(population: Any, lots: int = LOTS_ERFS) -> Source:
    """La population ERFS du constructeur, entière, vieillie depuis 2022 (D-735, D-738) ;
    au-delà de 2024, par le jeu du cas, depuis 2024."""
    from impots import hypotheses
    from impots.erfs.construire import ANNEE_REVENUS, verifier_pret
    from impots.erfs.vieillir import vieillir, vieillir_insee

    verifier_pret(population)

    def cadre(annee: int, jeu: str | None) -> tuple[pl.DataFrame, dict[str, Any]]:
        if annee == ANNEE_REVENUS:
            return population.personnes, {"de": annee, "vers": annee}
        if annee <= BASE_EEC:
            v = vieillir_insee(population, annee)
            return v.personnes, v.stats["vieillissement"]
        if jeu is None:
            raise MesureRefusee(f"vieillir l'ERFS vers {annee} demande un jeu d'hypothèses")
        v = vieillir_insee(population, BASE_EEC)
        u, _ = hypotheses.vieillissement_menages(jeu, BASE_EEC, annee)
        v = vieillir(v, annee, u)
        return v.personnes, v.stats["vieillissement"]

    return Source("erfs", cadre, None, lots,
                  essai=frozenset(population.stats.get("complete_pour_essai", ())))


def menages(source: Source, frame: pl.DataFrame, **kw: Any) -> pl.DataFrame:
    """Le cadre des ménages d'une passe : l'échantillon de la source s'il y en a un (l'EEC,
    d'un seul tenant, comme ses études), sinon la population entière par lots (l'ERFS,
    D-751), chaque lot au poids de la France le temps de ses imputations."""
    from impots.population.runner import households_par_lots, run

    if source.echantillon is not None:
        return run(frame, sample=source.echantillon, **kw).households
    return households_par_lots(frame, source.lots, **kw)


# ---------------------------------------------------------------------------- les intervalles


def intervalle(households: pl.DataFrame, statistique: Callable[[pl.DataFrame], Any], *,
               tirages: int = TIRAGES, graine: int = GRAINE, niveau: float = NIVEAU
               ) -> Any:
    """L'intervalle bootstrap de `statistique` : (bas, haut), ou {clé: (bas, haut)} si elle
    rend un dictionnaire. Les ménages sont tirés avec remise ; un ménage tiré k fois pèse
    k fois son poids."""
    rng = np.random.default_rng(graine)
    n = households.height
    if n == 0:
        raise MesureRefusee("un intervalle sur aucun ménage")
    poids = households["weight"].to_numpy().astype(np.float64)
    valeurs = []
    for _ in range(tirages):
        k = rng.multinomial(n, np.full(n, 1.0 / n))
        valeurs.append(statistique(households.with_columns(
            pl.Series("weight", poids * k))))
    a, b = (1 - niveau) / 2, 1 - (1 - niveau) / 2

    def borne(xs: list[float]) -> tuple[float, float] | None:
        xs = [x for x in xs if x is not None and np.isfinite(x)]
        return (float(np.quantile(xs, a)), float(np.quantile(xs, b))) if xs else None

    if isinstance(valeurs[0], dict):
        return {cle: borne([v.get(cle) for v in valeurs]) for cle in valeurs[0]}
    return borne(valeurs)


def note(verdicts: list[bool]) -> dict[str, Any]:
    """Combien tiennent, sur combien, et l'intervalle de Wilson."""
    from impots.loi_erreur import wilson

    k, n = sum(verdicts), len(verdicts)
    return {"tenus": k, "sur": n, "wilson": wilson(k, n) if n else None}


# ---------------------------------------------------------------------------- les effectifs
# Chaque nombre de la mesure porte les ménages non pondérés qui le font : c'est ce que
# `diffusion.liberer` lit contre son plancher (D-752). Un décile par ses ménages, un total
# par les ménages qui y contribuent (D-745).

#: Les mesures de la grille et les colonnes du cadre de ménages qui les portent : un ménage
#: y contribue si l'une est non nulle. None : un quantile, que tous les ménages portent.
CONTRIBUTIONS: dict[str, tuple[str, ...] | None] = {
    "cotisations_salariales": ("cotisations_salariales",),
    "cotisations_salariales - gérants": ("cotisations_salariales",),
    "salaire_super_brut - salaire_brut": ("salaire_super_brut",),
    "salaire_super_brut - salaire_brut - D291 - pension de l'État - hors brut":
        ("salaire_super_brut",),
    "prelevements_salaires_d291": ("prelevements_salaires_d291",),
    "pension_employeur_etat": ("pension_employeur_etat",),
    "remuneration_hors_brut": ("remuneration_hors_brut",),
    "allegement_general": ("allegement_general",),
    "allegement_bandeau_maladie": ("allegement_bandeau_maladie",),
    "allegement_bandeau_famille": ("allegement_bandeau_famille",),
    "csg_deductible + csg_imposable": ("csg_deductible", "csg_imposable"),
    "csg_deductible + csg_imposable + csg_non_salarie":
        ("csg_deductible", "csg_imposable", "csg_non_salarie"),
    "revenus_non_salaries_hors_gerants": ("revenus_non_salaries_hors_gerants",),
    "csg_retraite + csg_chomage": ("csg_retraite", "csg_chomage"),
    "ir_avant_niches": ("ir_avant_niches",),
    "salaire_imposable": ("salaire_imposable",),
    "retraite_imposable": ("retraite_imposable",),
    "rsa / 1,355": ("rsa_droit",), "ppa / 1,725": ("ppa_droit",),
    "rsa servi en espérance": ("rsa",), "ppa servie en espérance": ("ppa",),
    "aide_logement": ("aide_logement",), "af": ("af",),
    "niveau de vie médian servi, pondéré personne": None,
    "D9/D1 servi, pondéré personne": None,
    "niveau de vie médian, pondéré personne": None,
    "D9/D1, pondéré personne": None,
    # Le cadre de l'IR imputé (`verification.mesures_ir_de`).
    "ir, niches et capital imputés": ("ir",),
    "ir_avant_niches, niches et capital imputés": ("ir_avant_niches",),
    "reductions + credits_impot, imputés": ("reductions", "credits_impot"),
}


def effectif(h: pl.DataFrame, colonnes: tuple[str, ...] | None) -> int | None:
    """Les ménages non pondérés où l'une des `colonnes` est non nulle ; tous si None. None
    si une colonne manque au cadre : l'effectif est inconnu, et le tableau ne sort pas."""
    if colonnes is None:
        return h.height
    if any(c not in h.columns for c in colonnes):
        return None
    return int(h.select(pl.any_horizontal([pl.col(c).fill_null(0) != 0 for c in colonnes])
                        .sum()).item())


def effectif_grille(modele: str, h: pl.DataFrame, h_ir: pl.DataFrame | None) -> int | None:
    """L'effectif d'une mesure de la grille ; les comptes `n_…` par leurs ménages."""
    if modele.startswith("n_"):
        return effectif(h, (modele,))
    colonnes = CONTRIBUTIONS.get(modele, ())
    if modele in ("ir, niches et capital imputés", "ir_avant_niches, niches et capital "
                  "imputés", "reductions + credits_impot, imputés"):
        return None if h_ir is None else effectif(h_ir, colonnes)
    return None if colonnes == () else effectif(h, colonnes)


def contribuent(h: pl.DataFrame) -> int:
    """Les ménages qu'une réforme touche : une colonne X diffère de X_reform."""
    paires = [c.removesuffix("_reform") for c in h.columns
              if c.endswith("_reform") and c.removesuffix("_reform") in h.columns]
    if not paires:
        return 0
    return int(h.select(pl.any_horizontal([
        (pl.col(f"{c}_reform").fill_null(0) - pl.col(c).fill_null(0)).abs() > 1e-9
        for c in paires]).sum()).item())


def _sans_moteur_rapide() -> None:
    from impots.engine import incremental

    os.environ.pop(incremental.ENV, None)


# ---------------------------------------------------------------------------- 1. acceptation


def acceptation(source: Source, *, tirages: int = TIRAGES, graine: int = GRAINE
                ) -> dict[str, Any]:
    """Le cas d'acceptation, sur la population de son année."""
    from impots.api.schemas import ReformSpec
    from impots.behavioural import chiffrages
    from impots.population import aggregate

    _sans_moteur_rapide()
    case = next(c for c in chiffrages.load() if c.key == ACCEPTATION)
    frame, record = source.cadre(case.year, None)
    h = menages(source, frame, year=case.year, reform=ReformSpec(**case.reform),
                tier=case.tier)

    def cout(hb: pl.DataFrame) -> float:
        return float(aggregate.aggregate(hb).reform_cost)

    simule = cout(h)
    return {"cas": case.key, "annee": case.year, "publie_eur": case.published.signed,
            "simule_eur": simule, "intervalle_eur": intervalle(
                h, cout, tirages=tirages, graine=graine),
            "ecart_de_taille": case.magnitude_residual(simule), "bande": case.bound,
            "tolerance": case.tolerance, "tient": case.passes(simule),
            "menages": h.height, "effectif": contribuent(h), "vieillissement": record}


# ---------------------------------------------------------------------------- 2. grille


def lignes_menages(annee: int) -> list[dict[str, Any]]:
    """Les lignes des ménages d'une année, avec l'usage que D-745 a préenregistré : une
    ligne notée en calage pour l'EEC après coup (D-762, la prime de 2024) reste notée en
    validation ici, sur les deux populations, comme D-740 et D-745 l'ont écrit."""
    from impots import verification

    return [{**ligne, "usage": ligne.get("usage_preenregistre", ligne["usage"])}
            for ligne in verification.lignes()
            if ligne["annee"] == annee and ligne["id"] not in LIGNES_ENTREPRISES
            and ligne["publie"] is not None and ligne["usage"] in ("validation",
                                                                   "calibration")]


def grille(source: Source, annees: tuple[int, ...] = ANNEES_GRILLE, *,
           tirages: int = TIRAGES, graine: int = GRAINE, ir_net: bool = True
           ) -> dict[str, Any]:
    """Les lignes des ménages de la grille, par année ; la note porte sur la validation.

    `ir_net` à False saute la passe de l'IR net, qui impute les niches sur les classeurs de
    la DGFiP : seuls les tests le font, faute des classeurs dans la CI, et ses lignes sont
    alors « non mesurées », dites. La mesure de D-745 la garde."""
    from impots import verification
    from impots.population import aggregate

    _sans_moteur_rapide()
    out: dict[str, Any] = {"annees": {}}
    tenus: list[bool] = []
    for annee in annees:
        frame, record = source.cadre(annee, None)
        m, _, h, h_ir = verification.mesures_menages_detail(annee, source.lots, frame=frame,
                                                            record=record, ir_net=ir_net)
        bornes = intervalle(h, verification.mesures_de_passe, tirages=tirages,
                            graine=graine)
        if h_ir is not None:
            bornes |= intervalle(h_ir, lambda hb: verification.mesures_ir_de(
                aggregate.aggregate(hb).totals), tirages=tirages, graine=graine)
        n_tranche: int | None = None
        lignes = []
        for ligne in lignes_menages(annee):
            if ligne["modele"] == verification.MESURE_BANDEAU_TRANCHE:
                m, bornes, n_tranche = complement(source, frame, annee, m, bornes,
                                                  tirages=tirages, graine=graine)
            if ligne["modele"] not in m:
                lignes.append({"id": ligne["id"], "verdict": "non mesurée par la passe",
                               "raison": ("la passe de l'IR net sautée" if not ir_net
                                          and ligne["modele"].startswith("ir") else
                                          "absente de la passe")})
                continue
            sim = m[ligne["modele"]]
            ecart, verdict = verification.noter(ligne, sim)
            lignes.append({"id": ligne["id"], "usage": ligne["usage"], "publie": ligne[
                "publie"], "simule": sim, "intervalle": bornes.get(ligne["modele"]),
                "ecart": ecart, "tolerance": ligne["tolerance"], "verdict": verdict,
                "effectif": (n_tranche
                             if ligne["modele"] == verification.MESURE_BANDEAU_TRANCHE
                             else effectif_grille(ligne["modele"], h, h_ir))})
            if ligne["usage"] == "validation":
                tenus.append(verdict == "dans la tolérance")
        out["annees"][annee] = {"vieillissement": record, "lignes": lignes,
                                "menages": h.height}
    out["note"] = note(tenus)
    return out


def complement(source: Source, frame: pl.DataFrame, annee: int, m: dict[str, float],
               bornes: dict[str, Any], *, tirages: int = TIRAGES, graine: int = GRAINE
               ) -> tuple[dict[str, float], dict[str, Any], int | None]:
    """La ligne de D-531, que la passe de la grille ne porte pas, lue par personne sur le
    même cadre (D-750), et son intervalle : les ménages sont tirés comme pour les autres
    lignes, et la part ne dépend que du nombre de fois qu'un ménage est tiré, quel que soit
    le poids de ses membres (l'ERFS pèse les individus, `wpri`). Et son effectif (D-752) :
    les ménages non pondérés dont un membre porte du bandeau entre 2,5 et 3,5 Smic."""
    from impots import verification

    cle = verification.MESURE_BANDEAU_TRANCHE
    if cle in m:
        return m, bornes, None
    personnes = verification.bandeau_famille_par_personne(frame, annee, source.lots)
    bw = pl.col("bandeau") * pl.col("weight")
    haut = (pl.col("smic") > 2.5) & (pl.col("smic") <= 3.5)
    n = personnes.filter(haut & (pl.col("bandeau") != 0))["household_id"].n_unique()
    menages = (personnes.group_by("household_id", maintain_order=True)
               .agg(bw.sum().alias("tot"), bw.filter(haut).sum().alias("haut"))
               .with_columns(pl.lit(1.0).alias("weight")))

    def part(hb: pl.DataFrame) -> float | None:
        k = hb["weight"].to_numpy()
        t = float((k * hb["tot"].to_numpy()).sum())
        return float((k * hb["haut"].to_numpy()).sum()) / t if t > 0 else None

    return ({**m, cle: verification.part_bandeau_tranche(personnes)},
            {**bornes, cle: intervalle(menages, part, tirages=tirages, graine=graine)}, n)


# ---------------------------------------------------------------------------- 3. cas


def annee_des_montants(chiffrage: Any) -> tuple[int, str | None]:
    """L'année des montants de la population du cas sur l'EEC, et son jeu au-delà de 2024 :
    l'ERFS est portée à la même (D-745)."""
    v = chiffrage.vieillissement
    if v:
        return int(v["vers"]), v.get("jeu")
    return int(chiffrage.population_vintage), None


def prix_du_cas(cle: str, source: Source, *, tirages: int = TIRAGES, graine: int = GRAINE
                ) -> dict[str, Any]:
    """Un cas du registre, rechiffré sur la source, noté à sa tolérance."""
    from impots import preregistration, scenarios
    from impots.api.schemas import ReformSpec
    from impots.population import aggregate
    from impots.population import imputations as imp

    _sans_moteur_rapide()
    c = preregistration.load(cle)
    if c.moins:
        raise MesureRefusee(f"{cle} : un cas retranché n'est pas dans la mesure de D-745")
    scenario = scenarios.load(c.scenario)
    reforme = ReformSpec(**c.reform) if c.reform else scenario.reform
    annee_pop, jeu = annee_des_montants(c)
    frame, record = source.cadre(annee_pop, jeu)
    imputees = imp.imputations(reforme, scenario.year, demandees=scenario.imputations,
                               chemin=f"la mesure de « {cle} »")
    extra: dict[str, Any] = {}
    if imputees.capital and scenario.year != 2024 and record.get("facteur_salaires"):
        extra["capital_index"] = record["facteur_salaires"]
    if imputees.menages:
        extra["menages_facteurs"] = {
            "wage": record.get("facteur_salaires", 1.0),
            "price": record.get("facteur_prix", 1.0),
            "pension": record.get("facteur_pensions", 1.0)}
    h = menages(source, frame, year=scenario.year, reform=reforme, tier="full",
                **imputees.runner(), **extra)
    # Un cas révisé en effet budgétaire (D-292, D-704) : sa conversion de l'année pleine,
    # linéaire, appliquée telle quelle (le rapport que le registre garde).
    conversion = (c.mechanical_eur / c.revision["annee_pleine_eur"]
                  if c.revision and c.revision.get("annee_pleine_eur") else 1.0)

    def mecanique(hb: pl.DataFrame) -> float:
        return float(aggregate.aggregate(hb).reform_cost) * conversion

    simule = mecanique(h)
    g = preregistration.grade(replace(c, mechanical_eur=simule))
    return {"cas": cle, "annee_loi": scenario.year, "annee_montants": annee_pop,
            "simule_eur": simule, "intervalle_eur": intervalle(
                h, mecanique, tirages=tirages, graine=graine),
            "publie_eur": g.published_eur, "ecart": g.relative_gap,
            "verdict": g.verdict, "imputations": list(imputees.noms()),
            "menages": h.height, "effectif": contribuent(h), "vieillissement": record}


def cas(source: Source, cles: tuple[str, ...] = CAS_MENAGES, **kw: Any) -> dict[str, Any]:
    out: dict[str, Any] = {"cas": {}}
    tenus = []
    for cle in cles:
        try:
            r = prix_du_cas(cle, source, **kw)
        except (ValueError, RuntimeError) as refus:
            out["cas"][cle] = {"verdict": "refusé", "raison": str(refus)}
            continue
        out["cas"][cle] = r
        tenus.append(r["verdict"] == "within")
    out["note"] = note(tenus)
    return out


# ---------------------------------------------------------------------------- 4. juges


def _juges_b30() -> Any:
    chemin = ROOT / "scripts" / "juges_deciles_b30.py"
    spec = importlib.util.spec_from_file_location("_juges_deciles_b30_mesure", chemin)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module          # ses dataclasses lisent leur module
    spec.loader.exec_module(module)
    return module


def juge(cle: str, source: Source, sortie: Path, *, alternative: bool = False,
         tirages: int = TIRAGES, graine: int = GRAINE) -> dict[str, Any]:
    """Un juge par décile sur la source, ses grandeurs et son verdict (D-709, D-710)."""
    j30 = _juges_b30()
    definition = j30.JUGES[cle]
    annee_pop = definition.alternative if alternative else definition.population
    frame, record = source.cadre(annee_pop, None)
    nom = f"{source.nom}_{cle}" + ("_alternative" if alternative else "")
    chemin = j30.passe(cle, alternative, menages=source.echantillon, sortie=sortie,
                       frame=frame, nom=nom, vieillissement=record,
                       lots=1 if source.echantillon is not None else source.lots)
    h = pl.read_parquet(chemin)
    servi = j30.mesurer(h, j30.champ(h))
    publies = json.loads(j30.PUBLIES.read_text(encoding="utf-8"))
    lu = j30.juge_lu(publies, cle)
    bornes = intervalle(h, lambda hb: j30.mesurer(hb, j30.champ(hb))["ensemble"],
                        tirages=tirages, graine=graine)
    return {"juge": cle, "annee_population": annee_pop, "alternative": alternative,
            "servi_au_champ": servi, "intervalle_g1": bornes,
            "verdict": ("non noté (l'alternative)" if alternative else
                        j30.verdict(servi, lu) if lu is not None else "juge non lu"),
            "menages": h.height, "vieillissement": record}


def juges(source: Source, sortie: Path, cles: tuple[str, ...] = JUGES, **kw: Any
          ) -> dict[str, Any]:
    out: dict[str, Any] = {"juges": {}}
    tenus = []
    for cle in cles:
        try:
            r = juge(cle, source, sortie, **kw)
        except (ValueError, RuntimeError) as refus:
            out["juges"][cle] = {"verdict": "refusé", "raison": str(refus)}
            continue
        out["juges"][cle] = r
        if isinstance(r["verdict"], dict):
            tenus.append(bool(r["verdict"]["tient"]))
    if "j5" in cles:
        try:
            out["juges"]["j5_alternative"] = juge("j5", source, sortie, alternative=True,
                                                  **kw)
        except (ValueError, RuntimeError) as refus:
            out["juges"]["j5_alternative"] = {"verdict": "refusé", "raison": str(refus)}
    out["note"] = note(tenus)
    return out


# ---------------------------------------------------------------------------- 5. E2


def _quantiles_ponderes(x: np.ndarray, w: np.ndarray, qs: list[float]) -> np.ndarray:
    ordre = np.argsort(x)
    cum = np.cumsum(w[ordre]) / w.sum()
    return np.array([x[ordre][np.searchsorted(cum, q)] for q in qs])


def _classe(x: np.ndarray, w: np.ndarray, n: int) -> np.ndarray:
    seuils = _quantiles_ponderes(x, w, [k / n for k in range(1, n)])
    return np.searchsorted(seuils, x, side="right")


def _composition(personnes: pl.DataFrame) -> pl.DataFrame:
    """La composition de chaque ménage, lue sur ses rôles : celle de `TYPMEN`."""
    r = pl.col("role_menage")
    par = personnes.group_by("household_id").agg(
        pl.len().alias("n"), (r == "conjoint").sum().alias("conj"),
        (r == "enfant").sum().alias("enf"), (r == "autre").sum().alias("autres"))
    comp = (pl.when(pl.col("n") == 1).then(pl.lit("seul"))
            .when(pl.col("autres") > 0).then(pl.lit("autre"))
            .when((pl.col("conj") > 0) & (pl.col("enf") > 0))
            .then(pl.lit("couple_avec_enfants"))
            .when(pl.col("conj") > 0).then(pl.lit("couple_sans_enfant"))
            .when(pl.col("enf") > 0).then(pl.lit("monoparental"))
            .otherwise(pl.lit("autre")))
    return par.select(pl.col("household_id").cast(pl.String), comp.alias("composition"))


def _profil(nv: np.ndarray, w_menage: np.ndarray, n_personnes: np.ndarray,
            compo: np.ndarray, panier: np.ndarray) -> dict[str, Any]:
    """Les grandeurs des axes : parts de revenu par décile (pondéré personne), composition
    par quartile, part du panier par quartile."""
    wp = w_menage * n_personnes
    d = _classe(nv, wp, 10)
    q = _classe(nv, wp, 4)
    masse = nv * wp
    a1 = [float(masse[d == k].sum() / masse.sum()) for k in range(10)]
    a2 = {f"Q{k + 1}": {c: float(w_menage[(q == k) & (compo == c)].sum()
                                 / w_menage[q == k].sum()) for c in COMPOSITIONS}
          for k in range(4)}
    m3 = panier * w_menage
    a3 = [float(m3[q == k].sum() / m3.sum()) if m3.sum() > 0 else None for k in range(4)]
    # Les effectifs non pondérés de chaque case (D-752) : une clé de plus.
    effectifs = {"a1": [int((d == k).sum()) for k in range(10)],
                 "a2": {f"Q{k + 1}": {c: int(((q == k) & (compo == c)).sum())
                                      for c in COMPOSITIONS} for k in range(4)},
                 "a3": [int(((q == k) & (panier != 0)).sum()) for k in range(4)]}
    return {"a1": a1, "a2": a2, "a3": a3, "effectifs": effectifs}


def observe_erfs(population: Any) -> dict[str, Any]:
    """Les grandeurs E2 de l'ERFS observée, à 2022 : le revenu disponible observé par unité
    de consommation, la composition `typmen`, le panier observé."""
    from impots.population.aggregate import consumption_units

    p = population.personnes
    par = p.group_by("household_id").agg(
        pl.len().alias("n"), (pl.col("age") >= 14).sum().alias("a14"),
        (pl.col("age") < 14).sum().alias("e14"))
    m = population.menages.join(par, on="household_id", how="left", validate="1:1")
    uc = consumption_units(m["a14"].to_numpy(), m["e14"].to_numpy())
    compo = np.array([TYPMEN.get(int(t), "autre") for t in m["typmen"].to_list()],
                     dtype=object)
    capital = (p.group_by("household_id").agg(
        ((pl.col("revenu_capitaux_declare") > 0) | (pl.col("revenu_foncier_declare") > 0))
        .any().alias("k")).join(m.select("household_id", "weight"), on="household_id"))
    w = m["weight"].to_numpy().astype(float)
    return {**_profil(m["revdisp"].to_numpy() / uc, w, m["n"].to_numpy(), compo,
                      sum(m[c].to_numpy() for c in PANIER_OBSERVE)),
            "a4_part_menages_capital": float(
                (capital["k"].to_numpy() * capital["weight"].to_numpy()).sum()
                / capital["weight"].sum()),
            "menages": m.height}


def e2(source: Source, observe: dict[str, Any]) -> dict[str, Any]:
    """Les axes de D-136 : le modèle sur la source, à la loi de 2022, contre l'observé."""
    from impots.population.aggregate import consumption_units

    _sans_moteur_rapide()
    frame, record = source.cadre(ANNEE_E2, None)
    frame = frame.filter(pl.col("region") == "metropole")
    h = menages(source, frame, year=ANNEE_E2, tier="full")
    h = h.with_columns(pl.col("household_id").cast(pl.String)).join(
        _composition(frame), on="household_id", how="left", validate="1:1")
    uc = consumption_units(h["n_aged_14_plus"].to_numpy(), h["n_children_under_14"].to_numpy())
    modele = _profil(h["revenu_disponible"].to_numpy() / uc,
                     h["weight"].to_numpy().astype(float), h["n_persons"].to_numpy(),
                     h["composition"].to_numpy(),
                     sum(h[c].to_numpy() for c in PANIER_MODELE))

    def rel(a: float | None, b: float | None) -> float | None:
        return None if a is None or b in (None, 0) else a / b - 1.0

    nm, no = modele["effectifs"], observe["effectifs"]
    a1 = [{"decile": k + 1, "modele": modele["a1"][k], "observe": observe["a1"][k],
           "ecart": rel(modele["a1"][k], observe["a1"][k]),
           "effectif_modele": nm["a1"][k], "effectif_observe": no["a1"][k]}
          for k in range(10)]
    a2 = [{"quartile": qk, "composition": c, "modele": modele["a2"][qk][c],
           "observe": observe["a2"][qk][c], "ecart": rel(modele["a2"][qk][c],
                                                         observe["a2"][qk][c]),
           "effectif_modele": nm["a2"][qk][c], "effectif_observe": no["a2"][qk][c]}
          for qk in modele["a2"] for c in COMPOSITIONS]
    a3 = [{"quartile": f"Q{k + 1}", "modele": modele["a3"][k], "observe": observe["a3"][k],
           "ecart": rel(modele["a3"][k], observe["a3"][k]),
           "effectif_modele": nm["a3"][k], "effectif_observe": no["a3"][k]}
          for k in range(4)]

    def tient(e: float | None, tol: float) -> bool:
        return e is not None and abs(e) <= tol + 1e-12

    def a2_tient(x: dict[str, Any]) -> bool:
        if x["observe"] == 0:
            return x["modele"] == 0
        return tient(x["ecart"], TOLERANCE_A2)

    return {
        "vieillissement": record, "menages": h.height,
        "A1": {"deciles": a1, "tient": all(tient(x["ecart"], TOLERANCE_A1)
                                           for x in a1[1:9]),
               "note": "D2 à D9 ; D1 et D10 sans verdict (D-136)"},
        "A2": {"cases": a2, "tient": all(a2_tient(x) for x in a2)},
        "A3": {"quartiles": a3, "tient": all(tient(x["ecart"], TOLERANCE_A3) for x in a3),
               "panier_modele": PANIER_MODELE, "panier_observe": PANIER_OBSERVE},
        "A4": {"part_menages_capital_observee": observe["a4_part_menages_capital"],
               "note": "sans verdict (D-136)"},
    }


# ---------------------------------------------------------------------------- 6. le calage
# Les lignes C1 à C6 de D-740, dans leur note à part : les tolérances, les années et les
# lectures sont celles de l'entrée, fixées avant tout calcul. Chaque publié est lu là où le
# calage de l'EEC le lit (`margins`, `lignes.json`), pas recopié.

#: D-740 : 10 % pour une masse ou un effectif, 15 % pour une part.
TOLERANCE_NIVEAU, TOLERANCE_PART = 0.10, 0.15
#: C1 sur les trois années de la grille ; C2 et C3 en 2024 ; C4 à C6 sur les poids de 2022.
ANNEES_C1 = (2022, 2023, 2024)
ANNEE_C2_C3 = 2024
ANNEE_DEMOGRAPHIE = 2022
#: Les types de ménages de la marge (`calibrate.household_type`) et les statuts de LOG T10.
TYPES_MENAGES = ("personne_seule", "couple_sans_enfant", "couple_avec_enfant",
                 "monoparentale", "complexe")
STATUTS = ("proprietaire", "locataire_hlm", "locataire_autre", "loge_gratuitement")


@dataclass(frozen=True)
class LigneCalage:
    """Une ligne de D-740 : ce qu'elle lit sur le cadre des ménages, contre quel publié."""

    id: str
    groupe: str
    annee: int
    nature: str        # « niveau » ou « part »
    publie: float
    tolerance: float
    source: str
    colonne: str | None = None
    """Le montant ou le compte sommé (niveau), None : les ménages eux-mêmes."""
    categorie: tuple[str, str] | None = None
    """(colonne, valeur) d'une part : les ménages de cette catégorie sur tous."""


def lignes_calage() -> list[LigneCalage]:
    """Les lignes de D-740, avec leurs publiés lus à leur source."""
    from impots import verification
    from impots.population import margins

    out = []
    pensions = {x["annee"]: x for x in verification.lignes()
                if x["id"] == "pensions_declarees"}
    for annee in ANNEES_C1:
        x = pensions[annee]
        out.append(LigneCalage("pensions_declarees", "C1", annee, "niveau", x["publie"],
                               TOLERANCE_NIVEAU, x["source"], colonne="pension"))
    out.append(LigneCalage(
        "salaires_bruts_champ_enquete", "C2", ANNEE_C2_C3, "niveau",
        margins.TOTAL_GROSS_WAGES.value * margins.CHAMP_SALARIES_ENQUETE.value,
        TOLERANCE_NIVEAU, f"{margins.TOTAL_GROSS_WAGES.source}, au champ de l'enquête "
        f"({margins.CHAMP_SALARIES_ENQUETE.value:.4f})", colonne="salaire"))
    out.append(LigneCalage("allocations_chomage", "C3", ANNEE_C2_C3, "niveau",
                           margins.UNEMPLOYMENT_BENEFIT_SPEND.value, TOLERANCE_NIVEAU,
                           margins.UNEMPLOYMENT_BENEFIT_SPEND.source, colonne="chomage"))
    total = margins.HOUSEHOLDS.value
    out.append(LigneCalage("menages", "C4", ANNEE_DEMOGRAPHIE, "niveau", total,
                           TOLERANCE_NIVEAU, margins.HOUSEHOLDS.source))
    for t in TYPES_MENAGES:
        out.append(LigneCalage(f"menages_part_{t}", "C4", ANNEE_DEMOGRAPHIE, "part",
                               margins.HOUSEHOLDS_BY_TYPE[t] / total, TOLERANCE_PART,
                               margins.HOUSEHOLD_TYPES.source, categorie=("hh_type", t)))
    tenure = sum(margins.TENURE_2023.values())
    for t in STATUTS:
        out.append(LigneCalage(f"statut_part_{t}", "C5", ANNEE_DEMOGRAPHIE, "part",
                               margins.TENURE_2023[t] / tenure, TOLERANCE_PART,
                               margins.HOUSEHOLDS_BY_TENURE.source,
                               categorie=("tenure", t)))
    out.append(LigneCalage("enfants_moins_de_15_ans", "C6", ANNEE_DEMOGRAPHIE, "niveau",
                           margins.CHILDREN_UNDER_15.value, TOLERANCE_NIVEAU,
                           margins.CHILDREN_UNDER_15.source, colonne="enfants_15"))
    return out


#: Les colonnes du cadre des personnes que chaque montant somme.
_MONTANTS = {"pension": "pension_annuelle", "salaire": "salaire_brut_annuel",
             "chomage": "chomage_annuel"}


def menages_calage(frame: pl.DataFrame) -> pl.DataFrame:
    """Le cadre des ménages des lignes de D-740. Le poids d'un ménage est la moyenne de ceux
    de ses membres (`incomes.household_share_of_france`, `calibrate.py`) ; un montant y est
    la somme pondérée de ses membres divisée par ce poids, pour qu'un tirage du bootstrap,
    qui multiplie le poids du ménage, multiplie la somme. Le type est celui de la marge
    (`calibrate.household_type`), le statut celui de LOG T10 (`calibrate.TENURE`) ; un
    statut absent du cadre reste absent."""
    from impots.population.calibrate import TENURE, household_type

    f = household_type(frame)
    w = pl.col("weight")
    sommes = [(w * pl.col(c).fill_null(0.0)).sum().alias(nom)
              for nom, c in _MONTANTS.items() if c in f.columns]
    sommes.append((w * (pl.col("age") < 15).cast(pl.Float64)).sum().alias("enfants_15"))
    autres = [pl.col("hh_type").first()]
    if "statut_occupation" in f.columns:
        autres.append(pl.col("statut_occupation").first()
                      .replace_strict(TENURE, default="locataire_autre").alias("tenure"))
    h = f.group_by("household_id", maintain_order=True).agg(
        w.mean().alias("weight"), *sommes, *autres)
    noms = [n for n in (*_MONTANTS, "enfants_15") if n in h.columns]
    return h.with_columns((pl.col(n) / pl.col("weight")).alias(n) for n in noms)


def _valeur(ligne: LigneCalage, h: pl.DataFrame) -> float | None:
    w = h["weight"].to_numpy().astype(np.float64)
    if ligne.categorie is not None:
        col, val = ligne.categorie
        return float(w[h[col].to_numpy() == val].sum() / w.sum()) if w.sum() > 0 else None
    if ligne.colonne is None:
        return float(w.sum())
    return float((w * h[ligne.colonne].to_numpy()).sum())


def _effectif_calage(ligne: LigneCalage, h: pl.DataFrame) -> int:
    """Les ménages non pondérés qui portent la ligne : ceux de la catégorie d'une part, ceux
    dont le montant ou le compte est non nul, tous pour le nombre de ménages."""
    if ligne.categorie is not None:
        col, val = ligne.categorie
        return int((h[col] == val).sum())
    if ligne.colonne is None:
        return h.height
    return int((h[ligne.colonne] != 0).sum())


def _non_mesuree(ligne: LigneCalage, h: pl.DataFrame, source: Source) -> str | None:
    if ligne.categorie is not None and ligne.categorie[0] == "tenure":
        if "tenure" not in h.columns:
            return "le statut d'occupation est absent du cadre"
        if "statut_occupation" in source.essai:
            return "le statut d'occupation n'est pas branché, valeur d'essai (D-732)"
    if ligne.colonne in _MONTANTS and ligne.colonne not in h.columns:
        return f"« {_MONTANTS[ligne.colonne]} » est absente du cadre"
    if ligne.colonne in _MONTANTS and _MONTANTS[ligne.colonne] in source.essai:
        return f"« {_MONTANTS[ligne.colonne]} » porte une valeur d'essai"
    return None


def calage(source: Source, *, tirages: int = TIRAGES, graine: int = GRAINE,
           annees_c1: tuple[int, ...] = ANNEES_C1) -> dict[str, Any]:
    """Les lignes C1 à C6 de D-740 sur la source, chacune avec son intervalle bootstrap
    (D-745) et son effectif (D-752), dans une note à part : les niveaux (C1, C2, C3, le
    total de C4, C6) et les parts (C4, C5). Sur une source calée sur ces cibles (l'EEC),
    elles sont un témoin. Une ligne hors de sa tolérance ne recale rien (D-740)."""
    lignes = [x for x in lignes_calage() if x.groupe != "C1" or x.annee in annees_c1]
    out: list[dict[str, Any]] = []
    niveaux: list[bool] = []
    parts: list[bool] = []
    for annee in sorted({x.annee for x in lignes}):
        frame, record = source.cadre(annee, None)
        h = menages_calage(frame)
        ici = [x for x in lignes if x.annee == annee]
        mesurables = [x for x in ici if _non_mesuree(x, h, source) is None]

        def statistique(hb: pl.DataFrame, mesurables: list[LigneCalage] = mesurables
                        ) -> dict[str, float | None]:
            return {f"{x.id}_{x.annee}": _valeur(x, hb) for x in mesurables}

        bornes = (intervalle(h, statistique, tirages=tirages, graine=graine)
                  if mesurables else {})
        for x in ici:
            base = {"id": x.id, "groupe": x.groupe, "annee": x.annee, "nature": x.nature,
                    "publie": x.publie, "tolerance": x.tolerance, "source": x.source,
                    "vieillissement": record}
            raison = _non_mesuree(x, h, source)
            if raison is not None:
                out.append({**base, "verdict": "non mesurée", "raison": raison})
                continue
            sim = _valeur(x, h)
            ecart = None if sim is None else sim / x.publie - 1.0
            tient = ecart is not None and abs(ecart) <= x.tolerance + 1e-12
            out.append({**base, "simule": sim, "ecart": ecart,
                        "intervalle": bornes.get(f"{x.id}_{x.annee}"),
                        "effectif": _effectif_calage(x, h),
                        "verdict": "dans la tolérance" if tient else "hors de la tolérance"})
            (niveaux if x.nature == "niveau" else parts).append(tient)
    return {"decision": "D-740", "temoin": source.calee, "lignes": out,
            "note_niveaux": note(niveaux), "note_parts": note(parts),
            "note": note(niveaux + parts)}


# ---------------------------------------------------------------------------- l'ensemble


def _commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                              text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "inconnu"


def mesurer(sources: list[Source], observe: dict[str, Any] | None, sortie: Path, *,
            acceptation_seule: bool = False, tirages: int = TIRAGES, graine: int = GRAINE,
            cles_cas: tuple[str, ...] = CAS_MENAGES, cles_juges: tuple[str, ...] = JUGES,
            annees: tuple[int, ...] = ANNEES_GRILLE, ir_net: bool = True) -> dict[str, Any]:
    """La mesure de D-745, source par source, dans son ordre. `sortie` reçoit les passes des
    juges, hors du dépôt."""
    from impots.erfs.diffusion import DiffusionRefusee, _dans_le_depot

    if _dans_le_depot(sortie):
        raise DiffusionRefusee(f"{sortie} est dans le dépôt : les passes de la mesure "
                               f"dérivent de l'ERFS et n'y vont pas (D-755)")
    kw = {"tirages": tirages, "graine": graine}
    resultat: dict[str, Any] = {"decision": "D-745", "commit": _commit(),
                                "tirages": tirages, "graine": graine,
                                "etape": "acceptation" if acceptation_seule else "tout",
                                "ir_net": ir_net, "sources": {}}
    for s in sources:
        r: dict[str, Any] = {"acceptation": acceptation(s, **kw)}
        if not acceptation_seule:
            r["grille"] = grille(s, annees, ir_net=ir_net, **kw)
            r["cas"] = cas(s, cles_cas, **kw)
            r["juges"] = juges(s, sortie, cles_juges, **kw)
            if observe is not None:
                r["e2"] = e2(s, observe)
            # À côté, sa note à part (D-740) : la note de D-745 n'en dépend pas.
            r["calage"] = calage(s, **kw)
        resultat["sources"][s.nom] = r
    return resultat


def ecrire_local(resultat: dict[str, Any], chemin: Path) -> Path:
    """Le résultat, hors du dépôt : il dérive de l'ERFS (D-755)."""
    from impots.erfs.diffusion import DiffusionRefusee, _dans_le_depot

    if _dans_le_depot(chemin):
        raise DiffusionRefusee(f"{chemin} est dans le dépôt : le résultat de la mesure n'en "
                               f"sort que par `diffusion.liberer` (D-755)")
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(json.dumps(resultat, ensure_ascii=False, indent=1, default=float)
                      + "\n", encoding="utf-8")
    return chemin


# ---------------------------------------------------------------------------- les tableaux
# Ce qui peut sortir de la machine du propriétaire (D-752) : des tableaux de nombres, chacun
# avec l'effectif non pondéré de chaque case, qui passent par `diffusion.liberer`. Le tableau
# entier, ou rien : une case sous le plancher, un effectif inconnu ou une décision absente le
# retiennent entier (la soustraction des marges, `disclosure.check`).

#: Le plancher de D-745, en ménages non pondérés.
PLANCHER = 50
SORTIE = "rapports_erfs"


@dataclass(frozen=True)
class Tableau:
    """Un tableau à publier : ses cases, ou la raison qui le retient avant `liberer`."""

    nom: str
    titre: str
    cases: tuple[Any, ...]
    manque: str | None = None


def _cases(lignes: list[tuple[str, Any, Any]]) -> tuple[tuple[Any, ...], str | None]:
    """(libellé, valeur, effectif) → des `diffusion.Case`, et ce qui manque, dit."""
    from impots.erfs.diffusion import Case

    cases, manque = [], []
    for libelle, valeur, n in lignes:
        if valeur is None or n is None:
            manque.append(libelle)
            continue
        cases.append(Case(libelle, float(valeur), int(n)))
    raison = (f"valeur ou effectif inconnu : {manque[:5]}" if manque else
              None if cases else "aucune case")
    return tuple(cases), raison


def _avec_bornes(libelle: str, valeur: Any, bornes: Any, n: Any
                 ) -> list[tuple[str, Any, Any]]:
    lignes = [(libelle, valeur, n)]
    if bornes is not None:
        lignes += [(f"{libelle}, borne basse", bornes[0], n),
                   (f"{libelle}, borne haute", bornes[1], n)]
    return lignes


def _tableau(nom: str, titre: str, lignes: list[tuple[str, Any, Any]]) -> Tableau:
    cases, manque = _cases(lignes)
    return Tableau(nom, titre, cases, manque)


def tableaux(resultat: dict[str, Any]) -> list[Tableau]:
    """Les tableaux du résultat de `mesurer`, source par source, dans l'ordre de D-745.
    Les verdicts et les notes ne sont pas des cases : ils se lisent dans la D-entrée."""
    out: list[Tableau] = []
    for s, r in resultat["sources"].items():
        a = r["acceptation"]
        out.append(_tableau(f"{s}_acceptation", f"{s} : {a['cas']}, coût simulé (euros)",
                            _avec_bornes("coût simulé", a["simule_eur"],
                                         a["intervalle_eur"], a.get("effectif"))))
        for annee, g in r.get("grille", {}).get("annees", {}).items():
            lignes: list[tuple[str, Any, Any]] = []
            for ligne in g["lignes"]:
                if "simule" in ligne:
                    lignes += _avec_bornes(ligne["id"], ligne["simule"],
                                           ligne["intervalle"], ligne.get("effectif"))
            out.append(_tableau(f"{s}_grille_{annee}", f"{s} : grille de {annee}", lignes))
        if "cas" in r:
            lignes = []
            for cle, c in r["cas"]["cas"].items():
                if "simule_eur" in c:
                    lignes += _avec_bornes(cle, c["simule_eur"], c["intervalle_eur"],
                                           c.get("effectif"))
            out.append(_tableau(f"{s}_cas", f"{s} : les cas de ménages (euros)", lignes))
        for cle, j in r.get("juges", {}).get("juges", {}).items():
            if "servi_au_champ" not in j:
                continue
            v = j["servi_au_champ"]
            n = v.get("effectifs_deciles") or [None] * 10
            lignes = _avec_bornes("ensemble", v["ensemble"], j["intervalle_g1"],
                                  v["menages"])
            lignes += [(f"D{k + 1}", v["deciles"][k], n[k]) for k in range(10)]
            out.append(_tableau(f"{s}_juge_{cle}", f"{s} : juge {cle}, gain moyen par "
                                f"personne (euros par an)", lignes))
        if "calage" in r:
            lignes = []
            for x in r["calage"]["lignes"]:
                if "simule" in x:
                    lignes += _avec_bornes(f"{x['id']} {x['annee']}", x["simule"],
                                           x["intervalle"], x.get("effectif"))
            out.append(_tableau(f"{s}_calage", f"{s} : les lignes du calage (D-740)",
                                lignes))
        if "e2" in r:
            e = r["e2"]
            for axe, cle, cles_case in (("A1", "deciles", ("decile",)),
                                        ("A2", "cases", ("quartile", "composition")),
                                        ("A3", "quartiles", ("quartile",))):
                lignes = []
                for x in e[axe][cle]:
                    nom = " ".join(str(x[k]) for k in cles_case)
                    lignes += [(f"{nom}, modèle", x["modele"], x.get("effectif_modele")),
                               (f"{nom}, observé", x["observe"], x.get("effectif_observe"))]
                out.append(_tableau(f"{s}_e2_{axe.lower()}", f"{s} : E2, axe {axe}",
                                    lignes))
    return out


def publier(resultat: dict[str, Any], decision: str, dossier: Path, *,
            plancher: int = PLANCHER, sortie: str = SORTIE) -> dict[str, Any]:
    """Chaque tableau par `liberer`, écrit par `ecrire_libere` dans `dossier` ; un tableau
    refusé est retenu entier, avec sa raison. Les retenus ne s'écrivent pas : leur raison
    peut nommer une case fine, elle reste sur la machine du propriétaire."""
    from impots.erfs.diffusion import DiffusionRefusee, ecrire_libere, liberer
    from impots.erfs.disclosure import DisclosureRefused

    ecrits, retenus = [], []
    for t in tableaux(resultat):
        if t.manque is not None:
            retenus.append({"tableau": t.nom, "raison": t.manque})
            continue
        try:
            libere = liberer(t.titre, list(t.cases), plancher=plancher, sortie=sortie,
                             decision=decision)
        except (DiffusionRefusee, DisclosureRefused) as refus:
            retenus.append({"tableau": t.nom, "raison": str(refus)})
            continue
        ecrits.append(str(ecrire_libere(libere, dossier / f"{t.nom}.json")))
    return {"ecrits": ecrits, "retenus": retenus}
