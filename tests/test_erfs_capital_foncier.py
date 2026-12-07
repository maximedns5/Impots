"""Le capital, le foncier et les pensions reçues de l'ERFS, vers le moteur (D-736).

Aucune donnée ERFS. La composition du capital entre les cases est passée à la main : la
vraie vient des déclarations nationales de la DGFiP (`capital_foncier.composition_rcm`).
"""

from __future__ import annotations

import numpy as np
import polars as pl
import pytest

from impots.erfs import brut, construire, factice
from impots.erfs.capital_foncier import (
    CAPITAL,
    CompositionInvalide,
    attacher_capital_foncier,
    bases_foyers,
)
from impots.population.menages import PENSION_PERCUE

#: Des parts de test, pas celles de la DGFiP.
COMPOSITION = {"f2dc": 0.6, "f2tr": 0.3, "f2ts": 0.1}


@pytest.fixture(scope="module")
def f():
    return factice.generer()


@pytest.fixture(scope="module")
def pop(tmp_path_factory, f):
    return construire.construire(factice.ecrire_livraison(tmp_path_factory.mktemp("l"), f),
                                 composition=COMPOSITION)


def test_les_masses_sont_conservees_et_reparties(pop, f):
    p = pop.personnes
    capital = f.individus["rcapi"].clip(lower_bound=0).sum()
    for colonne, case in CAPITAL.items():
        assert p[colonne].sum() == pytest.approx(capital * COMPOSITION[case]), colonne
    assert p["foncier_4ba_annuel"].sum() == f.individus["zfoni"].clip(lower_bound=0).sum()
    assert p[PENSION_PERCUE].sum() == f.individus["zalri"].sum()
    bases = bases_foyers(p)
    assert len(bases["f2dc"]) == p["foyer_id"].n_unique()
    assert bases["f4ba"].sum() == pytest.approx(p["foncier_4ba_annuel"].sum())


def test_une_perte_est_nulle_et_comptee():
    cadre = pl.DataFrame({"revenu_capitaux_declare": [-500.0, 1_000.0],
                          "revenu_foncier_declare": [-3_000.0, 2_000.0],
                          "pension_alimentaire_recue": [0.0, 1_200.0]})
    sortie, stats = attacher_capital_foncier(cadre, COMPOSITION)
    assert sortie["capital_2dc_annuel"].to_list() == [0.0, 600.0]
    assert sortie["foncier_4ba_annuel"].to_list() == [0.0, 2_000.0]
    assert stats["deficits_fonciers"] == 1 and stats["deficit_foncier"] == 3_000.0
    assert stats["pertes_capital"] == 500.0 and stats["pensions_recues"] == 1


def test_une_composition_fausse_est_refusee():
    cadre = pl.DataFrame({"revenu_capitaux_declare": [1.0], "revenu_foncier_declare": [0.0],
                          "pension_alimentaire_recue": [0.0]})
    with pytest.raises(CompositionInvalide):
        attacher_capital_foncier(cadre, {"f2dc": 0.6, "f2tr": 0.3})
    with pytest.raises(CompositionInvalide):
        attacher_capital_foncier(cadre, {"f2dc": 0.6, "f2tr": 0.3, "f2ts": 0.2})


def test_les_assiettes_atteignent_la_loi(pop, f):
    """Le cas de bord « capital », par le chemin de `build_simulation` (les assiettes par
    foyer de `_set_niche_inputs`) : 16 000 € de capitaux, 12,8 % de PFU, 2 048 € ; 9 000 €
    de foncier, le revenu catégoriel foncier. Au barème de 2022."""
    from impots.engine.system import baseline
    from impots.population.to_openfisca import _set_niche_inputs

    system = baseline()
    menage = str(f.cas_de_bord["capital"])
    gens = pop.personnes.filter(pl.col("household_id") == menage).sort("person_id")
    simulation = brut._simulation(gens, system, 2022)
    foyers = np.sort(np.asarray(gens["foyer_id"].unique().to_list(), dtype=object))
    _set_niche_inputs(simulation, system, 2022, bases_foyers(gens), gens, foyers)
    pfu = simulation.calculate("prelevement_forfaitaire_unique_ir", "2022")
    assert pfu.sum() == pytest.approx(0.128 * 16_000, abs=1.0)
    foncier = simulation.calculate("revenu_categoriel_foncier", "2022")
    assert foncier.sum() == pytest.approx(9_000, abs=1.0)
