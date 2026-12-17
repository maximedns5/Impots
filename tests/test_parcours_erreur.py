"""La page 8 du parcours (D-375) montre l'erreur mesurée des fichiers commités, sans
script, et n'en tait aucune."""

import html
import json
import re

from impots import parcours
from impots.parcours import erreur

GRILLE = parcours.ROOT / "reports" / "verification" / "grille.json"
REGISTRE = parcours.ROOT / "reports" / "chiffrages_preregistres.md"


def _texte(corps: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", corps)))


def test_la_page_montre_la_grille_et_chaque_ligne_hors_de_sa_tolerance():
    page = erreur.page()
    parcours._check("erreur", page)
    assert page.script == ""
    texte = _texte(page.corps)
    rows = json.loads(GRILLE.read_text(encoding="utf-8"))["lignes"]
    notees = [r for r in rows if r["usage"] == "validation" and r["ecart"] is not None]
    tenues = sum(r["verdict"] == "dans la tolérance" for r in notees)
    assert f"{tenues} sur {len(notees)} lignes tenues" in texte
    # D-371 : 84 sur 113 ; la grille du but 27 et le point de l'Insee (D-553) : 99 sur 100 ;
    # la prime de 2024 notée en calage (D-762) : 98 sur 99.
    assert (tenues, len(notees)) == (98, 99)
    hors = {r["id"] for r in notees if r["verdict"] == "hors de la tolérance"}
    for ident in hors:
        bloc = re.search(rf'<section class="hors-ligne" id="hors-{ident}">(.*?)</section>',
                         page.corps, re.S)
        assert bloc, ident
        assert ("Pas encore expliquée" in bloc[1]) != (ident in erreur.EXPLICATIONS), ident
        assert "Ce qu'elle touche." in bloc[1], ident
    # Une explication sans ligne hors de tolérance serait une explication de trop.
    assert set(erreur.EXPLICATIONS) <= hors


def test_les_juges_sont_ceux_du_registre():
    texte = _texte(erreur.page().corps)
    note = re.search(r"\*\*(\d+) sur (\d+) dans la tolérance déclarée", REGISTRE.read_text(
        encoding="utf-8"))
    assert f"{note[1]} sur {note[2]} cas aveugles" in texte
    for cas in ("plf2027_art_2", "plf2027_art_74_ppa"):
        assert f"{cas} : chiffré" in texte


def test_la_page_ne_parle_pas_la_langue_du_depot():
    """Relecture adverse : ni jargon interne, ni seconde décomposition de la prime ; L0 est
    défini à son premier emploi."""
    texte = _texte(erreur.page().corps)
    for mot in ("VERIFIE_PAR", "But 19", "but 19", "étape « al »"):
        assert mot not in texte, mot
    assert texte.index("qu'elle appelle L0") < texte.index("la loi codée : chaque taux")
    # Le chemin a renuméroté les pages (D-451) : la page du coût est l'étape 5.
    assert "Le détail est sur l'étape 5" in texte
    assert "ne sont donc pas trois épreuves indépendantes" in texte


def test_les_lignes_calees_par_le_non_recours_sont_dites():
    """Seconde relecture adverse : le compte reste préenregistré, la page dit combien des
    lignes tenues sont calées par le non-recours, et ne dit plus la prime calée sur des
    allocataires."""
    page = erreur.page()
    texte = _texte(page.corps)
    # D-685 : 84 sur 113, dont 2, avant la grille du but 27 ; 99 sur 100, dont 5 (D-553) ;
    # 98 sur 99, dont 4, la prime de 2024 notée en calage (D-762).
    assert "98 sur 99 lignes tenues (dont 4 calées par le non-recours" in texte
    for ident in ("rsa_foyers_servis", "ppa_foyers_servis"):
        ligne = re.search(rf'<tr id="stable-{ident}">(.*?)</tr>', page.corps, re.S)[1]
        assert "calée par le non-recours" in ligne, ident
    assert "allocataires de la Drees" not in texte
    assert "allocataires que compte la Drees" not in texte
