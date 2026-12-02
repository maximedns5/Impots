"""Les juges par décile de l'Insee (but 30, D-709) : le miroir daté, le champ, le verdict.

Le miroir sur deux cas types calculés à la main : l'ARS de 2020 d'une famille de deux
enfants, avec la majoration exceptionnelle et sans elle (la correction 28 la lit, D-715 ;
le témoin de J1 bouge) ; l'ASF de 2022 d'un parent
isolé, au taux du 1er novembre ou au taux d'avant sur toute l'année (J4). Le verdict sur
des chiffres synthétiques, chaque grandeur dedans et dehors. Le champ sur des ménages
écrits à la main.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import polars as pl
import pytest

from impots.engine import miroir

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def script():
    return _load("juges_deciles_b30")


@pytest.fixture(scope="module")
def base():
    from impots.engine.system import baseline

    return baseline()


def _montant(systeme, menage: dict, annee: int, variable: str) -> float:
    from impots.api.schemas import HouseholdInput
    from impots.engine import situations
    from impots.engine.compute import _build

    h = HouseholdInput.model_validate(menage)
    sim = _build(systeme, situations.build_situation(h, annee), annee, "full")
    return float(sim.calculate_add(variable, str(annee)).sum())


# --------------------------------------------------------------------------- #
# le miroir daté
# --------------------------------------------------------------------------- #


def test_l_ars_de_2020_avec_et_sans_la_majoration(script, base):
    """Un enfant de 8 ans (primaire) et un de 13 ans (collège) en décembre 2020, sans
    ressources : la BMAF d'octobre 2020, 414,40 €, fois 0,8972 + 0,9467, soit 764,11 €, plus
    la majoration de 2020, 0,2426 BMAF par enfant (décret n° 2020-985, art. 2), 201,06 € :
    965,17 € dans la loi. Le miroir de J1 la remet à zéro : 764,11 €. Le témoin bouge, de
    201,06 € (D-715 ; jusqu'à la correction 28, la formule d'openfisca ne lisait pas
    `ars_maj`, et ce témoin refusait)."""
    sans = miroir.systeme(base, script.j1_surcharges(base.parameters))
    base_ars = 414.40 * (0.8972 + 0.9467)
    majoration = 2 * 0.2426 * 414.40
    menage = script._famille(2020)
    assert _montant(base, menage, 2020, "ars") == pytest.approx(base_ars + majoration,
                                                                abs=0.01)
    assert _montant(sans, menage, 2020, "ars") == pytest.approx(base_ars, abs=0.01)
    # Le paramètre, lui, bouge : nul sur la plage, intact au lendemain.
    assert miroir.valeur(base.parameters, script.ARS_MAJ, "2020-09-01") == 0.2426
    assert miroir.valeur(sans.parameters, script.ARS_MAJ, "2020-09-01") == 0.0
    assert miroir.valeur(sans.parameters, script.ARS_MAJ, "2021-01-01") == 0.2426
    (temoin,) = script.temoins(script.JUGES["j1"], base, sans)
    assert temoin["reference"] - temoin["reforme"] == pytest.approx(majoration, abs=0.01)


def test_l_asf_de_2022_en_annee_pleine(script, base):
    """Un parent isolé, un enfant de 8 ans, sans ressources ni pension alimentaire : l'ASF
    de l'année est le taux du mois fois la BMAF du mois (414,81 € de janvier à mars,
    422,28 € d'avril à juin, 439,17 € ensuite). La loi : 0,2813 jusqu'en octobre, 0,422
    en novembre et décembre ; J4 pose l'un ou l'autre sur les douze mois."""
    menage = {"adults": [{"salaire_brut_annuel": 0, "annee_naissance": 1985}],
              "children": [{"annee_naissance": 2014}], "parent_isole": True}
    bmaf = [414.81] * 3 + [422.28] * 3 + [439.17] * 6
    loi = 0.2813 * sum(bmaf[:10]) + 0.422 * sum(bmaf[10:])
    avec = miroir.systeme(base, script.j4_reference(base.parameters))
    sans = miroir.systeme(base, script.j4_surcharges(base.parameters))
    assert _montant(base, menage, 2022, "asf") == pytest.approx(loi, abs=0.01)
    assert _montant(avec, menage, 2022, "asf") == pytest.approx(0.422 * sum(bmaf), abs=0.01)
    assert _montant(sans, menage, 2022, "asf") == pytest.approx(0.2813 * sum(bmaf), abs=0.01)


def test_le_miroir_refuse_ce_qui_ne_change_rien_ou_n_existe_pas(script, base):
    asf = script.ASF[0]
    with pytest.raises(miroir.MiroirError, match="ne changerait rien"):
        miroir.systeme(base, [miroir.avant(asf, "2022-01-01", "2022-10-31")])
    with pytest.raises(miroir.MiroirError, match="n'est pas dans l'arbre"):
        miroir.systeme(base, [miroir.Surcharge(asf + "_x", "2022-01-01", "2022-12-31", 1.0)])
    with pytest.raises(miroir.MiroirError, match="deux fois"):
        miroir.systeme(base, [miroir.annee_pleine(asf, 2022, "2022-11-01"),
                              miroir.annee_pleine(asf, 2022, "2022-10-31")])
    with pytest.raises(miroir.MiroirError, match="aucune valeur"):
        miroir.systeme(base, [miroir.avant(script.ARS_MAJ, "2020-08-06", "2020-12-31")])
    # La base est intacte.
    assert miroir.valeur(base.parameters, asf, "2022-06-01") == 0.2813


def test_j3_retire_chaque_revision_de_juillet_jusqu_a_sa_date(script, base):
    surcharges = {s.chemin: s for s in script.j3_surcharges(base.parameters)}
    rsa = f"{script._MINIMA}.rsa.rsa_m.montant_de_base_du_rsa"
    assert surcharges[rsa].fin == "2022-12-31"
    sans = miroir.systeme(base, list(surcharges.values()))
    assert miroir.valeur(sans.parameters, rsa, "2022-12-01") == 575.52
    assert miroir.valeur(sans.parameters, rsa, "2023-04-01") == 607.75
    al = [c for c in surcharges if c.startswith(script._AL)]
    assert al and all(surcharges[c].fin == "2022-09-30" for c in al
                      if c not in script.J3_AL_COMME_ASPA)
    assert "saint_pierre_et_miquelon" not in " ".join(al)


def test_j5_ramene_l_aspa_de_2019_au_coefficient_de_l_art_l_161_25(script, base):
    # D-718 : l'Aspa d'une personne seule, 868,20 € par mois en 2019 (10 418,40 € par an),
    # 903,20 € en 2020 avec la revalorisation exceptionnelle ; sans elle, 10 418,40 × 1,010.
    surcharges = {s.chemin: s for s in script.j5_surcharges(base.parameters)}
    seule = f"{script._ASPA}.montant_maximum_annuel.personnes_seules"
    assert surcharges[seule].valeur == 10522.58
    assert surcharges[f"{script._ASPA}.montant_maximum_annuel.couples"].valeur == 16336.34
    assert miroir.valeur(base.parameters, seule, "2020-06-01") == 10838.4
    sans = miroir.systeme(base, list(surcharges.values()))
    assert miroir.valeur(sans.parameters, seule, "2020-06-01") == 10522.58


# --------------------------------------------------------------------------- #
# le champ de l'Insee
# --------------------------------------------------------------------------- #


def test_les_attributs_des_menages(script):
    frame = pl.DataFrame({
        "household_id": ["a", "a", "b", "c", "d", "e"],
        "role_menage": ["personne_de_reference", "enfant", "personne_de_reference",
                        "personne_de_reference", "personne_de_reference",
                        "personne_de_reference"],
        "region": ["metropole", "metropole", "dom", "metropole", "metropole", "metropole"],
        "age": [20, 2, 45, 22, 22, 30],
        "statut_activite": ["inactive", "student", "employed", "employed", "employed",
                            "inactive"],
        "salaire_brut_annuel": [0.0, 0.0, 30000.0, 5000.0, 20000.0, 0.0],
    })
    a = script.attributs_menages(frame)
    assert a["household_id"].to_list() == ["a", "b", "c", "d", "e"]
    assert a["metropole"].to_list() == [True, False, True, True, True]
    assert a["pr_etudiante_probable"].to_list() == [True, False, True, False, False]
    with pytest.raises(ValueError, match="personne de référence"):
        script.attributs_menages(frame.with_columns(pl.lit("personne_de_reference")
                                                    .alias("role_menage")))


def test_le_champ(script):
    h = pl.DataFrame({
        "metropole": [True, False, True, True, True, True],
        "pr_etudiante_probable": [False, False, True, False, False, False],
        "salaire_brut_reform": [20000.0, 20000.0, 5000.0, 0.0, 0.0, 0.0],
        "revenus_non_salaries_reform": [0.0, 0.0, 0.0, -100.0, 0.0, 0.0],
        "revenu_disponible_reform": [18000.0, 18000.0, 9000.0, 8000.0, -1.0, 0.0],
    })
    assert script.champ(h).tolist() == [True, False, False, False, False, True]
    assert script.champ(h, etudiants=False).tolist() == [True, False, True, False, False,
                                                         True]


# --------------------------------------------------------------------------- #
# le verdict de D-709
# --------------------------------------------------------------------------- #
JUGE = {"ensemble": 40.0, "deciles": [100.0, 80, 60, 50, 40, 30, 20, 10, 10, 0]}


def _v(script, ensemble=40.0, deciles=None, juge=JUGE):
    return script.verdict({"ensemble": ensemble, "deciles": deciles or JUGE["deciles"]}, juge)


def test_le_juge_lui_meme_tient(script):
    v = _v(script)
    assert v["tient"] and all(v[g]["tient"] for g in ("G1", "G2", "G3", "G4"))
    assert v["G3"]["groupes"]["D1-D3"]["juge"] == pytest.approx(0.60)


def test_g1_trente_pour_cent_au_moins_cinq_euros(script):
    assert _v(script, ensemble=52.0)["G1"]["tient"]
    assert not _v(script, ensemble=52.1)["G1"]["tient"]
    assert _v(script, ensemble=28.0)["G1"]["tient"]
    petit = {"ensemble": 10.0, "deciles": JUGE["deciles"]}
    assert _v(script, ensemble=15.0, juge=petit)["G1"]["tient"]
    assert not _v(script, ensemble=15.1, juge=petit)["G1"]["tient"]
    assert not _v(script, ensemble=52.1)["tient"]


def test_g2_sept_deciles_sur_dix(script):
    # Les tolérances : 35, 28, 21, 17,5, 14, 10,5, puis 10 € (le plancher).
    sept = [100.0, 80, 60, 50, 40, 30, 20, 21, 21, 11]   # trois dehors de peu
    six = [100.0, 80, 60, 50, 40, 41, 20, 21, 21, 11]    # quatre dehors
    bord = [135.0, 52, 39, 67.5, 26, 19.5, 30, 0, 0, 10]  # dix au bord, dedans
    assert _v(script, deciles=sept)["G2"]["deciles_dans"] == 7
    assert _v(script, deciles=sept)["G2"]["tient"]
    assert _v(script, deciles=six)["G2"]["deciles_dans"] == 6
    assert not _v(script, deciles=six)["G2"]["tient"]
    assert _v(script, deciles=bord)["G2"]["deciles_dans"] == 10


def test_g3_dix_points_par_groupe(script):
    dedans = [130.0, 80, 60, 50, 40, 30, 20, 10, 10, 0]   # D1-D3 à 62,8 %
    dehors = [200.0, 150, 100, 50, 40, 30, 20, 10, 10, 0]  # D1-D3 à 73,8 %
    v = _v(script, deciles=dedans)["G3"]
    assert v["tient"] and v["groupes"]["D1-D3"]["ecart_points"] == pytest.approx(
        100 * (270 / 430 - 0.6))
    v = _v(script, deciles=dehors)["G3"]
    assert not v["tient"] and not v["groupes"]["D1-D3"]["tient"]
    assert v["groupes"]["D8-D10"]["tient"]
    assert not script.verdict({"ensemble": 0.0, "deciles": [0.0] * 10}, JUGE)["G3"]["tient"]


def test_g4_un_decile(script):
    assert _v(script, deciles=[80.0, 100, 60, 50, 40, 30, 20, 10, 10, 0])["G4"]["tient"]
    loin = _v(script, deciles=[60.0, 80, 100, 50, 40, 30, 20, 10, 10, 0])
    assert not loin["G4"]["tient"] and not loin["tient"]
    # Deux déciles ex aequo au plus haut chez le juge, arrondi à la dizaine.
    egal = {"ensemble": 40.0, "deciles": [90.0, 90, 60, 50, 40, 30, 20, 10, 10, 0]}
    assert _v(script, deciles=[60.0, 80, 100, 50, 40, 30, 20, 10, 10, 0],
              juge=egal)["G4"]["juge"] == [1, 2]
    assert _v(script, deciles=[60.0, 80, 100, 50, 40, 30, 20, 10, 10, 0],
              juge=egal)["G4"]["tient"]


def test_le_fichier_des_juges_ne_porte_que_les_juges_ouverts(script):
    """Vide à l'enregistrement (D-709) ; J3 et J4 remplis à l'ouverture de leur figure
    (D-712), J1 (D-716) et J5 (D-719) après leur refus de D-710. Un juge rempli dit sa
    source."""
    import json

    lus = json.loads(script.PUBLIES.read_text(encoding="utf-8"))
    assert set(lus["juges"]) == set(script.JUGES)
    ouverts = {k for k in script.JUGES if script.juge_lu(lus, k) is not None}
    assert ouverts == {"j1", "j3", "j4", "j5"}
    for k in ouverts:
        juge = lus["juges"][k]
        assert juge["serie"] and juge["url"] and juge["lu_le"] and juge["note"]
    plein = {"juges": {"j4": {"ensemble": 1.0, "deciles": list(np.arange(10.0))}}}
    assert script.juge_lu(plein, "j4") is not None
