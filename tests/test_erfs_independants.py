"""Les indépendants de l'ERFS : revenu et régime lus du déclaré (D-734). Aucune donnée ERFS."""

from __future__ import annotations

import polars as pl
import pytest

from impots.erfs.independants import CATEGORIES, attacher_independants
from impots.population.incomes import REGIMES
from impots.population.to_openfisca import SELF_EMPLOYMENT_INPUTS


def _cadre(ba, bic, bnc):
    return pl.DataFrame({"benefice_agricole_declare": ba, "bic_declare": bic,
                         "bnc_declare": bnc}, schema={c: pl.Float64 for c, _ in CATEGORIES})


def test_les_regimes_sont_ceux_que_le_moteur_cable():
    regimes = {r for _, r in CATEGORIES}
    assert regimes <= set(REGIMES) and regimes <= set(SELF_EMPLOYMENT_INPUTS)


def test_revenu_regime_perte_et_pluriactivite():
    cadre, stats = attacher_independants(_cadre(
        ba=[0.0, 0.0, 1_500.0, 0.0, 2_000.0],
        bic=[0.0, -4_000.0, 0.0, 30_000.0, 0.0],
        bnc=[0.0, 0.0, 6_000.0, 0.0, 2_000.0]))
    assert cadre["regime_non_salarie"].to_list() == [
        None, "reel_bic", "reel_bnc", "reel_bic", "reel_ba"]   # à égalité, l'agricole
    assert cadre["revenu_non_salarie_annuel"].to_list() == [0.0, 0.0, 7_500.0, 30_000.0,
                                                            4_000.0]
    assert stats == {
        "independants": 4,
        "par_regime": {"reel_ba": 1, "reel_bic": 2, "reel_bnc": 1},
        "plusieurs_categories": 2, "deficitaires": 1, "pertes": 4_000.0, "revenu_nul": 1,
    }


@pytest.fixture(scope="module")
def pop(tmp_path_factory):
    from impots.erfs import construire, factice

    f = factice.generer()
    return f, construire.construire(
        factice.ecrire_livraison(tmp_path_factory.mktemp("l"), f),
        composition={"f2dc": 0.6, "f2tr": 0.3, "f2ts": 0.1})


def test_les_cas_de_bord_de_la_factice(pop):
    f, p = pop

    def gens(cas):
        return p.personnes.filter(pl.col("household_id") == str(f.cas_de_bord[cas]))

    indep = gens("independant").filter(pl.col("regime_non_salarie").is_not_null())
    assert sorted(indep["regime_non_salarie"]) == ["reel_bic", "reel_bnc"]
    perte = gens("deficitaire").filter(pl.col("role_menage") == "personne_de_reference")
    assert perte["regime_non_salarie"][0] == "reel_bic"
    assert perte["revenu_non_salarie_annuel"][0] == 0 and perte["bic_declare"][0] == -4_000
    pluri = gens("pluriactif")
    assert pluri["regime_non_salarie"][0] == "reel_bnc" and pluri["is_salarie"][0]
    assert pluri["revenu_non_salarie_annuel"][0] == 7_500
    assert p.stats["independants"]["deficitaires"] >= 1
    assert p.stats["independants"]["plusieurs_categories"] >= 1
    total = sum(f.individus[c].clip(lower_bound=0).sum() for c in ("zragi", "zrici", "zrnci"))
    assert p.personnes["revenu_non_salarie_annuel"].sum() == total
