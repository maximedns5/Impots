"""La diffusion de ce qui dérive de l'ERFS : trois rails et un contrôle (D-755).

Le volet 4 du but 31 (`erfs-secret`) : « chaque sortie qui quitte la machine du
propriétaire (rapports, cellules du jumeau, pages du site, réponses de l'API) passe par
`disclosure.py`, et un contrôle le prouve sur la liste des sorties, avant la première
publication ». La convention n° 38715 impose une obligation de résultat, sans seuil chiffré
(D-140) ; tant que le propriétaire n'a pas décidé ce qu'on publie, **rien de public ne
dérive de l'ERFS** (D-760). Ce module fait de cette posture une mécanique.

**Rail 1, la population ERFS ne vit jamais dans l'arbre du dépôt.** `ecrire_population`
refuse tout répertoire du dépôt et inscrit la provenance dans les métadonnées du parquet.
Or tous les canaux qui publient lisent leur population à un chemin fixe du dépôt,
`data/processed/population_<millésime>.parquet` (`SORTIES`). Ils ne peuvent donc pas
lire l'ERFS par mégarde, et un fichier ERFS copié dans le dépôt serait trouvé par sa
provenance (`controler`).

**Rail 2, une seule porte pour un agrégat.** `liberer` vérifie le tableau entier contre
le plancher de `disclosure.check`, en effectifs non pondérés. Il exige une décision de
publication du propriétaire, inscrite dans `DECISIONS_DE_PUBLICATION`, vide aujourd'hui :
tout est refusé. Ce qui passe sort tamponné : provenance, convention, plancher, case la plus
fine, décision, sortie, citation, et une empreinte du contenu. `ecrire_libere` écrit ce
tampon avec le tableau.

**Rail 3, le contrôle de la liste.** `controler` vérifie que chaque canal de `SORTIES` lit
bien sa population dans le dépôt, qu'aucun parquet du dépôt ne porte la provenance ERFS, et
que tout fichier du dépôt marqué ERFS porte un tampon valide : la décision inscrite, chaque
case au-dessus du plancher, l'empreinte recalculée. Il rend la liste des fautes ; vide, la
liste des sorties est prouvée. `scripts/controle_diffusion_erfs.py` le lance.

CE QUE LES RAILS NE FONT PAS. Ils ne voient pas un nombre recopié à la main hors du
mécanisme, ni une sortie qui ne serait sur aucune liste : la règle reste que tout ce qui
dérive de l'ERFS passe par `liberer`, et le contrôle ne prouve que ce qu'il connaît. Une
sortie neuve s'ajoute à `SORTIES` avant de servir.

LA CITATION ET LE SIGNALEMENT (`CITATION`, `signalement`) sont des projets. Leur forme
exacte se confronte à la convention et à la fiche de la livraison, que seul le propriétaire
détient. Toute publication est signalée à l'ADISP, au Comité du secret statistique et à
la DGFiP, avec la citation du modèle (`docs/BUT.md`, but 31).
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from impots.erfs import disclosure

ROOT = Path(__file__).resolve().parents[3]

#: La provenance que porte tout ce qui dérive de l'ERFS : métadonnée d'un parquet, clé
#: d'un fichier libéré.
PROVENANCE = "erfs_fpr_2022"
CLE_PARQUET = "impots.provenance"
CLE_LIBERE = "provenance_erfs"

#: Les décisions du propriétaire qui autorisent une publication, par numéro de D-entrée.
#: VIDE : D-760 tient, rien de public ne dérive de l'ERFS. Le propriétaire y inscrit une
#: décision, dans le commit qui la consigne ; aucun autre code ne l'écrit.
DECISIONS_DE_PUBLICATION: tuple[str, ...] = ()

#: Projet de citation, à confronter à la convention n° 38715 et à la fiche de la livraison.
CITATION = ("Insee, DGFiP, Cnaf, Cnav et CCMSA, enquête Revenus fiscaux et sociaux (ERFS) "
            "2022, version FPR [producteurs] ; ADISP [diffuseur], livraison lil-1696. "
            "Projet de citation, à vérifier contre la convention et la fiche de la "
            "livraison.")

#: Les destinataires du signalement d'une publication (`docs/BUT.md`, but 31).
DESTINATAIRES = ("ADISP (Progedo)", "Comité du secret statistique",
                 "DGFiP, bureau des études statistiques")


class DiffusionRefusee(RuntimeError):
    """Une sortie dérivée de l'ERFS allait quitter la machine sans ses garanties."""


# --------------------------------------------------------------------- les sorties


@dataclass(frozen=True)
class Sortie:
    """Un canal par lequel un nombre quitte la machine du propriétaire."""

    nom: str
    quoi: str
    population: Callable[[], Path] | None
    """Le chemin de la population que le canal lit, ou None s'il n'en lit pas."""
    garde: str


def _service() -> Path:
    from impots import service
    from impots.population.build import PROCESSED

    return PROCESSED / f"population_{service.POPULATION_VINTAGE}.parquet"


def _site() -> Path:
    from impots.site_population import agregats

    return agregats.POPULATION


def _cas_types() -> Path:
    from impots import cas_types

    return cas_types.POPULATION


def _verification() -> Path:
    from impots import verification

    return verification.POPULATION


def _chiffrages() -> Path:
    from impots.population.build import PROCESSED

    return PROCESSED / "population_<millésime>.parquet"


def _jumeau() -> Path:
    import importlib.util

    chemin = ROOT / "scripts" / "jumeau_cellules.py"
    spec = importlib.util.spec_from_file_location("_jumeau_cellules_controle", chemin)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.POPULATION


SORTIES: tuple[Sortie, ...] = (
    Sortie("api", "réponses de l'API, simulations sur la population", _service,
           "rail 1 : la population de l'API est un fichier du dépôt"),
    Sortie("site", "pages du site, agrégats de la population (`site_population`)", _site,
           "rail 1"),
    Sortie("jumeau", "cellules du jumeau (`scripts/jumeau_cellules.py`)", _jumeau,
           "rail 1"),
    Sortie("cas_types", "cas types publiés", _cas_types, "rail 1"),
    Sortie("verification", "rapports de vérification", _verification, "rail 1"),
    Sortie("chiffrages", "chiffrages et études (`impots` en ligne de commande)",
           _chiffrages, "rail 1 : le millésime est un identifiant, jamais un chemin"),
    Sortie("rapports_erfs", "rapports qui dérivent de l'ERFS, dans `reports/`", None,
           "rail 2 : `liberer` puis `ecrire_libere` ; rail 3 : le tampon contrôlé"),
)


# --------------------------------------------------------------------- rail 1


def _dans_le_depot(chemin: Path, racine: Path = ROOT) -> bool:
    return chemin.resolve().is_relative_to(racine.resolve())


def ecrire_population(personnes, menages, dossier: Path, *, racine: Path = ROOT
                      ) -> tuple[Path, Path]:
    """Écrit la population ERFS (personnes, ménages) hors du dépôt, provenance inscrite."""
    if _dans_le_depot(dossier, racine):
        raise DiffusionRefusee(
            f"{dossier} est dans le dépôt : la population ERFS n'y est jamais écrite. Tous "
            f"les canaux qui publient lisent leur population dans le dépôt ; un fichier "
            f"ERFS y serait lu et publié sans garde (rail 1, D-755).")
    dossier.mkdir(parents=True, exist_ok=True)
    meta = {CLE_PARQUET: PROVENANCE}
    p, m = dossier / "personnes.parquet", dossier / "menages.parquet"
    personnes.write_parquet(p, metadata=meta)
    menages.write_parquet(m, metadata=meta)
    return p, m


def provenance(chemin: Path) -> str | None:
    import polars as pl

    try:
        return pl.read_parquet_metadata(chemin).get(CLE_PARQUET)
    except Exception as exc:
        raise DiffusionRefusee(f"{chemin} : métadonnées illisibles ({exc})") from exc


# --------------------------------------------------------------------- rail 2


@dataclass(frozen=True)
class Case:
    """Un nombre publié, et l'effectif non pondéré qui le porte."""

    libelle: str
    valeur: float
    effectif_non_pondere: int


def _empreinte(contenu: dict) -> str:
    texte = json.dumps(contenu, ensure_ascii=False, sort_keys=True, default=float)
    return hashlib.sha256(texte.encode("utf-8")).hexdigest()


def liberer(titre: str, cases: list[Case], *, plancher: int, sortie: str, decision: str
            ) -> dict:
    """Le tableau, tamponné, s'il peut quitter la machine ; un refus sinon."""
    if not re.fullmatch(r"D-\d+", decision):
        raise DiffusionRefusee(f"« {decision} » n'est pas une D-entrée")
    if decision not in DECISIONS_DE_PUBLICATION:
        raise DiffusionRefusee(
            f"aucune publication n'est décidée sous {decision} : D-760 tient, rien de "
            f"public ne dérive de l'ERFS. Le propriétaire inscrit sa décision dans "
            f"`DECISIONS_DE_PUBLICATION`, dans le commit qui la consigne.")
    noms = {s.nom for s in SORTIES}
    if sortie not in noms:
        raise DiffusionRefusee(f"sortie « {sortie} » inconnue de `SORTIES` ({sorted(noms)}) "
                               f": une sortie s'inscrit avant de servir")
    disclosure.check([disclosure.Cell(c.libelle, c.effectif_non_pondere) for c in cases],
                     floor=plancher)
    contenu = {"titre": titre,
               "cases": [{"libelle": c.libelle, "valeur": c.valeur,
                          "effectif_non_pondere": c.effectif_non_pondere} for c in cases]}
    return {
        CLE_LIBERE: PROVENANCE,
        **contenu,
        "diffusion": {
            "convention": disclosure.CONVENTION,
            "plancher": plancher,
            "case_la_plus_fine": disclosure.minimum(
                [disclosure.Cell(c.libelle, c.effectif_non_pondere) for c in cases]),
            "decision": decision,
            "sortie": sortie,
            "citation": CITATION,
            "empreinte": _empreinte(contenu),
        },
    }


def ecrire_libere(libere: dict, chemin: Path) -> Path:
    """Écrit un tableau que `liberer` a tamponné, et lui seul."""
    fautes = _fautes_du_tampon(libere)
    if fautes:
        raise DiffusionRefusee(f"{chemin.name} : {fautes}")
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(json.dumps(libere, ensure_ascii=False, indent=1, default=float) + "\n",
                      encoding="utf-8")
    return chemin


# --------------------------------------------------------------------- rail 3


def _fautes_du_tampon(contenu: dict) -> list[str]:
    tampon = contenu.get("diffusion")
    if not isinstance(tampon, dict):
        return ["marqué ERFS sans tampon de diffusion"]
    fautes = []
    if tampon.get("decision") not in DECISIONS_DE_PUBLICATION:
        fautes.append(f"décision {tampon.get('decision')!r} non inscrite")
    plancher = tampon.get("plancher")
    if not isinstance(plancher, int) or plancher < 1:
        fautes.append(f"plancher {plancher!r}")
    cases = contenu.get("cases", [])
    if not cases:
        fautes.append("aucune case")
    elif isinstance(plancher, int) and any(
            c.get("effectif_non_pondere", 0) < plancher for c in cases):
        fautes.append("une case sous le plancher")
    attendu = _empreinte({"titre": contenu.get("titre"), "cases": cases})
    if tampon.get("empreinte") != attendu:
        fautes.append("empreinte fausse : le contenu a changé après le tampon")
    return fautes


#: Les fichiers où un nombre publié peut se trouver.
_TEXTES = {".json", ".md", ".html", ".csv", ".yaml", ".yml", ".txt"}


def controler(racine: Path = ROOT, *, sorties: tuple[Sortie, ...] = SORTIES) -> list[str]:
    """Les fautes de diffusion du dépôt `racine` ; une liste vide prouve la liste."""
    fautes: list[str] = []
    for s in sorties:
        if s.population is None:
            continue
        chemin = s.population()
        if not _dans_le_depot(chemin, racine):
            fautes.append(f"sortie {s.nom} : sa population, {chemin}, est hors du dépôt, "
                          f"là où le rail 1 ne la garde pas")
    for chemin in sorted(racine.rglob("*")):
        if ".git" in chemin.parts or ".venv" in chemin.parts or not chemin.is_file():
            continue
        if chemin.suffix == ".parquet":
            try:
                origine = provenance(chemin)
            except DiffusionRefusee as refus:
                fautes.append(str(refus))
                continue
            if origine == PROVENANCE:
                fautes.append(f"{chemin.relative_to(racine)} : un parquet ERFS dans le dépôt")
        elif chemin.suffix in _TEXTES and chemin.stat().st_size < 20_000_000:
            texte = chemin.read_text(encoding="utf-8", errors="replace")
            if CLE_LIBERE not in texte:
                continue
            try:
                contenu = json.loads(texte)
            except json.JSONDecodeError:
                contenu = None
            if not isinstance(contenu, dict) or contenu.get(CLE_LIBERE) != PROVENANCE:
                if chemin.suffix == ".json" or f'"{CLE_LIBERE}"' in texte:
                    fautes.append(f"{chemin.relative_to(racine)} : marqué ERFS hors d'un "
                                  f"tableau libéré")
                continue
            fautes += [f"{chemin.relative_to(racine)} : {f}"
                       for f in _fautes_du_tampon(contenu)]
    return fautes


def signalement(*, titre: str, date: str, lien: str, sorties: list[str], plancher: int,
                citation_modele: str) -> str:
    """Le projet de lettre qui signale une publication. Sa forme se confronte à la
    convention ; ses destinataires sont ceux du but 31."""
    return (
        f"Objet : signalement d'une publication fondée sur l'ERFS 2022 (FPR)\n\n"
        f"Destinataires : {', '.join(DESTINATAIRES)}.\n\n"
        f"Au titre de l'engagement de confidentialité ({disclosure.CONVENTION}), nous "
        f"signalons la publication suivante : « {titre} », le {date}, à l'adresse {lien}.\n\n"
        f"Les sorties concernées : {', '.join(sorties)}. Chaque tableau publié a été vérifié "
        f"avant diffusion : aucune case ne repose sur moins de {plancher} ménages non "
        f"pondérés, et un tableau dont une case est sous ce plancher est retiré en entier, "
        f"pour qu'aucune valeur ne se retrouve par soustraction. Aucune donnée individuelle "
        f"n'a quitté le poste de travail.\n\n"
        f"Source : {CITATION}\n"
        f"Modèle : {citation_modele}\n\n"
        f"Projet de lettre, à confronter à la convention avant envoi."
    )
