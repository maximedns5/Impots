"""La page 3 du parcours, « Le coût d'une mesure » (D-375) : elle se construit, tient ses
promesses, et porte les nombres des rapports de la série (D-373) et des juges."""

from __future__ import annotations

import pytest

from impots import parcours
from impots.parcours import cout


@pytest.fixture(scope="module")
def page() -> parcours.Page:
    return cout.page()


def test_la_page_tient_ses_promesses(page: parcours.Page) -> None:
    parcours._check("cout", page)
    assert 'type="range"' in page.corps and "<noscript>" in page.corps


def test_attal_pas_a_pas_porte_les_nombres_du_rapport(page: parcours.Page) -> None:
    rep = cout.lire(cout.ATTAL)
    m, f = cout.menages_entreprises(rep)
    # Le coût de la série de D-397, et ses deux couches, lus dans le rapport : 65,69 Md€
    # et 20,28 points sur celle de D-373 ; les pensions alimentaires s'ajoutent. La série
    # de D-559 (D-685) : 66,18 → 62,94 Md€ ; celle de D-689 (D-692) : 62,86.
    assert cout.md(cout.cout_total(rep)) == "+62,86 Md€"
    for texte in ("+62,86 Md€", cout.md(m["reform_cost"]), cout.md(f["reform_cost"]),
                  cout.md(m["deltas"]["salaire_net"]), cout.md(-m["deltas"]["ir"])):
        assert texte in page.corps
    # La dette sans boucle : +20,45 pt à D-397, +20,41 avec le canal des créations (D-403),
    # +20,44 à son élasticité de D-427, +20,46 sans la CVAE dans le canal (D-440), +19,54
    # sur la série de D-559 (D-685), +19,50 sur celle de D-689 (D-692).
    assert "+19,50 pt" in page.corps


def test_la_prime_est_lue_en_miroir(page: parcours.Page) -> None:
    m, _ = cout.menages_entreprises(cout.lire(cout.PPA))
    # −557 M€ sur la série de 5a68669, −749 sur celle de D-559 (D-559 : le recours calé
    # sur la Cnaf, D-496 ; D-685) ; −755 sur celle de D-689 (D-692).
    assert cout.meur(-m["reform_cost"]) == "−755 M€"
    assert "−755 M€" in page.corps
    # Le juge : le chiffre de l'enregistrement, pas celui de la série.
    assert "−887 M€" in page.corps and "−332 M€" in page.corps and "−167 %" in page.corps


def test_les_juges_et_ce_que_vaut_la_note(page: parcours.Page) -> None:
    assert "<strong>3 sur 5</strong>" in page.corps
    bas, haut = cout.clopper_pearson(3, 5)
    assert round(bas, 3) == 0.147 and round(haut, 3) == 0.947  # « 15 % à 95 % », BUT.md
    # 44 mesures en attente de juge : les enregistrements des programmes de D-394
    # (13 sur la série du but 19). Les cas rétrospectifs du but 30 qui attendent leur annexe
    # ne sont pas de l'étude (D-717).
    from impots import preregistration as pr

    attente = [n for n in filter(parcours.cas_de_l_etude, pr.available())
               if pr.load(n).comparator is None]
    assert len(attente) == 44 and all(n.startswith("pres2027_") for n in attente)
    assert "6 sur 9" in page.corps and f"{len(attente)} mesures" in page.corps


def test_le_curseur_choisit_des_points_des_plages(page: parcours.Page) -> None:
    donnees, _ = cout._bouton_donnees()
    # Attal (0 ; 0,22 ; 1) et Retailleau (0,805 ; 0,87 ; 1) sur le même bouton ; sur la
    # série de D-559 (D-685), +85,01, +66,40, +16,66 et +11,11 Md€ → +80,66, +62,98, +15,81
    # et +10,55 ; sur celle de D-689 (D-692), ceux-ci.
    assert [p["cout"] for p in donnees["cotisations"]] == [
        "+80,52 Md€", "+62,88 Md€", "+15,78 Md€", "+10,52 Md€", "0,00 Md€"]
    assert [p["cout"] for p in donnees["tva_energie"]] == [
        "+16,06 Md€", "+11,64 Md€", "0,00 Md€"]
    assert donnees["depart"] == {"cotisations": 1, "tva_energie": 1}
    assert "+62,88 Md€" in page.corps and "+11,64 Md€" in page.corps
    for ancien in ("explorer.html", "reports/grille", "1,108", "+59,91"):
        assert ancien not in page.corps


def test_nombres_a_la_francaise() -> None:
    assert cout.num(-0.004, 2) == "0,00"
    assert cout.md(-1_234_500_000_000) == "−1\u202f234,50 Md€"
    assert cout.pct(0.25, 0) == "+25 %"


def test_le_tableau_de_passage_porte_chaque_convention(page: parcours.Page) -> None:
    """Constat 4 : chaque nombre de la mesure, avec sa convention, lu dans les fichiers.
    Sur la série du but 21 (D-397), les ménages du programme d'Attal portent aussi les
    pensions alimentaires : +61,73, +63,14, +66,40 et +68,02 Md€ sur celle du but 19 ;
    le préenregistré ne bouge pas. Sur la série de D-559 (D-685) : +62,27, +63,63,
    +66,93, +68,59 et +63,59 Md€ → ceux-ci ; la prime : −1 056, −560, −557, −493, −791
    et −952 M€ → ceux-ci (le recours calé sur la Cnaf, D-496) ; le juge ne bouge pas. Sur
    la série de D-689 (D-692) : +59,05, +60,39, +63,53, +65,07 et +60,41 Md€ → ceux-ci ;
    la prime : −1 229, −753, −749, −688, −1 122 et −1 278 M€ → ceux-ci."""
    attal = [r[2] for r in cout.passage_attal()]
    for texte in ("+58,97 Md€", "+60,31 Md€", "+63,43 Md€", "+64,97 Md€", "+60,35 Md€",
                  "+75,66 Md€"):
        assert any(texte in x for x in attal), texte
    ppa, _ = cout.passage_ppa()
    for texte in ("−1\u202f238 M€", "−758 M€", "−755 M€", "−695 M€", "−1\u202f136 M€",
                  "−1\u202f288 M€", "−887 M€", "−819 M€"):
        assert any(texte in r[2] for r in ppa), texte
    for mot, _ in cout.CONVENTIONS:
        assert f"<dt>{mot}</dt>" in page.corps


def test_le_rate_du_juge_se_decompose(page: parcours.Page) -> None:
    """Constat 5 : mois × taux × population refont le rapport du cas au juge (D-316)."""
    t = cout._ecart_ppa_textes()
    assert (t["mois_cas"], t["base"], t["taux_cas"], t["taux_fiche"]) == (7.05, 1.66, 2.1, 2.3)
    _, texte = cout.passage_ppa()
    assert "2,67" in texte and "1,76" in texte and "0,91" in texte and "1,66" in texte
    assert f"{cout.pct(0.001, 1)}</span>" in texte  # le reste du produit, +0,1 %
    assert "chiffrée dans\naucun fichier" in texte or "chiffrée dans aucun fichier" in texte


def test_le_juge_de_l_art_15_et_sa_sensibilite() -> None:
    """Relecture 2, constat 5 : contre 5,5 Md€ (2027 et 2028) le cas tient sa tolérance ;
    contre 5,0 Md€ (2027 seul) il en sortirait. Chaque juge dit sa convention d'année."""
    a = cout.art15()
    assert a["g"].verdict == "within"
    assert cout.md(a["seul"]) == "−5,00 Md€" and not a["within_seul"]
    assert cout.md(a["gap_seul"]) == "−2,05 Md€"
    assert cout.md(a["allowed_seul"], signed=False) == "1,50 Md€"
    corps = cout.page().corps
    assert "l'année du juge" in corps and "hors de la tolérance" in corps


def test_les_menages_disent_leur_population() -> None:
    """Relecture 2, constat 4 : 31,05 M (les ménages tirés), 31,01 M (la population
    entière), 31,27 M (le recensement de 2023, la cible du calage)."""
    corps = cout.page().corps
    for n in ("31,05 M", "31,01 M", "31,27 M"):
        assert n in corps
    assert "pour les ménages, en 2026, vue vieillie" in corps
