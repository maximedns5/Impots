"""Les données de ménages imputées pour les mesures des programmes (but 21, étape 4).

Chaque total imputé est celui de sa source par construction : ces tests tiennent que la
source est lue comme la `Figure` la dit, que la calibration refait son total, que les
règles de répartition (qui en a) sont celles que le module déclare, et que la passe les
porte jusqu'à openfisca. Aucun ne dit que les totaux sont justes : ils sont dépensés.
"""

from __future__ import annotations

import numpy as np
import polars as pl
import pytest

from impots.engine.system import baseline
from impots.population import imputations as imp
from impots.population import margins, menages, runner

DECLARATIONS_PRESENT = (menages.RAW / menages.DECLARATIONS_FILE).exists()
needs_boxes = pytest.mark.skipif(not DECLARATIONS_PRESENT,
                                 reason="cases 2042 absentes de data/raw")


@pytest.fixture(scope="module")
def population() -> pl.DataFrame:
    from impots.population.cli import PROCESSED

    frame = pl.read_parquet(PROCESSED / "population_2024.parquet")
    return runner.subsample(frame, 3_000).sort("person_id")


@pytest.fixture(scope="module")
def imputed(population):
    return menages.impute(population)


def _poids(frame: pl.DataFrame) -> np.ndarray:
    return frame.select(pl.col("weight").mean().over("household_id")).to_series().to_numpy()


# --- les sources ---------------------------------------------------------------------


@needs_boxes
@pytest.mark.parametrize("nom", sorted(menages.CASES))
def test_each_figure_is_its_boxes_in_the_manifested_export(nom) -> None:
    """La figure de `margins` et l'export 2042 disent le même montant, à l'euro."""
    nombre, montant = menages.declare(nom)
    assert montant == pytest.approx(menages.FIGURES[nom].value, abs=1.0)
    assert nombre > 0


@needs_boxes
def test_a_figure_the_export_contradicts_is_refused(monkeypatch) -> None:
    figure = margins.HEURES_SUP_DECLAREES
    monkeypatch.setitem(menages.FIGURES, "heures_sup",
                        type(figure)(**{**figure.__dict__, "value": figure.value * 1.01}))
    with pytest.raises(menages.MenagesError, match="la figure"):
        menages.declare("heures_sup")


def test_the_deduction_is_the_trees() -> None:
    """La déduction de 10 % que la loi des frais réels compare est celle de l'arbre."""
    abatpro = baseline().parameters("2024-01-01").impot_revenu.calcul_revenus_imposables \
        .deductions.abatpro
    assert pytest.approx(float(abatpro.taux)) == menages.DEDUCTION_TAUX
    assert float(abatpro.min) == menages.DEDUCTION_MIN
    assert float(abatpro.max) == menages.DEDUCTION_MAX


def test_every_imputed_figure_is_spent() -> None:
    for figure in (*menages.FIGURES.values(), margins.INTERETS_EMPRUNT_RESIDENCE_PRINCIPALE):
        assert figure.use == "calibration", figure.scope


# --- la calibration ------------------------------------------------------------------


@needs_boxes
def test_each_total_is_its_source(imputed) -> None:
    """Le montant de chaque donnée refait sa cible (dépensée) ; le nombre de qui en a la
    refait au tirage près, sauf les ménages accédants, dont le nombre n'est pas calé."""
    frame, stats = imputed
    poids_moyen = float(_poids(frame).mean())
    for c in stats.composantes:
        assert c.depense
        assert abs(c.ecart_montant) < menages.TOLERANCE_MONTANT, c.nom
        if c.nom != "interets_emprunt":
            # Un tirage de Bernoulli : quatre écarts-types relatifs sur ce nombre de tirés.
            tires = c.cible_nombre / poids_moyen
            assert abs(c.ecart_nombre) < 4.0 / np.sqrt(tires), (c.nom, c.ecart_nombre)


@needs_boxes
def test_the_exempt_share_keeps_its_total_and_moves_to_overtime(population, imputed) -> None:
    """Les heures supplémentaires sont prises dans la part exonérée : le total exonéré ne
    bouge pas, et qui fait des heures a une part plus haute que qui n'en fait pas."""
    from impots.population.incomes import EXEMPT_SHARE, IMPOSABLE_SUR_BRUT

    frame, _ = imputed
    poids = _poids(population)
    imposable = IMPOSABLE_SUR_BRUT * population["salaire_brut_annuel"].to_numpy()
    avant = float((population[EXEMPT_SHARE].to_numpy() * imposable * poids).sum())
    apres = float((frame[EXEMPT_SHARE].to_numpy() * imposable * poids).sum())
    assert apres == pytest.approx(avant, rel=1e-9)
    hs = frame[menages.HEURES_SUP].to_numpy()
    part = frame[EXEMPT_SHARE].to_numpy()
    porteurs = population[EXEMPT_SHARE].to_numpy() > 0
    assert part[porteurs & (hs > 0)].min() > part[porteurs & (hs == 0)].max()
    assert hs.max() <= menages.PLAFOND_HEURES_SUP
    # Des heures communes à temps plein : le montant suit le salaire horaire.
    heures = frame[menages.HEURES_SUP_HEURES].to_numpy()
    plein = (hs > 0) & (hs < menages.PLAFOND_HEURES_SUP) \
        & (frame["quotite_travail"].to_numpy() == 1.0)
    assert np.ptp(heures[plein]) < 1e-6 * heures[plein].max()


@needs_boxes
def test_frais_reels_are_declared_above_the_deduction_only(imputed) -> None:
    frame, _ = imputed
    from impots.population.incomes import IMPOSABLE_SUR_BRUT

    trajet = frame[menages.FRAIS_TRAJET].to_numpy()
    reels = frame[menages.FRAIS_REELS].to_numpy()
    deduction = np.clip(menages.DEDUCTION_TAUX * IMPOSABLE_SUR_BRUT
                        * frame["salaire_brut_annuel"].to_numpy(),
                        menages.DEDUCTION_MIN, menages.DEDUCTION_MAX)
    assert np.array_equal(reels > 0, trajet > deduction)
    assert np.allclose(reels[reels > 0], trajet[reels > 0])
    assert (trajet[frame["salaire_brut_annuel"].to_numpy() == 0] == 0).all()


@needs_boxes
def test_who_has_what_follows_the_declared_rules(imputed) -> None:
    frame, _ = imputed
    foyers = menages._foyers(frame)
    principal = frame["role_foyer"].to_numpy() == "declarant_principal"
    age = frame["age"].to_numpy()
    percue = frame[menages.PENSION_PERCUE].to_numpy() > 0
    assert (principal & frame["parent_isole"].to_numpy())[percue].all()
    mineurs = frame[menages.PENSION_VERSEE_MINEURS].to_numpy() > 0
    assert (principal & ~foyers["couple"].to_numpy() & (foyers["a_charge"].to_numpy() == 0)
            & (age >= 25) & (age <= 64))[mineurs].all()
    garde = frame[menages.FRAIS_GARDE].to_numpy() > 0
    assert ((frame["role_foyer"].to_numpy() == "personne_a_charge") & (age < 6))[garde].all()
    interets = frame[menages.INTERETS_EMPRUNT].to_numpy() > 0
    assert ((frame["statut_occupation"].to_numpy() == "primo_accedant")
            & (frame["role_menage"].to_numpy() == "personne_de_reference"))[interets].all()


@needs_boxes
def test_another_year_without_its_factors_is_refused(population) -> None:
    """Sans les facteurs qui ont vieilli la population, une autre année ne se ramène pas à
    2024 : refusée. La politique d'imputation, elle, la laisse au runner."""
    with pytest.raises(menages.MenagesError, match="2025"):
        menages.impute(population, 2025)
    assert imp.imputations(None, 2025, demandees=[imp.MENAGES]).menages


@needs_boxes
def test_an_aged_population_is_imputed_on_2024_and_aged_by_its_indices(population,
                                                                       imputed) -> None:
    """Vieillie de 2024 à 2027, la population reçoit les données de 2024, aux mêmes
    personnes, chaque montant multiplié par le facteur de son indice (`INDICES`) ; les
    nombres et la part exonérée ne bougent pas, les totaux calés restent ceux des sources
    de 2024. Le choix tenu : imputer sur 2024 puis vieillir, plutôt que d'imputer sur la
    population vieillie, où les seuils nominaux de 2024 (le plafond de 7 500 €, les bornes
    de la déduction de 10 %) changeraient qui a quoi."""
    from impots import uprating as up
    from impots.population.incomes import EXEMPT_SHARE

    vieillissement = up.Uprating(wage=0.031, price=0.017, source="essai", base_year=2024)
    facteurs = menages.facteurs_de(vieillissement, 2027)
    assert facteurs["wage"] == pytest.approx(1.031 ** 3)
    vieillie = up.uprate(population, 2027, vieillissement).sort("person_id")
    frame, stats = menages.impute(vieillie, 2027, facteurs=facteurs)
    base, stats_base = imputed
    assert set(menages.INDICES) | set(menages.NOMBRES) == set(menages.COLONNES)
    for colonne, indice in menages.INDICES.items():
        assert np.allclose(frame[colonne].to_numpy(),
                           base[colonne].to_numpy() * facteurs[indice], rtol=1e-9), colonne
    for colonne in (*menages.NOMBRES, EXEMPT_SHARE):
        assert np.allclose(frame[colonne].to_numpy(), base[colonne].to_numpy(),
                           rtol=1e-9), colonne
    for colonne in up.UPRATED:
        assert np.array_equal(frame[colonne].to_numpy(), vieillie[colonne].to_numpy())
    for avant, apres in zip(stats_base.composantes, stats.composantes, strict=True):
        assert apres.montant == pytest.approx(avant.montant, rel=1e-9), apres.nom
    assert stats.facteurs == facteurs


def test_the_imputation_is_asked_for_never_required() -> None:
    assert imp.imputations(None, 2024, demandees=[imp.MENAGES]).runner() == {
        "impute_menages": True}
    assert not imp.imputations(None, 2024).menages


# --- la passe ------------------------------------------------------------------------


@needs_boxes
def test_the_childcare_goes_child_by_child_onto_the_cases(imputed) -> None:
    frame, _ = imputed
    foyer_ids = np.sort(frame["foyer_id"].unique().to_numpy().astype(str))
    cases = menages.garde_par_foyer(frame, foyer_ids)
    total = sum(float(v.sum()) for v in cases.values())
    assert total == pytest.approx(float(frame[menages.FRAIS_GARDE].sum()))
    # Un foyer à deux enfants gardés a ses deux cases remplies.
    deux = (frame.filter(pl.col(menages.FRAIS_GARDE) > 0).group_by("foyer_id").len()
            .filter(pl.col("len") == 2)["foyer_id"])
    if deux.len():
        i = int(np.searchsorted(foyer_ids, str(deux[0])))
        assert cases["f7ga"][i] > 0 and cases["f7gb"][i] > 0


@needs_boxes
def test_openfisca_reads_the_imputed_data(imputed) -> None:
    """Les frais réels, les pensions perçues et versées et les frais de garde arrivent sur
    les variables d'openfisca de leur case."""
    from impots.population.to_openfisca import build_simulation

    frame, _ = imputed
    some = frame.filter(pl.col("household_id").is_in(
        frame.filter((pl.col(menages.PENSION_PERCUE) > 0) | (pl.col(menages.FRAIS_GARDE) > 0)
                     | (pl.col(menages.PENSION_VERSEE_MINEURS) > 0))["household_id"]
        .unique()[:60].implode()))
    built = build_simulation(some, baseline(), 2024)
    sim = built.simulation
    assert float(sim.calculate("frais_reels", "2024").sum()) == pytest.approx(
        float(some[menages.FRAIS_REELS].sum()), abs=len(some))
    assert float(sim.calculate_add("pensions_alimentaires_percues", "2024").sum()) == \
        pytest.approx(float(some[menages.PENSION_PERCUE].sum()), rel=1e-6)
    assert float(sim.calculate("f6gu", "2024").sum()) == pytest.approx(
        float(some[menages.PENSION_VERSEE_MINEURS].sum()), abs=len(some))
    garde = sum(float(sim.calculate(c, "2024").sum()) for c in menages.CASES_GARDE)
    assert garde == pytest.approx(float(some[menages.FRAIS_GARDE].sum()), abs=len(some))


@needs_boxes
def test_the_frais_reels_total_holds_on_a_small_aged_lot() -> None:
    """Sur 1 500 ménages, un déclarant pèse 0,2 % des frais réels : la population ramenée à
    2024 par division (un écart d'un ulp sur les salaires) déplaçait la marche où la
    bissection s'arrêtait, et le total manquait sa cible de 0,2 %, refusé. Pris sous la
    cible puis relevé, il la refait exactement, vieilli ou non."""
    from impots import uprating as up
    from impots.population.cli import PROCESSED

    frame = pl.read_parquet(PROCESSED / "population_2024.parquet")
    vieillissement = up.Uprating(wage=0.025, price=0.015, source="essai", base_year=2024)
    lot = runner.subsample(up.uprate(frame, 2026, vieillissement), 1_500)
    _, stats = menages.impute(lot, 2026, facteurs=menages.facteurs_de(vieillissement, 2026))
    assert abs(stats.par_nom()["frais_reels"].ecart_montant) < 1e-9


@needs_boxes
def test_une_pension_recue_observee_est_gardee_et_le_reste_impute(population) -> None:
    """D-743 : un cadre qui porte la pension alimentaire reçue, observée (l'ERFS, D-736),
    la garde telle quelle ; sa composante la met contre le publié sans le dépenser, et les
    autres données de ménages sont imputées comme sans elle."""
    principal = (population["role_foyer"] == "declarant_principal").to_numpy()
    observee = np.where(principal & (np.arange(population.height) % 7 == 0), 1_200.0, 0.0)
    cadre = population.with_columns(pl.Series(menages.PENSION_PERCUE, observee))
    out, stats = menages.impute(cadre)
    assert out[menages.PENSION_PERCUE].to_numpy() == pytest.approx(observee)
    (c,) = [x for x in stats.composantes if x.nom == "pensions_percues"]
    assert not c.depense and "observée" in c.note
    assert c.montant == pytest.approx(float((observee * _poids(out)).sum()))
    sans, _ = menages.impute(population)
    for col in (menages.HEURES_SUP, menages.FRAIS_REELS, menages.FRAIS_GARDE,
                menages.INTERETS_EMPRUNT):
        assert out[col].sum() > 0 and sans[col].sum() > 0, col


@needs_boxes
def test_le_runner_garde_la_pension_observee_et_impute_le_reste(population) -> None:
    """D-743 : la passe n'est plus refusée quand le cadre porte la pension reçue ; la garde le
    dit, la pension reste, les autres données de ménages sont là."""
    principal = (population["role_foyer"] == "declarant_principal").to_numpy()
    observee = np.where(principal & (np.arange(population.height) % 7 == 0), 1_200.0, 0.0)
    cadre = population.with_columns(pl.Series(menages.PENSION_PERCUE, observee))
    r = runner.run(cadre, year=2024, tier="light", impute_menages=True)
    assert "observée" in r.guards["pension_alimentaire_percue"]
    (c,) = [x for x in r.guards["menages"].composantes if x.nom == "pensions_percues"]
    assert not c.depense
    assert r.households.height == population["household_id"].n_unique()


def test_sans_accedant_les_interets_sont_refuses_par_leur_nom() -> None:
    """D-744 : une population sans ménage accédant (le statut d'essai de la factice ERFS)
    n'a personne à qui donner les intérêts d'emprunt ; refusée en le disant, pas divisée
    par zéro."""
    frame = pl.DataFrame({
        "household_id": ["a", "b"], "role_menage": ["personne_de_reference"] * 2,
        "statut_occupation": ["locataire_vide", "proprietaire"], "age": [40, 50],
        "salaire_brut_annuel": [30_000.0, 40_000.0]})
    with pytest.raises(menages.MenagesError, match="accédant"):
        menages._interets(frame, np.array([100.0, 100.0]))
    accedant = frame.with_columns(pl.lit("primo_accedant").alias("statut_occupation"))
    colonnes, _ = menages._interets(accedant, np.array([100.0, 100.0]))
    assert float((colonnes[menages.INTERETS_EMPRUNT] * 100.0).sum()) == pytest.approx(
        margins.INTERETS_EMPRUNT_RESIDENCE_PRINCIPALE.value)
