"""Le dictionnaire d'une livraison qui a perdu une table, et la liste publique des variables
(D-761). Aucune donnée ERFS : la factice, et des listes écrites à la main."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from impots.erfs import config, factice
from impots.erfs.liste_variables import analyser

ROOT = Path(__file__).resolve().parents[1]


def _lancer(script, *args, env_dir):
    env = {**os.environ, config.ENV_VAR: str(env_dir), "PYTHONPATH": str(ROOT / "src")}
    return subprocess.run([sys.executable, str(ROOT / "scripts" / script), *map(str, args)],
                          capture_output=True, text=True, env=env, cwd=ROOT, check=False)


def test_une_livraison_sans_table_des_individus(tmp_path):
    """Comme celle du propriétaire au 8 décembre : sans `--partiel`, rien n'est écrit ;
    avec, la table des ménages, et l'absente nommée dans le fichier."""
    csv_dir = factice.ecrire_livraison(tmp_path / "l")
    (csv_dir / "fpr_indiv_2022.csv").unlink()
    (factice.dossier_stata(csv_dir) / "fpr_indiv_2022.dta").unlink()
    sortie = tmp_path / "docs" / "dictionnaire.json"
    entier = _lancer("schema_erfs.py", sortie, env_dir=csv_dir)
    assert entier.returncode == 0 and not sortie.exists()
    partiel = _lancer("schema_erfs.py", sortie, "--partiel", env_dir=csv_dir)
    assert partiel.returncode == 0, partiel.stderr
    contenu = json.loads(sortie.read_text(encoding="utf-8"))
    assert [t["table"] for t in contenu["tables"]] == ["fpr_menage_2022"]
    assert contenu["tables_absentes"] == ["fpr_indiv_2022"]
    ecarts = factice.confronter(contenu)
    par_table = {(e["table"], e["ecart"]) for e in ecarts}
    assert par_table == {("fpr_menage_2022", "casse"), ("fpr_indiv_2022", "non_confirme")}


def test_la_liste_avec_une_colonne_de_table():
    feuilles = {"Variables": [
        ["Liste des variables FPR 2022"],
        ["Table", "Nom", "Libellé"],
        ["Ménages", "WPRM", "Pondération du ménage"],
        ["Individus", "zsali", "Salaires déclarés"],
        ["Individus", "", ""],
        ["Autre", "XYZ", "?"],
    ]}
    contenu = analyser(feuilles, "test")
    tables = {t["table"]: t["variables"] for t in contenu["tables"]}
    assert [v["stata"] for v in tables["fpr_menage_2022"]] == ["wprm"]
    assert tables["fpr_indiv_2022"][0]["label"] == "Salaires déclarés"
    assert tables["fpr_indiv_2022"][0]["csv"] is None
    assert contenu["non_classees"] == 1 and contenu["brut"] == feuilles


def test_la_liste_avec_une_feuille_par_table_et_une_feuille_sans_en_tete():
    feuilles = {"FPR_MENAGE": [["Variable", "Libellé"], ["typmen", "Type de ménage"]],
                "FPR_INDIV": [["Nom de la variable", "Libellé court"], ["ZCHOI", "Chômage"]],
                "Notes": [["Lisez-moi"]]}
    contenu = analyser(feuilles, "test")
    assert {t["table"]: len(t["variables"]) for t in contenu["tables"]} == {
        "fpr_indiv_2022": 1, "fpr_menage_2022": 1}
    assert contenu["feuilles_sans_entete"] == ["Notes"]


def test_la_confrontation_a_la_liste_ne_cherche_ni_casse_ni_type():
    variables = {t: [{"stata": v.nom, "csv": None, "type": None, "label": ""}
                     for v in factice.variables(cle)]
                 for cle, t in (("menage", "fpr_menage_2022"), ("indiv", "fpr_indiv_2022"))}
    variables["fpr_indiv_2022"] = [v for v in variables["fpr_indiv_2022"]
                                   if v["stata"] != "rcapi"]
    contenu = {"tables": [{"table": t, "variables": v} for t, v in variables.items()]}
    assert [(e["nom"], e["ecart"]) for e in factice.confronter(contenu)] == [
        ("rcapi", "absent")]
    assert factice.noms_csv(contenu) == {"menage": {}, "indiv": {}}


def test_le_script_de_la_liste_lit_un_export_csv(tmp_path):
    export = tmp_path / "liste.csv"
    export.write_text("Table;Nom;Libellé\nMénages;WPRM;Pondération\nIndividus;AGE;Âge\n",
                      encoding="latin-1")
    sortie = tmp_path / "liste.json"
    run = _lancer("liste_variables_erfs.py", export, sortie, env_dir=tmp_path)
    assert run.returncode == 0, run.stderr
    assert "noms provisoires de la factice absents de la liste" in run.stdout
    contenu = json.loads(sortie.read_text(encoding="utf-8"))
    assert {t["table"] for t in contenu["tables"]} == {"fpr_menage_2022", "fpr_indiv_2022"}
