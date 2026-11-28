"""Le miroir de paramètres daté (but 30, D-709).

Une mesure de l'année se retire de l'arbre openfisca de cette année en remettant ses
paramètres à une autre valeur sur une plage de dates : « la valeur d'avant la révision du
2022-07-01, jusqu'au 2022-12-31 », « zéro du 2020-08-06 au 2020-12-31 », « la valeur du
2022-11-01 sur toute l'année ». C'est la généralisation de
`juges_passe_b28._miroir_reformed_for` (la bonification de 2018 posée sur 2019, D-535),
qui ne savait poser qu'une valeur fixe sur trois années.

Une `Surcharge` nomme une feuille de l'arbre par son chemin pointé, une plage de dates
(bornes comprises) et la valeur à y poser : une valeur donnée (`valeur`), ou celle que
l'arbre d'origine porte à une date (`valeur_au`) ; sans l'une ni l'autre, la valeur de la
veille du début, « la valeur d'avant ». `systeme` rend un système réformé neuf, la base
intacte (`Reform` copie l'arbre), et refuse :

* un chemin qui n'est pas une feuille, ou une valeur lue à une date où la feuille n'existe
  pas (la valeur `None` d'openfisca) ;
* un miroir inerte : une surcharge dont la valeur posée est celle que l'arbre d'origine
  porte déjà partout sur la plage ;
* une écriture qui déborde : l'arbre réformé est relu au début, à la fin, à chaque date
  de révision de la plage, à la veille du début et au lendemain de la fin.

Un paramètre que le miroir change n'est pas une formule qui le lit : l'ARS de 2020
d'openfisca ne lit pas `ars_maj` (D-709, J1 ; la correction 28 la lit depuis D-715). Ce que
le miroir déplace dans les montants se vérifie sur un cas type
(`scripts/juges_deciles_b30.py`, les témoins).
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from typing import Any

from openfisca_core import periods
from openfisca_core.parameters import Parameter, ParameterNode
from openfisca_core.reforms import Reform


class MiroirError(ValueError):
    """Une surcharge que l'arbre ne permet pas, ou qui ne change rien."""


@dataclass(frozen=True)
class Surcharge:
    """La feuille `chemin`, posée du `debut` à la `fin` (comprises, « AAAA-MM-JJ »)."""

    chemin: str
    debut: str
    fin: str
    valeur: float | None = None
    valeur_au: str | None = None

    def __post_init__(self) -> None:
        if self.valeur is not None and self.valeur_au is not None:
            raise MiroirError(f"{self.chemin} : une valeur, ou une date où la lire, pas les deux")
        if _jour(self.fin) < _jour(self.debut):
            raise MiroirError(f"{self.chemin} : la plage {self.debut} → {self.fin} est vide")

    @property
    def lue_au(self) -> str | None:
        """La date où la valeur posée est lue dans l'arbre d'origine, s'il y en a une."""
        if self.valeur is not None:
            return None
        return self.valeur_au or _decaler(self.debut, -1)


def avant(chemin: str, debut: str, fin: str) -> Surcharge:
    """La valeur de la veille de `debut`, posée jusqu'à `fin` : la révision retirée."""
    return Surcharge(chemin, debut, fin)


def annee_pleine(chemin: str, annee: int, au: str) -> Surcharge:
    """La valeur de l'arbre au `au`, posée sur toute l'année (l'effet consolidé)."""
    return Surcharge(chemin, f"{annee}-01-01", f"{annee}-12-31", valeur_au=au)


def _jour(date: str) -> dt.date:
    return dt.date.fromisoformat(date)


def _decaler(date: str, jours: int) -> str:
    return (_jour(date) + dt.timedelta(days=jours)).isoformat()


def feuille(parametres: ParameterNode, chemin: str) -> Parameter:
    """La feuille au bout du chemin pointé, ou un refus qui nomme ce qui manque."""
    noeud: Any = parametres
    for rang, nom in enumerate(chemin.split(".")):
        enfants = getattr(noeud, "children", None)
        if enfants is None or nom not in enfants:
            raise MiroirError(f"{chemin} : « {nom} » n'est pas dans l'arbre "
                              f"(après {'.'.join(chemin.split('.')[:rang]) or 'la racine'})")
        noeud = enfants[nom]
    if not isinstance(noeud, Parameter):
        raise MiroirError(f"{chemin} : un nœud ou un barème, pas une feuille")
    return noeud


def valeur(parametres: ParameterNode, chemin: str, date: str) -> Any:
    """La valeur de la feuille à la date, `None` là où elle n'existe pas."""
    return feuille(parametres, chemin).get_at_instant(periods.instant(date))


def revisions(parametres: ParameterNode, prefixe: str, date: str) -> list[str]:
    """Les feuilles sous `prefixe` dont une valeur commence exactement à `date`."""
    racine: Any = parametres
    for nom in prefixe.split("."):
        racine = racine.children[nom]
    sortie: list[str] = []

    def descendre(noeud: Any, chemin: str) -> None:
        if isinstance(noeud, Parameter):
            if any(v.instant_str == date for v in noeud.values_list):
                sortie.append(chemin)
            return
        for nom, enfant in getattr(noeud, "children", {}).items():
            descendre(enfant, f"{chemin}.{nom}")

    descendre(racine, prefixe)
    return sorted(sortie)


def _dates_controle(f: Parameter, s: Surcharge) -> list[str]:
    """Le début, la fin et chaque révision de la feuille entre les deux."""
    dedans = {v.instant_str for v in f.values_list if s.debut <= v.instant_str <= s.fin}
    return sorted({s.debut, s.fin, *dedans})


def cibles(parametres: ParameterNode, surcharges: tuple[Surcharge, ...]
           ) -> list[tuple[Surcharge, float]]:
    """Chaque surcharge et la valeur qu'elle pose, lue dans l'arbre d'origine, avec les
    refus de l'en-tête : feuille absente, valeur lue absente, miroir inerte."""
    chemins = [s.chemin for s in surcharges]
    doubles = sorted({c for c in chemins if chemins.count(c) > 1})
    if doubles:
        # Deux plages sur une feuille s'écriraient l'une sur l'autre dans un ordre que
        # personne ne relit : une feuille, une surcharge.
        raise MiroirError(f"une feuille surchargée deux fois : {', '.join(doubles)}")
    sortie = []
    for s in surcharges:
        f = feuille(parametres, s.chemin)
        if s.lue_au is None:
            pose = s.valeur
        else:
            pose = f.get_at_instant(periods.instant(s.lue_au))
            if pose is None:
                raise MiroirError(f"{s.chemin} : aucune valeur au {s.lue_au} dans l'arbre")
        if f.get_at_instant(periods.instant(s.debut)) is None:
            raise MiroirError(f"{s.chemin} : la feuille n'existe pas au {s.debut}")
        if all(f.get_at_instant(periods.instant(d)) == pose for d in _dates_controle(f, s)):
            raise MiroirError(
                f"{s.chemin} : {pose} est déjà la valeur de l'arbre du {s.debut} au "
                f"{s.fin} ; le miroir ne changerait rien")
        sortie.append((s, float(pose)))
    return sortie


def appliquer(parametres: ParameterNode, poses: list[tuple[Surcharge, float]]) -> None:
    """Écrit les valeurs sur l'arbre donné, qui doit être une copie."""
    for s, pose in poses:
        feuille(parametres, s.chemin).update(
            start=periods.instant(s.debut), stop=periods.instant(s.fin), value=pose)


def verifier(origine: ParameterNode, reforme: ParameterNode,
             poses: list[tuple[Surcharge, float]]) -> None:
    """Relit l'arbre réformé : la valeur posée dans la plage, l'origine autour."""
    for s, pose in poses:
        f_o, f_r = feuille(origine, s.chemin), feuille(reforme, s.chemin)
        for d in _dates_controle(f_o, s):
            lu = f_r.get_at_instant(periods.instant(d))
            if lu != pose:
                raise MiroirError(f"{s.chemin} au {d} : {lu} lu, {pose} posé")
        for d in (_decaler(s.debut, -1), _decaler(s.fin, 1)):
            a, b = (f.get_at_instant(periods.instant(d)) for f in (f_o, f_r))
            if a != b:
                raise MiroirError(f"{s.chemin} au {d}, hors de la plage : {b} au lieu de {a}")


def systeme(base: Any, surcharges: tuple[Surcharge, ...] | list[Surcharge],
            nom: str = "Miroir") -> Any:
    """Le système `base` où chaque surcharge est posée ; `base` n'est pas touchée."""
    surcharges = tuple(surcharges)
    if not surcharges:
        raise MiroirError("un miroir sans surcharge")
    poses = cibles(base.parameters, surcharges)

    def apply(self: Any) -> None:
        def modifier(p: ParameterNode) -> ParameterNode:
            appliquer(p, poses)
            return p
        self.modify_parameters(modifier_function=modifier)

    reforme = type(nom, (Reform,), {"apply": apply})(base)
    verifier(base.parameters, reforme.parameters, poses)
    from impots.engine import parametres

    # Son propre cache des arbres par instant, comme la base (D-311).
    parametres.memoriser(reforme)
    return reforme
