"""La loi d'erreur du L2 (but 30) : ses nombres, sur un registre synthétique.

Six cas écrits à la main dans un dossier temporaire : quatre d'IR, dont un en miroir sur
un gain, et deux de prestations, une famille trop petite pour une loi. Chaque nombre
attendu est calculé ici, sur les écarts qu'on a choisis, et non par le module.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from impots import loi_erreur as le
from impots import preregistration as ch

TOLERANCE = ch.Tolerance(relative=0.20, absolute_eur=200e6, rationale="essai : 20 %")


def _save(directory, name: str, mechanical: float, published: float, *,
          mirror: bool = False) -> None:
    comparator = ch.Comparator(
        published_eur=published, source="essai", vintage="essai", perimeter="État",
        net_of="brut", sign="yield" if published < 0 else "cost", basis="premiere-annee")
    ch.save(ch.Chiffrage(
        case=name, pre_registered="2026-11-28T00:00:00+00:00", commit="deadbeef",
        population_vintage="2024", sample=20_000, engine={}, mechanical_eur=mechanical,
        tolerance=TOLERANCE, scenario=name, comparator=comparator, mirror=mirror),
        directory)


#: (simulé, publié, famille, aveugle, miroir) ; les écarts de taille sont +10 %, −10 %,
#: +50 % et −10 % pour l'IR, +100 % et 0 pour les prestations.
CAS = {
    "a": (1.1e9, 1.0e9, "ir", True, False),
    "b": (0.9e9, 1.0e9, "ir", False, False),
    "c": (1.5e9, 1.0e9, "ir", False, False),
    # Le miroir : le moteur chiffre le contraire, +1,8 Md€, d'un gain publié de 2 Md€.
    "d": (1.8e9, -2.0e9, "ir", False, True),
    "e": (2.0e9, 1.0e9, "prestations", True, False),
    "f": (1.0e9, 1.0e9, "prestations", False, False),
}


@pytest.fixture
def registre(tmp_path):
    directory = tmp_path / "chiffrages"
    for name, (sim, pub, _, _, mirror) in CAS.items():
        _save(directory, name, sim, pub, mirror=mirror)
    retenus = {name: le.Classement(famille, aveugle, "essai")
               for name, (_, _, famille, aveugle, _) in CAS.items()}
    return le.recenser(directory, retenus=retenus, ecartes={}, variante={},
                       verifier=False)


def test_the_gap_is_one_of_size_and_the_mirror_is_turned_back(registre):
    cas = {c.case: c for c in registre.retenus}
    assert [round(cas[n].ecart, 12) for n in "abcdef"] == [0.1, -0.1, 0.5, -0.1, 1.0, 0.0]
    # Le gain de 1,8 Md€ contre 2 Md€ est 10 % trop petit ; `grade` le dit +10 %.
    assert cas["d"].simule_eur == -1.8e9
    assert cas["d"].ecart_grade == pytest.approx(0.1)
    assert [cas[n].dans for n in "abcdef"] == [True, True, False, True, False, True]


def test_bias_and_dispersion_of_a_family(registre):
    ir = le.par_famille(registre.retenus)["ir"]["tous"]
    assert ir.n == 4 and ir.dans == 3
    assert ir.moyenne == pytest.approx(0.1)
    assert ir.mediane == pytest.approx(0.0)
    # Les écarts à la moyenne : 0, −0,2, +0,4, −0,2 ; 0,24 sur 3.
    assert ir.ecart_type == pytest.approx(math.sqrt(0.08))
    # Les écarts à la médiane 0 : 0,1, 0,1, 0,5, 0,1.
    assert ir.ecart_absolu_median == pytest.approx(0.1)
    # L'ensemble : médiane 0,05 ; les écarts à elle 0,05, 0,05, 0,15, 0,15, 0,45, 0,95 ;
    # les écarts en valeur absolue 0, 0,1, 0,1, 0,1, 0,5, 1.
    tout = le.par_famille(registre.retenus)[le.ENSEMBLE]["tous"]
    assert (tout.n, tout.dans) == (6, 4)
    assert tout.moyenne == pytest.approx(1.4 / 6) and tout.mediane == pytest.approx(0.05)
    assert tout.ecart_absolu_median == pytest.approx(0.15)
    assert tout.mediane_abs == pytest.approx(0.1)
    blind = le.par_famille(registre.retenus)["ir"]["aveugles"]
    assert blind.n == 1 and blind.ecart_type is None and blind.moyenne == pytest.approx(0.1)


def test_wilson_on_three_of_four():
    low, high = le.wilson(3, 4)
    # z = 1,959964 ; centre (0,75 + z²/8) / (1 + z²/4), demi-largeur
    # z √(0,1875/4 + z²/64) / (1 + z²/4).
    assert (low, high) == (pytest.approx(0.30064, abs=1e-5), pytest.approx(0.95442, abs=1e-5))
    assert le.wilson(0, 3)[0] == 0.0 and le.wilson(3, 3)[1] == 1.0


def test_student_quantiles():
    assert le.student_quantile(0.975, 1) == pytest.approx(12.7062, abs=1e-3)
    assert le.student_quantile(0.95, 2) == pytest.approx(2.91999, abs=1e-4)
    assert le.student_quantile(0.975, 3) == pytest.approx(3.18245, abs=1e-4)
    assert le.student_quantile(0.025, 3) == pytest.approx(-3.18245, abs=1e-4)


def test_the_law_of_a_family_and_the_fallback(registre):
    lois = le.lois(registre.retenus)
    logs = [math.log(1.1), math.log(0.9), math.log(1.5), math.log(0.9)]
    mu = sum(logs) / 4
    s = math.sqrt(sum((x - mu) ** 2 for x in logs) / 3)
    ir = lois["ir"]
    assert (ir.portee_par, ir.n, ir.nu) == ("ir", 4, 3)
    assert ir.mu == pytest.approx(mu)
    assert ir.echelle == pytest.approx(s * math.sqrt(1 + 1 / 4))
    assert ir.rapport(0.975) == pytest.approx(math.exp(mu + ir.echelle * 3.18245), rel=1e-4)
    # Deux cas de prestations : pas de loi propre, celle de l'ensemble des six.
    prestations, ensemble = lois["prestations"], lois[le.ENSEMBLE]
    assert prestations.portee_par == le.ENSEMBLE and prestations.n == 6
    assert (prestations.mu, prestations.echelle) == (ensemble.mu, ensemble.echelle)
    every = [*logs, math.log(2.0), 0.0]
    assert ensemble.mu == pytest.approx(sum(every) / 6)


def test_the_draws_follow_the_law(registre):
    ir = le.lois(registre.retenus)["ir"]
    draws = np.log(ir.tirer(200_000, np.random.default_rng(1)))
    assert np.median(draws) == pytest.approx(ir.mu, abs=0.005)
    # Le quartile supérieur d'une Student à 3 degrés de liberté : 0,764892.
    assert np.quantile(draws, 0.75) == pytest.approx(ir.mu + 0.764892 * ir.echelle,
                                                     abs=0.005)


def test_a_graded_case_left_unclassified_is_refused(tmp_path):
    directory = tmp_path / "chiffrages"
    _save(directory, "a", 1.1e9, 1.0e9)
    _save(directory, "neuf", 1.0e9, 1.0e9)
    with pytest.raises(le.LoiErreurError, match="ni retenu ni écarté"):
        le.recenser(directory, retenus={"a": le.Classement("ir", True, "essai")},
                    ecartes={}, variante={}, verifier=False)


def test_a_case_of_opposite_signs_has_no_ratio(tmp_path):
    directory = tmp_path / "chiffrages"
    _save(directory, "a", -0.5e9, 1.0e9)
    with pytest.raises(le.LoiErreurError, match="même signe"):
        le.recenser(directory, retenus={"a": le.Classement("ir", True, "essai")},
                    ecartes={}, variante={}, verifier=False)


def test_the_shipped_classification_covers_every_graded_case():
    """Le classement du dépôt tient sur le registre commité, sans git ni passe."""
    recensement = le.recenser(verifier=False)
    assert {c.case for c in recensement.retenus} == set(le.RETENUS)
    assert all(c.famille in le.FAMILLES for c in recensement.retenus)
