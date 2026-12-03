"""Du déclaré au brut, par le barème de 2022 (D-733). Aucune donnée ERFS."""

from __future__ import annotations

import numpy as np
import polars as pl
import pytest

from impots.erfs import brut
from impots.erfs.brut import InversionImpossible, inverser


def _f(x):
    """Croissante, linéaire par morceaux, comme un barème : 0,8 puis 0,5 au-delà de 1 000."""
    return np.where(x < 1000, 0.8 * x, 800 + 0.5 * (x - 1000))


def test_l_inversion_retrouve_l_antecedent_de_part_et_d_autre_du_coude():
    vrai = np.array([0.0, 10.0, 999.0, 1000.0, 1500.0, 1e5])
    x, pas = inverser(_f, _f(vrai), tolerance=1e-6)
    assert np.allclose(x, vrai, atol=1e-4) and 0 < pas < 60


def test_l_inversion_refuse_plutot_que_d_approcher():
    with pytest.raises(InversionImpossible, match="négatif"):
        inverser(_f, np.array([-1.0]))
    with pytest.raises(InversionImpossible, match="moitié"):
        inverser(lambda x: 0.3 * x, np.array([100.0]))
    courbe = lambda x: x * (0.6 + 0.4 * x / (x + 1000.0))  # noqa: E731
    with pytest.raises(InversionImpossible, match="pas"):
        inverser(courbe, np.array([500.0]), tolerance=1e-12, iterations=1)


def _personnes(ages, declares=None):
    n = len(ages)
    cadre = pl.DataFrame({
        "household_id": [str(i) for i in range(n)],
        "foyer_id": [f"{i}#0" for i in range(n)],
        "famille_id": [f"{i}#0" for i in range(n)],
        "role_menage": ["personne_de_reference"] * n,
        "role_foyer": ["declarant_principal"] * n,
        "role_famille": ["demandeur"] * n,
        "age": ages,
    })
    colonnes = ["salaire_declare", "chomage_declare", "retraite_declaree",
                "pension_alimentaire_recue", "benefice_agricole_declare", "bic_declare",
                "bnc_declare", "revenu_foncier_declare", "revenu_capitaux_declare"]
    return cadre.with_columns(pl.Series(c, (declares or {}).get(c, [0.0] * n), dtype=pl.Float64)
                              for c in colonnes)


@pytest.fixture(scope="module")
def system():
    from impots.engine.system import baseline

    return baseline()


def test_le_bareme_2022_d_un_salarie_du_prive(system):
    """Le nombre tenu : 30 000 € bruts d'un non-cadre du privé font 24 602,70 € imposables
    en 2022 (openfisca-france 176.0.8, système corrigé du projet)."""
    p = _personnes([40])
    imposable = brut.imposable_salaire(p, np.array([30_000.0]), system, 2022,
                                       "prive_non_cadre")
    assert imposable[0] == pytest.approx(24_602.70, abs=0.01)


def test_l_aller_retour_des_salaires_sous_et_au_dela_du_plafond(system):
    vrais = np.array([0.0, 12_000.0, 30_000.0, 41_136.0, 90_000.0, 250_000.0])
    p = _personnes([40] * len(vrais), {"salaire_declare": [0.0] * len(vrais)})
    imposables = brut.imposable_salaire(p, vrais, system, 2022, "prive_non_cadre")
    p = p.with_columns(pl.Series("salaire_declare", imposables),
                       pl.Series("chomage_declare", np.zeros(len(vrais))))
    cadre, stats = brut.attacher_bruts(p, 2022, "prive_non_cadre", system)
    assert np.allclose(cadre["salaire_brut_annuel"].to_numpy(), vrais, atol=1.0)
    assert stats["salaries"] == 5


def test_le_chomage_exonere_en_bas_et_impose_au_dessus(system):
    """Deux chômeurs seuls : 9 000 € déclarés, sous le plancher du SMIC et sous le seuil
    de revenu, sont exonérés de CSG (brut = déclaré) ; 24 000 €, au-dessus des deux,
    paient la part déductible, 3,8 % de 98,25 % du brut, et leur brut est plus grand."""
    p = _personnes([45, 45], {"chomage_declare": [9_000.0, 24_000.0]})
    cadre, stats = brut.attacher_bruts(p, 2022, "prive_non_cadre", system)
    exonere, impose = cadre["chomage_annuel"].to_list()
    assert exonere == pytest.approx(9_000.0, abs=0.5)
    assert impose == pytest.approx(24_000.0 / (1 - 0.038 * 0.9825), abs=1.0)
    assert stats["chomeurs_exoneres_de_csg"] == 1 and stats["ecart_max_chomage"] <= 0.5


def test_le_revenu_du_foyer_decide_de_l_exoneration(system):
    """24 000 € bruts de chômage, au-dessus du plancher : exonérés si le RFR de N−2 est
    sous le seuil, imposés au-dessus. Et le RFR approché du foyer est le déclaré, abattu de
    10 % sur les traitements et pensions, entier sur le reste."""
    p = _personnes([45, 45])
    imposable = brut.imposable_chomage(p, np.array([24_000.0, 24_000.0]), system, 2022,
                                       np.array([5_000.0, 80_000.0]), np.ones(2))
    assert imposable[0] == pytest.approx(24_000.0, abs=0.01)
    assert imposable[1] == pytest.approx(24_000.0 * (1 - 0.038 * 0.9825), abs=0.5)
    q = _personnes([45], {"salaire_declare": [10_000.0], "revenu_foncier_declare": [1_000.0]})
    assert brut.rfr_approche(q)["rfr"][0] == pytest.approx(10_000.0)
