"""La population factice du but 31 : deux tables au schéma FPR, sans un octet d'ERFS (D-731).

Le constructeur de la population sur l'ERFS 2022 (but 31, D-730, D-760) s'écrit et se teste
dans des conteneurs qui ne voient jamais la livraison (D-134, D-140). Il lui faut donc une
population **entièrement synthétique** qui ait la forme des deux tables, `fpr_menage_2022`
et `fpr_indiv_2022` : mêmes fichiers, même séparateur, même encodage, un `.dta` au format
111 réduit à son en-tête, et le piège de casse de D-135. Ce module la génère, à partir d'une
graine fixe ; rien n'en est commité, parce que le garde-fou refuse tout fichier au nom ERFS
qui n'est pas une source Python, et que c'est bien ainsi.

RIEN ICI NE VIENT DE L'ERFS. Les lois de génération sont simples (uniformes, log-normales,
tirages de Bernoulli) et leurs paramètres sont des **nombres ronds arbitraires**, choisis
pour donner des ménages plausibles à l'œil, pas pour ressembler à la livraison. Aucun
n'a été calé sur un agrégat ERFS, et aucun ne doit l'être : une factice qui imiterait la
distribution de la vraie table cesserait d'être factice. Les codes de nomenclature
(`sexe`, `typmen`, `acteu`, `lprm`) sont ceux de la factice, à confirmer comme les noms.

LE SCHÉMA EST PROVISOIRE. Le dictionnaire des variables (`scripts/schema_erfs.py`, D-760)
n'est pas encore dans le dépôt. Chaque variable de `SCHEMA` est donc marquée provisoire,
avec le degré de confiance de son nom :

* « attesté » : `wprm` et `wpri`, les seuls noms que le dépôt connaissait déjà ;
* « usuel » : un nom public habituel des fichiers ERFS (`zsali`, `zchoi`, `zrsti`, …),
  dont l'existence au millésime 2022 reste à confirmer ;
* « neutre » : un nom choisi ici, sans prétention, que le dictionnaire remplacera.

`confronter()` lit le dictionnaire écrit par `schema_erfs.py` et liste les écarts : nom
absent, type de famille différente, casse du CSV. Les noms du schéma sont écrits en
minuscules, comme Stata les écrit ; **la casse du CSV n'est pas connue** (443 des 467
variables individu en portent, D-135, sans qu'on sache lesquelles). La factice écrit donc
ses CSV dans une casse arbitraire et déclarée (`casse_factice`), pour que le piège existe
dans les tests, et le constructeur doit résoudre ses colonnes par `colonne()`, jamais par
un nom littéral comparé avec `==`.
"""

from __future__ import annotations

import json
import struct
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import polars as pl

from impots.erfs.config import TABLES

#: Le fichier qui marque une livraison factice, à côté des CSV (D-749).
MARQUEUR = "FACTICE"

#: La graine par défaut. Arbitraire ; même graine, mêmes tables.
GRAINE = 2022

#: Tableaux d'une factice de taille par défaut : quelques centaines de ménages.
N_MENAGES = 300

MENAGE, INDIV = "menage", "indiv"
_TABLE = {MENAGE: TABLES[0], INDIV: TABLES[1]}


@dataclass(frozen=True)
class Variable:
    """Une variable de la factice. `nom` est le nom Stata, en minuscules (D-135)."""

    table: str
    nom: str
    type: str          # type Stata déclaré : byte, int, long, double, ou strN
    sens: str
    loi: str
    certitude: str     # attesté, usuel, neutre
    statut: str = "provisoire, nom à confirmer par le dictionnaire"


def _m(nom, type_, sens, loi, certitude="neutre"):
    return Variable(MENAGE, nom, type_, sens, loi, certitude)


def _i(nom, type_, sens, loi, certitude="neutre"):
    return Variable(INDIV, nom, type_, sens, loi, certitude)


#: Les catégories de revenus individuels : (nom individu, nom ménage, sens).
REVENUS = (
    ("zsali", "zsalm", "salaires et traitements déclarés"),
    ("zchoi", "zchom", "allocations chômage déclarées"),
    ("zrsti", "zrstm", "retraites et pensions déclarées"),
    ("zalri", "zalrm", "pensions alimentaires reçues"),
    ("zragi", "zragm", "revenus agricoles (indépendants)"),
    ("zrici", "zricm", "bénéfices industriels et commerciaux (indépendants)"),
    ("zrnci", "zrncm", "bénéfices non commerciaux (indépendants)"),
    ("zfoni", "zfonm", "revenus fonciers déclarés"),
    ("rcapi", "rcapm", "revenus de capitaux mobiliers déclarés"),
)
_CERTITUDE_REVENU = {"rcapi": "neutre", "rcapm": "neutre"}

#: Les prestations, au niveau du ménage. Montants forfaitaires arbitraires (voir `_prestations`).
PRESTATIONS = (
    ("prest_fam", "prestations familiales, hors ASF"),
    ("prest_asf", "allocation de soutien familial (ASF)"),
    ("prest_log", "aides au logement"),
    ("minima_aspa", "allocation de solidarité aux personnes âgées (Aspa)"),
    ("minima_autres", "autres minima sociaux (RSA, AAH, etc.)"),
    ("ppa", "prime d'activité"),
)

SCHEMA: tuple[Variable, ...] = (
    _m("ident", "long", "identifiant du ménage", "séquentiel, 22 000 001 et suivants"),
    _m("wprm", "double", "pondération du ménage", "uniforme sur [400, 1 600]", "attesté"),
    _m("typmen", "byte", "type de ménage : 1 seul, 2 monoparental, 3 couple sans enfant, "
       "4 couple avec enfant(s), 5 autre", "catégorielle, parts rondes arbitraires"),
    *(_m(m, "double", f"{sens}, somme du ménage", "somme des individus",
         _CERTITUDE_REVENU.get(m, "usuel")) for _, m, sens in REVENUS),
    *(_m(nom, "double", sens, "forfait arbitraire sous une règle simple")
      for nom, sens in PRESTATIONS),
    _m("revdisp", "double", "revenu disponible du ménage",
       "revenus × (1 − 0,17) + prestations ; 0,17 arbitraire"),
    _i("ident", "long", "identifiant du ménage (lien individu-ménage)", "celui du ménage"),
    _i("noi", "byte", "numéro d'individu dans le ménage", "1, 2, … ; 1 = référence",
       "usuel"),
    _i("noindiv", "double", "identifiant de l'individu", "ident × 100 + noi", "usuel"),
    _i("wpri", "double", "pondération de l'individu", "celle de son ménage", "attesté"),
    _i("age", "byte", "âge en années révolues", "uniforme par rôle dans le ménage"),
    _i("sexe", "byte", "sexe : 1 homme, 2 femme", "équiprobable", "usuel"),
    _i("lprm", "byte", "lien à la personne de référence : 1 référence, 2 conjoint, "
       "3 enfant, 6 autre", "selon le type de ménage", "usuel"),
    _i("couple", "byte", "vit en couple : 1 oui, 2 non", "selon le type de ménage"),
    _i("acteu", "byte", "statut d'activité : 1 occupé, 2 chômeur, 3 inactif",
       "Bernoulli par âge", "usuel"),
    *(_i(i, "double", sens, "log-normale, paramètres ronds arbitraires",
         _CERTITUDE_REVENU.get(i, "usuel")) for i, _, sens in REVENUS),
)

#: Le taux de prélèvement du revenu disponible de la factice. Arbitraire.
TAUX_PRELEVEMENTS = 0.17

#: Les ménages de bord, toujours présents, en tête de la table ménages, dans cet ordre.
CAS_DE_BORD = (
    "seul", "couple_sans_enfant", "monoparental", "autre", "independant", "capital",
    "aspa", "asf", "deficitaire", "pluriactif",
)


def variables(table: str) -> tuple[Variable, ...]:
    return tuple(v for v in SCHEMA if v.table == table)


def casse_factice(nom: str) -> str:
    """La casse des CSV de la factice : arbitraire et déclarée, pour que le piège existe.

    Les poids gardent la minuscule, tout le reste passe en majuscules. Rien ne dit que la
    vraie livraison fait ainsi ; le dictionnaire du propriétaire donnera sa casse.
    """
    return nom if nom in ("wprm", "wpri") else nom.upper()


def colonne(entete: list[str] | tuple[str, ...], nom: str) -> str:
    """Le nom CSV d'une variable, retrouvé à la casse près. Lève s'il manque ou s'il hésite.

    C'est par ici que le constructeur lit ses colonnes : un `==` sur un nom littéral
    sélectionnerait le vide sans lever (D-135).
    """
    trouves = [h for h in entete if h.lower() == nom.lower()]
    if len(trouves) != 1:
        raise KeyError(f"« {nom} » : {len(trouves)} colonne(s) à la casse près, 1 attendue")
    return trouves[0]


# ------------------------------------------------------------------------- la génération


@dataclass(frozen=True)
class Factice:
    menages: pl.DataFrame
    individus: pl.DataFrame
    cas_de_bord: dict[str, int]      # nom du cas → ident du ménage
    graine: int


def _personne(age, sexe, lprm, couple, acteu, **revenus):
    p = {"age": age, "sexe": sexe, "lprm": lprm, "couple": couple, "acteu": acteu}
    for i, _, _ in REVENUS:
        p[i] = float(revenus.get(i, 0))
    return p


def _lognormale(rng, mediane, sigma):
    return float(round(mediane * np.exp(sigma * rng.standard_normal())))


def _adulte(rng, age, sexe, lprm, couple):
    """Un adulte tiré : statut par âge, puis revenus. Paramètres ronds et arbitraires."""
    u = rng.random()
    seuils = (0.72, 0.79) if age < 62 else (0.05, 0.05)
    acteu = 1 if u < seuils[0] else (2 if u < seuils[1] else 3)
    rev: dict[str, float] = {}
    if acteu == 1:
        if rng.random() < 0.11:
            cat = rng.choice(["zragi", "zrici", "zrnci"], p=[0.1, 0.5, 0.4])
            rev[str(cat)] = _lognormale(rng, 25_000, 0.9)
        else:
            rev["zsali"] = _lognormale(rng, 24_000, 0.5)
    elif acteu == 2:
        rev["zchoi"] = _lognormale(rng, 9_000, 0.5)
    if age >= 62 and acteu == 3:
        rev["zrsti"] = _lognormale(rng, 18_000, 0.45)
    if rng.random() < 0.07:
        rev["zfoni"] = _lognormale(rng, 6_000, 1.0)
    if rng.random() < 0.15:
        rev["rcapi"] = _lognormale(rng, 800, 1.3)
    return _personne(age, sexe, lprm, couple, acteu, **rev)


def _enfant(rng, age):
    return _personne(age, int(rng.integers(1, 3)), 3, 2, 3)


def _enfants(rng, age_parent, n):
    plafond = max(0, min(24, age_parent - 18))
    return [_enfant(rng, int(rng.integers(0, plafond + 1))) for _ in range(n)]


def _menage_tire(rng):
    typmen = int(rng.choice([1, 2, 3, 4, 5], p=[0.37, 0.09, 0.26, 0.24, 0.04]))
    if typmen == 1:
        return typmen, [_adulte(rng, int(rng.integers(18, 96)), int(rng.integers(1, 3)), 1, 2)]
    if typmen == 2:
        a = int(rng.integers(20, 61))
        parent = _adulte(rng, a, int(rng.choice([1, 2], p=[0.15, 0.85])), 1, 2)
        if rng.random() < 0.4:
            parent["zalri"] = _lognormale(rng, 2_500, 0.5)
        return typmen, [parent, *_enfants(rng, a, int(rng.integers(1, 4)))]
    if typmen in (3, 4):
        a = int(rng.integers(20, 91) if typmen == 3 else rng.integers(22, 61))
        b = max(18, a + int(rng.integers(-5, 6)))
        s = int(rng.integers(1, 3))
        couple = [_adulte(rng, a, s, 1, 1), _adulte(rng, b, 3 - s, 2, 1)]
        if typmen == 3:
            return typmen, couple
        n = int(rng.choice([1, 2, 3, 4], p=[0.4, 0.4, 0.15, 0.05]))
        return typmen, couple + _enfants(rng, min(a, b), n)
    n = int(rng.integers(2, 4))
    return typmen, [_adulte(rng, int(rng.integers(18, 91)), int(rng.integers(1, 3)),
                            1 if k == 0 else 6, 2) for k in range(n)]


def _cas(nom):
    """Les ménages de bord, écrits à la main, sans tirage. Montants ronds arbitraires."""
    p = _personne
    if nom == "seul":
        return 1, [p(45, 1, 1, 2, 1, zsali=21_000)]
    if nom == "couple_sans_enfant":
        return 3, [p(58, 1, 1, 1, 1, zsali=32_000), p(56, 2, 2, 1, 1, zsali=27_000)]
    if nom == "monoparental":
        return 2, [p(38, 2, 1, 2, 1, zsali=19_000, zalri=2_400),
                   p(12, 1, 3, 2, 3), p(9, 2, 3, 2, 3)]
    if nom == "autre":
        return 5, [p(27, 1, 1, 2, 1, zsali=23_000), p(29, 2, 6, 2, 2, zchoi=8_000),
                   p(31, 1, 6, 2, 1, zsali=26_000)]
    if nom == "independant":
        return 4, [p(44, 1, 1, 1, 1, zrici=38_000), p(42, 2, 2, 1, 1, zrnci=29_000),
                   p(14, 2, 3, 2, 3), p(11, 1, 3, 2, 3)]
    if nom == "capital":
        return 3, [p(67, 1, 1, 1, 3, zrsti=31_000, rcapi=12_000, zfoni=9_000),
                   p(65, 2, 2, 1, 3, zrsti=22_000, rcapi=4_000)]
    if nom == "aspa":
        return 1, [p(79, 2, 1, 2, 3, zrsti=6_500)]
    if nom == "asf":
        return 2, [p(33, 2, 1, 2, 1, zsali=14_000), p(7, 1, 3, 2, 3), p(4, 2, 3, 2, 3)]
    if nom == "deficitaire":
        # Un commerçant en perte, sa conjointe salariée : une perte se déclare négative.
        return 3, [p(51, 1, 1, 1, 1, zrici=-4_000), p(49, 2, 2, 1, 1, zsali=26_000)]
    if nom == "pluriactif":
        # Un salarié qui déclare aussi un BNC et un petit bénéfice agricole.
        return 1, [p(36, 2, 1, 2, 1, zsali=20_000, zrnci=6_000, zragi=1_500)]
    raise KeyError(nom)


def _prestations(typmen, personnes):
    """Des règles simples et des forfaits ronds arbitraires. Ce n'est pas le droit.

    L'ASF va au ménage monoparental sans pension alimentaire ; l'Aspa à la personne de
    référence de 65 ans ou plus dont le ménage a moins de 12 000 € de retraites, à hauteur
    de l'écart. Le reste suit des seuils ronds.
    """
    enfants = sum(1 for q in personnes if q["lprm"] == 3 and q["age"] < 20)
    total = sum(q[i] for q in personnes for i, _, _ in REVENUS)
    salaires = sum(q["zsali"] for q in personnes)
    retraites = sum(q["zrsti"] for q in personnes)
    alimentaires = sum(q["zalri"] for q in personnes)
    reference = next(q for q in personnes if q["lprm"] == 1)
    adultes = sum(1 for q in personnes if q["age"] >= 18)
    out = dict.fromkeys((nom for nom, _ in PRESTATIONS), 0.0)
    if enfants >= 2:
        out["prest_fam"] = 1_600.0 * (enfants - 1)
    if typmen == 2 and enfants >= 1 and alimentaires == 0:
        out["prest_asf"] = 2_400.0 * enfants
    if reference["age"] >= 65 and retraites < 12_000:
        out["minima_aspa"] = 12_000.0 - retraites
    elif total == 0 and adultes >= 1:
        out["minima_autres"] = 7_000.0
    if total / (1 + 0.5 * (len(personnes) - 1)) < 12_000:
        out["prest_log"] = 2_400.0
    if 8_000 <= salaires <= 22_000:
        out["ppa"] = 1_200.0
    return out


def generer(n_menages: int = N_MENAGES, graine: int = GRAINE) -> Factice:
    """La factice : `n_menages` ménages, dont les cas de bord en tête. Même graine, mêmes tables."""
    if n_menages < len(CAS_DE_BORD):
        raise ValueError(f"{n_menages} ménages : il en faut au moins {len(CAS_DE_BORD)}, "
                         f"un par cas de bord")
    rng = np.random.default_rng(graine)
    menages, individus, cas = [], [], {}
    for k in range(n_menages):
        ident = 22_000_001 + k
        if k < len(CAS_DE_BORD):
            typmen, personnes = _cas(CAS_DE_BORD[k])
            cas[CAS_DE_BORD[k]] = ident
        else:
            typmen, personnes = _menage_tire(rng)
        wprm = float(round(rng.uniform(400, 1_600), 4))
        ligne = {"ident": ident, "wprm": wprm, "typmen": typmen}
        for i, m, _ in REVENUS:
            ligne[m] = float(sum(q[i] for q in personnes))
        ligne |= _prestations(typmen, personnes)
        revenus = sum(ligne[m] for _, m, _ in REVENUS)
        ligne["revdisp"] = float(round(revenus * (1 - TAUX_PRELEVEMENTS))
                                 + sum(ligne[nom] for nom, _ in PRESTATIONS))
        menages.append(ligne)
        for noi, q in enumerate(personnes, start=1):
            individus.append({"ident": ident, "noi": noi, "noindiv": float(ident * 100 + noi),
                              "wpri": wprm, **q})
    m_cols = [v.nom for v in variables(MENAGE)]
    i_cols = [v.nom for v in variables(INDIV)]
    return Factice(pl.DataFrame(menages).select(m_cols),
                   pl.DataFrame(individus).select(i_cols), cas, graine)


# ------------------------------------------------------------------ la livraison sur disque

_CODES = {"byte": 251, "int": 252, "long": 253, "float": 254, "double": 255}
_FORMATS = {"byte": "%8.0g", "int": "%8.0g", "long": "%12.0g", "double": "%10.0g"}


def _pad(text: str, width: int) -> bytes:
    return text.encode("latin-1")[: width - 1].ljust(width, b"\0")


def _code(type_: str) -> int:
    return int(type_[3:]) if type_.startswith("str") else _CODES[type_]


def ecrire_entete_dta(chemin: Path, vars_: tuple[Variable, ...], nobs: int) -> None:
    """Un `.dta` au format 111, petit-boutiste, réduit à l'en-tête : aucune observation écrite.

    `nobs` est le nombre de lignes du CSV d'à côté, pour que les contrôles qui comparent
    les deux encodages (D-135) aient quelque chose à comparer.
    """
    n = len(vars_)
    tete = bytes([111, 2, 1, 0]) + struct.pack("<H", n) + struct.pack("<I", nobs)
    tete += _pad("Population factice, aucune donnée ERFS", 81) + _pad("", 18)
    corps = bytes(_code(v.type) for v in vars_)
    corps += b"".join(_pad(v.nom.lower(), 33) for v in vars_)
    corps += b"\0" * (2 * (n + 1))
    corps += b"".join(_pad(_FORMATS.get(v.type, f"%{v.type[3:]}s"), 49) for v in vars_)
    corps += b"".join(_pad("", 33) for _ in vars_)
    corps += b"".join(_pad(v.sens, 81) for v in vars_)
    chemin.write_bytes(tete + corps)


def _csv(chemin: Path, table: pl.DataFrame, noms: dict[str, str]) -> None:
    texte = table.rename(noms).write_csv(separator=";", float_precision=None)
    chemin.write_bytes(texte.encode("latin-1"))


def dossier_stata(csv_dir: Path) -> Path:
    """Où les scripts du propriétaire cherchent les `.dta` : deux crans au-dessus du CSV."""
    return csv_dir.parent.parent / ("lil-" "1696.dta") / "Stata"


def ecrire_livraison(racine: Path, factice: Factice | None = None,
                     noms_csv: dict[str, dict[str, str]] | None = None) -> Path:
    """Écrit une livraison factice complète sous `racine` ; rend le répertoire des CSV.

    La disposition est celle que lisent `config.erfs_dir()`, `scripts/verify_erfs.py` et
    `scripts/schema_erfs.py` : les deux CSV (`;`, latin-1) dans `racine/csv/Csv`, les
    deux `.dta` réduits à l'en-tête deux crans au-dessus. `IMPOTS_ERFS_DIR` se pointe sur le
    répertoire rendu. `noms_csv` ({table: {nom: nom CSV}}) impose la casse du dictionnaire ;
    à défaut, `casse_factice`.
    """
    factice = factice if factice is not None else generer()
    csv_dir = racine / "csv" / "Csv"
    stata = dossier_stata(csv_dir)
    csv_dir.mkdir(parents=True, exist_ok=True)
    stata.mkdir(parents=True, exist_ok=True)
    for table, df in ((MENAGE, factice.menages), (INDIV, factice.individus)):
        vars_ = variables(table)
        noms = {v.nom: (noms_csv or {}).get(table, {}).get(v.nom, casse_factice(v.nom))
                for v in vars_}
        fichier = _TABLE[table]
        _csv(csv_dir / fichier, df, noms)
        ecrire_entete_dta(stata / fichier.replace(".csv", ".dta"), vars_, df.height)
    # Le marqueur qui dit la livraison factice : seul `essai.completer_pour_essai` le lit, et
    # refuse toute population construite sans lui (D-749).
    (csv_dir / MARQUEUR).write_text("population factice, aucune donnée ERFS\n",
                                    encoding="utf-8")
    return csv_dir


# ------------------------------------------------------------ la confrontation au dictionnaire


def _famille(type_: str) -> str:
    return "texte" if type_.startswith("str") else "nombre"


def confronter(dictionnaire: Path | dict) -> list[dict[str, str]]:
    """Les écarts entre `SCHEMA` et le dictionnaire écrit par `scripts/schema_erfs.py`.

    Un écart par ligne : `absent` (le nom n'est pas dans la table, à la casse près),
    `type` (nombre contre texte ; la largeur d'un nombre ne compte pas), `casse` (le CSV
    écrit le nom autrement que le schéma : ce n'est pas une faute, c'est le nom à lire),
    `non_confirme` (la table manque à la livraison : un dictionnaire partiel, D-761).
    Une liste vide veut dire que tous les noms provisoires sont confirmés.

    Lit aussi le fichier de `scripts/liste_variables_erfs.py`, tiré de la documentation :
    une variable sans type n'a pas d'écart de type, une variable sans nom CSV n'a pas
    d'écart de casse (la documentation ne dit pas la casse du CSV).
    """
    if not isinstance(dictionnaire, dict):
        dictionnaire = json.loads(Path(dictionnaire).read_text(encoding="utf-8"))
    tables = {t["table"]: {v["stata"].lower(): v for v in t["variables"]}
              for t in dictionnaire["tables"]}
    absentes = set(dictionnaire.get("tables_absentes", []))
    ecarts = []
    for v in SCHEMA:
        stem = _TABLE[v.table].removesuffix(".csv")
        connues = tables.get(stem)
        if connues is None and stem in absentes:
            ecarts.append({"table": stem, "nom": v.nom, "ecart": "non_confirme",
                           "detail": "table absente de la livraison"})
            continue
        if connues is None:
            ecarts.append({"table": stem, "nom": v.nom, "ecart": "absent",
                           "detail": "table absente du dictionnaire"})
            continue
        vraie = connues.get(v.nom.lower())
        if vraie is None:
            ecarts.append({"table": stem, "nom": v.nom, "ecart": "absent",
                           "detail": f"{v.sens} ({v.certitude})"})
            continue
        if vraie.get("type") and _famille(vraie["type"]) != _famille(v.type):
            ecarts.append({"table": stem, "nom": v.nom, "ecart": "type",
                           "detail": f"{vraie['type']} au dictionnaire, {v.type} ici"})
        if vraie.get("csv") and vraie["csv"] != v.nom:
            ecarts.append({"table": stem, "nom": v.nom, "ecart": "casse",
                           "detail": f"le CSV écrit « {vraie['csv']} »"})
    return ecarts


def noms_csv(dictionnaire: Path | dict) -> dict[str, dict[str, str]]:
    """{table: {nom du schéma: nom CSV}} pour les variables que le dictionnaire connaît."""
    if not isinstance(dictionnaire, dict):
        dictionnaire = json.loads(Path(dictionnaire).read_text(encoding="utf-8"))
    out: dict[str, dict[str, str]] = {}
    par_stem = {f.removesuffix(".csv"): table for table, f in _TABLE.items()}
    for t in dictionnaire["tables"]:
        table = par_stem.get(t["table"])
        if table is None:
            continue
        connus = {v["stata"].lower(): v["csv"] for v in t["variables"] if v.get("csv")}
        out[table] = {v.nom: connus[v.nom] for v in variables(table) if v.nom in connus}
    return out
