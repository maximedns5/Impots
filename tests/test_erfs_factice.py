"""La population factice du but 31 : cohérente, reproductible, lisible par les lecteurs FPR (D-731).

Aucune donnée ERFS : tout est généré par `impots.erfs.factice`, dans un répertoire
temporaire. Les contrôles portent sur la cohérence interne et sur le chemin de bout en bout
(`config.erfs_dir()`, `schema.dictionary()`, `scripts/verify_erfs.py`).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import polars as pl
import pytest

from impots.erfs import config, factice
from impots.erfs.factice import (
    CAS_DE_BORD,
    INDIV,
    MENAGE,
    PRESTATIONS,
    REVENUS,
    SCHEMA,
    TAUX_PRELEVEMENTS,
    colonne,
    confronter,
    ecrire_livraison,
    generer,
    noms_csv,
)
from impots.erfs.schema import dictionary

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def f():
    return generer()


def test_tailles_parametrables_et_par_defaut(f):
    assert f.menages.height == factice.N_MENAGES
    assert generer(40, graine=7).menages.height == 40
    with pytest.raises(ValueError, match="au moins"):
        generer(len(CAS_DE_BORD) - 1)


def test_meme_graine_memes_tables_autre_graine_autres(f):
    g = generer()
    assert f.menages.equals(g.menages) and f.individus.equals(g.individus)
    assert not generer(graine=1).individus.equals(f.individus)


def test_chaque_individu_a_un_menage_et_chaque_menage_des_individus(f):
    idents = set(f.menages["ident"])
    assert f.menages["ident"].n_unique() == f.menages.height
    assert set(f.individus["ident"]) == idents
    assert f.individus["noindiv"].n_unique() == f.individus.height
    assert (f.individus["noindiv"] == f.individus["ident"] * 100 + f.individus["noi"]).all()


def test_une_seule_personne_de_reference_par_menage(f):
    ref = f.individus.filter(pl.col("lprm") == 1).group_by("ident").len()
    assert ref.height == f.menages.height and (ref["len"] == 1).all()
    assert f.individus.filter(pl.col("noi") == 1)["lprm"].eq(1).all()


def test_les_poids_sont_positifs_et_l_individu_porte_celui_du_menage(f):
    assert (f.menages["wprm"] > 0).all() and (f.individus["wpri"] > 0).all()
    joint = f.individus.join(f.menages.select("ident", "wprm"), on="ident")
    assert (joint["wpri"] == joint["wprm"]).all()


def test_les_sommes_menage_egalent_les_sommes_des_individus(f):
    sommes = f.individus.group_by("ident").agg(pl.col(i).sum() for i, _, _ in REVENUS)
    joint = f.menages.join(sommes, on="ident")
    for i, m, _ in REVENUS:
        assert (joint[m] == joint[i]).all(), m
        assert joint[m].sum() > 0, f"{m} : aucune masse, la catégorie n'est pas exercée"


def test_le_revenu_disponible_suit_sa_regle(f):
    revenus = sum(f.menages[m] for _, m, _ in REVENUS)
    prestations = sum(f.menages[p] for p, _ in PRESTATIONS)
    attendu = (revenus * (1 - TAUX_PRELEVEMENTS)).round(0) + prestations
    assert (f.menages["revdisp"] == attendu).all()


def test_les_mineurs_n_ont_ni_salaire_ni_revenu(f):
    mineurs = f.individus.filter(pl.col("age") < 18)
    assert mineurs.height > 0
    for i, _, _ in REVENUS:
        assert (mineurs[i] == 0).all(), i


def test_un_couple_a_deux_membres_marques(f):
    conjoints = f.individus.filter(pl.col("lprm") == 2)
    ref = f.individus.filter((pl.col("lprm") == 1) & pl.col("ident").is_in(conjoints["ident"]))
    assert (conjoints["couple"] == 1).all() and (ref["couple"] == 1).all()
    assert set(f.menages.filter(pl.col("ident").is_in(conjoints["ident"]))["typmen"]) <= {3, 4}


def _menage(f, cas):
    ident = f.cas_de_bord[cas]
    return (f.menages.filter(pl.col("ident") == ident).row(0, named=True),
            f.individus.filter(pl.col("ident") == ident))


def test_les_cas_de_bord_sont_la(f):
    assert tuple(f.cas_de_bord) == CAS_DE_BORD
    m, p = _menage(f, "seul")
    assert p.height == 1 and m["typmen"] == 1
    m, p = _menage(f, "couple_sans_enfant")
    assert sorted(p["lprm"]) == [1, 2] and m["typmen"] == 3
    m, p = _menage(f, "monoparental")
    assert m["typmen"] == 2 and (p["age"] >= 18).sum() == 1 and (p["lprm"] == 3).sum() >= 1
    m, p = _menage(f, "autre")
    assert m["typmen"] == 5 and (p["age"] >= 18).sum() >= 2 and (p["couple"] == 2).all()
    m, p = _menage(f, "independant")
    assert m["zragm"] + m["zricm"] + m["zrncm"] > 0
    m, p = _menage(f, "capital")
    assert m["rcapm"] > 0
    m, p = _menage(f, "aspa")
    assert m["minima_aspa"] > 0 and p.filter(pl.col("lprm") == 1)["age"][0] >= 65
    m, p = _menage(f, "asf")
    assert m["prest_asf"] > 0 and m["typmen"] == 2 and m["zalrm"] == 0


def test_le_schema_est_provisoire_et_porte_les_noms_attestes():
    assert all(v.statut.startswith("provisoire, nom à confirmer") for v in SCHEMA)
    attestes = {(v.table, v.nom) for v in SCHEMA if v.certitude == "attesté"}
    assert attestes == {(MENAGE, "wprm"), (INDIV, "wpri")}
    assert all(v.nom == v.nom.lower() for v in SCHEMA)


def test_colonne_retrouve_a_la_casse_pres_et_refuse_l_ambiguite():
    assert colonne(["IDENT", "wprm", "ZSALI"], "zsali") == "ZSALI"
    with pytest.raises(KeyError):
        colonne(["IDENT"], "zsali")
    with pytest.raises(KeyError):
        colonne(["zsali", "ZSALI"], "zsali")


@pytest.fixture(scope="module")
def livraison(tmp_path_factory, f):
    return ecrire_livraison(tmp_path_factory.mktemp("factice"), f)


def test_la_livraison_passe_par_config_et_par_le_dictionnaire(livraison, f, monkeypatch):
    monkeypatch.setenv(config.ENV_VAR, str(livraison))
    assert config.erfs_dir() == livraison
    stata = factice.dossier_stata(livraison)
    for name, df in zip(config.TABLES, (f.menages, f.individus), strict=True):
        d = dictionary(livraison / name, stata / name.replace(".csv", ".dta"))
        assert d["observations"] == df.height
        assert [v["stata"] for v in d["variables"]] == df.columns
        assert any(v["csv"] != v["stata"] for v in d["variables"])  # le piège de casse
    relu = pl.read_csv(livraison / config.TABLES[1], separator=";", encoding="latin1")
    assert relu.height == f.individus.height
    assert relu[colonne(relu.columns, "zsali")].sum() == f.individus["zsali"].sum()


def test_verify_erfs_sur_la_factice(livraison):
    """Les empreintes et les comptes de la vraie livraison sont figés : ils échouent ici.

    `verify_erfs.py` fige la taille en octets, les 43 684 ménages, les 91 921 individus et
    les 87 et 467 colonnes (D-135). La factice ne les imite pas et ne doit pas les imiter :
    ces lignes-là sortent en ÉCHEC, attendu. Ce qui se teste est le reste, l'accord entre
    le CSV et l'en-tête Stata (section 3) et le piège de casse (section 4).
    """
    env = {**os.environ, config.ENV_VAR: str(livraison), "PYTHONPATH": str(ROOT / "src")}
    run = subprocess.run([sys.executable, str(ROOT / "scripts" / "verify_erfs.py")],
                         capture_output=True, text=True, env=env, cwd=ROOT, check=False)
    assert run.returncode == 1
    sections = run.stdout.split("=== ")
    figees = "".join(s for s in sections if s.startswith(("1.", "2.")))
    lisibles = "".join(s for s in sections if s.startswith(("3.", "4.")))
    assert figees.count("ÉCHEC") == 6 and "  OK" not in figees
    assert lisibles.count("  OK") == 6 and "ÉCHEC" not in lisibles


def test_la_confrontation_au_dictionnaire_liste_les_ecarts(livraison):
    stata = factice.dossier_stata(livraison)
    tables = [dictionary(livraison / n, stata / n.replace(".csv", ".dta"))
              for n in config.TABLES]
    assert {e["ecart"] for e in confronter({"tables": tables})} == {"casse"}
    # un dictionnaire où un nom manque et où un autre change de famille de type
    for v in tables[1]["variables"]:
        if v["stata"] == "age":
            v["type"] = "str3"
    tables[1]["variables"] = [v for v in tables[1]["variables"] if v["stata"] != "rcapi"]
    ecarts = {(e["nom"], e["ecart"]) for e in confronter({"tables": tables})
              if e["ecart"] != "casse"}
    assert ecarts == {("age", "type"), ("rcapi", "absent")}


def test_la_casse_du_dictionnaire_s_impose_a_la_livraison(tmp_path, f, livraison):
    stata = factice.dossier_stata(livraison)
    tables = [dictionary(livraison / n, stata / n.replace(".csv", ".dta"))
              for n in config.TABLES]
    for v in tables[0]["variables"]:
        v["csv"] = v["stata"].capitalize()
    chemin = tmp_path / "dictionnaire.json"
    chemin.write_text(json.dumps({"tables": tables}), encoding="utf-8")
    autre = ecrire_livraison(tmp_path / "l", f, noms_csv(chemin))
    entete = (autre / config.TABLES[0]).read_text(encoding="latin-1").splitlines()[0]
    assert entete.split(";")[:2] == ["Ident", "Wprm"]


def test_schema_erfs_ecrit_le_dictionnaire_de_la_factice(livraison, tmp_path):
    """Le script du propriétaire tourne sur la factice, et son fichier se confronte."""
    sortie = tmp_path / "dictionnaire.json"
    env = {**os.environ, config.ENV_VAR: str(livraison), "PYTHONPATH": str(ROOT / "src")}
    run = subprocess.run([sys.executable, str(ROOT / "scripts" / "schema_erfs.py"),
                          str(sortie)], capture_output=True, text=True, env=env, cwd=ROOT,
                         check=False)
    assert run.returncode == 0, run.stderr
    assert {e["ecart"] for e in confronter(sortie)} == {"casse"}
