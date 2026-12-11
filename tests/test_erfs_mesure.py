"""Le code de la mesure de D-745, sur la population factice (D-749). Aucune donnée ERFS.

Les nombres de la factice n'ont pas de sens : elle pèse quelques centaines de milliers de
ménages, et ses montants sont arbitraires (D-731). Ce qui est tenu ici est la plomberie et
les nombres qui ne dépendent pas d'elle : l'intervalle, la note, les refus, le capital
observé qui atteint le moteur.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import polars as pl
import pytest

from impots import hypotheses as hyp
from impots.erfs import construire, essai, factice, mesure
from impots.erfs.diffusion import DiffusionRefusee

COMPOSITION = {"f2dc": 0.6, "f2tr": 0.3, "f2ts": 0.1}
ANS = range(2018, 2028)


@pytest.fixture
def constate(monkeypatch):
    """Un jeu constaté de test, à la place des sources de l'Insee et de la Drees."""
    h = hyp.Hypotheses(texte="essai", salaires=dict.fromkeys(ANS, 0.02),
                       prix=dict.fromkeys(ANS, 0.015), pib_valeur={}, source="taux d'essai",
                       constate=True, pensions=dict.fromkeys(ANS, 0.01))
    monkeypatch.setitem(hyp.JEUX, "insee_constate", lambda: h)


def _population(n, graine, tmp):
    f = factice.generer(n, graine)
    p = construire.construire(factice.ecrire_livraison(Path(tmp), f), composition=COMPOSITION)
    return essai.completer_pour_essai(p)


def test_l_intervalle_bootstrap_contient_l_estimation_et_se_reproduit():
    rng = np.random.default_rng(0)
    h = pl.DataFrame({"weight": rng.uniform(1, 3, 400), "x": rng.normal(10, 2, 400)})

    def total(hb):
        return float((hb["weight"] * hb["x"]).sum())

    bas, haut = mesure.intervalle(h, total, tirages=200)
    assert bas < total(h) < haut
    assert mesure.intervalle(h, total, tirages=200) == (bas, haut)
    deux = mesure.intervalle(h, lambda hb: {"t": total(hb), "n": float(hb["weight"].sum())},
                             tirages=50)
    assert set(deux) == {"t", "n"} and deux["t"][0] < deux["t"][1]


def test_la_note_porte_son_intervalle_de_wilson():
    n = mesure.note([True] * 9 + [False])
    assert (n["tenus"], n["sur"]) == (9, 10)
    assert n["wilson"][0] < 0.9 < n["wilson"][1]
    assert mesure.note([])["wilson"] is None


def test_la_completion_d_essai_refuse_une_population_qui_n_est_pas_la_factice(tmp_path):
    p = construire.construire(factice.ecrire_livraison(tmp_path, factice.generer(20)),
                              composition=COMPOSITION)
    from dataclasses import replace

    reelle = replace(p, stats={**p.stats, "factice": False})
    with pytest.raises(essai.EssaiRefuse, match="factice"):
        essai.completer_pour_essai(reelle)
    construire.verifier_pret(essai.completer_pour_essai(p))


def test_le_resultat_ne_s_ecrit_pas_dans_le_depot():
    with pytest.raises(DiffusionRefusee, match="dépôt"):
        mesure.ecrire_local({}, mesure.ROOT / "reports" / "x.json")
    with pytest.raises(DiffusionRefusee, match="dépôt"):
        mesure.mesurer([], None, mesure.ROOT / "reports")


def test_le_capital_observe_atteint_le_moteur_et_n_est_pas_impute(tmp_path):
    """Le cas de bord « capital » de la factice : 16 000 € de capitaux et 9 000 € de foncier
    observés, que le runner lit du cadre au lieu d'imputer, même quand on lui demande
    l'imputation. En 2022 : 12,8 % de PFU sur les capitaux, 17,2 % de prélèvements
    sociaux sur les deux, et 60 % des capitaux en dividendes (la composition de test)."""
    from impots.population.runner import run

    p = _population(30, 2022, tmp_path)
    r = run(p.personnes, year=2022, tier="light", impute_capital=True)
    assert "observé" in r.guards["capital"]
    ident = str(factice.generer(30, 2022).cas_de_bord["capital"])
    ligne = r.households.filter(pl.col("household_id").cast(pl.String) == ident)
    assert ligne["pfu"][0] == pytest.approx(0.128 * 16_000, abs=1.0)
    assert ligne["prelevements_sociaux_capital"][0] == pytest.approx(0.172 * 25_000, abs=1.0)
    assert ligne["dividendes"][0] == pytest.approx(0.6 * 16_000, abs=1.0)
    with pytest.raises(Exception, match="pension alimentaire"):
        run(p.personnes, year=2022, tier="light", impute_menages=True)


def test_la_mesure_tourne_de_bout_en_bout_sur_deux_sources(constate):
    """Les cinq mesures de D-745, dans leur ordre, sur deux factices (l'une tenant le rôle
    de l'EEC), à trois tirages : chaque mesure rend sa note, chaque juge et chaque cas son
    verdict ou son refus dit. La passe de l'IR net est sautée faute des classeurs de la
    DGFiP dans la CI ; ses lignes le disent."""
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b, \
            tempfile.TemporaryDirectory() as sortie:
        p_erfs, p_autre = _population(30, 2022, a), _population(30, 7, b)
        autre = mesure.source_erfs(p_autre)
        sources = [mesure.Source("eec_factice", autre.cadre, None, 1),
                   mesure.source_erfs(p_erfs)]
        r = mesure.mesurer(sources, mesure.observe_erfs(p_erfs), Path(sortie), tirages=3,
                           cles_cas=("plf2024_art_2",), cles_juges=("j4",), annees=(2022,),
                           ir_net=False)
    assert list(r["sources"]) == ["eec_factice", "erfs"]
    for s in r["sources"].values():
        assert s["acceptation"]["cas"] == mesure.ACCEPTATION
        assert s["grille"]["note"]["sur"] > 0
        lignes = s["grille"]["annees"][2022]["lignes"]
        assert any(x["verdict"] == "non mesurée par la passe" for x in lignes)
        # La ligne de D-531 est mesurée sur le même cadre, avec son intervalle (D-750).
        (b,) = [x for x in lignes if x["id"] == "bandeau_famille_part_2_5_3_5_smic"]
        assert "simule" in b and 0.0 <= b["simule"] <= 1.0
        assert b["intervalle"] is not None
        assert s["cas"]["cas"]["plf2024_art_2"]["verdict"] in ("within", "outside")
        assert isinstance(s["juges"]["juges"]["j4"]["verdict"], dict)
        assert set(s["e2"]) >= {"A1", "A2", "A3", "A4"}


def test_une_acceptation_seule_s_arrete_la(constate, tmp_path):
    with tempfile.TemporaryDirectory() as sortie:
        p = _population(30, 2022, tmp_path)
        r = mesure.mesurer([mesure.source_erfs(p)], None, Path(sortie), tirages=3,
                           acceptation_seule=True)
    assert set(r["sources"]["erfs"]) == {"acceptation"} and r["etape"] == "acceptation"


def test_les_lots_rendent_la_passe_d_un_seul_tenant(constate, tmp_path):
    """La population ERFS entière passe par lots pour tenir en mémoire (D-751). Sans
    imputation, un lot ne voit rien de la population autour de lui : l'acceptation, E2 et
    un juge rendent, en trois lots, ce qu'ils rendent d'un seul tenant."""
    p = _population(40, 2022, tmp_path / "a")
    un, trois = mesure.source_erfs(p, lots=1), mesure.source_erfs(p, lots=3)
    a1 = mesure.acceptation(un, tirages=3)
    a3 = mesure.acceptation(trois, tirages=3)
    assert a3["simule_eur"] == pytest.approx(a1["simule_eur"], rel=1e-9, abs=1e-6)
    assert a3["menages"] == a1["menages"]
    obs = mesure.observe_erfs(p)
    e1, e3 = mesure.e2(un, obs), mesure.e2(trois, obs)
    assert [x["modele"] for x in e3["A3"]["quartiles"]] == pytest.approx(
        [x["modele"] for x in e1["A3"]["quartiles"]], rel=1e-9, abs=1e-9)
    j1 = mesure.juge("j4", un, tmp_path / "s1", tirages=3)
    j3 = mesure.juge("j4", trois, tmp_path / "s3", tirages=3)
    assert j3["servi_au_champ"]["ensemble"] == pytest.approx(
        j1["servi_au_champ"]["ensemble"], rel=1e-9, abs=1e-9)
