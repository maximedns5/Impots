"""La revalorisation des pensions lue dans la série mensuelle de la Drees (D-737, D-738), sur
un classeur fabriqué ici au format de la fiche 04 : aucune donnée de la Drees."""

from __future__ import annotations

from datetime import datetime

import pytest

from impots.hypotheses import HypothesesError, revalorisation_pensions


def _classeur(chemin, colonnes=("Date", "Agirc-Arrco", "Prix (hors tabac)", "RAFP",
                                "Régimes de base")):
    """La base revalorisée de 4 % au 1er juillet 2022, puis portée à 104,8 en 2023 ;
    l'Agirc-Arrco de 5 % au 1er novembre 2022 puis à 110 au 1er novembre 2023 ; un mois de
    2024, une année incomplète."""
    import openpyxl

    classeur = openpyxl.Workbook()
    feuille = classeur.active
    feuille.title = "F04_Graphique1"
    feuille.append([None, "Graphique 1. Revalorisation annuelle cumulée"])
    feuille.append([None, *colonnes])
    for m in range(1, 13):
        feuille.append([None, datetime(2022, m, 1), 105.0 if m >= 11 else 100.0, 100.0,
                        100.0, 104.0 if m >= 7 else 100.0])
    for m in range(1, 13):
        feuille.append([None, datetime(2023, m, 1), 110.0 if m >= 11 else 105.0, 100.0,
                        100.0, 104.8])
    feuille.append([None, datetime(2024, 1, 1), 110.0, 100.0, 100.0, 110.0])
    classeur.save(chemin)
    return chemin


def test_la_moyenne_annuelle_pondere_base_et_complementaire(tmp_path):
    taux = revalorisation_pensions(_classeur(tmp_path / "f.xlsx"), poids_agirc_arrco=0.25)
    base = 104.8 / ((6 * 100 + 6 * 104) / 12) - 1                         # 2,745 %
    aa = ((10 * 105 + 2 * 110) / 12) / ((10 * 100 + 2 * 105) / 12) - 1   # 4,959 %
    assert list(taux) == [2023]                       # 2024 est incomplète
    assert taux[2023] == pytest.approx(0.75 * base + 0.25 * aa)


def test_un_classeur_sans_les_colonnes_ou_absent_est_refuse(tmp_path):
    chemin = _classeur(tmp_path / "f.xlsx",
                       colonnes=("Date", "Agirc", "Prix", "RAFP", "Régimes de base"))
    with pytest.raises(HypothesesError, match="introuvables"):
        revalorisation_pensions(chemin)
    with pytest.raises(HypothesesError, match="absent"):
        revalorisation_pensions(tmp_path / "rien.xlsx")
