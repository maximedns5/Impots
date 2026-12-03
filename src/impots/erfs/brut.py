"""Du déclaré au brut : les salaires et le chômage de l'ERFS, inversés par le barème (D-733).

L'ERFS porte les montants déclarés à l'impôt : le salaire net imposable (`zsali`), le
chômage imposable (`zchoi`). Le moteur lit des bruts (`salaire_de_base`, `chomage_brut`),
dont il retire lui-même les cotisations et la CSG déductible. Ce module cherche, personne
par personne, le brut dont openfisca, **au barème de l'année des revenus** (2022 pour
l'ERFS 2022), tire exactement l'imposable déclaré. Aucun ratio moyen : celui de
`incomes.IMPOSABLE_SUR_BRUT` (0,8285) est une moyenne de la population EEC de 2024, faite
par le modèle ; l'appliquer à l'ERFS mettrait le modèle dans la donnée.

LA MÉTHODE. L'imposable est une fonction croissante et continue du brut, linéaire par
morceaux (les plafonds de la sécurité sociale, l'exonération du chômage). On l'encadre
entre le déclaré lui-même (l'imposable ne dépasse jamais le brut) et le double, puis on
resserre par fausse position modifiée (Illinois) : chaque pas est une simulation sur tout
le vecteur. L'arrêt est à `TOLERANCE` euros près, sur chaque personne ; au-delà de
`ITERATIONS` pas, l'inversion lève plutôt que de rendre un brut approché sans le dire.

LES HYPOTHÈSES, DITES ICI ET COMPTÉES DANS `stats`, parce que les variables FPR qui les
lèveraient sont à confirmer par le dictionnaire (D-731) :

* **la catégorie de salarié est la même pour tous**, passée en argument (le constructeur
  passe `prive_non_cadre`) : la PCS et l'employeur public sont à brancher. Un cadre a la
  contribution APEC et la CET au-delà du plafond ; un titulaire de la fonction publique a
  d'autres cotisations ;
* **le salaire est réparti sur douze mois égaux, à temps plein** : les mois travaillés et
  la quotité sont à brancher. Le plafond de la sécurité sociale est mensuel, donc un
  salaire concentré sur peu de mois cotise moins au-delà ;
* **aucune part exonérée** : l'imposable déclaré ne compte pas les heures
  supplémentaires exonérées, que le brut reconstruit ne compte donc pas non plus ;
* **le chômage, sur douze mois égaux** ; la cotisation de retraite complémentaire sur
  l'allocation, qui lit le salaire journalier de référence, est nulle ;
* **le taux de CSG du chômage** lit le revenu fiscal de référence de N−2 : il est approché
  par celui de l'année, reconstitué du déclaré du foyer (`rfr_approche`). Seule
  l'exonération compte : la part déductible est la même au taux réduit et au taux plein.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import polars as pl

#: L'écart admis entre l'imposable du brut trouvé et le déclaré, en euros par an.
TOLERANCE = 0.5
ITERATIONS = 60
#: La borne haute de l'encadrement : un imposable n'est jamais sous la moitié du brut.
BORNE = 2.0
#: L'abattement de 10 % sur traitements et pensions, sans plancher ni plafond : une
#: approximation du revenu fiscal de référence, pour le seul seuil d'exonération du chômage.
ABATTEMENT = 0.10


class InversionImpossible(RuntimeError):
    """Le brut d'un déclaré n'a pas été trouvé dans l'encadrement ou dans le nombre de pas."""


def inverser(f: Callable[[np.ndarray], np.ndarray], cible: np.ndarray,
             tolerance: float = TOLERANCE, iterations: int = ITERATIONS
             ) -> tuple[np.ndarray, int]:
    """(x, pas) tel que |f(x) − cible| ≤ tolérance, f croissante avec f(x) ≤ x.

    Fausse position modifiée, vectorisée : un appel de `f` par pas, sur tout le vecteur.
    """
    cible = np.asarray(cible, dtype=np.float64)
    if (cible < 0).any():
        raise InversionImpossible(f"{int((cible < 0).sum())} déclaré(s) négatif(s)")
    actif = cible > 0
    x = np.where(actif, cible, 0.0)
    if not actif.any():
        return x, 0
    lo, hi = cible.copy(), cible * BORNE
    f_lo, f_hi = f(lo) - cible, f(hi) - cible
    if ((f_lo > tolerance) & actif).any():
        raise InversionImpossible("un imposable dépasse son brut : l'encadrement est faux")
    if ((f_hi < -tolerance) & actif).any():
        raise InversionImpossible(
            f"{int(((f_hi < -tolerance) & actif).sum())} imposable(s) sous la moitié du brut")
    fait = ~actif | (np.abs(f_lo) <= tolerance)
    x = np.where(fait, lo, x)
    cote = np.zeros(cible.shape, dtype=np.int8)
    for pas in range(1, iterations + 1):
        if fait.all():
            return np.where(actif, x, 0.0), pas - 1
        pente = np.where(f_hi != f_lo, f_hi - f_lo, 1.0)
        essai = np.where(fait, x, lo - f_lo * (hi - lo) / pente)
        essai = np.clip(essai, lo, hi)
        y = f(essai) - cible
        x = np.where(fait, x, essai)
        fait |= np.abs(y) <= tolerance
        bas = ~fait & (y < 0)
        haut = ~fait & (y > 0)
        lo, f_lo = np.where(bas, essai, lo), np.where(bas, y, f_lo)
        hi, f_hi = np.where(haut, essai, hi), np.where(haut, y, f_hi)
        # Illinois : la borne qui n'a pas bougé deux fois de suite voit sa valeur divisée.
        f_hi = np.where(bas & (cote == -1), f_hi / 2, f_hi)
        f_lo = np.where(haut & (cote == 1), f_lo / 2, f_lo)
        cote = np.where(bas, -1, np.where(haut, 1, cote)).astype(np.int8)
    if not fait.all():
        raise InversionImpossible(f"{int((~fait).sum())} brut(s) non trouvé(s) en "
                                  f"{iterations} pas")
    return np.where(actif, x, 0.0), iterations


# ----------------------------------------------------------------------------- le barème


def _simulation(personnes: pl.DataFrame, system, annee: int):
    from openfisca_core.simulation_builder import SimulationBuilder

    n = personnes.height
    builder = SimulationBuilder()
    builder.create_entities(system)
    builder.declare_person_entity("individu", np.arange(n))
    texte = {c: np.asarray(personnes[c].cast(pl.String).to_list(), dtype=object)
             for c in ("household_id", "foyer_id", "famille_id",
                       "role_menage", "role_foyer", "role_famille")}
    for entite, cle, role in (("menage", "household_id", "role_menage"),
                              ("foyer_fiscal", "foyer_id", "role_foyer"),
                              ("famille", "famille_id", "role_famille")):
        instance = builder.declare_entity(entite, np.unique(texte[cle]))
        builder.join_with_persons(instance, texte[cle], texte[role])
    simulation = builder.build(system)
    naissances = np.array([f"{annee - a:04d}-01-01" for a in personnes["age"].to_list()],
                          dtype="datetime64[D]")
    simulation.set_input("date_naissance", "ETERNITY", naissances)
    return simulation


def _mois(annee: int) -> list[str]:
    return [f"{annee}-{m:02d}" for m in range(1, 13)]


def imposable_salaire(personnes: pl.DataFrame, brut: np.ndarray, system, annee: int,
                      categorie: str) -> np.ndarray:
    """Le salaire imposable annuel qu'openfisca tire de `brut`, au barème de `annee`."""
    simulation = _simulation(personnes, system, annee)
    possibles = system.variables["categorie_salarie"].possible_values
    cat = possibles.encode(np.full(personnes.height, categorie))
    for mois in _mois(annee):
        simulation.set_input("categorie_salarie", mois, cat)
        simulation.set_input("salaire_de_base", mois, brut / 12.0)
    return np.asarray(simulation.calculate_add("salaire_imposable", str(annee)))


def rfr_approche(personnes: pl.DataFrame) -> pl.DataFrame:
    """Le revenu fiscal de référence du foyer, reconstitué du déclaré : (foyer_id, rfr)."""
    abattus = ["salaire_declare", "chomage_declare", "retraite_declaree",
               "pension_alimentaire_recue"]
    entiers = ["benefice_agricole_declare", "bic_declare", "bnc_declare",
               "revenu_foncier_declare", "revenu_capitaux_declare"]
    return personnes.group_by("foyer_id").agg(
        (sum(pl.col(c) for c in abattus) * (1 - ABATTEMENT)
         + sum(pl.col(c) for c in entiers)).sum().alias("rfr"))


def imposable_chomage(personnes: pl.DataFrame, brut: np.ndarray, system, annee: int,
                      rfr: np.ndarray, nbptr: np.ndarray) -> np.ndarray:
    """Le chômage imposable annuel tiré de `brut`, le RFR et les parts de N−2 donnés."""
    simulation = _simulation(personnes, system, annee)
    simulation.set_input("rfr", str(annee - 2), rfr)
    simulation.set_input("nbptr", str(annee - 2), nbptr)
    for mois in _mois(annee):
        simulation.set_input("chomage_brut", mois, brut / 12.0)
    return np.asarray(simulation.calculate_add("chomage_imposable", str(annee)))


def nombre_de_parts(personnes: pl.DataFrame, system, annee: int) -> np.ndarray:
    """Les parts de chaque foyer, dans l'ordre des `foyer_id` triés, au barème de `annee`."""
    simulation = _simulation(personnes, system, annee)
    return np.asarray(simulation.calculate("nbptr", str(annee)))


def attacher_bruts(personnes: pl.DataFrame, annee: int, categorie: str,
                   system=None) -> tuple[pl.DataFrame, dict]:
    """`salaire_brut_annuel` et `chomage_annuel`, inversés du déclaré ; (cadre, stats)."""
    if system is None:
        from impots.engine.system import baseline

        system = baseline()
    salaire = personnes["salaire_declare"].to_numpy().astype(np.float64)
    brut_salaire, pas_s = inverser(
        lambda b: imposable_salaire(personnes, b, system, annee, categorie), salaire)

    foyers = np.unique(np.asarray(personnes["foyer_id"].to_list(), dtype=object))
    rfr = (pl.DataFrame({"foyer_id": foyers.tolist()})
           .join(rfr_approche(personnes), on="foyer_id", how="left")["rfr"].to_numpy())
    parts = nombre_de_parts(personnes, system, annee)
    chomage = personnes["chomage_declare"].to_numpy().astype(np.float64)
    brut_chomage, pas_c = inverser(
        lambda b: imposable_chomage(personnes, b, system, annee, rfr, parts), chomage)
    imposable = imposable_chomage(personnes, brut_chomage, system, annee, rfr, parts)
    exoneres = (chomage > 0) & (np.abs(brut_chomage - chomage) <= TOLERANCE)

    cadre = personnes.with_columns(
        pl.Series("salaire_brut_annuel", brut_salaire),
        pl.Series("chomage_annuel", brut_chomage),
    )
    stats = {
        "annee_du_bareme": annee,
        "categorie_salarie": categorie,
        "salaries": int((salaire > 0).sum()),
        "chomeurs": int((chomage > 0).sum()),
        "chomeurs_exoneres_de_csg": int(exoneres.sum()),
        "pas_salaire": pas_s,
        "pas_chomage": pas_c,
        "ecart_max_chomage": float(np.abs(imposable - chomage).max(initial=0.0)),
    }
    return cadre, stats
