"""Le constructeur ERFS, premier pas, sur la population factice (D-732). Aucune donnée ERFS."""

from __future__ import annotations

import polars as pl
import pytest

from impots.erfs import construire, factice
from impots.erfs.construire import (
    BRANCHEMENTS,
    DECLARES,
    ErfsIncoherente,
    a_brancher,
    verifier_pret,
)
from impots.population.build import SCHEMA

#: Des parts de test du capital entre les cases, pas celles de la DGFiP (D-736).
COMPOSITION = {"f2dc": 0.6, "f2tr": 0.3, "f2ts": 0.1}


@pytest.fixture(scope="module")
def f():
    return factice.generer()


@pytest.fixture(scope="module")
def csv_dir(tmp_path_factory, f):
    return factice.ecrire_livraison(tmp_path_factory.mktemp("livraison"), f)


@pytest.fixture(scope="module")
def pop(csv_dir):
    return construire.construire(csv_dir, composition=COMPOSITION)


def test_le_registre_couvre_exactement_le_contrat():
    assert [b.colonne for b in BRANCHEMENTS] == list(SCHEMA)
    assert {b.etat for b in BRANCHEMENTS} <= {"lue", "construite", "à brancher"}
    assert all(b.raison for b in BRANCHEMENTS if b.etat == "à brancher")


def test_rien_n_est_rempli_par_defaut_et_le_moteur_est_refuse(pop):
    lues = [b.colonne for b in BRANCHEMENTS if b.etat != "à brancher"]
    assert set(lues) <= set(pop.personnes.columns)
    assert not set(a_brancher()) & set(pop.personnes.columns)
    with pytest.raises(ErfsIncoherente, match="à brancher"):
        verifier_pret(pop)


def test_personnes_poids_et_montants_conserves(pop, f):
    assert pop.personnes.height == f.individus.height
    assert pop.personnes["person_id"].n_unique() == pop.personnes.height
    assert pop.personnes["weight"].sum() == pytest.approx(f.individus["wpri"].sum())
    assert pop.personnes["pension_annuelle"].sum() == f.individus["zrsti"].sum()
    for erfs, colonne in DECLARES.items():
        assert pop.personnes[colonne].sum() == f.individus[erfs].sum(), colonne
    declare = pop.personnes["salaire_declare"]
    assert ((pop.personnes["salaire_brut_annuel"] > declare) | (declare == 0)).all()
    assert (pop.personnes.filter(declare == 0)["salaire_brut_annuel"] == 0).all()
    assert (pop.personnes["chomage_annuel"] >= pop.personnes["chomage_declare"]).all()
    assert pop.menages.height == f.menages.height
    assert pop.menages["prest_asf"].sum() == f.menages["prest_asf"].sum()


def test_chaque_unite_a_un_chef_et_les_roles_sont_ceux_du_squelette(pop):
    p = pop.personnes
    assert set(p["role_menage"]) <= {"personne_de_reference", "conjoint", "enfant", "autre"}
    chefs_foyer = p.filter(pl.col("role_foyer") == "declarant_principal").group_by(
        "foyer_id").len()
    assert chefs_foyer.height == p["foyer_id"].n_unique() and (chefs_foyer["len"] == 1).all()
    chefs_famille = p.filter(pl.col("role_famille") == "demandeur").group_by(
        "famille_id").len()
    assert chefs_famille.height == p["famille_id"].n_unique()
    assert (p.filter(pl.col("age") < 15)["statut_activite"] == "student").all()
    assert not p["synthetic"].any()


def _menage(pop, f, cas):
    ident = str(f.cas_de_bord[cas])
    return pop.personnes.filter(pl.col("household_id") == ident)


def test_les_cas_de_bord_se_structurent(pop, f):
    seul = _menage(pop, f, "seul")
    assert seul["foyer_id"].n_unique() == 1 and not seul["parent_isole"].any()
    couple = _menage(pop, f, "couple_sans_enfant")
    assert sorted(couple["role_foyer"]) == ["conjoint", "declarant_principal"]
    assert couple["foyer_id"].n_unique() == 1
    for cas in ("monoparental", "asf"):
        mono = _menage(pop, f, cas)
        assert mono["foyer_id"].n_unique() == 1 and mono["parent_isole"].all(), cas
        assert (mono.filter(pl.col("age") < 18)["role_famille"] == "enfant").all()
    autre = _menage(pop, f, "autre")
    assert autre["foyer_id"].n_unique() == 3 and autre["famille_id"].n_unique() == 3
    assert autre["colocation"].all() and not autre["aide_logement_heberge"].any()
    indep = _menage(pop, f, "independant")
    assert not indep["is_salarie"].any()
    assert indep["bic_declare"].sum() > 0 and indep["bnc_declare"].sum() > 0
    assert _menage(pop, f, "capital")["revenu_capitaux_declare"].sum() > 0
    aspa = _menage(pop, f, "aspa")
    assert aspa["pension_annuelle"].sum() > 0 and aspa["age"][0] >= 65
    observe = pop.menages.filter(pl.col("household_id") == str(f.cas_de_bord["aspa"]))
    assert observe["minima_aspa"][0] > 0


def test_la_casse_du_csv_ne_change_rien(tmp_path, f, pop):
    noms = {t: {v.nom: v.nom.capitalize() for v in factice.variables(t)}
            for t in (factice.MENAGE, factice.INDIV)}
    autre = construire.construire(factice.ecrire_livraison(tmp_path, f, noms),
                                   composition=COMPOSITION)
    assert autre.personnes.equals(pop.personnes) and autre.menages.equals(pop.menages)


def _ecrire(tmp_path, menages, individus):
    return factice.ecrire_livraison(
        tmp_path, factice.Factice(menages, individus, {}, 0))


def test_un_menage_a_deux_references_refuse(tmp_path, f):
    conjoint = f.individus.filter(pl.col("lprm") == 2)["noindiv"][0]
    individus = f.individus.with_columns(
        pl.when(pl.col("noindiv") == conjoint).then(1)
        .otherwise(pl.col("lprm")).alias("lprm"))
    with pytest.raises(ErfsIncoherente, match="personne de référence"):
        construire.lire(_ecrire(tmp_path, f.menages, individus))


def test_un_individu_sans_menage_refuse(tmp_path, f):
    with pytest.raises(ErfsIncoherente, match="absents"):
        construire.lire(_ecrire(tmp_path, f.menages.slice(1), f.individus))


def test_un_montant_vide_est_lu_zero_et_compte(tmp_path, f):
    csv_dir = factice.ecrire_livraison(tmp_path, f)
    chemin = csv_dir / "fpr_indiv_2022.csv"
    lignes = chemin.read_text(encoding="latin-1").splitlines()
    entete = lignes[0].split(";")
    k = entete.index(factice.colonne(entete, "zsali"))
    champs = lignes[1].split(";")
    champs[k] = ""
    lignes[1] = ";".join(champs)
    chemin.write_text("\n".join(lignes) + "\n", encoding="latin-1")
    _, individus, vides = construire.lire(csv_dir)
    assert vides == 1 and individus["zsali"][0] == 0
