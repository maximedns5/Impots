"""L'indice des pensions : la revalorisation constatée, en moyenne annuelle, de la Drees (D-737).

Une population vieillie garde ses retraités : leurs pensions suivent la **revalorisation
des pensions déjà liquidées**, pas l'évolution de la pension moyenne, qui mêle l'arrivée de
nouveaux retraités aux pensions plus hautes (l'effet de noria). La Drees publie cette
revalorisation dans « Les retraités et les retraites », fiche 04, avec une **série
mensuelle de l'indice cumulé** par famille de régimes (feuille `F04_Graphique1`, base 100
au 1er janvier 2015) : les régimes de base, l'Agirc-Arrco, la RAFP.

L'ERFS porte des pensions **annuelles** : le montant versé sur l'année. L'indice qui convient
est donc la moyenne des douze mois de l'année rapportée à celle de l'année d'avant. Les
glissements de décembre à décembre que la Drees met en tableau ne le sont pas : la
revalorisation de 4 % au 1er juillet 2022 compte pour moitié en 2022 et pour moitié en 2023.

LA PONDÉRATION, DÉCLARÉE. La pension d'un retraité est faite de base et de complémentaire.
Les régimes de base, l'Ircantec et la SSI complémentaire suivent la colonne « régimes de
base » (feuille `F04_Tableau1_Comp`) ; l'Agirc-Arrco a la sienne. Le poids de l'Agirc-Arrco
est sa part dans la pension brute moyenne, publiée par la Drees en note du graphique 2 de la
même fiche : **23,7 % dans l'édition 2025** (structure de 2013, des parts qui somment à
100 %), **16,1 % dans l'édition 2026** (structure de 2014, des parts qui ne somment qu'à
89,7 %). La seconde est incomplète ; la première est retenue (`POIDS_AGIRC_ARRCO`). Le
choix pèse un dixième de point de 2022 à 2024 (D-737). La RAFP, très petite, est rangée
avec la base. Les poids sont fixes, comme ceux de la Drees.

UNE LIMITE. En 2020, la base a été revalorisée de 1,0 % sous 2 000 € de pension totale et de
0,3 % au-dessus ; la série de la Drees porte 1,0 %. Un vieillissement qui remonterait vers
2020 surestimerait d'autant la revalorisation des hautes pensions.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from impots.donnees import RAW
from impots.erfs.vieillir import IndicePensions, VieillissementRefuse

FICHIER = "drees_rr2026_fiche04_revalorisation_pensions.xlsx"
FEUILLE = "F04_Graphique1"
COLONNES = {"date": "Date", "agirc_arrco": "Agirc-Arrco", "base": "Régimes de base"}
#: La part de l'Agirc-Arrco dans la pension brute moyenne (Drees, RR 2025, fiche 04, note
#: du graphique 2 : structure de 2013). Voir le docstring pour l'édition 2026.
POIDS_AGIRC_ARRCO = 0.237
SOURCE = ("Drees, « Les retraités et les retraites » 2026, fiche 04, indice mensuel de la "
          "revalorisation, en moyenne annuelle ; régimes de base et Agirc-Arrco pondérés "
          "à 76,3 et 23,7 % (édition 2025, structure de 2013)")


def _series(chemin: Path) -> tuple[dict[int, list[float]], dict[int, list[float]]]:
    import openpyxl

    classeur = openpyxl.load_workbook(chemin, read_only=True, data_only=True)
    if FEUILLE not in classeur.sheetnames:
        raise VieillissementRefuse(f"{chemin.name} : pas de feuille {FEUILLE}")
    lignes = list(classeur[FEUILLE].iter_rows(values_only=True))
    entete = next((r for r in lignes if r and COLONNES["date"] in r), None)
    if entete is None or not all(c in entete for c in COLONNES.values()):
        raise VieillissementRefuse(f"{chemin.name} : colonnes {list(COLONNES.values())} "
                                   f"introuvables dans {FEUILLE}")
    i = {k: entete.index(v) for k, v in COLONNES.items()}
    base: dict[int, list[float]] = defaultdict(list)
    complementaire: dict[int, list[float]] = defaultdict(list)
    for r in lignes:
        date = r[i["date"]] if len(r) > i["date"] else None
        if not hasattr(date, "year"):
            continue
        base[date.year].append(float(r[i["base"]]))
        complementaire[date.year].append(float(r[i["agirc_arrco"]]))
    return base, complementaire


def indice_drees(chemin: Path | None = None, poids_agirc_arrco: float = POIDS_AGIRC_ARRCO
                 ) -> IndicePensions:
    """L'indice des pensions, année par année, des années complètes de la série."""
    chemin = chemin if chemin is not None else RAW / FICHIER
    if not chemin.exists():
        raise VieillissementRefuse(f"{chemin} absent : `impots data fetch {FICHIER}`")
    if not 0 <= poids_agirc_arrco <= 1:
        raise VieillissementRefuse(f"poids de l'Agirc-Arrco {poids_agirc_arrco}")
    base, complementaire = _series(chemin)
    completes = sorted(y for y in base if len(base[y]) == 12 and len(complementaire[y]) == 12)
    taux = []
    for annee in completes:
        if annee - 1 not in completes:
            continue

        def evolution(serie: dict[int, list[float]], y: int = annee) -> float:
            return sum(serie[y]) / sum(serie[y - 1]) - 1.0

        taux.append((annee, (1 - poids_agirc_arrco) * evolution(base)
                     + poids_agirc_arrco * evolution(complementaire)))
    if not taux:
        raise VieillissementRefuse(f"{chemin.name} : aucune année complète à enchaîner")
    return IndicePensions(tuple(taux), SOURCE if poids_agirc_arrco == POIDS_AGIRC_ARRCO
                          else f"{SOURCE.split(' ; ')[0]} ; Agirc-Arrco pondéré à "
                               f"{poids_agirc_arrco:.1%}")
