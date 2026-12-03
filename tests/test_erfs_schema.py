"""Le dictionnaire FPR lu dans un en-tête au format 111 fabriqué ici, sans données (D-760)."""

from __future__ import annotations

import struct

import pytest

from impots.erfs.schema import dictionary


def _pad(text: str, width: int) -> bytes:
    return text.encode("latin-1").ljust(width, b"\0")


def _dta(path, variables):
    """Un `.dta` 111 petit-boutiste, zéro observation : l'en-tête seul."""
    n = len(variables)
    head = bytes([111, 2, 1, 0]) + struct.pack("<H", n) + struct.pack("<I", 0)
    head += _pad("", 81) + _pad("", 18)
    body = bytes(code for _, code, _, _ in variables)
    body += b"".join(_pad(name, 33) for name, _, _, _ in variables)
    body += b"\0" * (2 * (n + 1))
    body += b"".join(_pad(fmt, 49) for _, _, fmt, _ in variables)
    body += b"".join(_pad("", 33) for _ in variables)
    body += b"".join(_pad(label, 81) for _, _, _, label in variables)
    path.write_bytes(head + body)


def test_le_dictionnaire_apparie_le_csv_et_l_en_tete_stata(tmp_path):
    _dta(tmp_path / "t.dta", [("ident", 253, "%12.0g", "Identifiant du ménage"),
                              ("wprm", 255, "%10.0g", "Pondération ménage"),
                              ("typmen", 7, "%7s", "Type de ménage")])
    (tmp_path / "t.csv").write_text("IDENT;wprm;TypMen\n", encoding="latin-1")
    d = dictionary(tmp_path / "t.csv", tmp_path / "t.dta")
    assert d["observations"] == 0
    assert [(v["csv"], v["stata"], v["type"]) for v in d["variables"]] == [
        ("IDENT", "ident", "long"), ("wprm", "wprm", "double"), ("TypMen", "typmen", "str7")]
    assert d["variables"][1]["label"] == "Pondération ménage"
    assert d["variables"][0]["format"] == "%12.0g"


def test_un_nom_qui_differe_autrement_que_par_la_casse_refuse(tmp_path):
    _dta(tmp_path / "t.dta", [("ident", 253, "%12.0g", "")])
    (tmp_path / "t.csv").write_text("IDENTIFIANT\n", encoding="latin-1")
    with pytest.raises(ValueError, match="face à"):
        dictionary(tmp_path / "t.csv", tmp_path / "t.dta")
