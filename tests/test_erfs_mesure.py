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
from impots.population import menages as menages_module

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


@pytest.mark.skipif(not (menages_module.RAW / menages_module.DECLARATIONS_FILE).exists(),
                    reason="cases 2042 absentes de data/raw")
def test_sur_l_erfs_les_donnees_de_menages_attendent_la_part_exoneree(tmp_path):
    """D-743 : la pension reçue observée ne refuse plus l'imputation en bloc ; ce qui
    l'arrête sur l'ERFS est la part exonérée des salaires, nulle tant que le dictionnaire
    n'a rien dit (D-740), et le refus la nomme."""
    from impots.population.runner import run

    p = _population(30, 2022, tmp_path)
    with pytest.raises(menages_module.MenagesError, match="part exonérée"):
        run(p.personnes, year=2022, tier="light", impute_menages=True,
            menages_facteurs={"wage": 1.0, "price": 1.0, "pension": 1.0})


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
        # Les effectifs non pondérés de chaque nombre (D-752).
        assert 0 < s["acceptation"]["effectif"] <= s["acceptation"]["menages"]
        # La factice de 30 ménages n'a parfois personne dans la bande : zéro ménage, part
        # nulle, et l'inverse.
        assert 0 <= b["effectif"] <= s["grille"]["annees"][2022]["menages"]
        assert (b["effectif"] == 0) == (b["simule"] == 0)
        (nv,) = [x for x in lignes if x["id"] == "niveau_de_vie_median"]
        assert nv["effectif"] == s["grille"]["annees"][2022]["menages"]
        j4 = s["juges"]["juges"]["j4"]["servi_au_champ"]
        assert sum(j4["effectifs_deciles"]) == j4["menages"]
        a1 = s["e2"]["A1"]["deciles"]
        assert sum(x["effectif_modele"] for x in a1) == s["e2"]["menages"]
        assert sum(x["effectif_observe"] for x in a1) == p_erfs.menages.height
        # Les lignes du calage de D-740, dans leur note à part, sur les trois années de C1.
        c = s["calage"]
        assert c["decision"] == "D-740" and not c["temoin"]
        assert {(x["groupe"], x["annee"]) for x in c["lignes"] if x["groupe"] == "C1"} == {
            ("C1", 2022), ("C1", 2023), ("C1", 2024)}
        assert c["note"]["sur"] == c["note_niveaux"]["sur"] + c["note_parts"]["sur"]
        (m,) = [x for x in c["lignes"] if x["id"] == "menages"]
        assert m["effectif"] == s["grille"]["annees"][2022]["menages"]
    # Sur la factice, le statut d'occupation est une valeur d'essai : C5 n'est pas mesuré.
    c5 = [x for x in r["sources"]["erfs"]["calage"]["lignes"] if x["groupe"] == "C5"]
    assert len(c5) == 4 and all(x["verdict"] == "non mesurée" for x in c5)
    # Les tableaux : sans décision inscrite, tout est retenu et rien ne s'écrit.
    t = mesure.tableaux(r)
    assert {x.nom for x in t} >= {"erfs_acceptation", "erfs_grille_2022", "erfs_cas",
                                  "erfs_calage",
                                  "erfs_juge_j4", "erfs_e2_a1", "erfs_e2_a2", "erfs_e2_a3"}
    with tempfile.TemporaryDirectory() as d:
        pub = mesure.publier(r, "D-752", Path(d))
        assert pub["ecrits"] == [] and len(pub["retenus"]) == len(t)
        assert not any(Path(d).iterdir())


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


def _resultat(n_deciles):
    """Un résultat fabriqué : une acceptation et un juge, aux effectifs donnés."""
    servi = {"menages": sum(n_deciles), "ensemble": 12.0, "deciles": [float(k)
             for k in range(10)], "effectifs_deciles": n_deciles}
    return {"sources": {"erfs": {
        "acceptation": {"cas": mesure.ACCEPTATION, "simule_eur": -1.0e9,
                        "intervalle_eur": (-1.2e9, -0.8e9), "effectif": 400},
        "juges": {"juges": {"j4": {"servi_au_champ": servi, "intervalle_g1": (10.0, 14.0)},
                            "j1": {"verdict": "refusé", "raison": "essai"}}}}}}


def test_publier_ecrit_les_tableaux_epais_et_retient_le_fin_entier(monkeypatch, tmp_path):
    """Avec une décision inscrite (de test), le tableau dont un décile est sous le plancher
    est retenu entier ; l'autre est écrit, tamponné, et le contrôle de la diffusion le
    passe. Un juge refusé ne fait pas de tableau."""
    from impots.erfs import diffusion

    monkeypatch.setattr(diffusion, "DECISIONS_DE_PUBLICATION", ("D-752",))
    r = _resultat([60] * 9 + [49])
    pub = mesure.publier(r, "D-752", tmp_path / "reports")
    assert [Path(x).name for x in pub["ecrits"]] == ["erfs_acceptation.json"]
    assert [x["tableau"] for x in pub["retenus"]] == ["erfs_juge_j4"]
    assert "plancher" in pub["retenus"][0]["raison"]
    assert diffusion.controler(tmp_path, sorties=()) == []
    ecrit = (tmp_path / "reports" / "erfs_acceptation.json").read_text(encoding="utf-8")
    assert '"borne basse"' not in ecrit and "coût simulé, borne basse" in ecrit

    pub = mesure.publier(_resultat([60] * 10), "D-752", tmp_path / "autre")
    assert len(pub["ecrits"]) == 2 and pub["retenus"] == []


def test_un_effectif_inconnu_retient_le_tableau():
    """Une case sans effectif ne se publie pas : le tableau est retenu, la raison dite."""
    r = _resultat([60] * 10)
    r["sources"]["erfs"]["acceptation"]["effectif"] = None
    t = {x.nom: x for x in mesure.tableaux(r)}
    assert t["erfs_acceptation"].manque.startswith("valeur ou effectif inconnu")
    assert t["erfs_juge_j4"].manque is None and len(t["erfs_juge_j4"].cases) == 13


def test_l_effectif_compte_les_menages_qui_contribuent():
    h = pl.DataFrame({"weight": [1.0] * 4, "af": [0.0, 10.0, 0.0, 3.0],
                      "rsa": [0.0, 0.0, 5.0, None], "ir": [1.0, 1.0, 1.0, 1.0],
                      "ir_reform": [1.0, 2.0, 1.0, 1.0], "n_foyers_imposes": [0, 1, 1, 2]})
    assert mesure.effectif(h, ("af",)) == 2
    assert mesure.effectif(h, ("af", "rsa")) == 3
    assert mesure.effectif(h, None) == 4
    assert mesure.effectif(h, ("absente",)) is None
    assert mesure.effectif_grille("n_foyers_imposes", h, None) == 3
    assert mesure.effectif_grille("ligne inconnue", h, None) is None
    assert mesure.effectif_grille("ir, niches et capital imputés", h, None) is None
    assert mesure.contribuent(h) == 1


def test_la_mesure_note_les_lignes_telles_que_d745_les_a_preenregistrees():
    """D-762 note la prime de 2024 en calage pour la grille de l'EEC ; la mesure de D-745
    garde ses 90 lignes de validation des ménages, celle-là comprise (D-740)."""
    lignes = [x for a in (2022, 2023, 2024) for x in mesure.lignes_menages(a)]
    assert sum(x["usage"] == "validation" for x in lignes) == 90
    [ppa] = [x for x in mesure.lignes_menages(2024) if x["id"] == "ppa_foyers_servis"]
    assert ppa["usage"] == "validation"


def test_les_publies_du_calage_sont_ceux_de_d740():
    """Les lignes C1 à C6 de D-740 : leurs publiés, lus à leur source, et leurs tolérances.
    Sept lignes de niveau, neuf parts."""
    lignes = {(x.id, x.annee): x for x in mesure.lignes_calage()}
    for annee, md in ((2022, 333.9), (2023, 351.4), (2024, 374.4)):
        assert lignes[("pensions_declarees", annee)].publie / 1e9 == pytest.approx(md, abs=0.05)
    assert lignes[("salaires_bruts_champ_enquete", 2024)].publie / 1e9 == pytest.approx(
        1034.4, abs=0.05)
    assert lignes[("allocations_chomage", 2024)].publie == 35.9e9
    assert lignes[("menages", 2022)].publie / 1e6 == pytest.approx(31.27, abs=0.005)
    assert lignes[("enfants_moins_de_15_ans", 2022)].publie / 1e6 == pytest.approx(
        11.39, abs=0.005)
    for groupe in ("C4", "C5"):
        parts = [x.publie for x in lignes.values() if x.groupe == groupe and x.nature == "part"]
        assert sum(parts) == pytest.approx(1.0)
    niveaux = [x for x in lignes.values() if x.nature == "niveau"]
    parts = [x for x in lignes.values() if x.nature == "part"]
    assert (len(niveaux), len(parts)) == (7, 9)
    assert {x.tolerance for x in niveaux} == {0.10} and {x.tolerance for x in parts} == {0.15}


def _cadre_calage():
    """Trois ménages : une retraitée seule (poids 100) ; un couple et son enfant de 6 ans
    (200), l'un salarié, l'autre au chômage ; deux adultes sans lien de famille (300 et 310,
    le ménage pèse 305)."""
    return pl.DataFrame({
        "household_id": ["a", "b", "b", "b", "c", "c"],
        "role_menage": ["personne_de_reference", "personne_de_reference", "conjoint",
                        "enfant", "personne_de_reference", "autre"],
        "age": [70, 40, 38, 6, 30, 45],
        "weight": [100.0, 200.0, 200.0, 200.0, 300.0, 310.0],
        "pension_annuelle": [20_000.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "salaire_brut_annuel": [0.0, 30_000.0, 0.0, 0.0, 10_000.0, 0.0],
        "chomage_annuel": [0.0, 0.0, 5_000.0, 0.0, 0.0, 0.0],
        "statut_occupation": ["proprietaire", "locataire_hlm", "locataire_hlm",
                              "locataire_hlm", "locataire_meuble", "locataire_meuble"],
    })


def test_les_lignes_du_calage_lisent_le_cadre_des_menages():
    """Les sommes pondérées des personnes, le poids moyen du ménage, le type de la marge, le
    statut de LOG T10, et l'effectif de chaque ligne ; une valeur d'essai n'est pas mesurée."""
    frame = _cadre_calage()
    source = mesure.Source("main", lambda annee, jeu: (frame, {}), None, 1)
    r = mesure.calage(source, tirages=5)
    v = {(x["id"], x["annee"]): x for x in r["lignes"]}
    assert v[("pensions_declarees", 2023)]["simule"] == pytest.approx(100 * 20_000)
    assert v[("pensions_declarees", 2023)]["effectif"] == 1
    assert v[("salaires_bruts_champ_enquete", 2024)]["simule"] == pytest.approx(
        200 * 30_000 + 300 * 10_000)
    assert v[("allocations_chomage", 2024)]["simule"] == pytest.approx(200 * 5_000)
    assert v[("menages", 2022)]["simule"] == pytest.approx(605)
    assert v[("menages", 2022)]["effectif"] == 3
    assert v[("enfants_moins_de_15_ans", 2022)]["simule"] == pytest.approx(200)
    assert v[("menages_part_personne_seule", 2022)]["simule"] == pytest.approx(100 / 605)
    assert v[("menages_part_couple_avec_enfant", 2022)]["simule"] == pytest.approx(200 / 605)
    assert v[("menages_part_complexe", 2022)]["simule"] == pytest.approx(305 / 605)
    assert v[("statut_part_locataire_autre", 2022)]["simule"] == pytest.approx(305 / 605)
    assert v[("statut_part_locataire_autre", 2022)]["effectif"] == 1
    # Trois ménages : tout est hors de tolérance, et chaque ligne a son intervalle.
    assert r["note"] == {"tenus": 0, "sur": 16, "wilson": r["note"]["wilson"]}
    assert all(x["intervalle"] is not None for x in r["lignes"])
    essai_ = mesure.Source("main", source.cadre, None, 1,
                           essai=frozenset({"statut_occupation"}))
    r = mesure.calage(essai_, tirages=5)
    assert [x["verdict"] for x in r["lignes"] if x["groupe"] == "C5"] == ["non mesurée"] * 4
    assert (r["note_niveaux"]["sur"], r["note_parts"]["sur"]) == (7, 5)
