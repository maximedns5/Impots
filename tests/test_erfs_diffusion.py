"""La diffusion de ce qui dérive de l'ERFS : les trois rails et le contrôle (D-755).

Aucune donnée ERFS : la population factice, et des tableaux écrits à la main. Chaque refus
a son pendant qui passe, pour qu'un garde qui refuserait tout ne se lise pas comme une
garantie.
"""

from __future__ import annotations

import json

import polars as pl
import pytest

from impots.erfs import diffusion as d
from impots.erfs.disclosure import DisclosureRefused

CASES = [d.Case("D1", 120.0, 400), d.Case("D2", 80.0, 380)]


@pytest.fixture
def decidee(monkeypatch):
    """Une décision de publication de test : aucune n'existe dans le dépôt (D-760)."""
    monkeypatch.setattr(d, "DECISIONS_DE_PUBLICATION", ("D-9999",))


def test_sans_decision_du_proprietaire_rien_ne_sort():
    with pytest.raises(d.DiffusionRefusee, match="D-760"):
        d.liberer("t", CASES, plancher=50, sortie="rapports_erfs", decision="D-9999")
    assert d.DECISIONS_DE_PUBLICATION == ()


def test_une_case_fine_refuse_le_tableau_et_une_sortie_inconnue_aussi(decidee):
    with pytest.raises(DisclosureRefused, match="ENTIER"):
        d.liberer("t", [*CASES, d.Case("D3", 5.0, 12)], plancher=50,
                  sortie="rapports_erfs", decision="D-9999")
    with pytest.raises(d.DiffusionRefusee, match="inconnue"):
        d.liberer("t", CASES, plancher=50, sortie="twitter", decision="D-9999")


def test_un_tableau_libere_s_ecrit_et_se_controle(decidee, tmp_path):
    libere = d.liberer("t", CASES, plancher=50, sortie="rapports_erfs", decision="D-9999")
    assert libere["diffusion"]["case_la_plus_fine"] == 380
    d.ecrire_libere(libere, tmp_path / "reports" / "a.json")
    assert d.controler(tmp_path, sorties=()) == []


def test_le_controle_trouve_un_tampon_absent_altere_ou_hors_decision(decidee, tmp_path,
                                                                     monkeypatch):
    libere = d.liberer("t", CASES, plancher=50, sortie="rapports_erfs", decision="D-9999")
    altere = {**libere, "cases": [{**libere["cases"][0], "valeur": 999.0},
                                  libere["cases"][1]]}
    (tmp_path / "altere.json").write_text(json.dumps(altere), encoding="utf-8")
    sans = {d.CLE_LIBERE: d.PROVENANCE, "titre": "t", "cases": []}
    (tmp_path / "sans.json").write_text(json.dumps(sans), encoding="utf-8")
    (tmp_path / "copie.md").write_text(f'{{"{d.CLE_LIBERE}": "x"}}', encoding="utf-8")
    fautes = d.controler(tmp_path, sorties=())
    assert any("altere.json" in f and "empreinte" in f for f in fautes)
    assert any("sans.json" in f and "sans tampon" in f for f in fautes)
    assert any("copie.md" in f for f in fautes)
    (tmp_path / "altere.json").unlink()
    (tmp_path / "sans.json").unlink()
    (tmp_path / "copie.md").unlink()
    d.ecrire_libere(libere, tmp_path / "ok.json")
    monkeypatch.setattr(d, "DECISIONS_DE_PUBLICATION", ())   # la décision retirée
    assert any("non inscrite" in f for f in d.controler(tmp_path, sorties=()))


def test_la_population_erfs_ne_s_ecrit_pas_dans_le_depot(tmp_path):
    personnes, menages = pl.DataFrame({"a": [1]}), pl.DataFrame({"b": [2]})
    depot = tmp_path / "depot"
    with pytest.raises(d.DiffusionRefusee, match="rail 1"):
        d.ecrire_population(personnes, menages, depot / "data" / "processed", racine=depot)
    p, _ = d.ecrire_population(personnes, menages, tmp_path / "atelier", racine=depot)
    assert d.provenance(p) == d.PROVENANCE
    # Copiée dans le dépôt quand même, elle est trouvée par sa provenance.
    (depot / "data").mkdir(parents=True)
    (depot / "data" / "population_2024.parquet").write_bytes(p.read_bytes())
    assert any("parquet ERFS" in f for f in d.controler(depot, sorties=()))


def test_une_sortie_qui_lit_hors_du_depot_est_une_faute(tmp_path):
    ailleurs = d.Sortie("x", "essai", lambda: tmp_path / "ailleurs.parquet", "aucune")
    assert any("hors du dépôt" in f
               for f in d.controler(tmp_path / "depot", sorties=(ailleurs,)))


def test_le_depot_tel_qu_il_est_passe_le_controle():
    """La liste des sorties, prouvée sur le dépôt : chaque canal lit sa population dans le
    dépôt, aucun fichier ERFS n'y est, aucun tampon n'y manque."""
    assert d.controler() == []


def test_le_signalement_nomme_les_destinataires_et_la_convention():
    texte = d.signalement(titre="t", date="2027-01-01", lien="https://x", sorties=["site"],
                          plancher=50, citation_modele="Impots")
    assert all(dest in texte for dest in d.DESTINATAIRES)
    assert "38715" in texte and "50 ménages" in texte and "Projet" in texte
