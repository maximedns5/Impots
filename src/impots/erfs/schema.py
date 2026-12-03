"""Le dictionnaire des tables FPR, lu dans l'en-tête des fichiers, sans aucune valeur (D-760).

Les noms des variables, leur type et leur libellé sont de la métadonnée, publiée par l'Insee
avec la documentation du millésime : ils peuvent entrer dans git, et le constructeur de la
population (but 31) comme la population factice des tests se bâtissent dessus. **Rien ici
ne lit une observation** : l'en-tête d'un `.dta` au format 111 s'arrête avant la première
ligne, et du CSV on ne lit que la première ligne, celle des noms.

LE FORMAT 111, à la main, comme `scripts/verify_erfs.py` (D-135), pour ne pas ajouter de
lecteur Stata compilé : 109 octets d'en-tête (`nvar` aux octets 4-5, `nobs` aux octets
6-9), puis `typlist` (un octet par variable), `varlist` (33 octets), `srtlist` (2 octets
par variable, plus 2), `fmtlist` (49 octets), `lbllist` (33 octets), et les libellés des
variables (81 octets chacun).

LE PIÈGE DE CASSE (D-135) : Stata met les noms en minuscules, le CSV les garde. Le
dictionnaire porte les deux noms côte à côte, et vérifie qu'ils ne diffèrent que par la
casse : le constructeur lit le CSV par son nom à lui.
"""

from __future__ import annotations

import csv
import struct
from dataclasses import asdict, dataclass
from pathlib import Path

HEADER = 109
_TYPES = {251: "byte", 252: "int", 253: "long", 254: "float", 255: "double"}


@dataclass(frozen=True)
class Variable:
    csv: str
    stata: str
    type: str
    format: str
    label: str


def _field(raw: bytes, start: int, width: int) -> str:
    return raw[start:start + width].split(b"\0")[0].decode("latin-1")


def stata_dictionary(path: Path) -> tuple[int, list[dict[str, str]]]:
    """(nobs, [{stata, type, format, label}]) depuis l'en-tête d'un `.dta` au format 111."""
    with path.open("rb") as handle:
        head = handle.read(HEADER)
        if len(head) < HEADER or head[0] != 111:
            raise ValueError(f"{path.name} : format {head[:1]!r}, 111 attendu")
        endian = ">" if head[1] == 1 else "<"
        nvar = struct.unpack(endian + "H", head[4:6])[0]
        nobs = struct.unpack(endian + "I", head[6:10])[0]
        raw = handle.read(nvar * (1 + 33 + 49 + 33 + 81) + 2 * (nvar + 1))
    types = raw[:nvar]
    names = nvar
    sorts = names + 33 * nvar
    formats = sorts + 2 * (nvar + 1)
    lbls = formats + 49 * nvar
    labels = lbls + 33 * nvar
    out = []
    for i in range(nvar):
        code = types[i]
        out.append({
            "stata": _field(raw, names + 33 * i, 33),
            "type": _TYPES.get(code, f"str{code}" if 1 <= code <= 244 else f"?{code}"),
            "format": _field(raw, formats + 49 * i, 49),
            "label": _field(raw, labels + 81 * i, 81),
        })
    return nobs, out


def csv_names(path: Path, sep: str = ";", encoding: str = "latin-1") -> list[str]:
    """La première ligne du CSV, et rien d'autre."""
    with path.open(encoding=encoding, newline="") as handle:
        return next(csv.reader(handle, delimiter=sep))


def dictionary(csv_path: Path, dta_path: Path) -> dict:
    """Le dictionnaire d'une table : les noms du CSV appariés à l'en-tête du `.dta`."""
    names = csv_names(csv_path)
    nobs, stata = stata_dictionary(dta_path)
    if len(names) != len(stata):
        raise ValueError(f"{csv_path.name} : {len(names)} colonnes, le .dta en a {len(stata)}")
    variables = []
    for name, var in zip(names, stata, strict=True):
        if name.lower() != var["stata"].lower():
            raise ValueError(f"{csv_path.name} : « {name} » face à « {var['stata']} »")
        variables.append(asdict(Variable(csv=name, **var)))
    return {"table": csv_path.stem, "observations": nobs, "variables": variables}
