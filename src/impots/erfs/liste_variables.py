"""La liste publique des variables FPR, lue dans la documentation de la livraison (D-761).

La livraison porte `Liste_Variables_FPR_2022.xls` : les variables des deux tables, avec
leurs libellés. C'est de la métadonnée publiée par l'Insee avec le millésime, sans aucune
valeur de ligne (D-135, D-760). Tant que la table des individus manque à la livraison du
propriétaire, cette liste est la seule source de ses noms. Ce module en tire un fichier au
format du dictionnaire de `scripts/schema_erfs.py`, que `factice.confronter` lit.

**Ce que la liste ne dit pas : la casse du CSV et le type.** Les variables sortent donc sans
nom CSV ni type (`csv` et `type` à None) : `confronter` ne cherche pas d'écart de casse ni
de type sur elles. Seul l'en-tête des fichiers les confirme.

**La mise en page du classeur n'est pas connue d'ici.** La lecture cherche dans chaque
feuille une ligne d'en-tête qui nomme la variable et son libellé, et la table dans une
colonne ou dans le nom de la feuille. Ce qu'elle n'a pas su classer est compté, et les
lignes brutes sont gardées dans le fichier (`brut`), pour corriger la lecture si elle se
trompe.
"""

from __future__ import annotations

import csv
import re
import unicodedata
from pathlib import Path

TABLES = {"menage": "fpr_menage_2022", "indiv": "fpr_indiv_2022"}


def _plat(texte: object) -> str:
    t = unicodedata.normalize("NFKD", str(texte or "")).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", t).strip().lower()


def _table(texte: object) -> str | None:
    t = _plat(texte)
    if "men" in t:
        return TABLES["menage"]
    if "ind" in t:
        return TABLES["indiv"]
    return None


def lire_feuilles(chemin: Path) -> dict[str, list[list[str]]]:
    """Les lignes de chaque feuille, en texte : `.xls` (xlrd), `.xlsx`, ou un export `.csv`."""
    suffixe = chemin.suffix.lower()
    if suffixe == ".xls":
        try:
            import xlrd
        except ImportError as exc:
            raise SystemExit(
                "Lire un .xls demande xlrd : `.venv/bin/pip install xlrd`, ou un export du "
                "classeur en .xlsx ou en .csv.") from exc
        classeur = xlrd.open_workbook(chemin)
        return {f.name: [[str(c.value) for c in f.row(i)] for i in range(f.nrows)]
                for f in classeur.sheets()}
    if suffixe == ".xlsx":
        import openpyxl

        classeur = openpyxl.load_workbook(chemin, read_only=True, data_only=True)
        return {f.title: [["" if c is None else str(c) for c in r]
                          for r in f.iter_rows(values_only=True)] for f in classeur}
    if suffixe == ".csv":
        for encodage in ("utf-8-sig", "latin-1"):
            try:
                texte = chemin.read_text(encoding=encodage)
                break
            except UnicodeDecodeError:
                continue
        dialecte = csv.Sniffer().sniff(texte[:4096], delimiters=";,\t")
        return {chemin.stem: list(csv.reader(texte.splitlines(), dialecte))}
    raise SystemExit(f"{chemin.name} : format non lu (.xls, .xlsx ou .csv)")


def _entete(lignes: list[list[str]]) -> tuple[int, int, int, int | None] | None:
    """(ligne, colonne du nom, colonne du libellé, colonne de la table ou None)."""
    for i, ligne in enumerate(lignes[:50]):
        plats = [_plat(c) for c in ligne]
        nom = next((j for j, c in enumerate(plats)
                    if c in {"nom", "variable", "variables", "nom de la variable",
                             "nom variable", "name"}), None)
        lib = next((j for j, c in enumerate(plats) if "libell" in c or c == "label"), None)
        if nom is not None and lib is not None:
            table = next((j for j, c in enumerate(plats)
                          if j not in (nom, lib) and ("table" in c or "fichier" in c)), None)
            return i, nom, lib, table
    return None


def analyser(feuilles: dict[str, list[list[str]]], source: str) -> dict:
    """Le fichier au format du dictionnaire, tiré des lignes des feuilles."""
    par_table: dict[str, list[dict]] = {}
    non_classees, sans_entete = 0, []
    for nom_feuille, lignes in feuilles.items():
        entete = _entete(lignes)
        if entete is None:
            sans_entete.append(nom_feuille)
            continue
        i, j_nom, j_lib, j_table = entete
        for ligne in lignes[i + 1:]:
            nom = ligne[j_nom].strip() if j_nom < len(ligne) else ""
            if not nom or " " in nom:
                continue
            table = (_table(ligne[j_table]) if j_table is not None and j_table < len(ligne)
                     else None) or _table(nom_feuille)
            if table is None:
                non_classees += 1
                continue
            libelle = ligne[j_lib].strip() if j_lib < len(ligne) else ""
            par_table.setdefault(table, []).append(
                {"stata": nom.lower(), "nom_liste": nom, "csv": None, "type": None,
                 "label": libelle})
    return {
        "livraison": "ERFS 2022 FPR, documentation",
        "source": source,
        "note": ("noms et libellés de la documentation ; ni la casse du CSV ni le type, "
                 "que seul l'en-tête des fichiers confirme"),
        "tables": [{"table": t, "variables": v} for t, v in sorted(par_table.items())],
        "non_classees": non_classees,
        "feuilles_sans_entete": sans_entete,
        "brut": feuilles,
    }
