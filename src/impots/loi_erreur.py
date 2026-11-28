"""La loi d'erreur du coût de la première année (L2), par famille d'instrument (but 30).

Elle se lit sur les cas déjà notés du registre (`chiffrages_preregistres/`, notés par
`preregistration.grade`), sans aucune passe. Chaque nombre en sort : le simulé et le
publié de chaque cas, son verdict contre sa tolérance déclarée. Ce module ne fait que les
ranger et les résumer.

**L'écart d'un cas** est `simulé / publié − 1`, les deux dans la convention du moteur et
le miroir déjà retourné par `grade`. C'est un écart DE TAILLE : positif quand le moteur
chiffre un effet plus grand que la fiche, qu'il s'agisse d'un coût ou d'un gain. L'écart de
`grade` (`relative_gap`, celui du tableau de D-704) en diffère de signe sur les gains ; il
est gardé dans la sortie, à côté. Un cas dont le simulé et le publié n'ont pas le même
signe n'a pas de rapport, et il est refusé.

**Le classement est écrit ici, à la main, et nulle part déduit.** Pour chaque cas noté :
sa famille d'instrument, et s'il est aveugle, sur les D-entrées qui le disent (D-204, D-300
pour le PLF 2027 ; D-360, D-702, D-703, D-706 pour le but 30). Un cas noté du registre qui
n'est ni retenu ni écarté ici est un refus : un cas neuf ne s'ajoute pas en silence à la
loi, ni ne s'en retire. Une révision et son cas d'origine ne comptent qu'une fois, sur la
base que la D-entrée retient.

**La loi tirable.** Sur `x = ln(simulé / publié)`, la loi prédictive d'un cas neuf sous un
a priori non informatif sur la moyenne et la variance d'une normale :
`x ~ μ + s √(1 + 1/n) · T(n − 1)`, μ et s la moyenne et l'écart-type (n − 1) des `x` de la
famille, T une Student. Une famille de moins de `N_MIN` cas n'a pas de loi : elle prend
celle de l'ensemble. Le coût publié qu'un tirage suggère est `simulé / exp(x)`. Rien ne la
branche au Monte-Carlo : c'est au propriétaire d'en décider.
"""

from __future__ import annotations

import math
import statistics
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from statistics import NormalDist
from typing import Any

import numpy as np

from impots import preregistration

ROOT = Path(__file__).resolve().parents[2]
SORTIE = ROOT / "reports" / "verification" / "loi_erreur_l2"

#: Une famille de moins de cas ne propose pas de loi : avec deux cas, une Student a un
#: degré de liberté et pas de variance.
N_MIN = 3
#: Le niveau de l'intervalle de Wilson sur le taux dans la tolérance.
NIVEAU = 0.95

#: Les familles d'instrument, dans l'ordre du rapport.
FAMILLES: dict[str, str] = {
    "ir": "IR, barème et paramètres",
    "prestations": "Prestations",
    "cotisations": "Cotisations, CSG et allègements",
    "production": "Impôts de production (CVAE, C3S)",
    "entreprises": "IS et contributions des entreprises",
    "autres": "Autres",
}
ENSEMBLE = "ensemble"


class LoiErreurError(RuntimeError):
    """Le registre ne se range pas comme ce module le demande."""


@dataclass(frozen=True)
class Classement:
    """Ce que le registre ne dit pas d'un cas, et où le dépôt le dit."""

    famille: str
    aveugle: bool
    source: str
    reserve: str = ""


#: Les cas retenus. Un cas « connu » a un rendement connu de celui qui l'enregistre
#: (D-360, D-702, D-706) ou est une révision écrite après l'annexe (D-292).
RETENUS: dict[str, Classement] = {
    # Le PLF 2027 (buts 1 à 10).
    "plf2027_art_2_base2027": Classement(
        "ir", False, "D-292",
        "révision de l'art. 2 sur la base de l'annexe, écrite après son ouverture ; "
        "l'enregistrement aveugle, en année pleine, est la variante"),
    "plf2027_art_3": Classement("ir", True, "D-204"),
    "plf2027_art_2_ij_atmp": Classement("ir", False, "D-306, D-308"),
    "plf2027_art_2_ij_ald": Classement("ir", False, "D-312"),
    "plf2027_art_2_csg_ij": Classement("cotisations", False, "D-306, D-308"),
    "plf2027_art_74_apl": Classement("prestations", True, "D-298, D-300"),
    "plf2027_art_74_ppa": Classement("prestations", True, "D-298, D-300"),
    "plf2027_art_15": Classement("entreprises", True, "D-204"),
    # Les juges du passé (but 30).
    "plf2021_art_2": Classement(
        "ir", True, "D-703, D-705",
        "le coût officiel d'un point d'indexation (PLF 2024 et 2025) lu avant le commit"),
    "plf2024_art_2": Classement("ir", False, "D-360, D-702, D-704"),
    "plf2025_art_2_budget2025": Classement(
        "ir", True, "D-702, D-704",
        "la conversion par le calendrier du PAS, fixée avant l'ouverture, n'est pas une "
        "révision"),
    "plfss2025_art_6": Classement("cotisations", False, "D-360, D-702, D-704"),
    "plf2024_art_8": Classement("production", False, "D-360, D-702, D-704"),
    "plf2025_art_15": Classement("production", False, "D-360, D-702, D-704"),
    "plf2021_art_3": Classement("production", False, "D-706, D-707"),
    "plf2025_art_11": Classement(
        "entreprises", False, "D-360, D-702, D-704",
        "connu deux fois : la raison de plf2027_art_15 cite son rendement"),
}

_VIEILLI = ("révision vieillie de « {} », écrite après l'annexe (D-317) : le même article, "
            "compté une fois, sur son enregistrement")

#: Les cas notés qui n'entrent pas, et pourquoi.
ECARTES: dict[str, str] = {
    "plf2025_art_2": "l'année pleine des revenus 2024 contre un effet budgétaire de 2025 ; "
                     "la base retenue est sa conversion, plf2025_art_2_budget2025 (D-702, "
                     "D-704)",
    "plf2027_art_2": "l'année pleine des revenus 2026 contre un effet budgétaire de 2027 ; "
                     "la base retenue est sa révision, plf2027_art_2_base2027 (D-292). "
                     "Gardé en variante, aveugle",
    **{f"{case}_vieilli": _VIEILLI.format(case) for case in (
        "plf2027_art_2", "plf2027_art_3", "plf2027_art_15", "plf2027_art_74_apl",
        "plf2027_art_74_ppa")},
}

#: La variante : l'enregistrement aveugle à la place de sa révision.
VARIANTE: dict[str, tuple[str, Classement]] = {
    "plf2027_art_2_base2027": ("plf2027_art_2", Classement("ir", True, "D-204, D-292")),
}

#: La suite rétrospective (`behavioural/chiffrages.py`, `tests/chiffrages/`) note bien le
#: L2, mais n'est pas lue : ses chiffres simulés ne sont écrits que dans la prose de ses
#: `caveat`, mesurés en septembre sur un moteur d'avant, et aucune commande ne la fait plus
#: tourner ; ses cas ont été écrits la réponse connue ; deux d'entre eux sont des articles
#: du registre (l'indexation de 2024, la CEBGE de 2025).
SUITE_RETROSPECTIVE = (
    "non lue : aucun chiffre simulé n'y est stocké (seulement dans la prose des "
    "« caveat », sur le moteur de septembre), aucune commande ne la fait tourner, ses "
    "quatre cas sont écrits la réponse connue, et deux sont déjà au registre "
    "(plf2024_art_2, plf2025_art_11)")


# --------------------------------------------------------------------------- #
# Les cas
# --------------------------------------------------------------------------- #

@dataclass(frozen=True)
class Cas:
    case: str
    famille: str
    aveugle: bool
    source: str
    reserve: str
    basis: str
    simule_eur: float
    publie_eur: float
    ecart: float
    """simulé / publié − 1 : l'écart de taille, positif quand le moteur chiffre plus."""
    ln_rapport: float
    ecart_grade: float | None
    verdict: str
    tolerance_relative: float
    tolerance_absolue_eur: float

    @property
    def dans(self) -> bool:
        return self.verdict == "within"


def _cas(chiffrage: preregistration.Chiffrage, classement: Classement) -> Cas:
    if classement.famille not in FAMILLES:
        raise LoiErreurError(f"« {chiffrage.case} » : famille « {classement.famille} » "
                             f"inconnue ; les familles sont {', '.join(FAMILLES)}")
    note = preregistration.grade(chiffrage)
    simule, publie = note.simulated_eur, note.published_eur
    if publie == 0 or simule * publie <= 0:
        raise LoiErreurError(
            f"« {chiffrage.case} » : simulé {simule:+.0f} et publié {publie:+.0f} n'ont pas "
            f"le même signe ; leur rapport n'a pas de logarithme, et un écart de taille "
            f"n'a pas de sens.")
    rapport = simule / publie
    return Cas(
        case=chiffrage.case, famille=classement.famille, aveugle=classement.aveugle,
        source=classement.source, reserve=classement.reserve,
        basis=chiffrage.comparator.basis, simule_eur=simule, publie_eur=publie,
        ecart=rapport - 1.0, ln_rapport=math.log(rapport), ecart_grade=note.relative_gap,
        verdict=note.verdict, tolerance_relative=chiffrage.tolerance.relative,
        tolerance_absolue_eur=chiffrage.tolerance.absolute_eur)


@dataclass(frozen=True)
class Recensement:
    retenus: list[Cas]
    ecartes: list[tuple[str, str]]
    en_attente: list[str]
    variante: list[Cas]
    """Les retenus, la révision remplacée par son enregistrement aveugle."""


def recenser(directory: Path | None = None, *,
             retenus: Mapping[str, Classement] | None = None,
             ecartes: Mapping[str, str] | None = None,
             variante: Mapping[str, tuple[str, Classement]] | None = None,
             verifier: bool = True) -> Recensement:
    """Chaque cas du registre : retenu, écarté ou en attente d'un comparateur.

    `verifier` refuse un cas dont la tolérance a bougé depuis son commit, comme
    `preregistration.report` ; il lit git, et un registre de test n'en a pas.
    """
    retenus = RETENUS if retenus is None else retenus
    ecartes = ECARTES if ecartes is None else ecartes
    variante = VARIANTE if variante is None else variante
    double = set(retenus) & set(ecartes)
    if double:
        raise LoiErreurError(f"retenus et écartés à la fois : {', '.join(sorted(double))}")
    names = preregistration.available(directory)
    absents = sorted((set(retenus) | set(ecartes)) - set(names))
    if absents:
        raise LoiErreurError(f"classés mais absents du registre : {', '.join(absents)}")

    chiffrages: dict[str, preregistration.Chiffrage] = {}
    en_attente: list[str] = []
    for name in names:
        chiffrage = preregistration.load(name, directory)
        if chiffrage.comparator is None:
            if name in retenus:
                raise LoiErreurError(f"« {name} » est retenu mais n'a pas de comparateur")
            en_attente.append(name)
            continue
        if name not in retenus and name not in ecartes:
            raise LoiErreurError(
                f"« {name} » est noté mais ni retenu ni écarté : un cas neuf ne s'ajoute "
                f"pas à la loi en silence. Le classer dans `loi_erreur.RETENUS` ou "
                f"`loi_erreur.ECARTES`, sur la D-entrée qui le dit.")
        if verifier:
            preregistration.verify_tolerance_unchanged(name, directory)
        chiffrages[name] = chiffrage

    cas = [_cas(chiffrages[name], retenus[name]) for name in names if name in retenus]
    remplaces = {name: _cas(chiffrages[origine], classement)
                 for name, (origine, classement) in variante.items()
                 if name in retenus}
    return Recensement(
        retenus=cas,
        ecartes=[(name, ecartes[name]) for name in names if name in ecartes],
        en_attente=en_attente,
        variante=[remplaces.get(c.case, c) for c in cas])


# --------------------------------------------------------------------------- #
# Les statistiques
# --------------------------------------------------------------------------- #

def wilson(k: int, n: int, niveau: float = NIVEAU) -> tuple[float, float]:
    """L'intervalle de score de Wilson d'une proportion k / n."""
    if n <= 0 or not 0 <= k <= n:
        raise LoiErreurError(f"Wilson : {k} sur {n} n'est pas une proportion")
    z = NormalDist().inv_cdf(0.5 + niveau / 2)
    p = k / n
    denominateur = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denominateur
    demi = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denominateur
    return max(0.0, centre - demi), min(1.0, centre + demi)


@dataclass(frozen=True)
class Resume:
    n: int
    dans: int
    taux: float | None
    wilson: tuple[float, float] | None
    moyenne: float | None
    mediane: float | None
    ecart_type: float | None
    """Écart-type de l'échantillon (n − 1), None sous deux cas."""
    ecart_absolu_median: float | None
    """La médiane des |écart − médiane| : la dispersion robuste."""
    mediane_abs: float | None
    """La médiane des |écart| : la taille typique de l'erreur."""
    ln_moyenne: float | None
    ln_ecart_type: float | None


def resumer(cas: Sequence[Cas]) -> Resume:
    n = len(cas)
    if not n:
        return Resume(0, 0, None, None, None, None, None, None, None, None, None)
    ecarts = [c.ecart for c in cas]
    logs = [c.ln_rapport for c in cas]
    dans = sum(c.dans for c in cas)
    mediane = statistics.median(ecarts)
    return Resume(
        n=n, dans=dans, taux=dans / n, wilson=wilson(dans, n),
        moyenne=statistics.fmean(ecarts), mediane=mediane,
        ecart_type=statistics.stdev(ecarts) if n >= 2 else None,
        ecart_absolu_median=statistics.median(abs(e - mediane) for e in ecarts),
        mediane_abs=statistics.median(abs(e) for e in ecarts),
        ln_moyenne=statistics.fmean(logs),
        ln_ecart_type=statistics.stdev(logs) if n >= 2 else None)


def par_famille(cas: Sequence[Cas]) -> dict[str, dict[str, Resume]]:
    """Pour chaque famille et l'ensemble : tous les cas, et les seuls aveugles."""
    groupes = {famille: [c for c in cas if c.famille == famille] for famille in FAMILLES}
    groupes[ENSEMBLE] = list(cas)
    return {famille: {"tous": resumer(groupe),
                      "aveugles": resumer([c for c in groupe if c.aveugle])}
            for famille, groupe in groupes.items()}


# --------------------------------------------------------------------------- #
# La loi tirable
# --------------------------------------------------------------------------- #

def _betacf(a: float, b: float, x: float) -> float:
    """La fraction continue de la bêta incomplète (Lentz modifié)."""
    tiny, eps = 1e-300, 1e-15
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 500):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            return h
    raise LoiErreurError("la bêta incomplète ne converge pas")  # pragma: no cover


def _betainc(a: float, b: float, x: float) -> float:
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                     + a * math.log(x) + b * math.log1p(-x))
    if x < (a + 1.0) / (a + b + 2.0):
        return front * _betacf(a, b, x) / a
    return 1.0 - front * _betacf(b, a, 1.0 - x) / b


def student_cdf(t: float, nu: float) -> float:
    """La fonction de répartition d'une Student à `nu` degrés de liberté."""
    queue = 0.5 * _betainc(nu / 2.0, 0.5, nu / (nu + t * t))
    return 1.0 - queue if t >= 0 else queue


def student_quantile(p: float, nu: float) -> float:
    """Son inverse, par bissection : assez pour un rapport, pas pour un tirage massif."""
    if not 0.0 < p < 1.0:
        raise LoiErreurError(f"quantile {p} hors de ]0, 1[")
    if p == 0.5:
        return 0.0
    if p < 0.5:
        return -student_quantile(1.0 - p, nu)
    low, high = 0.0, 1.0
    while student_cdf(high, nu) < p:
        high *= 2.0
    for _ in range(200):
        mid = 0.5 * (low + high)
        if student_cdf(mid, nu) < p:
            low = mid
        else:
            high = mid
    return 0.5 * (low + high)


@dataclass(frozen=True)
class Loi:
    """La loi de x = ln(simulé / publié) d'un cas neuf de la famille."""

    famille: str
    portee_par: str
    """La famille elle-même, ou l'ensemble quand elle a moins de `N_MIN` cas."""
    n: int
    mu: float
    echelle: float
    """s √(1 + 1/n) : l'écart-type des x, élargi de l'incertitude sur leur moyenne."""
    nu: int

    def quantile(self, p: float) -> float:
        return self.mu + self.echelle * student_quantile(p, self.nu)

    def rapport(self, p: float) -> float:
        """Le quantile p du rapport simulé / publié."""
        return math.exp(self.quantile(p))

    def tirer(self, taille: int, rng: np.random.Generator) -> np.ndarray:
        """`taille` tirages du rapport simulé / publié ; le publié vaut simulé / tirage."""
        return np.exp(self.mu + self.echelle * rng.standard_t(self.nu, size=taille))


def _loi(famille: str, portee_par: str, cas: Sequence[Cas]) -> Loi:
    n = len(cas)
    logs = [c.ln_rapport for c in cas]
    return Loi(famille=famille, portee_par=portee_par, n=n, mu=statistics.fmean(logs),
               echelle=statistics.stdev(logs) * math.sqrt(1.0 + 1.0 / n), nu=n - 1)


def lois(cas: Sequence[Cas]) -> dict[str, Loi]:
    """La loi de chaque famille, ou celle de l'ensemble quand la famille a moins de
    `N_MIN` cas, et celle de l'ensemble. Refuse un ensemble de moins de `N_MIN` cas."""
    if len(cas) < N_MIN:
        raise LoiErreurError(f"{len(cas)} cas en tout : il en faut {N_MIN} pour une loi")
    ensemble = _loi(ENSEMBLE, ENSEMBLE, cas)
    out: dict[str, Loi] = {}
    for famille in FAMILLES:
        groupe = [c for c in cas if c.famille == famille]
        out[famille] = (_loi(famille, famille, groupe) if len(groupe) >= N_MIN
                        else Loi(famille, ENSEMBLE, ensemble.n, ensemble.mu,
                                 ensemble.echelle, ensemble.nu))
    out[ENSEMBLE] = ensemble
    return out


def loi(famille: str, directory: Path | None = None) -> Loi:
    """La loi d'une famille, lue sur le registre : la seule porte que ce module offre au
    Monte-Carlo, qui ne la prend pas encore."""
    table = lois(recenser(directory).retenus)
    if famille not in table:
        raise LoiErreurError(f"famille « {famille} » inconnue : {', '.join(table)}")
    return table[famille]


# --------------------------------------------------------------------------- #
# Les sorties
# --------------------------------------------------------------------------- #

def _ronde(x: float | None, digits: int = 4) -> float | None:
    return None if x is None else round(x, digits)


def _resume_json(r: Resume) -> dict[str, Any]:
    out = {key: (_ronde(value) if isinstance(value, float) else value)
           for key, value in asdict(r).items()}
    out["wilson"] = None if r.wilson is None else [_ronde(v) for v in r.wilson]
    return out


def _loi_json(lo: Loi) -> dict[str, Any]:
    return {"portee_par": lo.portee_par, "n": lo.n, "mu": _ronde(lo.mu),
            "echelle": _ronde(lo.echelle), "nu": lo.nu,
            "rapport_mediane": _ronde(lo.rapport(0.5)),
            "rapport_05": _ronde(lo.rapport(0.05)), "rapport_95": _ronde(lo.rapport(0.95))}


def construire(directory: Path | None = None, *, verifier: bool = True,
               commit: str | None = None) -> dict[str, Any]:
    recensement = recenser(directory, verifier=verifier)
    cas = recensement.retenus
    return {
        "genere_par": "impots chiffrage loi-erreur",
        "commit": commit,
        "ecart": "simulé / publié − 1, le miroir retourné : positif quand le moteur "
                 "chiffre un effet plus grand que la fiche, coût ou gain",
        "loi": "x = ln(simulé / publié) ~ μ + s √(1 + 1/n) · T(n − 1), par famille ; "
               f"repli sur l'ensemble sous {N_MIN} cas ; publié = simulé / exp(x)",
        "wilson": f"intervalle de score de Wilson à {NIVEAU:.0%}",
        "cas": [{**asdict(c), "simule_eur": round(c.simule_eur),
                 "publie_eur": round(c.publie_eur), "ecart": _ronde(c.ecart),
                 "ln_rapport": _ronde(c.ln_rapport),
                 "ecart_grade": _ronde(c.ecart_grade)} for c in cas],
        "ecartes": [{"case": name, "raison": why} for name, why in recensement.ecartes],
        "en_attente": recensement.en_attente,
        "suite_retrospective": SUITE_RETROSPECTIVE,
        "familles": FAMILLES,
        "statistiques": {famille: {k: _resume_json(v) for k, v in groupe.items()}
                         for famille, groupe in par_famille(cas).items()},
        "lois": {famille: _loi_json(lo) for famille, lo in lois(cas).items()},
        "variante": {
            "remplace": {name: origine for name, (origine, _) in VARIANTE.items()},
            "statistiques": {famille: {k: _resume_json(v) for k, v in groupe.items()}
                             for famille, groupe in par_famille(recensement.variante).items()
                             if famille in ("ir", ENSEMBLE)},
        },
    }


def _pct(x: float | None, signe: bool = True) -> str:
    if x is None:
        return "—"
    text = f"{x:+.1%}" if signe else f"{x:.1%}"
    return text.replace(".", ",").replace("-", "−").replace("%", " %")


def _num(x: float | None, digits: int = 3) -> str:
    return "—" if x is None else f"{x:.{digits}f}".replace(".", ",").replace("-", "−")


def _ligne(nom: str, r: dict[str, Any], *, n_min: bool) -> str:
    if not r["n"]:
        return f"| {nom} | 0 | — | — | — | — | — | — |"
    w = r["wilson"]
    taux = f"{r['dans']} sur {r['n']} ({_pct(w[0], False)} à {_pct(w[1], False)})"
    marque = "" if not n_min or r["n"] >= N_MIN else " ¹"
    return (f"| {nom}{marque} | {r['n']} | {taux} | {_pct(r['moyenne'])} | "
            f"{_pct(r['mediane'])} | {_pct(r['ecart_type'], False)} | "
            f"{_pct(r['ecart_absolu_median'], False)} | {_pct(r['mediane_abs'], False)} |")


def _tableau(stats: Mapping[str, Mapping[str, Any]], cle: str, noms: Mapping[str, str]
             ) -> list[str]:
    lines = ["| famille | n | dans la tolérance (Wilson 95 %) | biais : moyenne | "
             "médiane | écart-type | écart absolu médian ³ | taille médiane ⁴ |",
             "|---|---|---|---|---|---|---|---|"]
    for famille, groupe in stats.items():
        lines.append(_ligne(noms.get(famille, famille), groupe[cle], n_min=True))
    return lines


def markdown(payload: Mapping[str, Any]) -> str:
    noms = {**payload["familles"], ENSEMBLE: "**Ensemble**"}
    stats = payload["statistiques"]
    out = [
        "# La loi d'erreur du coût de la première année (L2)",
        "",
        "Généré par `impots chiffrage loi-erreur`"
        + (f" au commit `{payload['commit'][:7]}`" if payload.get("commit") else "")
        + ". Chaque nombre est calculé depuis le registre `chiffrages_preregistres/`, noté "
          "par `preregistration.grade` ; le classement des cas (famille, aveugle) est "
          "dans `src/impots/loi_erreur.py`, sur les D-entrées qu'il cite.",
        "",
        f"L'écart d'un cas : {payload['ecart']}. Le tableau de D-704 donne l'écart de "
        "`grade`, de signe opposé sur les gains.",
        "",
        "## Par famille, tous les cas",
        "",
        *_tableau(stats, "tous", noms),
        "",
        f"¹ Moins de {N_MIN} cas : pas de loi propre, le repli sur l'ensemble. "
        "³ La médiane des écarts à la médiane : la dispersion robuste. "
        "⁴ La médiane des écarts en valeur absolue : la taille typique de l'erreur.",
        "",
        "## Par famille, les seuls aveugles",
        "",
        *_tableau(stats, "aveugles", noms),
        "",
        "## La loi tirable",
        "",
        f"{payload['loi']}. Un cas neuf de la famille tire son rapport simulé / publié "
        "dans cette loi ; elle n'est branchée à aucun Monte-Carlo (décision du "
        "propriétaire). Portée sur tous les cas retenus, aveugles et connus.",
        "",
        "| famille | portée par | n | degrés de liberté | μ | échelle | rapport médian | rapport à 5 % | "
        "rapport à 95 % |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for famille, lo in payload["lois"].items():
        out.append(
            f"| {noms.get(famille, famille)} | {noms.get(lo['portee_par'], lo['portee_par'])}"
            f" | {lo['n']} | {lo['nu']} | {_num(lo['mu'])} | {_num(lo['echelle'])} | "
            f"{_num(lo['rapport_mediane'])} | {_num(lo['rapport_05'])} | "
            f"{_num(lo['rapport_95'])} |")
    out += [
        "",
        "## Les cas retenus",
        "",
        "| cas | famille | aveugle | base | simulé (Md€) | publié (Md€) | écart | "
        "écart de `grade` | note | source |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for c in payload["cas"]:
        aveugle = ("oui" if c["aveugle"] else "non") + (" ²" if c["reserve"] else "")
        out.append(
            f"| `{c['case']}` | {noms[c['famille']]} | {aveugle} | {c['basis']} | "
            f"{_num(c['simule_eur'] / 1e9)} | {_num(c['publie_eur'] / 1e9)} | "
            f"{_pct(c['ecart'])} | {_pct(c['ecart_grade'])} | "
            f"{'dans' if c['verdict'] == 'within' else '**hors**'} | {c['source']} |")
    out += ["", "² Ce que le classement dit de plus :", ""]
    out += [f"* `{c['case']}` : {c['reserve']}." for c in payload["cas"] if c["reserve"]]
    out += ["", "## Les cas écartés", ""]
    out += [f"* `{e['case']}` : {e['raison']}." for e in payload["ecartes"]]
    out += [f"* La suite rétrospective (`tests/chiffrages/`) : "
            f"{payload['suite_retrospective']}.",
            f"* {len(payload['en_attente'])} cas sans comparateur, en attente : "
            + ", ".join(f"`{name}`" for name in payload["en_attente"]) + ".",
            "", "## La variante : l'art. 2 du PLF 2027 sur son enregistrement aveugle", "",
            "La révision de base remplacée par l'enregistrement aveugle, en année pleine "
            "(" + ", ".join(f"`{a}` pour `{b}`" for b, a in
                            payload["variante"]["remplace"].items()) + ").", ""]
    out += _tableau(payload["variante"]["statistiques"], "tous", noms)
    out += ["", "Les seuls aveugles de la variante :", ""]
    out += _tableau(payload["variante"]["statistiques"], "aveugles", noms)
    return "\n".join(out) + "\n"


def ecrire(payload: Mapping[str, Any], sortie: Path = SORTIE) -> tuple[Path, Path]:
    import json

    sortie.parent.mkdir(parents=True, exist_ok=True)
    json_path, md_path = sortie.with_suffix(".json"), sortie.with_suffix(".md")
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                         encoding="utf-8")
    md_path.write_text(markdown(payload), encoding="utf-8")
    return json_path, md_path


__all__ = [
    "Cas", "Classement", "Loi", "LoiErreurError", "construire", "ecrire", "loi", "lois",
    "markdown", "par_famille", "recenser", "resumer", "student_quantile", "wilson"]
