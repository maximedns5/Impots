"""L'indice des pensions lu dans la série mensuelle de la Drees (D-737), sur un classeur
fabriqué ici au format de la fiche 04 : aucune donnée de la Drees, aucune donnée ERFS."""

from __future__ import annotations

from datetime import datetime

import pytest

from impots.erfs.pensions import FEUILLE, indice_drees
from impots.erfs.vieillir import VieillissementRefuse


def _classeur(chemin, mois, colonnes=("Date", "Agirc-Arrco", "Prix (hors tabac)", "RAFP",
                                      "Régimes de base")):
    import openpyxl

    classeur = openpyxl.Workbook()
    feuille = classeur.active
    feuille.title = FEUILLE
    feuille.append([None, "Graphique 1. Revalorisation annuelle cumulée"])
    feuille.append([None, *colonnes])
    for (annee, m), (aa, base) in mois.items():
        feuille.append([None, datetime(annee, m, 1), aa, 100.0, 100.0, base])
    classeur.save(chemin)
    return chemin


def _mois():
    """La base revalorisée de 4 % au 1er juillet 2022 puis de 0,769… % au 1er janvier 2023 ;
    l'Agirc-Arrco de 5 % au 1er novembre 2022 puis de 4,76… % au 1er novembre 2023 ; un
    mois de 2024, une année incomplète."""
    out = {}
    for m in range(1, 13):
        out[(2022, m)] = (105.0 if m >= 11 else 100.0, 104.0 if m >= 7 else 100.0)
        out[(2023, m)] = (110.0 if m >= 11 else 105.0, 104.8)
    out[(2024, 1)] = (110.0, 110.0)
    return out


def test_la_moyenne_annuelle_pondere_base_et_complementaire(tmp_path):
    indice = indice_drees(_classeur(tmp_path / "f.xlsx", _mois()), poids_agirc_arrco=0.25)
    base = 104.8 / ((6 * 100 + 6 * 104) / 12) - 1                 # 2,745 %
    aa = ((10 * 105 + 2 * 110) / 12) / ((10 * 100 + 2 * 105) / 12) - 1   # 4,959 %
    assert [y for y, _ in indice.taux] == [2023]
    assert indice.taux[0][1] == pytest.approx(0.75 * base + 0.25 * aa)
    assert "25.0%" in indice.source
    with pytest.raises(VieillissementRefuse, match="2024"):
        indice.facteur(2023, 2024)                                 # l'année incomplète


def test_un_classeur_sans_les_colonnes_est_refuse(tmp_path):
    chemin = _classeur(tmp_path / "f.xlsx", _mois(),
                       colonnes=("Date", "Agirc", "Prix", "RAFP", "Régimes de base"))
    with pytest.raises(VieillissementRefuse, match="introuvables"):
        indice_drees(chemin)
    with pytest.raises(VieillissementRefuse, match="absent"):
        indice_drees(tmp_path / "rien.xlsx")
