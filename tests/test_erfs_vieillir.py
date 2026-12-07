"""Le vieillissement de la population ERFS de 2022 à 2024 (D-735). Aucune donnée ERFS."""

from __future__ import annotations

from dataclasses import replace

import pytest

from impots import uprating as up
from impots.erfs import construire, factice
from impots.erfs.vieillir import (
    AUTRES_MONTANTS,
    IndicePensions,
    VieillissementRefuse,
    vieillir,
)

#: Des taux de test, pas des indices : 5 % puis 2 % sur les salaires, 4 % puis 1 % sur les
#: prix. Les vrais viennent de `hypotheses` (D-362).
INDICES = up.Uprating.par_annee({2023: 0.05, 2024: 0.02}, {2023: 0.04, 2024: 0.01},
                                "taux de test", 2022)


@pytest.fixture(scope="module")
def pop(tmp_path_factory):
    f = factice.generer()
    return construire.construire(factice.ecrire_livraison(tmp_path_factory.mktemp("l"), f),
                                 composition={"f2dc": 0.6, "f2tr": 0.3, "f2ts": 0.1})


def test_les_montants_vieillissent_sur_leur_indice_et_rien_d_autre(pop):
    v = vieillir(pop, 2024, INDICES)
    salaires, prix = 1.05 * 1.02, 1.04 * 1.01
    avant, apres = pop.personnes, v.personnes
    for colonne, facteur in (("salaire_brut_annuel", salaires), ("chomage_annuel", salaires),
                             ("revenu_non_salarie_annuel", salaires),
                             ("pension_annuelle", prix)):
        assert apres[colonne].to_numpy() == pytest.approx(
            avant[colonne].to_numpy() * facteur), colonne
    for colonne in ("capital_2dc_annuel", "foncier_4ba_annuel", "pension_alimentaire_percue_annuel"):
        facteur = salaires if colonne.startswith("capital") else prix
        assert apres[colonne].to_numpy() == pytest.approx(
            avant[colonne].to_numpy() * facteur), colonne
    figees = [c for c in avant.columns if c not in up.UPRATED and c not in AUTRES_MONTANTS]
    assert apres.select(figees).equals(avant.select(figees))   # déclaré, poids, âges
    assert v.menages.equals(pop.menages)
    s = v.stats["vieillissement"]
    assert v.stats["annee_des_montants"] == 2024 and s["a_brancher_non_vieillies"] == [
        "loyer_mensuel"]
    assert s["facteur_salaires"] == pytest.approx(salaires)
    assert "2022" in s["avertissement"] and "2024" in s["avertissement"]


def test_des_indices_d_une_autre_annee_de_base_refuses(pop):
    autres = up.Uprating.par_annee({2024: 0.02}, {2024: 0.01}, "taux de test", 2023)
    with pytest.raises(VieillissementRefuse, match="2023"):
        vieillir(pop, 2024, autres)
    with pytest.raises(VieillissementRefuse, match="2024"):
        vieillir(vieillir(pop, 2024, INDICES), 2025, INDICES)


def test_une_colonne_monetaire_absente_sans_raison_refusee(pop):
    sans = replace(pop, personnes=pop.personnes.drop("pension_annuelle"))
    with pytest.raises(VieillissementRefuse, match="pension_annuelle"):
        vieillir(sans, 2024, INDICES)
    sans = replace(pop, personnes=pop.personnes.drop("foncier_4ba_annuel"))
    with pytest.raises(VieillissementRefuse, match="foncier_4ba_annuel"):
        vieillir(sans, 2024, INDICES)



#: Des taux de test, pas la revalorisation constatée.
PENSIONS = IndicePensions(((2023, 0.03), (2024, 0.05)), "taux de test")


def test_l_indice_des_pensions_remplace_les_prix_pour_la_seule_retraite(pop):
    v = vieillir(pop, 2024, INDICES, PENSIONS)
    avant, apres = pop.personnes, v.personnes
    assert apres["pension_annuelle"].to_numpy() == pytest.approx(
        avant["pension_annuelle"].to_numpy() * 1.03 * 1.05)
    assert apres["pension_alimentaire_percue_annuel"].to_numpy() == pytest.approx(
        avant["pension_alimentaire_percue_annuel"].to_numpy() * 1.04 * 1.01)
    s = v.stats["vieillissement"]
    assert s["colonnes"]["pension_annuelle"] == "pension"
    assert s["facteur_pensions"] == pytest.approx(1.03 * 1.05)
    assert "indice des pensions" in s["avertissement"]


def test_l_indice_des_pensions_s_enchaine_et_refuse_ce_qui_manque():
    assert PENSIONS.facteur(2022, 2024) == pytest.approx(1.0815)
    assert PENSIONS.facteur(2024, 2022) == pytest.approx(1 / 1.0815)
    assert PENSIONS.facteur(2023, 2023) == 1.0
    with pytest.raises(VieillissementRefuse, match="2025"):
        PENSIONS.facteur(2022, 2025)
    with pytest.raises(VieillissementRefuse, match="source"):
        IndicePensions(((2023, 0.03),), " ")
