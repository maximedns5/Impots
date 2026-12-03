# La loi d'erreur du coût de la première année (L2)

Généré par `impots chiffrage loi-erreur` au commit `4782add`. Chaque nombre est calculé depuis le registre `chiffrages_preregistres/`, noté par `preregistration.grade` ; le classement des cas (famille, aveugle) est dans `src/impots/loi_erreur.py`, sur les D-entrées qu'il cite.

L'écart d'un cas : simulé / publié − 1, le miroir retourné : positif quand le moteur chiffre un effet plus grand que la fiche, coût ou gain. Le tableau de D-704 donne l'écart de `grade`, de signe opposé sur les gains.

## Par famille, tous les cas

| famille | n | dans la tolérance (Wilson 95 %) | biais : moyenne | médiane | écart-type | écart absolu médian ³ | taille médiane ⁴ |
|---|---|---|---|---|---|---|---|
| IR, barème et paramètres | 7 | 7 sur 7 (64,6 % à 100,0 %) | +0,5 % | −3,3 % | 9,8 % | 3,8 % | 7,1 % |
| Prestations ¹ | 2 | 1 sur 2 (9,4 % à 90,5 %) | +72,3 % | +72,3 % | 134,1 % | 94,8 % | 94,8 % |
| Cotisations, CSG et allègements ¹ | 2 | 1 sur 2 (9,4 % à 90,5 %) | +13,5 % | +13,5 % | 38,0 % | 26,9 % | 26,9 % |
| Impôts de production (CVAE, C3S) | 3 | 3 sur 3 (43,9 % à 100,0 %) | −9,4 % | −11,8 % | 9,4 % | 5,5 % | 11,8 % |
| IS et contributions des entreprises ¹ | 2 | 2 sur 2 (34,2 % à 100,0 %) | +23,6 % | +23,6 % | 6,5 % | 4,6 % | 23,6 % |
| Autres | 0 | — | — | — | — | — | — |
| **Ensemble** | 16 | 14 sur 16 (64,0 % à 96,5 %) | +12,1 % | −2,5 % | 44,8 % | 12,1 % | 12,6 % |

¹ Moins de 3 cas : pas de loi propre, le repli sur l'ensemble. ³ La médiane des écarts à la médiane : la dispersion robuste. ⁴ La médiane des écarts en valeur absolue : la taille typique de l'erreur.

## Par famille, les seuls aveugles

| famille | n | dans la tolérance (Wilson 95 %) | biais : moyenne | médiane | écart-type | écart absolu médian ³ | taille médiane ⁴ |
|---|---|---|---|---|---|---|---|
| IR, barème et paramètres | 3 | 3 sur 3 (43,9 % à 100,0 %) | +1,6 % | −5,7 % | 14,0 % | 1,7 % | 7,3 % |
| Prestations ¹ | 2 | 1 sur 2 (9,4 % à 90,5 %) | +72,3 % | +72,3 % | 134,1 % | 94,8 % | 94,8 % |
| Cotisations, CSG et allègements | 0 | — | — | — | — | — | — |
| Impôts de production (CVAE, C3S) | 0 | — | — | — | — | — | — |
| IS et contributions des entreprises ¹ | 1 | 1 sur 1 (20,6 % à 100,0 %) | +28,3 % | +28,3 % | — | 0,0 % | 28,3 % |
| Autres | 0 | — | — | — | — | — | — |
| **Ensemble** | 6 | 5 sur 6 (43,6 % à 97,0 %) | +29,6 % | +6,0 % | 69,8 % | 17,8 % | 20,1 % |

## La loi tirable

x = ln(simulé / publié) ~ μ + s √(1 + 1/n) · T(n − 1), par famille ; repli sur l'ensemble sous 3 cas ; publié = simulé / exp(x). Un cas neuf de la famille tire son rapport simulé / publié dans cette loi ; elle n'est branchée à aucun Monte-Carlo (décision du propriétaire). Portée sur tous les cas retenus, aveugles et connus.

| famille | portée par | n | degrés de liberté | μ | échelle | rapport médian | rapport à 5 % | rapport à 95 % |
|---|---|---|---|---|---|---|---|---|
| IR, barème et paramètres | IR, barème et paramètres | 7 | 6 | 0,001 | 0,101 | 1,001 | 0,823 | 1,217 |
| Prestations | **Ensemble** | 16 | 15 | 0,066 | 0,303 | 1,068 | 0,628 | 1,815 |
| Cotisations, CSG et allègements | **Ensemble** | 16 | 15 | 0,066 | 0,303 | 1,068 | 0,628 | 1,815 |
| Impôts de production (CVAE, C3S) | Impôts de production (CVAE, C3S) | 3 | 2 | −0,102 | 0,118 | 0,903 | 0,640 | 1,276 |
| IS et contributions des entreprises | **Ensemble** | 16 | 15 | 0,066 | 0,303 | 1,068 | 0,628 | 1,815 |
| Autres | **Ensemble** | 16 | 15 | 0,066 | 0,303 | 1,068 | 0,628 | 1,815 |
| **Ensemble** | **Ensemble** | 16 | 15 | 0,066 | 0,303 | 1,068 | 0,628 | 1,815 |

## Les cas retenus

| cas | famille | aveugle | base | simulé (Md€) | publié (Md€) | écart | écart de `grade` | note | source |
|---|---|---|---|---|---|---|---|---|---|
| `plf2021_art_2` | IR, barème et paramètres | oui ² | annee-pleine | 0,217 | 0,230 | −5,7 % | −5,7 % | dans | D-703, D-705 |
| `plf2021_art_3` | Impôts de production (CVAE, C3S) | non | premiere-annee | 5,962 | 5,900 | +1,0 % | +1,0 % | dans | D-706, D-707 |
| `plf2024_art_2` | IR, barème et paramètres | non | annee-pleine | 6,003 | 6,100 | −1,6 % | −1,6 % | dans | D-360, D-702, D-704 |
| `plf2024_art_8` | Impôts de production (CVAE, C3S) | non | premiere-annee | −2,646 | −3,000 | −11,8 % | +11,8 % | dans | D-360, D-702, D-704 |
| `plf2025_art_11` | IS et contributions des entreprises | non ² | premiere-annee | −9,521 | −8,000 | +19,0 % | −19,0 % | dans | D-360, D-702, D-704 |
| `plf2025_art_15` | Impôts de production (CVAE, C3S) | non | premiere-annee | −0,827 | −1,000 | −17,3 % | +17,3 % | dans | D-360, D-702, D-704 |
| `plf2025_art_2_budget2025` | IR, barème et paramètres | oui ² | premiere-annee | 3,429 | 3,700 | −7,3 % | −7,3 % | dans | D-702, D-704 |
| `plf2027_art_15` | IS et contributions des entreprises | oui | annee-pleine | −7,054 | −5,500 | +28,3 % | −28,3 % | dans | D-204 |
| `plf2027_art_2_base2027` | IR, barème et paramètres | non ² | premiere-annee | 3,902 | 4,200 | −7,1 % | −7,1 % | dans | D-292 |
| `plf2027_art_2_csg_ij` | Cotisations, CSG et allègements | non | annee-pleine | −0,468 | −0,540 | −13,4 % | +13,4 % | dans | D-306, D-308 |
| `plf2027_art_2_ij_ald` | IR, barème et paramètres | non | annee-pleine | −0,258 | −0,267 | −3,3 % | +3,3 % | dans | D-312 |
| `plf2027_art_2_ij_atmp` | IR, barème et paramètres | non | annee-pleine | −0,366 | −0,330 | +10,8 % | −10,8 % | dans | D-306, D-308 |
| `plf2027_art_3` | IR, barème et paramètres | oui | annee-pleine | −1,295 | −1,100 | +17,7 % | −17,7 % | dans | D-204 |
| `plf2027_art_74_apl` | Prestations | oui | premiere-annee | −0,078 | −0,101 | −22,5 % | +22,5 % | dans | D-298, D-300 |
| `plf2027_art_74_ppa` | Prestations | oui | premiere-annee | −0,887 | −0,332 | +167,1 % | −167,1 % | **hors** | D-298, D-300 |
| `plfss2025_art_6` | Cotisations, CSG et allègements | non | annee-pleine | −7,159 | −5,100 | +40,4 % | −40,4 % | **hors** | D-360, D-702, D-704 |

² Ce que le classement dit de plus :

* `plf2021_art_2` : le coût officiel d'un point d'indexation (PLF 2024 et 2025) lu avant le commit.
* `plf2025_art_11` : connu deux fois : la raison de plf2027_art_15 cite son rendement.
* `plf2025_art_2_budget2025` : la conversion par le calendrier du PAS, fixée avant l'ouverture, n'est pas une révision.
* `plf2027_art_2_base2027` : révision de l'art. 2 sur la base de l'annexe, écrite après son ouverture ; l'enregistrement aveugle, en année pleine, est la variante.

## Les cas écartés

* `plf2025_art_2` : l'année pleine des revenus 2024 contre un effet budgétaire de 2025 ; la base retenue est sa conversion, plf2025_art_2_budget2025 (D-702, D-704).
* `plf2027_art_15_vieilli` : révision vieillie de « plf2027_art_15 », écrite après l'annexe (D-317) : le même article, compté une fois, sur son enregistrement.
* `plf2027_art_2` : l'année pleine des revenus 2026 contre un effet budgétaire de 2027 ; la base retenue est sa révision, plf2027_art_2_base2027 (D-292). Gardé en variante, aveugle.
* `plf2027_art_2_vieilli` : révision vieillie de « plf2027_art_2 », écrite après l'annexe (D-317) : le même article, compté une fois, sur son enregistrement.
* `plf2027_art_3_vieilli` : révision vieillie de « plf2027_art_3 », écrite après l'annexe (D-317) : le même article, compté une fois, sur son enregistrement.
* `plf2027_art_74_apl_vieilli` : révision vieillie de « plf2027_art_74_apl », écrite après l'annexe (D-317) : le même article, compté une fois, sur son enregistrement.
* `plf2027_art_74_ppa_vieilli` : révision vieillie de « plf2027_art_74_ppa », écrite après l'annexe (D-317) : le même article, compté une fois, sur son enregistrement.
* La suite rétrospective (`tests/chiffrages/`) : non lue : aucun chiffre simulé n'y est stocké (seulement dans la prose des « caveat », sur le moteur de septembre), aucune commande ne la fait tourner, ses quatre cas sont écrits la réponse connue, et deux sont déjà au registre (plf2024_art_2, plf2025_art_11).
* 47 cas sans comparateur, en attente : `plf2022_art_2`, `plf2023_art_2`, `plf2023_art_5`, `pres2027_arthaud_revenu_minimum_2200_net`, `pres2027_attal_a16_droit_au_brut`, `pres2027_attal_a18_suppression_cvae`, `pres2027_attal_a22_pensions_alimentaires`, `pres2027_bouamrane_hausse_salaires_150`, `pres2027_dupont_aignan_nd08_heures_supplementaires`, `pres2027_dupont_aignan_nd32_indexation_point_indice`, `pres2027_dupont_aignan_nd38_allocations_familiales_universelles`, `pres2027_dupont_aignan_nd40_plafond_quotient_familial`, `pres2027_glucksmann_smic_1700_net`, `pres2027_kazib_smic_2000`, `pres2027_labib_revenu_minimum_2200`, `pres2027_labib_suppression_tva_taxes_carburants`, `pres2027_le_pen_lp20_tva_energie`, `pres2027_le_pen_lp21_ir_moins_30_ans`, `pres2027_le_pen_lp22_part_pleine_2e_enfant`, `pres2027_le_pen_lp26_suppression_cvec`, `pres2027_lisnard_l1_csg_activite_6_6`, `pres2027_lisnard_l20_deplafonnement_qf`, `pres2027_lisnard_l4_suppression_c3s_cvae`, `pres2027_melenchon_defiscalisation_pensions_alimentaires`, `pres2027_melenchon_exonerations_au_dela_2_smic`, `pres2027_melenchon_garantie_autonomie_jeunes`, `pres2027_melenchon_indexation_pensions_prestations_10`, `pres2027_melenchon_point_indice_10`, `pres2027_melenchon_smic_1700_net`, `pres2027_melenchon_suppression_pfu`, `pres2027_philippe_p10_exoneration_deux_heures`, `pres2027_philippe_p11_allocation_familiale_unique`, `pres2027_retailleau_r13_zero_cotisation_1623_h`, `pres2027_retailleau_r15_revenu_incitation_activite`, `pres2027_retailleau_r19_gains_rendus_moitie`, `pres2027_retailleau_r21_c3s_cvae_forfait_social_cfe`, `pres2027_retailleau_r27_revenu_familial`, `pres2027_retailleau_r28_reduction_ir_interets_emprunt`, `pres2027_roussel_smic_plus_15`, `pres2027_roussel_tva_carburants_5_5`, `pres2027_ruffin_credit_impot_domicile_travail`, `pres2027_ruffin_smic_1600`, `pres2027_tondelier_apl_plus_10`, `pres2027_tondelier_point_indice_inflation`, `pres2027_tondelier_smic_2000_brut`, `pres2027_tondelier_tranche_ir_60`, `pres2027_zemmour_ez4_suppression_csg_activite`.

## La variante : l'art. 2 du PLF 2027 sur son enregistrement aveugle

La révision de base remplacée par l'enregistrement aveugle, en année pleine (`plf2027_art_2` pour `plf2027_art_2_base2027`).

| famille | n | dans la tolérance (Wilson 95 %) | biais : moyenne | médiane | écart-type | écart absolu médian ³ | taille médiane ⁴ |
|---|---|---|---|---|---|---|---|
| IR, barème et paramètres | 7 | 6 sur 7 (48,7 % à 97,4 %) | −2,8 % | −3,3 % | 15,2 % | 4,0 % | 7,3 % |
| **Ensemble** | 16 | 13 sur 16 (57,0 % à 93,4 %) | +10,7 % | −2,5 % | 45,8 % | 14,1 % | 15,3 % |

Les seuls aveugles de la variante :

| famille | n | dans la tolérance (Wilson 95 %) | biais : moyenne | médiane | écart-type | écart absolu médian ³ | taille médiane ⁴ |
|---|---|---|---|---|---|---|---|
| IR, barème et paramètres | 4 | 3 sur 4 (30,1 % à 95,4 %) | −6,4 % | −6,5 % | 19,6 % | 12,3 % | 12,5 % |
| **Ensemble** | 7 | 5 sur 7 (35,9 % à 91,8 %) | +21,0 % | −5,7 % | 67,6 % | 23,4 % | 22,5 % |
