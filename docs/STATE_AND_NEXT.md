# State of the project, and the directions open — 2026-10-30 (Phase 11, M0 to M6)

The 2026-12-17 update adds D-740, D-752 and D-762, all on `claude/but31` (from
`claude/but30`, PR #135 not merged), no PR. D-740 and D-752 were written on
`claude/but31-factice` (92aaa6ba, e0f5a5af) and brought over by the owner's word, D-752
renumbered (it was that branch's « D-751 »). That branch's own D-750 (a duplicate) and its
`STATE_AND_NEXT` commit (e7504c4d) are not brought over; it has diverged from
`claude/but31`. **Still no pass on the ERFS** (D-761).

* **The calibration's reading, volet 2 (D-740)**, a document and a preregistration, no
  code. The EEC population spends 25 published targets, in six families (weights, income
  levels, income shapes, drawn demography, take-up, runner imputations). On the ERFS:
  * no reweighting by the project (the Insee weights stay);
  * observed income levels move to validation;
  * the shapes fall, judged by D-745;
  * the demography is read, or set by the dictionary;
  * take-up stays calibrated on its sources, not re-solved, so the prime's served line
    becomes a real test;
  * imputations stay, except what the ERFS observes.

  Six line groups are preregistered, C1 to C6, with tolerances and forecasts: pensions
  declared 2022 to 2024, the D11 wage bill, unemployment benefits, households and their
  shares by type, shares by tenure, children under 15. Overall forecast: five or six of
  the seven level lines, eight of the nine shares. They are scored in a **separate note**,
  beside D-745's, which does not change. A calibrated ERFS would be a second measure
  (D-741, reserved).
* **The publishable tables (D-752)**:
  * every measure now carries its unweighted count (`effectif`): households that
    contribute to a total, households per decile or cell, `None` when a column is
    missing, never a substitute;
  * `mesure.tableaux` cuts the result into tables;
  * `mesure.publier` sends each through `diffusion.liberer`, a whole table or nothing,
    against the floor of 50;
  * `scripts/mesure_erfs.py publier <résultat.json> D-<n>` shows them.

  With `DECISIONS_DE_PUBLICATION` empty, everything is held back today. Tables are written
  to `reports/erfs/`, names the data guard refuses until the owner adds each to
  `ERFS_NAME_ALLOWED`.
* **The prime d'activité of 2024 marked as calibration (D-762)**, by the owner's word
  after D-740's finding. Take-up (`p_max = 0,6116`, D-497) is solved on the very 4,628 M
  households the line compares. The line is now `usage: "calibration"` in `lignes.json`,
  with tolerance and source unchanged, and the grid is rewritten on the same passes
  (bf45c32):
  * all years, **98 of 99** lines hold (4 by take-up), from 99 of 100;
  * 2024, **34 of 34**, from 35 of 35.

  The ERFS measure keeps the usage D-745 preregistered (`usage_preenregistre`): still 90
  household lines, this one included, held by a test. Ten studies and thirteen site pages
  are rewritten from their committed reports: « 2 années sur 2 » for the prime's law of
  error, and no costing moves. The prime of 2022 and 2023 and the RSA served stay
  validation lines, marked as set by take-up.
* **Tests.** Parcours, site, verification, sources, studies and the ERFS measure are
  green. Six studies' tests need the Mésange PDF, absent from a fresh worktree. The
  whole-site build test takes 12 min alone. No `make impact`, no heavy tests.

The 2026-12-11 update adds D-745, D-749 to D-751, D-755 and D-761: goal 31 (D-730,
D-760), volets 1, 3 and 4 written and tested on the synthetic population, all on
`claude/but31` (`claude/but31-factice` fast-forwarded into it at 4305397; from
`claude/but30`, PR #135 not merged), no PR. **No pass has run on the ERFS, and none can
yet**: the owner's delivery has lost its individuals' table (D-761).

* **The measure, preregistered (D-745)** before any ERFS computation: five measures in
  order, on the EEC and the ERFS at the same commit. The acceptance case
  `ir_bareme_indexation_lfi2024` first, its result alone in D-747; then D-371's grid (the
  90 household lines scored, the 10 firm lines a witness), goal 30's 11 household cases,
  the decile judges (J4 and J5 first, then J1 and J3), and the E2 axes (A1 to A3 judged,
  A4 without verdict); results in D-748. The ERFS whole (43 684 households), Insee weights,
  **no calibration by the project**; observed capital and maintenance never imputed;
  metropolitan only, the overseas gap carried uncorrected. Bootstrap intervals (1 000
  draws, seed 31), Wilson for the scores. Forecast for the grid: 72 to 85 of 90.
* **Its code, end to end on the synthetic population (D-749)**: `erfs/mesure.py` and
  `scripts/mesure_erfs.py` (two steps, `acceptation` then `tout`), each measure through the
  code that scored the EEC. E2 rewritten here, its code never left in the repository.
  Results and judge passes are written outside the repository and refused inside.
  `essai.completer_pour_essai` fills the 15 unwired columns with declared test values, on
  the synthetic population only (a marker in its delivery; the real one is refused).
* **D-531's complement line wired (D-750)**: `bandeau_famille_part_2_5_3_5_smic` (2022)
  is measured on both populations with its interval; the per-person computation moves
  into `verification`, shared with D-531's script (same share to the last digit on 2024).
* **Lots (D-751)**: at the delivery's size (43 684 households, 95 683 persons) the measure
  died of memory at the cases near 14 GB. A whole source now runs in eight lots everywhere
  (`mesure.LOTS_ERFS`), the EEC's sample stays in one piece; `households_par_lots` also
  rescales each lot for the sick-pay imputation (a real bug: an eighth of France got eight
  times its share). **The full ERFS side runs in 69 min, peak 4.4 GB**; with the EEC side,
  about an hour and a half on the owner's machine, 5 GB free.
* **Disclosure, volet 4 (D-755)**, `erfs/diffusion.py`: the ERFS population can never be
  written in the repository (rail 1); one door for an aggregate, `liberer`, which refuses
  everything while `DECISIONS_DE_PUBLICATION` is empty (rail 2); a check over the list of
  outputs, `scripts/controle_diffusion_erfs.py`, seven outputs, no fault (rail 3). The
  citation and the notice to the ADISP, the Comité du secret statistique and the DGFiP
  are drafts, to be checked against the convention.
* **The delivery (D-761)**: `fpr_indiv_2022` is gone in all four formats on the owner's
  machine; the households' table and the documentation are intact, at D-135's sizes.
  `schema_erfs.py --partiel` writes the dictionary of the tables present;
  `scripts/liste_variables_erfs.py` reads the public `Liste_Variables_FPR_2022.xls`. **An
  incident, on the record**: commit 70a9187 was pushed with a delivery path in a
  docstring, which the data guard had refused; the next commit removes it, history is not
  rewritten.
* **A file changed at the Drees (D-750)**: the pensions index workbook of D-737 is served
  at 47 305 bytes against 53 766 in the manifest; the downloader refuses it, so a fresh
  container can no longer age the populations to any year but 2024.
* **Tests.** The light ERFS tests and those of the touched files pass (184 passed, 3
  skipped); ruff, the data guard and the disclosure check green. No `make impact`, no heavy
  tests. Not started: volet 2, calibration (D-740 to D-744).

The 2026-12-08 update adds D-731 to D-739: goal 31, « the households' population on the
ERFS 2022 » (D-730, D-760), volet 1, the builder, on `claude/but31-factice` (from
`claude/but31`, itself from `claude/but30`, PR #135 not merged), no PR. **This file has no
update for goals 28 to 30**: their state is in `docs/BUT.md` and the D-entries up to D-720.
No container holds or reads the ERFS (D-134, D-140): everything below is written and
tested on a synthetic population; no pass has run on the ERFS.

* **Done, without the variable dictionary.** A synthetic population with the FPR tables'
  schema, generated by code from a fixed seed (`erfs/factice.py`, D-731): ten edge
  households, ASF and Aspa among them; provisional names, checked against the owner's
  dictionary by `confronter()`. The builder (`erfs/construire.py`, D-732): reads, checks,
  builds ménages, foyers and familles with the EEC skeleton's own rules; a register of the
  36 contract columns, **5 read, 16 built, 15 to wire**, none filled by default, and
  `verifier_pret()` refuses the engine until all are there. Declared salaries and
  unemployment inverted to gross on the 2022 law (`erfs/brut.py`, D-733). Self-employed
  income and regime from the declared categories (D-734). Ageing 2022 → 2024 on the
  gross, with the project's `uprating` (D-735). Capital (2DC, 2TR, 2TS on the DGFiP's 2022
  shares), property income (4BA) and maintenance received wired to the engine's existing
  inputs (D-736). Observed benefits stay at household level as comparators for J4 and J5.
* **One change reaches the EEC model** (D-737, D-738): pensions now age on the Drees's
  revaluation of pensions in payment, annual average (base and Agirc-Arrco weighted 76.3
  and 23.7 %), a third index in `uprating`. Only the observed set (`insee_constate`)
  changes; forecast sets and declared rates keep pensions on prices, the legal rule. From
  2024, pensions are +1.94 % higher brought back to 2020, −3.11 % to 2023. Goal 30's cases
  are not rerun; the J5 rerun is preregistered (D-739, a revision scored apart, forecast
  « still missed », G1 10.3 to 10.8 €), its pass not run.
* **Tests.** 60 light ERFS and reader tests pass; ruff and the data guard are green. The
  failures in the touched EEC files (24, and 13 in the API's) are the same, name by name,
  before and after: files missing from the container. No `make impact`, no heavy tests.

**Waiting on the owner, by impact.** (1) Run `scripts/schema_erfs.py` and file the
dictionary (D-760): it unlocks the 15 columns and every provisional name. (2) Read in the
public FPR dictionary PDF whether self-employed, property and capital amounts are before or
after the flat allowance, and whether a tax regime, the NAF and capital gains exist
(D-734, D-736). (3) Fetch the Drees workbook and check its fingerprint: the site refuses
the downloader from a container (D-737), and `insee_constate` now needs it. (4) Run the J5
passes of D-739, result in D-746 (D-745 stays reserved for the ERFS measure's
preregistration). (5) The manifested CPI series (BDM 001768695) changes fingerprint at each
request, its header ID varying (D-735): the same case as D-681's BDM files, which the owner
accepted; a separate task is proposed. The DGFiP n° 41 workbook is missing here, and two
`test_capital.py` tests fail for it (D-736). (6) Keep the branch for volet 1, or open the
goal's PR once volet 1 is wired. **Not started**: volet 2, calibration (D-740 to D-744);
volet 3, the measure (D-745 to D-754); volet 4, disclosure (D-755 to D-759).

The 2026-11-16 night update adds D-497 to D-499, D-512, D-520, D-521: the grid strand of
goal 27 is done and joined on `claude/but27` (D-512), no PR. Three rounds (Dares hourly
wages, housing tenure rank, contributions on the public schemes' field, PPV and employee
savings out of the contribution base) bring **35 of 35 judged lines within tolerance in
2024**, 98 of 99 over three years, 16 of 35 within ±5 %. The population of D-521 is the
one in `data/processed`; the twin's cells are rebuilt on it (they were still on goal 19's
population). The registry holds 941 numbers from 295 documents; the Dares total of
employee savings (27.2 bn€) is read only in press reprints and is marked « source
secondaire, à vérifier ». **What is left**: the twelve study pages still quote the grid of
D-496 and must be rewritten (no pass) before the site builds; the `mesure` strand; studies
touching the prime and the base; `make impact`, heavy tests, the PR.

The 2026-11-16 late update adds D-491 to D-511 (D-497 to D-499 and D-507 to D-509 still
free): goal 27, « right data, a demonstrable butterfly », four strands joined on
`claude/but27` (D-510), no PR. **Sources** (D-491 to D-493): every public number the
repository cites is harvested once into a registry (`src/impots/sources/`, 907 numbers,
291 documents, the text of each document cached outside git); one wrong location found
and fixed (the RSA line of the grid). **Grid** (D-494 to D-496): five lines that counted
something other than their published total are marked replaced, and the take-up of the
prime d'activité is calibrated on the Cnaf's paid households; 31 of 35 judged lines hold
their tolerance in 2024 (30 of 40 before), 13 within ±5 %; housing benefits, the general
relief, the family band and employee contributions stay out, each for lack of a source
(a parallel strand, `grille2`, works on them). **Butterfly** (D-500 to D-503): every arrow
of the twin on Mélenchon's programme audited; public pay no longer read as a private
labour cost; the programme runs in the structural mode through its single measures
(+12.3 pt of debt in 2035, against +25.1 in the reduced mode the studies publish), but
only in the script, not yet in the twin page. **Sheets** (D-504 to D-506): critical data
measure by measure for Mélenchon and Attal; the join takes the payers of Mélenchon's
benefits from them (D-510). Six study pages are rewritten from their reports, no pass;
the site is rebuilt. **What is left** (D-511): the `mesure` strand, the four lines out of
tolerance, rerunning the studies that touch the prime, `make impact` and the heavy tests,
the PR; nine decisions for the owner.

The 2026-11-16 evening update adds D-472 to D-489: goal 26, « the butterfly effect », in
five strands joined on `claude/but26` (D-487), no PR opened. Each of the 333 measures of
the eleven programmes has a sourced transmission sheet (D-472 to D-474); the employers'
contributions and capital levies are read in the committed reports, and the aged
population is ventilated by a declared convention (D-475 to D-477); a `travail` block
carries the minimum wage, its diffusion, the general reliefs by wage band and the
incidence of contributions over time (D-478 to D-480); the public accounts are split by
sub-sector and branch, with the State's compensation and the financing each programme
announces (D-481 to D-483); one page per measure draws the cascade, year by year
(D-484, D-485). The join wires them: sheet channels renamed to the registry's, the
structural mode reads minimum-wage measures through the `travail` block, the financing
reads the sheets' payers, the cascade shows labour and sub-sector nodes. Nine programmes
of eleven now run in the structural mode on both populations; Mélenchon and Tondelier
remain refused (mixed private and public employers, D-487). D-488 checks Attal a16's
orders of magnitude by decomposition: no code defect, two modelling choices (aggregate
labour-demand elasticity, +440k jobs against about +190k with Bozio-Wasmer's matrix;
self-financing 15 % structural against 85 % reduced). **What is left.** The tests of the
changed numbers (listed in D-489), `make impact` and the heavy tests, the PR; the owner
decides the eight points of D-489.

The 2026-11-16 update adds D-445 to D-470: goal 25, « the twin one understands », in six
strands joined on `claude/but25` (D-468), one PR opened. The site reads as a ten-step path
(D-450 to D-452); the population is shown, its 107 cells published (D-453); one measure is
followed end to end, the studies summarised first (D-456, D-457); the twin page shows its
annual step, the reach of each cursor, its ranges, and greys out what the structural mode
refuses (D-459, D-469). The incremental engine (`IMPOTS_MOTEUR=rapide`) gives back the
published numbers to the euro but meets 10 s only for the VAT measure (D-463 to D-465).
The novice reader goes from 15 blocking remarks to 1 (D-466, D-467): the structural mode
refuses 7 programmes of 11. `make impact` and the 29 heavy tests ran once (D-470): one red,
the twin page test, broken by D-469's behaviour; fixed by reordering its scenario, no
assertion touched, and a page fix. **What is left.** The owner merges, and decides the
engine default, the structural mode's coverage and the points listed in D-469.

The 2026-11-15 update adds D-431 to D-444: goal 23 closed and merged (PR #128), goal 24,
« the learnt twin », in three strands joined on `claude/but24`, one PR prepared, not
opened. **The strands.** Non-budget shocks (D-432, D-433: energy prices, interest rates
and credit, the euro exchange rate) identify no θ at step zero, so none is coded.
Fine-grained data (D-434, D-435): b, the response of wages to unemployment, is identified
on the department × sector panel (Urssaf, local unemployment), and the owner adopted the
combined law 0.210 ± 0.091 and the range (0; 0.20; 1), five times tighter than the
literature and five times smaller than Mésange's; η, ε_K and the accelerator are not
identified, β is not re-estimated. Creations in 2023 (D-436): 92 % of the twin's error is
the naive's; the CVAE and the C3S leave the births block, by the law (a new company pays
neither). D-437 had no use. **The fourth replay** (D-438 preregistered, D-439 scored):
the criterion is met to the letter, narrowly. b is identified by the fine data, not by
history, which still identifies no θ; the mechanical naive is beaten on 4 targets with
2023 (exports, imports, D61, and creations by 0.037 point on a tolerance of 10, carried
by one year, 2019) and on 6 without 2023; 9 targets of 12 held, the naive beaten on 9.
Activity, employment and unemployment stay behind the mechanical naive with 2023.
**After.** The consumption profile is declared non-monotone at the b of D-438 (D-442).
The studies' creations channel no longer reads the CVAE nor the C3S (D-440): six reports
(Attal, Lisnard, Retailleau: programme and one measure each) recomputed without a pass,
no verdict and no tier moves. The twin had read the channel's ΔP as the firms' total
tax: it now reads the pass's own sum (`recalcul.instruments`), or the firm layer for a
future pass, and the six read bit for bit as before D-440 outside the channel (Attal's
2026 household cost 63.63 bn€, not 66.91); the « Le jumeau » page is rebuilt (D-443).
The 40 other reports of the channel, where the two taxes were zero, are aligned on
D-440 by the owner's decision, not a number moved, checked byte for byte (D-444). `make
impact` and the 29 heavy tests ran once before the PR: green, the 21 skips of D-430
(D-443). **What is left.** The owner opens and merges the PR.

The 2026-11-15 update adds D-406 to D-430: goal 23, the digital twin, all seven lots
coded and joined on `claude/but23-cadre`, one PR prepared, not merged; the goal is not
done. **The lots.** Firms (D-407: births, survival, closures, productivity, location; the
goal-22 creations channel becomes a block), foreign trade (D-408: one block on the 2023
IOT and Mésange, gap stated), households (D-409: 50 cells, employment, wages,
consumption, winners and losers), history (D-410, D-412: the published state of 2010 to
2025, the pre-2021 SFA, the voted measures by government), joined in D-411 and D-412; the
voted measures read again in the Journal officiel (D-413: 95 checked, 19 corrected, 25
added); the structural mode completed (D-414: accelerator, price-wage loop, induced CIT,
a ten-year convention), public employment (D-418); the cursors page in the browser
(D-415, D-419: Pyodide, the computation in a Worker, no server). Each double-counted
channel is refused against Mésange (`DoubleCompte`); identities hold at 1e-9 each step.
**The twin.** 22 θ, each defined, sourced, with its range and, since D-424, a prior law
taken from the published literature; ε (creations to levies) is a θ at (0; 0.043; 0.20),
e₀ is 10.47 %, three ranges widened down, θ_survie declared non-monotone and its box read
on a grid (D-427). The 46 study reports carrying the channel were recomputed without a
pass at ε = 0.043: no verdict and no tier moves, the six SMIC rises turn positive at θ½
and stay « depends on θ » (D-427). Fine-grained data (D-425, D-426) identify ε (small),
not β nor η. A ten-year structural path takes 273 ms in Python (D-414), 0.5 to 0.9 s in
the browser (D-419); the 50 ms target at n = 1 is missed. **The three replays of history**
(estimated 2011-2017, scored 2018, 2019, 2022-2024; 2020-2021 excluded; each
preregistered, D-417, D-421, D-428): r1 7 targets of 12 (D-420), r2 9 (D-423: the
creations input fixed, world demand observed, phased measures dated), r3 9 (D-429: the
priors of D-424, ε = 0.043). The naive trend holds 6, the mechanical naive (voted shocks,
no behaviour) 9; the twin beats the mechanical naive on 3 targets only (exports and
imports through world demand, D61 by a hair). No θ is identified by 2011-2017, under
either prior: the prior carries everything. **The leads.** Creations in 2023 (+8 points,
the CVAE cut) is the first block to read again; revenue in 2023-2024 is overestimated by
1.4 to 1.6 points of GDP (the fall of apparent VAT and CIT rates is not voted, so not
entered); a longer estimation window, 1996-2009 (D-421 §4, about four lots, to launch
only if its step zero identifies a θ under 0.25), is proposed, not done. **What is
left.** The owner merges (the lots did not get one PR each, as the /goal wanted), the site
with the cursors page is published, the `parts_premiere_annee` convention on the page is
confirmed or reversed (D-416, D-419), and one pass per year would replace the convention.
`make impact` and the 29 heavy tests ran once before the PR, green after two goal-22
tests were mended, no number moved (D-430).

The 2026-11-14 update adds D-405: goal 23, lot 1, the frame of the digital twin
(`src/impots/jumeau/`, `docs/jumeau/CADRE.md`): field registry, state with absent fields
and contributions by block and measure, the five identities at 1e-9 of GDP, the annual
step with its fixed point and the accounts closed by the frame alone, reference and
variant, measures from a report or declared, the θ registry, and the published state of
2010 to 2025. The chain is found again (Δb equal to `rejouer.chemin` to 4e-16), Δb
decomposes by block and measure without remainder, and a ten-year path takes 22 ms
(n = 1) and 56 ms (n = 2 000). The published accounts forced four corrections to the frame
(printing rounding, the 2023-2024 sector split, the SFA as F_ASS + ORADJ + YA3 —
`comptes.sfa_publie` double-counts K61 and KX — and the 2025 vintage gap); the SFA before
2021 is missing, and the debt identity refuses those years by name. Next: lots 2 to 5.

The 2026-11-14 update adds D-399 to D-403: goal 22, stopped by the owner. The studies
gained SVG graphics, measures priced alone, and a company-creations channel in the debt, a
declared unvalidated hypothesis (D-400 to D-402). The preregistered series (D-402) was
stopped mid-way: 12 of 17 studies are complete and published (PLFSS 2027 and 11
programmes, 33 measures alone); Labib (cut), the PLF 2027, Arthaud, Glucksmann and Zemmour
are not rerun, have no page, and the site says so. First years and the debt without the
channel are those of D-397 exactly; the channel lowers the debt of the nine lines whose
levies fall, by 0.016 to 0.035 point per bn€, within its prognosis; all verdicts hold;
24 of 33 measures alone fall in their band (the four SMIC slightly lower the debt, the two
point d'indice weigh 0.8 point per bn€). The public path now replays the channel (its
scripts held to the engine as before) and skips a study without reports. Two goal-22
defects fixed, no number moved: the debt's layer no longer counts a creations channel that
reads no variation (PLFSS back to L2), and the replay adds the channel in the chain's
order, giving every report's Δb to the bit. Tests built on the unrun studies are moved to
present ones or withdrawn, each said (D-403). Next:
the project turns to the digital twin, goal 23 (D-404, branch `claude/but23-cadre`).

The 2026-11-13 update adds D-379 to D-398: goal 21, done once merged. The 24 programmes
were surveyed again (525 measures, from 321), and the coverage table written before any
pricing (`docs/presidentielle/couverture_avant.md`, `couverture_apres.md`): 44 measures
priced, from 13. New knobs (formula knobs, year-by-year indexation, a production-tax
envelope), new benefits coded as OpenFisca reforms (RIA, family allowance, youth
guarantee), households' data imputed and calibrated on named totals (overtime, commuting
costs, alimony, mortgage interest, childcare, students), and the SMIC and point d'indice
on the population, with a declared diffusion. 31 measures were preregistered before the
judge (D-384, D-392) and registered: 25 within their prognosis (D-391, D-393). On the way,
guard fixes, each tested: reforms start the year they price (D-386), pensions and PAJE in
the sector guard (D-387), the capital index on the registration path (D-388), a capital
gain kept in disposable income without the PFU (D-389), the unemployment CRDS (D-395),
households' data on the annual path (D-396). The series reran: 18 studies, 16 programmes
(8 new), each programme in one pass with an « if announced savings are kept » reading
beside its debt, never added (D-380). First years to the million; 32 of 40 prognoses held,
all 20 verdicts; the 8 Δb misses go one way (SMIC programmes weigh less on the debt,
transfer programmes more than the band taken from tax studies, D-397). Dupont-Aignan's
path is refused by the monotonicity guard under « tenue » persistence, and the site says
so (D-398). The E1/E2 decompositions of goal 16 are archived, to redo. Next: the owner
merges the goal 21 PR and republishes the site; then the refused path, the
decompositions, the retirement and estate modules (BUT.md).

The 2026-11-12 update adds D-375 to D-378: goal 20, done once merged. The site carries a
public path of eight pages and a comparison page (`src/impots/parcours/`, published by
`impots site construire` as `site/parcours-*.html`): one household, simulated France, the
cost of a measure, behaviours, activity, the debt, the verdict, where the tool is wrong,
and two candidates on the same base. Each page states what it proves, links its public
source and the repository file that computes it, and gives a cursor (the error page
excepted); scripts that compute are held against the engine by node (debt and loop to
1e-12, the Monte-Carlo to the bit). No study number changed. Two disposable-income lines
got their registry row, the RLS (D-374) and the ARS (D-376). The explorer is withdrawn
until its grid, from goal 16, is rerun (D-377, owner's decision). Two adversarial
readings by outsiders, and the fate of each finding, are in D-378: text and links fixed,
model choices said, not changed (Mésange's employee-contribution variant applied beyond
its field to Attal, the C1-and-loop overlap). Next: the owner merges the goal 20 PR, makes
the repository public and publishes the site; then the explorer grid, the store's
citations, and the past judges (BUT.md).

The 2026-11-11 update adds D-365 to D-373: goal 19, validated by the owner, done once
merged. Six diagnostics (`docs/diagnostics/`) traced the grid's misses to five causes;
`calibrate.py` was opened for this goal (D-365). The self-employed now have an income,
calibrated on Insee Première n° 2114; cohabiting partners file apart, young adults are
attached by probability and aged by their place in the household; wages are read on
published quantiles with the 1.9 M employees missing from the EEC extrapolated (D-368);
gérants majoritaires are paid as wages (art. 62 CGI); RSA and prime d'activité are served
in expectation of take-up in every reform's cost; the housing-aid zone, DOM, HLM rents and
co-renting are drawn from published sources; the grid compares employer contributions in
the D121 sense, a comparable net income tax and the IS at its profit year, and three
wrong page texts are fixed. The grid went from 58 of 80 lines held to 84 of 113 (57 of
the 80 old ones, none held by compensating errors any more), its prognosis held on all
113 (D-371). The ten studies reran on `601b442` (D-373): first-year costs to the euro,
25 of 26 prognoses held. Attal +59.5 → +65.7 bn€ and +3.41 → +4.21 points of debt;
Tondelier's Δb misses (+0.27 → +0.01): its sign came from the top-income response, which
the rebuilt top tail halved, and the prognosis scaled with the cost. Still off: the
general reduction (−17 %) and family band (+19 %), prime d'activité served (−25 %, a
target choice), housing aid (−28 %, out of field); not done: adults outside ordinary
households, the calibration of tax units by status and income bracket; housing aid keeps
full take-up, no national rate being published. Next: the owner merges the goal 19 PR,
makes the repository public and turns on the site; then goal 20, the eight-page path.

The 2026-11-09 update adds D-359 to D-364: goal 18. The past-judges bench found 9
priceable articles in 531, and was set aside (D-361) for a verification grid: each
instrument the studies price, against a published total for 2022, 2023 and 2024, the 2024
population brought back with observed INSEE indices (D-362). 93 lines were preregistered
with tolerances and a prognosis (D-363); on `da1cfab`, 58 of 80 graded lines hold, the
prognosis 18 of 22 points (D-364). The error is a structural bias, stable across years.
New: employer contributions sit +31 % above national accounts D121 (taxes on wages or
civil-service imputed pensions, to open next). Still out: RSA (bridge +61 %, recipients
+98 %), prime d'activité (bridge −28 %), tax units (−14 %), the 11 % bracket (−22 %). Each
study page now states its instruments' grid lines, under a new « vérifié » label; no
study number changed. Next: the owner merges #121 then the goal 18 PR.

The 2026-11-08 update adds D-345 to D-356: goal 16, validated by the owner. The public
sector is wired in the population (24 % of the wage bill no longer gets the private
reliefs and scales, D-346), the firm layer deducts the CVAE and C3S from taxable profit
(D-347), the household VAT shock takes Mésange's net point (D-348), and each debt figure
publishes its decomposition, the wage-setting variant, the market rate and a verdict read
on the Monte-Carlo (D-349). The ten studies reran on `12e769c`, all 39 prognoses held
(D-352): Attal +76.4 → +59.5 bn€ and +4.36 → +3.41 points of debt, Retailleau +20.8 →
+16.1 and +2.78 → +2.19, Mélenchon −8.7 → −6.6. The goal 15 grid reran on `3c19f52` with
the same verdicts (D-353). A preregistered decomposition (D-354, D-355) splits E1 from E2
for Attal, Retailleau and Mélenchon: no cross term, 11 of 15 prognoses held; E1 carries
the cost, yet E2 weighs three times E1 on Retailleau's debt. D-356 explains it: the macro
loop reads only household instruments, the corporate tax having no Mésange variant, so a
returned contribution self-finances about three quarters at θ½ by 2035 and a returned euro
of IS none; the Attal and Retailleau pages say so beside their decomposition table. Next:
the owner merges #118, #119 then #120; whether the firm layer should get a macro channel
is open, no source giving one (D-214, D-246).

The 2026-11-05 update adds D-343, D-344 and D-351: goal 15, validated by the owner. A
preregistered grid of 169 passes on `2124c44` prices the first-year cost of each knob the
ten studies claim (19 sliders, 11 pairs), and `site/explorer.html`, the one page with a
script, replays θ, the macro loop and the debt in the browser as `rejouer` does, held at
2.2e-16 on each point. The 19 law points cost 0 €, the 19 witnesses hold their cost
tolerance; the 60 % bracket misses its debt tolerance at the witness (+0.0022 pt for
±0.0021), its debt being convex in the rate, and two cross terms of eleven leave their
range (D-351). Next: make impact and the heavy tests, the PR; goal 16 runs beside it.

The second 2026-11-03 update adds D-336 to D-339: goal 14, validated by the owner, done
once merged. One imputation policy serves every pass path; the service layer left
`api/main.py` for `impots.service`; the study frame lives in `etudes/cadres/central.json`;
`impots etude` accepts a witness pass across commits and resumes a series (D-335). Each
path report writes its impulses by instrument and its channel statistics, and a pure
function (`predictif/rejouer.py`) replays the debt, the loop, the θ box and a Monte-Carlo
from them. The macro effect now persists as read in Mésange at 1, 2, 3, 5 and 10 years
(« lue »), the multiplier is bounded at zero and the feedback at the gross cost, C1 reads
the IR rate, C5 and C6 are unhooked; the ten-year rate decision is not applied, the PLF
text giving none (D-337). The ten studies ran once on `7235bd8`, preregistered (D-338):
costs 13 of 13 to the euro, verdicts 11 of 13, θ½ 5 of 8, Monte-Carlo 4 of 8; the three
programme misses come from the prognosis, which lost the VAT impulse (D-339). Attal's head
moves from +20.3 to +4.4 points of debt in 2035. `make data` now builds the firm
population. Next: the judge when it publishes; the precomputation layer for live sliders.

The 2026-11-03 update adds D-328 to D-334: goal 13, validated by the owner, done once
merged. `impots etude` takes a programme: `etudes/presidentielle_<slug>.json` prices its
whole priced part, households and firms together (a mixed first year is two calls), says
the coverage beside each number and each refused measure with its door, never gives the
debt as the programme's, walks each priced measure in three points of its range (cost and
debt by the fast mechanical path; a firm law that moves within the horizon has its debt
said absent, D-254), and shows the candidate's announced layer apart at ρ = 0, ½ and 1. The
consumption layer now runs on the annual path (D-328). Eight studies are written and on the
site, with a page of the 24 candidates: ten studies with three answers. The eight 2026
costs land in their prognosis, Attal +76.4 bn€ to Mélenchon −8.7; Labib's part passes its
cases by 15.5 %, a refutation read, the reduction for 2024 incomes not carrying to litres.
Six debt verdicts of eight miss: a full multiplier held ten years flips the sign at a
corner (Attal, Lisnard, Le Pen, Roussel, Mélenchon), and the top decile's elasticity makes
Tondelier's 60 % bracket cost once behaviour counts (D-333). Four engine fixes move no
number priced before them: a graft that told 3 from 3.0 (D-329), each pass of the path
freeing the year before and running in its own process (D-330, D-331), and the marginal
rates freeing their simulations (D-332), which took a pass from past 14.3 GB to 7.4, and
the runner freeing its own (D-334), which a heavy test needed on `main` too. Next: the
judge when it publishes; then indexation, successions and wealth, spending, the retirement
age; then a precomputation layer for live sliders, then the UI.

The 2026-11-02 update adds D-323 to D-327: goal 12, validated by the owner, done once
merged. The population now carries a consumption by poste (`impots.consommation`): the 138
postes of the Budget de famille 2017's TF106 table, by decile of niveau de vie, prorated by
consumption units within the decile, aged by the national accounts' division growth and,
past 2025, by the prices of the PLF 2027 set. The calibration is untouched: the layer adds
columns, it changes no weight. VAT is priced poste by poste at the 2026 rates of
`docs/consommation/regles.md`, 36 mixed postes at a principal rate with low and high
bounds; the energy excises at constant volumes, fully passed on. Ten knobs on `ReformSpec`
(the four rates, `tva_postes` by poste or group, five excises) reach only a population pass
that imputes consumption, which a scenario asks for with `imputations: ["consommation"]`
and the API does by itself; one household refuses them. The public cost and the deciles
count the taxes paid. Before any measure, the preregistered check held its three
tolerances (household VAT −26.0 %, fuels −18.4 %, excises −14.8 %; D-325), two prognoses of
six. Three programme measures are priced and preregistered, all in their prognosis: Roussel
+5.3 bn€, Le Pen +11.6, Labib +21.2 (D-327). No PLF 2027 article behind the door prices on
the household side; the euro share stays at 72.8 %. Price responses are absent. Next: the
judge when it publishes; then indexation, successions and wealth, spending, the retirement
age; then a precomputation layer for live sliders, then the UI.

The second 2026-11-01 update adds D-319 to D-322: goal 11, validated by the owner,
done once merged. The presidential programmes of 2027 are reforms the engine prices.
`docs/presidentielle/` holds the research (four sourced inventories, the judges listed
without any of their amounts, the engine's knobs); `programmes/<slug>.json` holds one
programme per declared candidate, 24 of them, 321 measures, each priced into engine knobs
or refused behind a door (`impots.programmes`). Five knobs were added (D-320): a sixth IR
bracket that wakes a dormant one, the quotient familial's parts and lone-parent ceiling, the
taxable part of the pension CSG (the deductible part cannot be one: declared pensions are
net of it, D-176), the social part of the PFU, and a factor on employees' retirement
contributions. Ten measures are priced and preregistered (D-321) before the Institut
Montaigne's costing, announced for Q1 2027; seven landed in their prognosis (D-322).
`impots programme <slug>` gives the three answers on the priced part, never as the
programme's debt, with the candidate's own announced amounts in a separate layer at a
realisation ρ the user sets. Next: the judge when it publishes; then, by euros opened,
indexation, consumption taxes, successions and wealth, spending, the retirement age; then a
precomputation layer for live sliders, then the UI. A fresh container needs `impots data
fetch` for 136 manifest files the « tests » profile does not bring (D-322).

The 2026-11-01 update adds D-317 and D-318: goal 10, validated by the owner, done. A case
is now priced on the population aged to its year. `impots chiffrage register --vieillir
plf2027` ages the 2024 incomes (wages and unemployment by wages per head, pensions and
rents by prices) with the rates of the graded text itself, read from the PLF 2027's exposé
général and the PLFSS 2027's annex B, both manifested (`impots.hypotheses`), never from
its fiche; `register-entreprises` scales the firm cost by nominal GDP (D-246's convention).
A case whose year is not its population's, without indices, is refused; the registry keeps
the set, its source, the rates and the factors (field `vieillissement`). `Uprating` takes
rates year by year (`par_annee`). The five graded PLF 2027 cases were repriced as dated
revisions counted apart (`<case>_vieilli`), preregistered in D-317 with a prognosis that
held on every point, beside a frozen control on the same commit that separates engine
drift (D-211 moved art. 2 by −3.4 % and art. 3 by −13.5 %) from the vintage. Two of five
revisions are within tolerance, against three blind cases, whose grades do not move. The
vintage closes 12 % of the gap for art. 2 and the prime, widens it for art. 3 and art. 15
(already above their fiche; art. 15 leaves its tolerance), and leaves housing flat
(`reports/revisions_vieillies.md`). D-316's reading is corrected: ageing incomes two years
removes 0.080 of the prime's year term (0.173), not all of it.

The fifth 2026-10-31 update adds D-315 and D-316: goal 9, validated by the owner, done.
The prime d'activité's +67 % (D-300) is explained by a measure, against two CNAF
publications now manifested (PA Conjoncture n° 32, Analyses statistiques n° 5): what one
point of forfait adds to the December prime, the engine's against the CNAF's, split in
six exact log terms (`population.ecart_ppa`, `scripts/verify_ecart_ppa.py`, preregistered
in D-315). In 2026 the engine's base is 1.66 times the fiche's. A third is the year: the
base grows 19 % from 2024 to 2026 on unaged 2024 incomes, and D-303's aged view removes
exactly that. Two thirds are the 2024 population against the CNAF (1.39): counts 15 %
(too many couples and over-55s, too few single men and lone parents), amounts 23 %,
elasticity 26 % (4.35 against 3.8; almost no RSA cumulants, many small amounts). Take-up
is not measurable: the DREES's non-take-up study was unreachable. No revision is written:
ageing the incomes alone would leave the case at +40 %, outside its ±30 %.

The fourth 2026-10-31 update adds D-314: goal 8 closed. The sick pay is now scaled on the
weight the aggregate reads, each household's mean (`ij.household_weights`): a pass saw 0.34
% less than the CCSS (D-308), and now sees its totals. The graded IJ cases are not rerun.
The goal is closed without being complete: no open source gives the severance pay above one
PASS, nor a key for the savings that would open arts 5, 6 or 7. BUT.md lists goal 8 among
those done, with what it lacks, and proposes goal 9, the prime d'activité's +67 % (D-300),
for the owner to validate or rewrite.

The third 2026-10-31 update adds D-312 and D-313: goal 8, third pass. The share of the
sickness allowances served for an ALD, 33 % of the days in 2024 by the PLFSS 2026's annex 9
(art. 29, p. 228, after the DREES), now sits in the population (`ij_maladie_ald_annuel`,
each person's 33 %), and correction 22 exempts it (CGI art. 80 quinquies; before, every
sickness allowance was taxed). Knob `ij_ald_part_exoneree`. Preregistered and pushed before
any pass: the exemption's cost, 516.7 M€ against the 621 M€ of tax expenditure 120204 (−16.8
%, within 25 %), and the revision case `plf2027_art_2_ij_ald`, the exemption halved: −258 M€
against −267 M€ (+3.3 %, within), as forecast. Revisions: 4 of 4 within, apart from the
blind cases (3 of 5). The 2027 euro share is 72.8 % (was 70.1 %). Still refused: the
severance pay (820 M€) and arts 5, 6 and 7; the AT-MP and CSG cases are not rerun on the new
baseline.

The second 2026-10-31 update adds D-311: the engine's cost. openfisca rebuilds the whole
parameter tree at each instant a formula reads (19 ms for the 2024 law) and keeps 128 of
them in one cache shared by every system: a full-tier household rebuilt 32 of the baseline's
each time, and a new reformed system rebuilt all of its own. `engine/parametres.py` gives
the baseline its own unbounded cache and gives each reformed system the baseline's tree with
only the branches its reform changes rebuilt, checked against the whole tree at build time
(`GreffeError`). A household with a new reform: 12.3 s to 6.2 s; the same reform again, 14.9
s to 7.0 s; the 61 knob cases, 257 s to 129 s on four processes, their rows identical byte
for byte. A 20 000-household population pass is identical and barely faster (123 s to 119
s): it reads each instant once, for all its households. Still costly: the reform's deep copy
in `modify_parameters` (about 1 s) and the month-by-month housing-aid history.

The first 2026-10-31 update adds D-310: the eight tests red on main, fixed at their causes.
Five `test_fan` tests used a stub aggregate that lacked the field `_macro` reads since
D-218; they now use the real `Aggregates`. A sixth used the allègement ceiling in 2026,
which D-239 routes to the uniform variant; it is dated 2025, the law it describes. A
guard-sweep mutation lost its text when D-307 put `csg_ij` after `cdhr`. The band test
(top rate 45 % to 50 %) was red because C1 rested on three to seven sample households,
each weighing 10 338 (from -297 to -1 493 M€ across the four samples, D-284). On every
household of the top, C1 is -570 M€ against a mechanical +549 M€: at the store's top
elasticity (0,31) the rise sits near the revenue-maximising rate. The owner chose to put
every household whose salaries reach 200 000 € in each EMTR sample, at its own weight
(`emtr.HAUT_CERTAIN`, 2 294 households), and to have the test assert the band sits below
the mechanical yield; its sign is a finding. The band is now -227 to +133 M€, the same C1
in every sample. Committed studies do not move; a rerun would change C1 at the top.

The second 2026-10-30 update adds D-309: faster tests, nothing lost. `make impact` reruns
only the tests whose dependencies changed since their last green pass: the files their
module imports, even indirectly (read in the source, so no process cache can hide one), the
files they read, the library versions. It runs them on `JOBS` xdist workers (4 by default).
A test never passed, red or skipped, and a module that launches a subprocess always rerun.
pytest-testmon was tried and rejected: it let D-306's bug through, because the tax system
is built once per process. Replayed on six real changes over 505 tests: nothing changed,
20 s instead of 459 s; a docs line, 21 s; both reintroduced bugs caught. Nineteen tests
climb 2 to 7 GB cold (`tests/lourds.txt`, measured one process per test). Two at once, one
beside the workers, or several in one process overflowed the 16 GB machine, so `make
impact` runs each in a fresh process after the parallel pass (45 min when all must rerun).
The EMTR caches are now written atomically. `make full` is unchanged.
Eight tests are red on main and not from this branch: six in `test_fan`, a guard-sweep
mutation broken by D-307, and D-308's band test. They are left for a separate fix. The
CLAUDE.md rule on targeted tests is rewritten, as a proposal that holds if the PR merges.

The first 2026-10-30 update adds D-306 to D-308: the goal's eighth aim, a second pass.
Corrections 22 and 23 (`engine/corrections.py`) put the sick pay in the IR (maladie whole,
AT-MP net of its 50 % exemption, a parameter the project adds) and levy its CSG
(`csg_indemnites_journalieres`, now a row `csg_ij` and a receipt of the ledger, D-307);
knobs `ij_at_mp_part_exoneree` and `csg_ij_taux`. The corrections' parameters go through
one `modify_parameters` call: a second one undid correction 6's age of 62, which seven
engine tests caught. A scenario may ask `imputations: ["ij"]`; `impots chiffrage register
--apres-annexe RAISON` writes a case counted with the revisions. Two such cases, graded:
the AT-MP IR at -366 M€ against -330 M€ (within; the prognosis said 150-260 M€ and is
contradicted: 80 % of the added base lands on foyers already taxed), the CSG at -468 M€
against -540 M€ (within, as forecast). The 2027 euro share is 70,1 % (was 63,8 %). Still
refused, each measured: the ALD part of the IR (450 M€), severance pay (820 M€), art. 5,
6 and 7. Open: an ALD source, a severance distribution, the savings, and scaling the IJ
imputation on the household weight the aggregate reads (the run sees 0,34 % less, D-308).

The eighth 2026-10-29 update adds D-305: the goal's eighth aim, a first pass. The
population can carry the régime général's sick pay of 2024 (`run(..., impute_ij=True)`,
`impots population run --impute-ij`, `src/impots/population/ij.py`): 10 690 M€ of maladie
and 4 955 M€ of AT-MP read in the CCSS of May 2026 (the reading is refused when the tables
contradict the text), handed to the private sector's 19,24 M employees on the EEC's weekly
sick-leave rate by age band and PCS, on a wage capped at 1,8 SMIC; a calibration,
`margins.SICK_PAY_BY_BRANCH`. openfisca reads it in the RSA, the prime, the ASS and the
ASPA, not in the IR nor the CSG. The art. 2 volets 4.2.1.3 and 4.2.1.4 and the art. 5, 6
and 7 stay refused, each with its measure (`plf_coverage.REFUS_MESURES_2027`, a new
section of `docs/PLF2027_COVERAGE.md`); the euro share stays at 63,8 %. What is missing is
at the end of D-305: the sick pay in the IR and the CSG (a correction, three knobs), an
open source for the ALD share, a distribution of severance pay, the savings imputed.

The seventh 2026-10-29 update added D-304: the goal's seventh aim, the studies online.
`impots site construire` writes `site/` (`src/impots/site.py`): an index listing every
study with its « En bref » table, and a page per study, plain HTML and one stylesheet, no
script. The text is the study page's own: `Etude.lines` now writes every number as a token
that carries its étage, the Markdown resolves it to its text (both committed pages stayed
byte-identical) and the site to its text and a badge linked to the legend. L1 for the
population (households, niveau de vie), L2 for the mechanical simulation, L3 for the band,
L4 for the fan; « publié », « texte », « hypothèse », « déclaré » for numbers taken from
elsewhere; a debt gap carries the highest layer that entered it (L4 when the loop did, L3
for a behavioural channel, L2 otherwise) and says it is conditional. A guard refuses any
amount (euros, points, shares) that no token carries; it found two quoted by the law, now
« texte ». Absent answers are marked on the site with their reasons. `impots site
verifier` and a test refuse the site's drift; the site refuses a study whose page drifts.
The PLF page moved to `docs/etudes/plf2027.md`. `.github/workflows/site.yml` checks the
site and publishes it on GitHub Pages only once the owner sets Pages to « GitHub Actions »
and the variable `SITE_PUBLIE=oui`; like `test.yml` (D-212), it runs by hand.
The sixth 2026-10-29 update adds D-301 to D-303: the goal's sixth aim, a study per
command. `impots etude lancer|premiere|ecrire|verifier <nom>` (`src/impots/etude.py`)
reads a definition, `etudes/<nom>.json`: the scenarios, households or firms, each with its
volet and its sense (in mirror or not), the text whose refusals the page lists, the frame
of D-289 and the D-entry that preregisters the passes. The launcher refuses a dirty
`src/`, a preregistration entry missing from the commit's `docs/DECISIONS.md`, a commit
no remote branch carries, and reports already there; it opens the simulator for its own
passes, closed without a key since D-295. A test refuses the drift of every page: a study
is either unrun (neither reports nor page) or rendered exactly. The PLF page is
regenerated by the command to one line, its generator header; the two PLF scripts are
gone but the art. 15 scenario writer. A multi-year path now carries a revaluation after
its first year: `Scenario.reform_in(year)` turns each dated knob into its carried one
(`ppa_revalorisation_portee`, `al_revalorisation_portee`), written at the legal date of
the year before and scaled segment by segment, and the October housing set past the tree
is its last revision. The first study the command produced, preregistered in D-302:
`docs/etudes/plfss2027.md`. No PLFSS article is priceable, so the study gives art. 74 of
the PLF in its two volets, in mirror, and the 49 PLFSS refusals with their doors. The
prime d'activité's suspension saves 887 M€ the first year and lowers the 2035 debt by
0.39 points (frozen view) and 0.27 (aged); the housing aid's 78 M€ and 0.07 points in
both views; no winner, no band, no fan, no loop (no channel and no Mésange variant for
transfers), θ moves nothing, « baisse » everywhere. Five prognosis points of six held;
the losers sit where expected (86 % and 70 %) but in every decile. On a full year the
prime's gap to the fiche's 2028 figure falls to +28 % in the aged view.
The fifth 2026-10-29 update adds D-297 to D-300: the goal's fifth aim, the autumn's
judges. The PLFSS 2027 (text n° 3211) was fetched, read through the amount mask and
triaged article by article (`plf_coverage.ARTICLES_PLFSS_2027`, rendered in
`docs/PLF2027_COVERAGE.md`): 49 articles, none the tool can price, each refusal with its
door, one new door (`sante`). Art. 74 of the PLF 2027 suspends two revaluations; two new
knobs write them as coefficients on their legal date (`ppa_revalorisation_avril` from
1 April, `al_revalorisation_octobre` on the 56 housing parameters the tree revised on
1 October 2025), read back against the baseline tree, and `grade` now honours `mirror`,
which it stored and ignored. Both volets were registered in mirror, with their prognosis,
and pushed (`8bfd30e`) before the fiche was read; the double entry refused the housing
pass first and was right to (D-299): it netted the housing aid's CRDS twice. Graded: the
housing volet is within its ±40 % (−22.5 % in magnitude), the prime d'activité outside
its ±30 % (+167 %). The fiche counts four months of the prime in 2027, the engine seven;
at equal months and rate the gap is still +67 %, and the engine matches the fiche's own
single-person case to the euro, so the residual lies in the population. The blind cases
are 3 of 5.
The fourth 2026-10-29 update adds D-296: the goal, revised once its first four aims were
done (`docs/BUT.md`). The owner chose the order: first new judges, since the first figure
has none left (the PLFSS 2027, never opened, and art. 74 of the PLF 2027, on housing aid
and the prime d'activité, whose fiche was never read); then a study per command; then the
studies on a static site, served without a computing server; then the household coverage
D-294 points to. Each is written for `/goal`. `CLAUDE.md` gains the working conventions
that made the last four aims fast.
The third 2026-10-29 update added D-295: the goal's fourth aim, the security pass before
any deployment (`src/impots/api/securite.py`). Closed by default: no third-party CORS
origin unless declared (`*` and `null` refused, so the page is opened through the
server), a key for every computation (`POST`), kept by the server as SHA-256 prints,
with computations answering 503 when none is configured and `IMPOTS_AUTH=aucune` opening
them for local use; a sliding one-minute rate per client (120 requests, 20 computations);
one population pass at a time across `/population/simulate` and `/predictif/simulate`.
An unreadable setting closes every request and stops the server at start. 34 tests
through the real app, 29 of the first 32 seen failing on the code before; 27 mutations
killed. The page sends a key when one is typed. Deploying is the owner's decision.
The second 2026-10-29 update added D-293 and D-294: the goal's third aim, the PLF 2027's
coverage in euros. The reading rule was preregistered before any amount was read (which
year, which volets, which administrations, what leaves the denominator), then the 32
fiches were read by hand, 64 lines each with its quote and page (`MONTANTS_2027`), a test
finding every quote on its page of the manifested PDF. The tool prices 63.8 % of the
16,624 M€ of 2027 effort the annex quantifies, for 3 articles of 33; 62.0 % if every
amount the rule leaves out came in. The 30 refusals fall into eight doors ranked by
euros: a sector's base (2.24 bn, six separate taxes), household data (0.79 bn),
consumption and the vehicle stock (0.37 bn), a firm dimension (0.23 bn), transmission
(0.07 bn), three at zero. The largest unpriced euros sit in art. 2's own unpriced volets
(severance pay and sickness benefits, 2.3 bn): household data would open 3.1 bn in all.
The prognosis held on three points of four; the heaviest door was not the one guessed.
The first 2026-10-29 update added D-291 and D-292: the goal's second aim
(`docs/BUT.md`), art. 2's
gap to the annex measured volet by volet (`scripts/verify_ecart_art2.py`,
`reports/ecart_art2.json`), preregistered with its prognosis, which held on all five points.
The control gives back the registered euro. The basis carries 77 % of the gap: the annex
publishes the 2027 budget effect (the avis on 2026 incomes and the PAS of 2027), the
registration a full year; `impots.pas` converts one into the other, validated on art. 3's
published chronicle. The vintage closes most of the rest (−4.8 % to −1.4 % aged, under two
declared index bounds); the tax level, +6.7 % above the DGFiP's, pulls the other way. A
revision, `plf2027_art_2_base2027`, written by `impots chiffrage revise`, changes the basis
only and lands at −7.1 %, within ±20 %; it says it was written after the annex, and the
report counts it apart. The blind cases stay 2 of 3, art. 2 outside its tolerance.
The ninth 2026-10-28 update added D-288 to D-290: the first study of the product's goal
(D-286), `docs/etudes/plf2027.md`, the PLF 2027's three priceable articles in three answers.
A scenario may now bound its measure to the years its text names (`annees`, D-288): the
annual path prices it there and an empty reform elsewhere, so the 2027 CEBGE of art. 15 is
a one-year receipt. Preregistered in D-289, priced on `02fd623`: art. 2 costs 2.83 bn,
+0.82 points of debt in 2035 (aged, extinct persistence), « dépend de θ »; art. 3 brings
1.12 bn, −0.35 points, « dépend de θ », with no behavioural band (no channel reads the
pension abatement, the one prognosis miss); art. 15 brings 7.05 bn in 2027, −0.23 points,
« baisse » everywhere. The two household first years were rerun once the TES and table
6.208 were fetched (sha256 verified), to the euro on everything but the fan they add. The
page is rendered from the committed reports, and a test refuses its drift.
The eighth 2026-10-28 update added D-285 to D-287. The owner set the product's goal
(D-286, `docs/BUT.md`, `CLAUDE.md`): journalists and citizens, three answers per reform,
published studies before any deployment, official costings retrieved as the measure.
The committed reports C1 prices (the décote and IR explorations, their annual paths) were
replayed on four EMTR samples (D-285, D-287, `reports/c1_quatre/`): costs to the euro,
no verdict moves, the gaps at θ½ those D-283's replications predict under the extinct
persistence to 2e-14 points; under the held one they are 0.03 to 0.3 % smaller, because
D-283's κ reads a GDP without the measure's held effect. The annual paths move by 0.013
points at most. The study's page renders it in « C1 sur quatre échantillons ».
The seventh 2026-10-28 update added D-284: C1 reads four EMTR samples, the study's and
those of seeds 1 to 3, pooled at a quarter of each household's weight, each keeping its
own top-decile split; its receipt is the mean of the four, which halves the noise D-283
measured (0.043 points at most). Only reforms C1 reads pay the three extra EMTR passes;
C7 reads the first sample; the EMTR caches carry the seed except for the study's sample,
whose files still serve. On real data, C1 on the 6,603 households gives back the mean of
D-283's first four replications to 2e-16 for two bundles. D-283's files say what changes:
up to −0.078 points of Δb 2035 for the IR scale at 0.93, −0.048 for the décote at 20 %
aged; no verdict moves. The committed reports are not re-priced: replaying them is next.
The sixth 2026-10-28 update added D-282 and D-283: C1's noise at the thresholds, measured.
The study's eight C1 bundles (décote, IR scale) were priced in both frames on eight EMTR
samples of 3,000 households and at four steps, C1 through the chain's own inputs and
channel (`scripts/bruit_c1.py`, `reports/bruit_c1/`). The study's sample gives back the
explorer's cached rates to the bit. C1's standard deviation across samples is 0.008 to
0.086 points of Δb 2035 per bundle, growing with the IR scale's cut; every Δb at θ = ½ is
10 to 123 of them, so no verdict moves. The study's sample is among the least favourable
for the IR scale: the samples' mean would lower the debt by 0.10 points more at 0.93. The
noise does not come through the net-of-tax floor, as D-279 thought, but through a few
top-decile households (elasticity 0.31 against 0.02) whose step crosses a small notch
under one law only; one household, a 26 € jump, is most of D-279's largest gap. The step
is no overall bias. One sample understates its own noise by a third. The remedy, a fuller
top decile or several samples, is a method decision, not taken.
The fifth 2026-10-28 update added D-280 and D-281: D-236's annual CSG path, priced again on
D-276's fix, preregistered before its eight passes and then run on that commit. The control
holds to the digit: the reference path, both views' mechanical costs and the GDP gap are
D-236's. Δb 2029 at θ = ½ falls by 0.00023 points aged and 0.00010 frozen, the same under
both persistences; the figures D-236 gives to the thousandth do not move, nor its verdict.
The year-by-year gap separates D-258 (C7's weights) from D-276 as preregistered. The served
report is the replay, with its θ box and its first year carried; the original is archived
under `reports/predictif_premier_tour/`, and a guard holds the replay to its frame. The
prognosis missed one point: frozen, every year priced is 0.989 times the carry under
« éteint », not 0.93 to 0.98, the carry holding the impulse as a share of GDP too.
The fourth 2026-10-28 update added D-279: the frozen view of the study's explorations, priced
again on D-276's fix. The aged view gives the study back (costs to the euro, Δb and corners
to 0.001 points for the CSG, to the digit elsewhere), and the nearest bundle gives back the
annual path's carry to the digit. The frozen Δb 2035 moves by under 0.001 points for the
CSG, from −0.096 to +0.032 for the décote and from −0.015 to +0.064 for the IR scale; no
verdict changes. The prognosis missed the décote and the IR scale: the gap does not follow
the bundle's cost, because C1 does not. Its marginal rates are finite differences of a
100 € step on 3,000 households, and the few households whose step crosses a threshold
weigh as much as half of C1's sum. That noise, a few hundredths of a point, is open.
The page renders the replay in « La vue figée, rechiffrée », the study's tables pointing to it.
The third 2026-10-28 update added D-278: the frozen view of the explorations, priced again on
D-276's fix, preregistered before its passes. The study's explorations whose box reads the
marginal rates, the CSG (C7), the décote and the IR scale (C1), are replayed as they were
played by `scripts/vue_figee.py`, which reads that menu off the committed reports, into
`reports/vue_figee/`; the study's reports do not move. Twenty-four passes. The prognosis:
the aged view gives the study back (the control), the nearest bundle gives back the annual
path's carry, the CSG does not move, the décote's frozen Δb falls and the IR scale's rises
in proportion to the bundle's frozen cost (+0.14 to +0.19 points at 0.93), the same under
both persistences; no verdict changes. The page will render it in its own section, each
replayed instrument pointing to it from its table. D-279 renders the result.
The second 2026-10-28 update added D-277: the study on the annual path, its result. The
four paths ran again on D-276's fix (`084d2c1`); the IR scale's alone after the container
restarted mid-path, with the launcher's own command. The carry on the same pass gives back
the study in the aged view to the digit (the ceiling its complement), and the study's
frozen view was off by up to 0.024 points (D-276). Every year priced, Δb 2035 at θ = ½ is
0.99 and 1.01 times the carry for the CSG, 1.14 and 1.16 for the ceiling, 0.86 and 0.84 for
the décote, 1.15 and 1.27 for the IR scale (« éteint », « tenu », aged); 0.86 to 0.90 frozen.
No verdict changes at θ = 0, ½ or 1. The prognosis held for the control, the décote and the
verdicts, and missed the frozen view, the CSG under « tenu », the IR scale and the ceiling:
the mechanical part follows D-275's arithmetic (0.874 frozen), but the loop answers each
change in the cost's share, not its level, and under « éteint » the carry's loop is gone
by 2029. The page renders the section after the θ = 0 and 1 one, the rest unchanged.
The first 2026-10-28 update added D-276: the annual path's control failed, and found a bug. The
four preregistered paths ran on `46c0a5e`. The carry redone on the same pass gave the study
back for the CSG and the ceiling's complement (D-239) for the ceiling, but not for the
décote or the IR scale: −0.061 against +0.261 points, +0.008 against +0.299. The cause:
the frozen view passed the aged view's uprating key to the EMTR caches, so the two views of
a year shared one file, and whichever was priced first wrote what both read. The annual
path prices the frozen view first, so its aged view read the frozen frame's marginal rates
every year; in 2026 the frozen view set its reform rates beside an aged baseline on disk,
and 98 % of households' rates moved under a décote. Since `b8093f4` (D-234), it touched
C1 and C7 only: every committed exploration's frozen view, and D-236's committed annual
CSG path; not the explorer's aged view, corners or verdicts. Fixed: the frozen view keys
on the vintage, and every cache file carries the fingerprint of the frame it was computed
on and serves no other (keys unchanged, D-226). The four paths run again on D-276's
commit; D-275's prognosis is graded on them in D-277.
The ninth 2026-10-27 update added D-275: the study on the annual path, its first part.
With behaviour or the loop, `impots predictif` now gives Δb at its last year at θ and at
every corner of the θ box, in both views and under each persistence, twice: every year
priced, and the first year alone carried as the explorer carries it, on the same pass. No
pass more. Δb at θ outside its corners is refused, the report's schema holds the box to
the paths, and the report names its commit, whether `src/` differed, and where it ran
(`--ou`). The study's nearest bundle of each instrument of D-237 (CSG at 6.7 %, the
ceiling at 3.5 SMIC, the décote at 0.4, the IR scale at 0.99) is preregistered on the
annual path under `etude/annuel/`, built from the committed reports by
`scripts/etude_annuelle.py`, in the study's frame field for field, with a prognosis
written before its 80 passes: the carry redone on the same pass gives the study back; the
frozen view is 0.86 to 0.89 times the carry; aged, the CSG 0.96 to 0.99, the IR scale 1.05 to
1.15 (frozen thresholds), the décote 0.80 to 0.97 and the ceiling 0.65 to 0.90 (frozen
SMIC); no verdict changes. The passes run next, then D-276 renders them.
The eighth 2026-10-27 update added D-274: the study read at θ = 0 and θ = 1, without a
pass. In the aged view, the box's corner where every row is at 0 is Δb at θ = 0, and the
one where every row is at 1 is Δb at θ = 1: every row a channel reads answers to the same
knobs as its siblings, and the chain reads no θ but the multiplier's. The study page,
`docs/PREDICTIF_ETUDE.md`, renders both for its fourteen reports, in a new section before
what the study does not say. At θ = 0 no bundle lowers the 2035 debt. At θ = 1 under
« tenu », every bundle of the CSG, the décote, the IR scale, the ceiling as a uniform cut
and both PFU readings does; under « éteint », one PFU bundle of four, the one D-253
replaces. The targeted curve, the study's ceiling and the IS do not move with θ. The
frozen view and the indices are not read at θ = 0 or 1: that would take passes. Twelve
page tests and two explorer tests.
The seventh 2026-10-27 update added D-273: the annual path, `impots predictif`, prices a
firm reform alone with behaviour asked instead of refusing it. The command carries the
simulator's `behaviour_asked` flag to each year, and `annuel.build` prices a flagged year
without channel inputs, its band and θ line saying no household channel reads the reform.
A year without inputs or flag is still refused, and years of both kinds side by side are.
The θ line no longer says « vue mécanique » for such a report, in the command or on the
page. On the real firm vintage, the CVAE at half over ten years runs in under a minute and
gives D-254's mechanical paths to the last digit. Two of the guard sweep's manual mutations
had gone stale with D-268 and are re-anchored; seven hand mutants killed.
The sixth 2026-10-27 update added D-272: the curve replayed with the reconciled C11 has run
on its preregistration commit, `fd83fce`, and `docs/PREDICTIF_ETUDE.md` renders it in its
own section. No bundle lowers the 2035 debt, at θ = ½ or at any of its 32 corners: Δb is
+0.196 to +1.372 point for the `t_delta` and +0.159 to +1.585 for the floor, C11 bringing
back 36.69 % and 32.68 % of the cut. Of D-271's seven points, three hold, three hold to the
thousandth, and one misses: C2's jobs fall 0.30 % (13 368 against 13 408), measured as
D-269's own weights, which D-269 had put at a few ten-thousandths. The committed curve and
its first replays count C2 at the households' mean weights and are not replayed.
Eighteen hand mutants of the page script killed, one after a test was added for it.
The fifth 2026-10-27 update added D-271: the curve's two buttons replayed with the
reconciled C11, preregistered before their passes under
`etude/courbe_autofinancement_mesure/`. The prognosis, from the replays of D-265 and D-267
and C2's reading scaled by 10 032 / 12 000: at θ = ½, C11 brings back 36.71 % of each
`t_delta` bundle and 32.68 % of each floor bundle, so Δb is 0.6329 and 0.6732 times the
curve's, +0.196 to +1.371 and +0.158 to +1.585 point, and no corner falls below zero. The
searches run next, then D-272 renders them.
The fourth 2026-10-27 update added D-270, the reconciliation of two lines of work. From
D-255 on, two sessions built Phase 11's M5 apart: main's D-256 to D-258 (C11 with a 30 %
centre and the value of a SMIC job measured on the engine, the curve replayed with it,
C7's weights) and a branch's D-259 to D-269, renumbered a seventh time (C2 at each
earner's own labour cost, the narrow band, C11 at the owner's midpoint, the curve's two
buttons replayed with it, D-251's labels). The merge keeps the branch's C11 and the study
page it renders, and takes from main the measured value of a job, 10 032 € in 2026 rather
than the Trésor-Éco's 12 000 € of 2009, C11's refusals on a mixed cut or a balance row
for the targeted variant, and C7's weights. Main's replay of D-257 leaves the page and the
tree; its requests and reports stay at `a203847`. The page's C11 replays were counted at
12 000 € a job: the curve is replayed next with the reconciled channel, preregistered.
The eleventh 2026-10-26 update added D-269, the merge of main's D-255, which found C2's
dilution apart and fixed it at each person's own weight with the household's rate. The
merge keeps both: each earner at their own labour cost (D-261) and their own weight in the
run, which `persons` now carries; the narrow band reads the same. The committed passes used
the households' mean weights, a few ten-thousandths off; they are not replayed. D-255's
page note no longer shows: the page renders the replays counted with the fix, and main's
test of it now says so. Three hand mutants killed.
The tenth 2026-10-26 update added D-268: D-251's two labels. A firm reform alone with
behaviour asked no longer reads « Comportement non demandé » in the band, its θ line and
the C2 and C7 indices: the first-year pass says behaviour was asked, and the chain and the
indices say no household channel reads a firm knob. The firm-layer indices of a household
reform say the reform sets no firm knob, not that the path prices only the population's.
Reports already drawn keep their text. The predictive example, which missed C11's open
row since D-263, is re-rendered: its θ list alone changes. Twelve hand mutants killed.
The ninth 2026-10-26 update added D-267: the floor replayed with C11 has run on its
preregistration commit, `2002304`, and the page renders it in its own section after the
`t_delta`'s, which is unchanged to the byte. Self-financing shrinks the curve's answer for
the floor too without turning it: Δb is 0.6679 times the curve's, +0.157 to +1.573 point
at θ = ½, and no corner falls below zero, the lowest +0.094 to +0.942. Per billion at
θ = ½, the floor leaves 0.206 point of debt in 2035 and the `t_delta` 0.191. The control
gives the curve back (largest gap 8.9e-17). Every point of D-266's prognosis held, to the
thousandth. Thirty-three hand mutants of the page script killed.
The eighth 2026-10-26 update added D-266: the curve's floor `t_min` replayed with C11,
preregistered before its passes, under its own directory,
`etude/courbe_autofinancement_plancher/`. The prognosis: C11 brings back 33.2 % of each
bundle at θ = ½, so Δb is 0.668 times the curve's, +0.157 to +1.573 point, and no corner
falls below zero, the lowest, at the Trésor-Éco's 60 %, +0.094 to +0.942. The control is
the `t_delta`'s. The replay runs next, then D-267 renders both replays.
The seventh 2026-10-26 update added D-265: the curve's `t_delta` replayed with C11 has run on
its preregistration commit, `847f519`, and `docs/PREDICTIF_ETUDE.md` renders it in its
own section. Self-financing shrinks D-242's answer without turning it: Δb is 0.6197 times
the curve's at each bundle, +0.192 to +1.343 point at θ = ½, and none of the 32 corners
falls below zero, the lowest, at the Trésor-Éco's 60 %, +0.124 to +0.867. The control
gives the curve back: its costs to the euro, 0.4 times its Δb at the sixteen corners
where the weight is 1 (largest gap 1.3e-16), C2's and Mésange's jobs alike. Every point
of D-264's prognosis held, to the thousandth. Twenty-five hand mutants of the page script
killed.
The sixth 2026-10-26 update added D-264: the curve's `t_delta` replayed with C11, its
self-financing, preregistered before its passes. The request is the curve's, field for
field, under `etude/courbe_autofinancement/`; only the code differs. The prognosis: C11
brings back 38.0 % of each bundle at θ = ½, so Δb is 0.620 times the curve's, +0.192 to
+1.343 point, and no bundle lowers the debt at any θ: at most 60 % comes back. The
control: the curve's costs to the euro, and at the sixteen corners where the weight is 1,
0.4 times the curve's Δb. The replay runs next, then D-265.
The fifth 2026-10-26 update added D-259 to D-263. C2's gap to the CAE came from the chain:
it read 15 % of the employees, the quick tier's households at the whole frame's weights
(D-259), and lent each employee the change in their household's labour cost, which gave
the 2026 ceiling 1 317 jobs for a cut above 3 SMIC where C2 does not respond (D-261). Each
employee now reads their own labour cost, off the run's persons; the narrow band reads
the same, and flags both threshold cases at 100 % (D-260, D-261). C2 counts 13 380 jobs
per billion for the `t_delta` and 5 348 for the floor, against 1 555 and 748; the rest of
the gap to the CAE, a factor 1.7, is the elasticity, the knob's spread and C2's profile.
The curve, the study and the ceiling's complement were replayed on their own commits with
C2's fixes alone, and give back every cost, Δb and corner; only the jobs index moves
(D-261, D-262). Then M5 (D-263): the owner chose C2's reading at θ = 0 and the Trésor-Éco
n° 97's 60 % at θ = 1, and C11 brings that share of a targeted cut back into the
receipts, only where Mésange's targeted variant has no balance row. On the study's pass,
11.8 %, 38.0 % and 60 % of a `t_delta` cut at θ = 0, ½ and 1; 4.8 %, 33.2 % and 60 % for
the floor. No more than 60 % ever comes back: without a loop, a targeted cut does not pay
for itself at any θ. Its three rows were read on the PDF by an adversarial pass, which
added a refusal for a negative reading.
The fourth 2026-10-26 update added D-255: C2's gap is explained, and it was the chain's.
`_employer_inputs` took every earner of the whole frame at the frame's weights, with a cost
change only for the households the pass had priced, one in ten on the quick tier: the jobs
near the SMIC came out 5.8 to 6.5 times too low. The earners are now those of the run's
households, each at the weight the subsample gives them. At the study's first bundles the
`t_delta` counts 9 936 jobs per bn (1 555 before), the floor 4 830 (748), the plafond 738
(128); costs and debt do not move, C2 being an index. What is left of the gap with the
CAE is C2's own profile: at −0.5, a cut landing wholly at the SMIC gives 22 480 jobs per
bn, the CAE's figure. At 12 000 € per job, C2 now says 5.8 to 11.9 % self-financing, not
0.9 to 1.9 %; R5 is still the owner's. The study page keeps its passes' C2 figures and says
beside each that they were counted before D-255. Nine hand mutants killed.
The third 2026-10-26 update added D-254: the CVAE has a knob for its whole schedule, and
is priced on the annual path. `cvae_echelle` scales the year's ceiling, brackets and
dégrèvement together, as the law moves them; it is read back against the law, and finds
nothing to scale once the CVAE is abolished in 2030. The carried path — `/predictif/
simulate` and the explorer — now refuses a firm knob whose law moves within its horizon,
the CVAE from 2028, and points to `impots predictif`. Advancing the abolition to 2026
costs 11.1 bn over 2026–2029 and leaves the 2035 debt 0.32 point higher (aged view); the
carry would have said 1.10. Halving the schedule: 5.6 bn, +0.16 point. No loop: the CVAE
has no Mésange variant. The firm layer likely understates the CVAE by about two fifths.
C4 now says an abolition and a year without the tax instead of failing. Sixteen hand
mutants killed.
The second 2026-10-26 update added D-253: the PFU replay has run on its preregistration
commit, `80a7405`, and `docs/PREDICTIF_ETUDE.md` renders it in its own section. With the
wage shift, no PFU bundle lowers the 2035 debt at θ = ½ any more: +0.05 to +0.22 point
under « tenu », against −0.03 to −0.05 in D-251, and +0.16 to +0.61 under « éteint ».
D-251's sign has turned: at one point, the shifted wages take back 0.27 of C10's 0.37 bn.
Only the corners where the multiplier is 1 still fall, 12 or 13 of 32 under « tenu ». At
no shift, the replay gives the wider menu back to the last figure. Every point of D-252's
prognosis held, to the thousandth. Thirteen hand mutants of the page script killed.
So no cut on the study's menu lowers the debt at θ = ½ under these hypotheses.
The first 2026-10-26 update added D-252: C10 now counts the wage the firm owners stop paying
themselves when their dividends rise, and the wider menu's PFU is replayed with it,
preregistered before its pass. The shift is a new row, 0 to 0.519 euro of taxable wage
per euro of dividend, centred on 0.309, read from Table 2B of Bach et al. Each euro
shifted takes back 0.7266 € in 2026: 1.1406 € of levies less the IS on the profit it
becomes, both measured on the engine at six PASS. The verifier first returned WRONG, on
the table's sample (the wealth-tax payers, not the top of the stable income), then
SCOPE_PROBLEM on the repaired row. The prognosis: under « tenu », no PFU bundle lowers the
debt at θ = ½ any more, +0.05 to +0.22 point, and D-251's sign turns; only corners where
the multiplier is 1 still fall. Eighteen hand mutants killed. The replay runs next (D-253).
The sixth 2026-10-25 update added D-251, the second step of M6: the study on the wider
menu has run on its preregistration commit, `ca6288d`, and `docs/PREDICTIF_ETUDE.md`
renders it in its own section. An IS cut lowers the 2035 debt for no θ: 0.30887 point per
billion of first-year cost, +0.26 to +3.39 points, no loop, the GDP effect beside it. A
PFU cut lowers it at θ = ½ under « tenu », at each of its four bundles, by 0.03 to 0.05
point: the first bundle of the whole study to meet the target at θ = ½. None is robust,
only the corners where the multiplier is 1 fall, and the sign rests on what C10 leaves
out: the wage shift would turn it at a cost above 29 % to 10 % of the wages it moves.
Under « éteint », +0.08 to +0.35. The cut goes to the top decile (197 € a household). The
four controls give the study back to the last figure. Every point of D-250's prognosis
held. Fourteen hand mutants of the page script killed.
The fifth 2026-10-25 update added D-250, the first step of Phase 11's M6: the study on
the wider menu is preregistered before any of its passes. Two new instruments, four
bundles each: the IS normal rate, from 25 % down to 21.75 %, and the PFU, from 12.8 %
down to 8.8 %, inside C10's support. The study's four instruments are replayed as they
are, as controls. Left out, with reasons: the CVAE, which the law abolishes in 2030
while the explorer carries the first year's cost ten years, and whose one rate knob
moves the top band only; the t_delta's self-financing, which waits on M5. What the code
got first: the CDHR is now a receipt of the ledger. openfisca takes it out of disposable
income but not out of `ir`, and with imputed capital it takes back 18 % of a one-point
PFU cut in 2026 (0.693 bn against 0.842), so the ledger refused the pass. Its holders'
dividends, 10.2 of 53.1 bn, leave C10's base. This corrects D-249's 2026 row. C8 is read
in the chain for an IS cut. The prognosis: no IS bundle lowers the debt; under « tenu »,
every PFU bundle lowers it by about 0.03 point at θ = ½, only at the corners where the
multiplier is 1, and on a sign the uncounted wage shift could turn. 226 mutations, 225
killed, one equivalent.
The fourth 2026-10-25 update added D-249, Phase 11's M4: the PFU has its knob, read back
(guard 9), a household can declare capital income, and the dividends' response is channel
C10, in the receipts. Its source is Bach et al. (PSE WP 2019-70 v2): elasticities to the
net-of-tax rate of 2.5 (firm owners, 2018) to 3.2 (2013), 0 to 2.4 for the others, and the
firm owners' share of declared dividends, 73.8 to 80.0 % in 2018–2021, read off Figure 2d's
vector drawing and checked against panel (b) and the text's 9 bn. A one-point cut costs
0.79 bn statically; C10 brings back 0.38 to 0.63 bn (θ = 0 to 1), half at θ = ½. Not
counted, and each lowers that: the 0.31 € of wage the owners pay themselves less per euro
of dividend, and the future plus-values. The social levies are measured, 18.6 % from 2026.
The capital is imputed whenever the reform moves the PFU, and ages with the frame on the
wage index. 40 hand mutants killed; the adversarial pass returned three SCOPE_PROBLEMs.
The third 2026-10-25 update added D-248: the owner had F1b built, and capital income is
imputed, opt-in (`impute_capital`, `--impute-capital`). The PFU's base comes from DGFiP n°
41's hors-barème tax by fractile of RFR per part, CEHR stripped, over the law's 12.8 %;
the 2042 boxes split it (62 % dividends, 23 % gains) and their total, 80.69 bn, gives
back the derived 80.63. Every foyer of a band gets the band's base, times France's foyers
per ménage over the population's (×1.17): the population holds 15 % fewer foyers. On the
full population the PFU owed is 10.26 bn against 10.32, the social levies 13.79 bn (a
new receipt), the IR +11.8 bn with the CEHR; benefits fall 0.73 bn on 20 000 ménages. A
foyer under the 61 € collection threshold pays none of its PFU. Refused beside it: another
year (the base is not aged) and the top-tail rake, which would cut wages 5.4 % to make room
for the capital. 28 hand mutants killed.
The second 2026-10-25 update added D-247, Phase 11's M3: it opens no index. Both conditions
M0 fixed were computed or read on the files, and neither holds. The OECD's effective-rate
method (`entreprises/taux_effectifs.py`, parameters read off the annex, France's 2025
rates manifested from the OECD's API) gives back buildings, inventories and software
within a tenth of a point, but not the tangibles, whose five subgroups share one
published allowance: the composite EMTR comes out 15.62 against 14.97, so the national
entry index (Da Rin et al.) is refused. The two gaps stand in the ratio a varying
allowance gives (8.88 against 8.99): the parameters are missing, not the method. The
authors' own EATR needs the EY guide and STAN margins, which the project lacks. The
investment index stays closed: equation (6) sits around reference values the paper does
not print, and figure A E.1 is a picture. Guard 7 is in: the IS's GDP effect plus
investment or entry is refused by name. The sweep holds 219 mutations, 218 killed.
The first 2026-10-25 update added D-246, Phase 11's M2. The IS on growth is a store row
read off Gechert and Heimberger's PDF (θ = 0 at −0.0001, θ = 1 at 0.019, θ = ½ at 0.00945 point a
year per IS point cut), with its rank, countries and years, and the store now refuses an
international row without them or a lower rank beside a higher one. Its index, `pib_is`,
is a ten-year ramp (0.0945 % of GDP at ten years at θ = ½), held outside the debt by
D-218. The elasticity loop is refused by computation: read off DP 098, 0.585 or 0.630,
it misses Mésange's own ratio by more than a quarter at 9 or 8 of the 15 variant-horizon
pairs, the employer contributions and VAT at every horizon. The aged firm view follows
nominal GDP from the 2023 vintage (×1.087 in 2026, ×1.421 in 2035 at 1 % real and 2 %
prices); a vintage without a year is refused. `impots predictif` takes a scenario's
`firm_reform`, by layer: one IS point alone costs 3.10 Md€ frozen and 3.38 aged in 2026,
and leaves the debt 0.75 and 0.93 point higher in 2035, in 24 seconds. The real run found
two defects, fixed: the annual report did not name the firm layer's conventions, and two
closed-channel reasons still denied that the trajectory prices the IS.
The third 2026-10-24 update added D-245, Phase 11's M0: eleven documents manifested and
read on file, `docs/M0_PHASE11.md`, two adversarial passes. Fixed: the IS on growth
(Gechert and Heimberger: θ = 0 at the bias-corrected centre, no effect; θ = 1 at the raw
centre, 0.019 point of growth a year per IS point; a ten-year ramp) and firm entry (Da
Rin et al., 0.043 to 0.356 point per EATR point). Closed, with reasons: the elasticity
loop fails its variant-by-variant cross-check against Mésange at all three horizons, so
the IS has no loop and, by D-218, its GDP effect stays an index outside the debt path; the
investment index opens in M3 only on the OECD's equation (6), once its decomposition is
reproduced for France. Left to the owner: the self-financing of targeted cuts, which
French sources put anywhere from 1 % (C2's jobs) to 60 % (Trésor-Éco n° 97); D-242 holds
until then. C2's job count, fifteen times below the CAE's at a similar elasticity, was
checked on a population pass and was diluted by the subsample (D-255): corrected, C2 says
5.8 to 11.9 %.
The second 2026-10-24 update adds D-244, Phase 11's M1: a firm reform enters the
predictive chain. `/predictif/simulate` takes a `firm_reform`, and `impots exploration` a
`firm_base` and firm knobs in its grid, alone or beside the households' reform. The first
year's cost is the sum of the two layers, each named, and a response whose cost is not
that sum is refused. A firm reform alone runs no population pass; its taxes have no
Mésange variant, so the loop is said absent, not zero; the CIR stays out (D-222). One IS
point, 25 to 24 %, costs 3.10 Md€ in 2026 on the 2023 firm population and 2.73 Md€ from
2027, once the CEBGE has lapsed. Two conventions are named in the note: the firm
population is not aged, so the same figure stands in both views, and the IS is counted by
exercise. The aged firm view and the annual path, `impots predictif`, go to M2. The sweep
holds 179 mutations, 178 killed, 1 equivalent.
The first 2026-10-24 update added D-243 with its spec. The owner asked where the
project stands against the finished product. The answer, in orders of magnitude: about
half way; the biggest hole is half the owner's question, firms and startups, on which
the machine says almost nothing. The owner confirmed the objective (D-213), named the
finished product as both an argued answer and an online tool others use, and allowed
published international ranges where no French estimate exists, under the seven
conditions of the spec's §2. The roadmap is reordered:
- Phase 11 puts firms, startups and capital into the chain: the IS on GDP with a loop,
  investment and creations as national indices, capital income and the PFU, and the
  self-financing of targeted contribution cuts; then the study is asked again.
- Phase 12 tests the chain on past reforms.
- Phase 13 is the online product.
Nothing is built yet; M0 reads seven documents first.
The third 2026-10-23 update added D-242: the answer of the study replayed with the 2026
curve. Both searches ran on the preregistration's commit, `893e4de`: eight bundles,
sixteen passes. No cut of the curve lowers the debt in 2035, for no θ: the floor costs
0.76 to 7.62 Md€ in 2026 and leaves +0.24 to +2.35 points, the `t_delta` 1.00 to
7.01 Md€ and +0.31 to +2.17 points, the same under both persistences, each θ box a
single point. Δb is 0.30887 point per billion of first-year cost, the ceiling's in the
study: nothing but the cost enters, since the loop is absent (no balance row for the
targeted variant) and the jobs do not reach receipts. All six forecast points hold;
per billion, the `t_delta` makes 2.08 times the floor's jobs near the SMIC (C2). The
frozen view prices the `t_delta` 9 % above the aged one. `docs/PREDICTIF_ETUDE.md` has
the section, its loader eight refusals, each seen failing on a mutation.
The second 2026-10-23 update added D-241: the study is replayed with the 2026 curve, and
preregistered first. Two requests under `etude/courbe/`, on the study's frame field for
field: the floor `t_min` from 2 % to 2.1, 2.4, 2.7 and 3 % (0.76 to 7.62 Md€), and the
`t_delta` from 37.81 % to 38.31, 39.31, 40.31 and 41.31 % (about 1 to 7 Md€), committed with
the forecast before any pass. The population carries no firm size, so every employee is in a
firm under 50: the grid walks that `t_delta`, and the one over 50 reaches no one (0 €,
measured). The forecast: no cut lowers the debt in 2035, for no θ, because the shock falls
under Mésange's targeted variant, which has no balance row, and the jobs C2 counts do not
enter receipts; Δb is the cost carried, 0.3089 point per billion as for the ceiling. The
result will be D-242.
The first 2026-10-23 update added D-240: knobs for the 2026 réduction générale's curve, the
floor `allegement_general_t_min` and the two `t_delta` (under and over 50 employees). Each
writes its child of the tree, read back by the engine; before 2026 each is refused by name,
the refusal naming the rates that then govern, and an old rate refused in 2026 now names the
knob that replaced it. One point on the floor costs 7.62 Md€ in 2026, one point on both
`t_delta` 2.00 Md€ (aged view, mechanical). Their shock goes to Mésange's targeted variant,
rightly this time, which prints no balance row: the loop is absent for them, and said so.
The page's employer panel has the two fields.
The fifth 2026-10-21 update added D-239: the réduction générale's ceiling is reclassed. From
the 2026 refonte the ceiling is only the exit threshold of the 2 % floor, so raising it
relieves wages above 3 SMIC, not low wages; from `REFONTE_YEAR`, held against openfisca's
tree, its shock goes to Mésange's uniform variant, which has a balance row, instead of the
targeted one, which has none. Before 2026 and for the bandeaux nothing changes, nor does the
CICE validation (D-227). Replayed outside the preregistration, with the study's request and
costs to the euro: no raise lowers the debt in 2035 at θ = ½, +0.47 to +1.48 points under
« éteint », +0.13 to +0.43 under « tenu », where the corners with the multiplier at 1 go
below zero, as for the other three instruments. The study page carries it in its own
section. The sweep holds 167 mutations, 166 killed.
The fourth 2026-10-21 update added D-237 and D-238, Phase 10's M4: **the study is done**,
its gate (`make full`) the owner's. The question, « quelles baisses d'impôt font baisser la
dette en 2035, et pour quels θ ? », was preregistered before any pass (D-237): four
requests under `etude/`, sixteen bundles of the CSG on earnings, the réduction générale's
ceiling, the décote's rate and the IR scale (`ir_bareme_echelle`, a named transformation),
and a seven-point forecast. The answer (D-238, `docs/PREDICTIF_ETUDE.md`): at θ = ½, no cut
lowers the debt in 2035, under either persistence or view; +0.23 to +2.82 points under
« éteint » with no corner below zero, +0.08 to +1.20 under « tenu », where exactly the
corners with the macro multiplier at 1 go below zero, whatever the other θ. The forecast
held. A finding: the ceiling falls under Mésange's targeted employer variant, which prints
no balance row, so its loop is ABSENT, not zero, and the classing of a 2026 ceiling raise
as a low-wage cut is to be revisited in its own entry. The reports now carry what the
chain lacks; a second round, on `e0c3d7f`, gives the first back figure for figure, the
first kept under `reports/etude_premier_tour/`. The sweep holds 166 mutations, 165 killed.
The third 2026-10-21 update added D-236, Phase 10's M3: `impots predictif` carries
behaviour and the loop (`--behavioural`, `--macro`, `--persistence`). Each year is priced
whole through the simulator's own pass, `_price_first_year`, in both views: its cost, the
channels' inputs and its impulse, so receipts at θ are read year by year and the loop
superposes one Mésange impulse per year. Past three years with no persistence named, both
scenarios stand side by side and the report has no path of its own (D-230). The command
refuses before any pass the « indexe » reference, another sample or vintage than the
simulator's, and a persistence without the loop. A D-228 bug found on the way: the
example snapshot sat under `predictif_*.json`, so `GET /predictif` listed a report its
schema refused and the page, which opened only the first name, showed no annual report;
it is renamed, and the page now draws every report listed. A real run, half a point of
deductible CSG from 2026 to 2029 at θ = ½: 4.41 Md€ in 2026 (the exploration's figure,
to the euro), and the debt gap reaches +0.354 point in 2029 if the macro effect dies,
+0.111 if it holds. Eight passes, fourteen minutes, 6.1 GB. The sweep holds 150
mutations, 149 killed, one equivalent.
The second 2026-10-21 update added D-235, Phase 10's M2: the explorations are read back.
`GET /explorations` and `GET /explorations/{name}` serve the reports, read only, through
`ExplorationReport`, which refuses eight reports a reader would misread (a candidate
without its θ verdict, « none » without the closest bundle, a bundle missing, no commit…)
and answers 500 with the reason rather than show one in part. Each bundle now carries its
first-year mechanical cost in both views: a point of deductible CSG costs 8.81 Md€ in
2026 on the aged population. The page has a panel: the question first, one table per
persistence search, cost, debt gaps, θ box and verdict per bundle, the closest when none
holds, the commit. The sweep holds 134 mutations, 133 killed, one equivalent.
The first 2026-10-21 update added D-233 and D-234: **Phase 10 is open**, to make the owner's
question askable (`docs/PHASE10_SPEC.md`), and its M1 is in. `impots exploration
<request.json>` runs D-224's conditional explorer from a validated request file, pricing
each bundle in both views through `/predictif/simulate`'s own hypotheses and first-year
pass (a test holds the two equal), both persistence scenarios from one pass per bundle and
view, into `reports/exploration_<name>.json`, which names its commit and holds every
bundle evaluated. A first real run, two cuts of the deductible CSG on earnings: neither
lowers the debt in 2035 at θ = ½ (+2.26 and +1.13 points under « éteint », +0.83 and
+0.42 under « tenu »); under « tenu » the sixteen corners with the strongest multiplier
lower it. The guard sweep holds 117 mutations, 116 killed, one equivalent.
The third 2026-10-20 update added D-232: `impots data fetch` now trusts OpenSSL's default
store completed by `certifi`'s, so the two downloads D-231 had to rerun by hand on the
owner's Mac pass on their own. Their roots, GlobalSign Root R46 and Sectigo R46, are in
`certifi` and missing from that store; the failure was reproduced against the real
hosts, word for word, with a store stripped of those two roots. `SSL_CERT_FILE` is still
read, and the check stays whole; four loopback TLS tests hold all three.
The second 2026-10-20 update added D-231: **Phase 9 is closed.** The owner ran `make full`
on `7cce463`, D-230's merge, in a fresh clone: PASS, 2 475 passed, 109 skipped, 102 min
41 s. It is the first whole-suite pass since D-204's commit, so it also covers D-205 to
D-212, the pension recalibration among them. Of the Phase 9 tests, only the two CIR
tests that read the Voies et moyens tome II can have skipped: that file is neither in the
`tests` profile nor among the twelve Phase 9 sources. On macOS 26.2, Homebrew's Python
3.11 is broken (its `pyexpat` needs a newer expat than the system's), so the venv runs on
a uv-managed 3.11.16; that Python reads OpenSSL's certificate store rather than the
keychain, and two downloads were rerun outside it, `fetch` checking both against the
manifest.
The first 2026-10-20 update added D-230: the owner's two choices left open by D-218. Past three
years with the loop and no persistence named, `/predictif/simulate` no longer refuses: it
computes « éteint » and « tenu » from the one population pass and returns them in
`side_by_side`, the response carrying no path of its own so that neither reads as the
lead; the page draws one table per scenario. The `multiplier_by_instrument` row is
reopened: its 1.0 linearity bound is kept, written now as the project's choice (the
document sets no threshold, and folio 108 says « quelques points de PIB »), and box 15
matches the sum of the VAT and employer-contribution variants to one unit of the last
printed digit, not « au centime ». An independent adversarial pass confirmed the first
and found three scope errors in the second, all corrected. The guard sweep has 103
mutations, 102 killed, one equivalent.
The twelfth 2026-10-19 update added D-229, M6's fifth step: the guard sweep.
`scripts/sweep_gardes_phase9.py` reads its catalogue from the code — every `raise` of
`predictif/`, of the two debt scenario modules, of D-224's explorer additions and of the
predictive API and command, plus fourteen guards written by hand (§2.4's guards 1 and 4
to 7, the page) — mutates each guard in turn and runs the tests that must kill it. The
first pass: 98 mutations, 27 survivors, among them a reform's priced years past the
horizon dropped without a word, a macro response of zero for an impulse with no
instrument, six API translations never exercised, and the chain's absences held to no
reason. Each survivor got a kill test seen failing on its mutation, or, once, a named
equivalence; `Trajectoire` now refuses an absence without its reason. The second pass,
on the commit with the tests, kills every mutation but that one, 98 of 99.
`tests/test_gardes_phase9.py` refuses a report that does not name every guard of today's
catalogue, so a guard added later fails until the sweep (`--missing`) has run on it.
The eleventh 2026-10-19 update added D-228, M6's fourth step: §9.4's worked example,
`docs/PREDICTIF_EXEMPLE.md`, which says it illustrates the machinery and recommends
nothing. The first income-tax bracket goes from 11 % to 10 % in 2026, 4.84 bn on the aged
population, 4.80 bn with behaviour at θ = ½. In 2035 the debt gap is +1.30 point of GDP
under frozen spending with the macro effect switched off after three years (box +1.13 to
+1.47), +0.54 with it held (box −0.20 to +1.28: the sign depends on θ) and +1.48 under a
constant spending share, where the loop does not apply; mechanical +1.50 everywhere,
behaviour −0.01. Persistence weighs more than everything else, and at the corner where
the multiplier is one IMK standard deviation above Mésange's centre the held feedback
repays the cut. `scripts/write_predictif_exemple.py` prices the first year once
(`--price`, three minutes, refused on an uncommitted `src/`), runs the chain under each
scenario and at every corner, and renders the page from `reports/exemple_predictif.json`
alone; the tests hold the page to the file everywhere and the file to the chain where the
accounts and Mésange are readable.
The tenth 2026-10-19 update added D-227, M6's third step: §9's coherence and the
preregistered containment. The rule — both Mésange variants of the CICE, jobs at three
years, the θ box must contain 100 000 to 400 000 and θ = ½ fall inside — was committed and
pushed before any number, with the expectation that it might fail. It passes: 31 200 to
443 300 FTE (uniform), 57 700 to 601 800 (targeted), centres 237 300 and 329 700. The
reason is recorded with it: the IMK standard deviation is almost the size of Mésange's
centre, so containment is weak evidence and the centre carries the test.
`predictif/validation.py` refuses a case never committed, one whose first commit already
held its outcome, or one whose rule moved. A null reform is null at every θ with
behaviour and loop, and the loop's GDP and balance come from one Mésange table. The entry
was written as D-225 and took D-227 when D-225 and D-226 reached `main` first.
The ninth 2026-10-19 update added D-225: the page names the fast version's population
view above its table, « vieillie », and shows its `population_note` under it, the
uprating caveat included. The fast version's entry took D-225 at the same time and
becomes D-226, every reference with it.
The eighth 2026-10-19 update added D-226: the fast version of `/predictif/simulate` now
prices its first year on the population aged to that year, « vieillie », the headline
of `impots predictif` and of the conditional explorer, by the owner's choice. It priced
the 2024 population as it is, and did not say so. The request gains a required
`uprating` block, the wage index and its source; prices are the growth scenario's. The
response names the view in `population_view` and carries the uprating caveat in
`population_note`. The EMTR caches now key on the uprating, so that the aged and the
as-built population never serve each other's marginal rates. The first-year cost rises
by roughly the measured gap, 5 to 9 %; the real run is the owner's.
The seventh 2026-10-19 update added D-224, M6's second step: the explorer searches the debt
at a fixed θ (§8). Its allowlist gains `dette_conditionnelle`, the reform's debt gap at
year T under named θ and scenarios, met from below; θ is required for it and refused for
the mechanical target, and no bound may name θ. Each candidate is re-read at the 2^K
corners of its θ box and marked « robuste » or « dépend de θ » with the first corner that
breaks it. `predictif/exploration.py` builds the evaluator from one population pass per
view and bundle. On a grid of CSG rates against −0,30 point of GDP in 2030, three bundles
meet the target at θ = ½ and none is robust: with the multiplier one IMK standard
deviation above Mésange's centre, the debt rises. The sixth 2026-10-19 update added D-223,
M6's first step: §7's indices.
`predictif/indices.py` holds a closed list of thirteen, each with its unit, its stage and
its source, grouped by whom they are for; an unknown index is refused by name and no index
may be added to another, the two employments (C2's persons, Mésange's full-time
equivalents) by their own reason. Three Mésange rows the reader already parsed —
consumption, business investment, real disposable income — enter the macro store after an
adversarial pass (SCOPE_PROBLEM, all 72 values exact); on its advice consumption and
investment follow the multiplier's θ like jobs, and only income, which holds the shock
itself, stays fixed at the centre, a departure from §7 recorded there. `/predictif/simulate`
carries the block and the page shows it; the trajectory gains the interest on the extra
debt. On D-220's CSG rise the indices give −0,23 % of consumption and −6 500 FTE in year
one, and 894 M€ of gross earnings lost to hours. The fifth 2026-10-19 update added D-222,
M5's last step. Two MESR GECIR publications are
now in the manifest, and D-154's gate on the CIR passes: the CIR is priced, with a banner,
on the créance of the 2019 millésime, 30 % below the 100 M€ threshold and 5 % above,
rebuilt from tableau 04 to within 0,09 % of the published 6 785 M€. A créance is not a
year's receipts, so the CIR has its own block in `/entreprises/simulate`, with the Voies
et Moyens dépense fiscale beside it, and stays out of `reform_cost`. §6.4 opens as C9, an
illustrative R&D index on the IPP's report n° 22 (« entre 0.8 et 1.4 »): an adversarial
pass returned SCOPE_PROBLEM, and the multiplier is now applied as a fixed point, since its
denominator already holds the induced créance, with m τ < 1 guarded. A cut of the full
rate to 25 % lowers the créance by 1 114,9 M€ and R&D by about 1,66 Md€. The
trajectory's closed-channel reasons for R&D and for company creations (the latter false
since D-221) now say why both stay out of it. The fourth 2026-10-19 update added D-221, M5's second
step. France Stratégie's 2023 final report on the capital-tax reforms, which M0 could
not reach (its address moved), is
manifested and read: it quantifies nothing for the IS and investment, which stay closed
with that reason. Its commissioned IPP study (report n° 47) does measure how company
creations respond to the taxation of profits, and §6.3 opens as C8: an illustrative
index, never revenue, for the IS normal rate only. The estimate is relative between
sectors and does not separate the IS from the flat tax, so its support is zero and its
range runs down to zero; one point of IS normal rate moves the creation rate by about
0,17 point. A channel's own band now carries the channel's unit rather than euros. The
third 2026-10-19 update added D-220, the first channel of Phase 9's M5: labour supply
reopens as C7, on the cells of Bargain, Orsini and Peichl (IZA DP 6735, now manifested)
that `behavioural/bop.py` reads out of the PDF. Four rows, one per group — women and men
in a couple, women and men alone — each a convention applied to the 1998 and 2001 cells:
own-wage plus cross-wage for a couple, the mean of the two years at the centre, the
envelope of the 95 % intervals widened for rounding. An adversarial pass returned
SCOPE_PROBLEM and its six repairs are in. C7 opens for the CSG on earnings only, on a
household sample the paper's own selection defines. A one-point rise of the deductible CSG
loses 384 M€ of its 8,37 Md€ to hours. The second 2026-10-19 update added D-219, Phase 9's
M4: neither missing multiplier opens.
The transfers rest on two IMK meta-analyses that disagree by a factor 2,5 on the width,
with no horizon profile and no balance row; Mésange 2017 has no corporate-tax variant and
no re-estimation has been published since. Both are shown closed on every trajectory, and
§5's two guards hold any future row: a transfers row loads only at `confidence: low`,
graded illustrative, and an IS delta receives no multiplier. The first 2026-10-19 update
added D-218, Phase 9's M3: the GDP → primary-balance loop read from
Mésange's « Solde primaire des APU » row, which an adversarial pass cleared with its
values exact and its scope repaired. The loop applies only under « Dépenses gelées en
volume », to the uniform fiscal variants, at one to three years, with a named persistence
scenario beyond and none by default. The reform's GDP divides its debt, and the macro
fan slice is computed from the multiplier's θ. The first real run found the shock builder
fed every population total, which had left the population endpoint's macro fan
unavailable for any costed reform; it now reads only the instruments. The sixth
2026-10-16 update added D-217,
Phase 9's M2: every open behavioural row declares
which end of its range θ = 1 designates, θ places each row through its published centre,
a pinned store runs the Phase 3 channels at θ unchanged, and the debt path's behaviour
slice becomes the θ box, read at its corners. No θ has a default — not the endpoint's,
the command's or the page's. The fifth added D-216, Phase 9's M1b: `impots predictif` prices every
year of the horizon on the frozen and the aged population and writes
`reports/predictif_<scenario>.json`, which `GET /predictif` serves; the page gains a
« Et la dette ? » panel whose scenario lists start empty. The fourth added D-215, Phase 9's M1: the chain reform → primary
balance → debt is linked (`predictif/chaine.py`, `dette/reference.py`), the spending rule
finally computes, growth and rate scenarios are named, and `POST /predictif/simulate`
serves the fast version (first projected year priced, later years carried as a share of
GDP, labelled). The third added D-214, Phase 9's reconnaissance (`docs/M0_PHASE9.md`):
Mésange's « Solde primaire des APU » row can carry the GDP → receipts loop, under
`gele_en_volume` only, for the fiscal variants, at one to three years, with the reform's
prices held. The second added D-213: the owner lifts the « no predictive model » rule
in favour of a conditional predictive layer, where every effect is set by a θ in [0, 1]
inside its published range, and `docs/PHASE9_SPEC.md` specifies it. The first added
D-212: with GitHub Actions out of runners and the owner carrying on without it, the
workflow runs on manual dispatch only. The fourth 2026-10-15
update added D-211: at the owner's request, the pension mass is
calibrated on the retirement boxes 1AS-1DS, 374,4 Md€, instead of the 400,4 Md€ of
« pensions et rentes ». The third added D-210: the 400,4 Md€ pension target decomposed box by
box; 26 Md€ of it are not retirement pensions, and without them art. 3 lands 1,8 % above
the annex. The second added D-209, the three candidate sources of the missing pension
foyers, which account for a quarter of art. 3's gap. The first added D-206 to D-208: `grade` refuses a comparator whose sign
contradicts its amount; art. 3's yield lands above the annex because the population's
pension mass sits on too few foyers; and a correction to D-205, whose cache fallback has
not yet run. The 2026-10-14 version it updates added D-204, the owner's full pass and the
three PLF 2027 registrations graded against the annex, and D-205, the CI cache fallback.
The 2026-10-06 version that one updated superseded the 2026-10-05 one, which stopped at
D-194.
D-195 to D-203 added the population skeleton's case T, case 7DG, a lone adult's
situation de famille, the home-help ceiling's increment for members over 65, the
population's case T on N-2 and N-1, the AAH of a pensioner left out of a spouse's ASPA,
alternating residence, adult dependants, and the MVA among a spouse's ASPA resources.
The 2026-10-05 version had superseded the 2026-10-01 one. That one kept its sections on
Phase 8, the CI and the PLF 2027 up to date, but it never described the household
calculator's arc, D-176 to D-194, and it counted 192 entries. It had itself superseded
the 2026-09-22 version, which predated D-158 to D-171. For any next session: read this,
`docs/CHARTER.md`, `docs/PHASE8_SPEC.md`, `docs/PHASE9_SPEC.md`, and the review file's last addenda
(`docs/REVIEW_2026-08-29.md`).

## Where the project stands, whole-arc

Seven weeks from the first audit, the tool prices household taxation exactly
(DGFiP-validated; niches, prestations, allègements as knobs), firms
(IS/CVAE/C3S/CEBGE on real DGFiP-Ésane cells), wealth (IFI exact, ISF revival,
backtested out-of-sample against IPP's 2017 tables), taxe foncière from the REI
at commune resolution, behavioural effects as bands on adversarially-verified
evidence, and a macro fan that refuses to be a number.

Phase 8 added the **policy laboratory** on top of that: a debt-dynamics spine
that refuses to draw a path without a named spending scenario, an aggregate
instrument engine for taxes with no population behind them, an auditable
coverage claim over the instrument universe, an objective explorer that hands
back candidates rather than an optimum, and a reindustrialization panel whose
defining feature is what it will not answer.

**Phase 8 is on `main`** since 2026-10-01: merge commit `1e12460` (PR #2), which
carries PR #1's 33 commits and `aa869dd`. Merged rather than squashed, so every
hash cited in this document, in `DECISIONS.md` and in the pass log is reachable
from `main`.

**Since 2026-10-02 the work has gone to the household calculator** (D-176 to D-203):
what a household can declare, and twenty-one places where this project corrects
openfisca's reading of the law. It has its own section below.

**2 584 tests at the last logged full pass** (`7cce463`, D-230's merge, run on
2026-10-20): 2 475 passed and 109 skipped, the skips being tests whose source files a
fresh clone does not fetch (D-204, D-231). It covers everything on `main`, Phase 9 and
D-205 to D-212 included. The CI `fast` job counted 1 781 passed,
120 skipped and 223 deselected on `50932a7` (D-200), and D-201 to D-203 add 98 tests. D-198 to D-203 ran
their own tests only, at the owner's request, and the CI `fast` job ran the suite on each
PR. The project also has fourteen replayable `verify_*.py` gate scripts and **297 decision
entries**, D-000 to D-296, recording every error in both directions.

## The household calculator, D-176 to D-203

**What a household can declare** (`api/schemas.py`):
- **per adult:**
  - the gross salary and the birth year;
  - the declared retirement pension (box 1AS, D-175, D-176);
  - the gross unemployment benefit (D-183);
  - a CDAPH incapacity rate and the RSDAE (D-184);
  - the invalidity card (D-188);
  - « fin de droits » for the ASS (D-189);
  - the declared invalidity pension (box 1AZ, D-190).
- **per child:** the birth year, and a disability: rate, establishment or care, AEEH
  complement category and card (D-191); alternating residence (D-201). From 20, a child
  at 80 % or more draws their own AAH, in a famille of their own (D-202).
- **per household:** besides the couple's status and case T, a lone adult's situation de
  famille, célibataire, divorcé ou veuf (D-197). A widowed parent gets the married parts
  and never case T. The persons in case R, card holders living under the roof (D-202).

The page sends every one of them (D-186, then each entry's own page change). Each entry
refuses, with a 422 naming the article, the combinations the engine would price wrong.
The builder also writes what the law derives from them: case 7DG, the home-help credit's
20 000 € ceiling, for a card or an AEEH complement in the household (D-196).

**Twenty-one corrections to openfisca** (`engine.corrections`). Each has a legal citation,
a measured defect, and a kill test that fails the day openfisca changes its mind.

| # | What | Law | Entry |
|---|---|---|---|
| 1 | the minimum deduction may not eat a pension | CGI art. 83, 3° | D-180 |
| 2 | the MVA goes to a full AAH, or to one beside a pension | CSS art. L. 821-1-2 | D-184 |
| 3 | the age of 62 for AAH holders | CSS art. L. 821-2 and L. 351-1-5 | D-185 |
| 4 | the AAH without the ASPA | CSS art. L. 821-1 | D-185 |
| 5 | the high-rent taper spares an AAH beneficiary | CCH art. D. 823-16 | D-187 |
| 6 | the art. 157 bis abatement doubled for a couple | CGI art. 157 bis | D-188 |
| 7 | the same abatement in the benefits' resources | CCH art. R. 822-4 | D-188 |
| 8 | the ASS counts the spouse's unemployment benefit | C. trav. art. R. 5423-2 | D-189 |
| 9 | the invalidity pension bears a pension's levies | CSS art. L. 136-8 and L. 137-41 | D-190 |
| 10 | the ASI of a lone beneficiary in a couple | CSS art. D. 815-19, 2° b | D-190 |
| 11 | each AEEH complement at its own category's rate | CSS art. D. 541-2 | D-191 |
| 12 | the ASS taxed as a salary | C. trav. art. L. 5428-1 | D-192 |
| 13 | the ASI beside a spouse at the ASPA | CSS art. D. 815-19, 2° c | D-194 |
| 14 | the ASPA beside a spouse at the ASI | CSS art. D. 815-1 | D-194 |
| 15 | the home-help ceiling raised for each member over 65 | CGI art. 199 sexdecies, 3 | D-198 |
| 16 | the AAH of a pensioner left out of a spouse's ASPA or ASI | CSS art. R. 815-22 | D-200 |
| 17 | the home-help increment halved for a shared child, not taken off | CGI art. 199 sexdecies, 3 | D-201 |
| 18 | the quotient caps beside a child in alternating residence | CGI art. 197, I, 2 | D-201 |
| 19 | no ASF for a child in alternating residence | CSS art. L. 523-1, I, 3° | D-201 |
| 20 | the first child's ceiling only beside a child | CGI art. 197, I, 2 | D-202 |
| 21 | the AAH's compléments counted as the AAH in a spouse's minimum | CSS art. R. 815-22 | D-203 |

D-193 found openfisca right: case T and the card's half-part stack, each under its own
ceiling. Fourteen tests pin it to the DGFiP's own figures. D-200 settled D-185's couple
question: without a pension, a spouse's AAH counts in the ASPA's resources, and D-185's
couple keeps its 18 943,38 €.

**What the owner has to know.**
- **`to_openfisca.WIRING` is « D-199 ».** Three changes move the population.
  - **D-188.** Correction 6 doubles the abatement for every couple whose two spouses
    are over 65, not only for card holders: on the fixture, 6 of 439 foyers lose
    1 398 € of RFR.
  - **D-195.** The skeleton no longer gives case T to a declarant who lives in a couple.
    On the full EEC, 444 such declarants lose a half-part: +47,1 M€ of income tax,
    weighted, and 10 773 more taxable foyers.
  - **D-199.** The population writes case T on N-2 and N-1 too, where the CSG rate on a
    pension or an unemployment benefit reads the parts: on the fixture, two pensioners'
    disposable income rises, by 839,58 € and 104,64 €. This one needs no rebuild.
  - **The population was rebuilt on 2026-10-14**, on the owner's machine, before the
    full pass and the PLF 2027 registrations (D-204). Nothing keys
    `population_2024.parquet` on the skeleton, so any older checkout still needs
    `impots population build`.
  - Corrections 2 to 5, 8 to 14 and 16 to 21 cannot reach the population: it declares
    no disability, no ASS, no invalidity pension, no alternating residence and no case R.
    Correction 15 reaches it only under a reform: its imputed home-help bases, 3 759,31 €
    at most, stay under the 12 000 € ceiling (D-198).
  - D-203 also pins the housing-aid amount the MVA reads, in the history both paths
    build. The fixture prices the same; a renting couple beside an AAH holder costs about
    5 s more at the full tier.
- **`PENSION_INVALIDITE_MINIMUM`** (correction 10) stops at January 2026. It needs a row
  every January from the Cnav circular, or correction 10 keeps the last amount.
- **Correction 14 rests on CSS art. D. 815-1 as the CNRACL applies it.** No Cnav text
  says how the ASPA is paid beside a spouse at the ASI (D-194).
- **Correction 16 applies the Cnav's list as published** (D-200), an owner's call. The
  first euro of a retirement pension takes an AAH holder's AAH out of the spouse's ASPA
  resources: 29 202,83 € of disposable income with 100 € of pension, 18 943,38 € without.
  Read narrowly, the ministerial letter of 1982 tied the exclusion to the AAH holder
  claiming the allocation supplémentaire.
- **Claiming the ASPA beside an AAH holder** (D-203), an owner's call. The engine never
  claims it (correction 4). From the generation born in 1955 the claim is the household's;
  for D-185's couple it would give about 5 000 € more, and less with a pension. Whether to
  show both figures is a product choice. A holder born before 1955 had to claim, which the
  engine does not model.
- **`aspa`, `ass` and `aeeh` are not in `STATE_TRANSFERS`** (D-186, D-189, D-191). That
  is to decide on a `make full`.
- **D-195's contradictory dwellings**, an owner's call: 89 foyers in a dwelling typed
  « famille monoparentale » whose reference answers « en couple ». Case T stays as it
  was, and a test pins the choice.
- **The upstream dossier** gains the openfisca-france defects these entries correct, the
  widowed parent's case T (D-193, D-197), the NaN tax of a `jeune_veuf` (D-197), the
  home-help increment of a case R dependant (D-198), and the RSA's at-charge test beside a
  child's AAH and the housing aid's strict 80 % (D-202).

## Verification, as it stands

* **Last logged full pass: `7cce463`, 2026-10-20 — PASS, 2 475 passed, 109 skipped,
  102 min 41 s**, on the owner's machine in a fresh clone, with the twelve Phase 9
  sources fetched on top of `make data` (D-231). The skips are data-absent skips; the
  Phase 9 tests that can skip there are the two CIR ones reading the Voies et moyens
  tome II. The two lines before it, `5b1ec10` and `05cc944` (D-204), had 116 skips; the
  `a9ea26f` one on 2026-09-25 had 3, on a machine holding every manifested file.
  Every line since the red `3101fff` one is green.
* **CI on `main`, run 36882194476 on `1e12460` — the full suite has still never
  finished on a runner.** `fast` passed (1 388 passed, 120 skipped, 221 deselected,
  11 min 23 s), and so did `perf` and `no-data-committed`. The full `pytest` job
  fetched, built and preflighted cleanly, then ran 73 min of tests until the
  runner received a shutdown signal (16:25:36 UTC), at about 63 % of the suite;
  the job is marked failed. **Up to that point it had printed only passes and
  skips — no test had failed or errored.** It is the second full job to die
  before its summary on a runner: `f1e5837`'s was SIGTERMed (D-160). The cause is
  not established. It is not the concurrency group, since `cancel-in-progress` is
  off on `main`, and not a timeout, since none is set. At the observed rate the
  suite needs about two hours there, against one locally.
* **GitHub Actions has been unavailable since 2026-10-15, 13:56 UTC** — no job gets a
  runner, the shape of an exhausted minutes quota (D-161) — and the owner decided to
  carry on without it (D-211). Until that changes, nothing below runs on its own: a PR
  is verified by its own targeted tests and by the owner's `make full`, which is now the
  only whole-suite check. Since 2026-10-16 the workflow runs on manual dispatch only
  (D-212), so a push no longer leaves a red cross that checked nothing; the comment
  under `on:` in `.github/workflows/test.yml` says how to restore the two triggers.
* **Automatic CI**, when restored — every PR and every push to `main` — runs `fast`,
  `perf` and `no-data-committed`; `fast` also carries the two engine-assumption scripts.
  **The full suite is out of automatic CI since 2026-10-02 (D-172)**, by the
  owner's decision: it runs only when the workflow is dispatched by hand, and
  `make full` is the full verification. `fast` was green on `aa869dd`: 1 388
  passed, 120 skipped, 10 min 57 s.
* **The raw-sources cache falls back on the previous one** when the manifest changes
  (D-205), so a PR that adds an entry outside the `tests` profile no longer contacts
  any source server. A restored file is kept only if it matches the manifest, and
  `donnees.elaguer_cache` drops what the manifest no longer sources. The first PR after
  it found no cache at all (D-208); the fallback first ran on D-209's PR, restoring the
  previous key and downloading nothing (D-210).
* **pytest is started two ways.** `make gate` and `make full` run
  `python -m pytest`, which puts the repo root on `sys.path`; CI and
  `make ci-local` run bare `pytest`, which does not. Five tests passed on the
  first route and failed on the second (D-171). The import guard now reports a
  `scripts` package import on either route, and `ci_local` is pinned to the
  workflow's command; the Makefile keeps its route.
* **`make ci-deps`** (≈ 15 s) and **`make ci-local`** replay CI in a throwaway
  worktree with a venv rebuilt from `pyproject.toml` alone (D-165). It is the
  check that `make full` cannot make, because `make full` runs in the owner's
  environment.

## The data chain (D-158 to D-160)

`impots data check | fetch | prepare`, `make data`, and a preflight that stops
`make full` in a second rather than an hour. The `tests` profile is declared
explicitly and checked against the readers' own constants by introspection
(D-160). Fetches go through the production manifest loader, refuse quarantined
entries, and keep a file only if its size **and** digest match. They trust OpenSSL's
default store completed by `certifi`'s, never replaced by it (D-232).

Two EconStor PDFs are re-stamped by the publisher on every request, so their
entries carry `normalization: pdf-stamp-v1` and are judged on a normalised digest
(D-159); the other 144 keep the raw comparison.

**146 files manifested: 70 sourced, 76 in D-028 quarantine.**

## Phase 8 — milestones

| | | |
|---|---|---|
| M0 | Recon (§1) | done |
| M1 | Debt closure (§3) | **done — closed 2026-09-25**, §6.1 graded (D-167, D-168) |
| M2 | Aggregate engine + produits (§2.2–2.3.1) | **partial, and frozen by instruction** — engine + 9 instruments (D-153); the anchor list verified and corrected (D-166, D-169) |
| M3 | Entreprises + personnes (§2.3.2–3) | **partial** — coverage claim (D-154); CIR and TH/TF gates blocked on files |
| M4 | Objective explorer (§4) | done — D-155 |
| M5 | Reindustrialization panel (§5) | done — D-156 |
| M6 | Consolidation | done — D-157; its « `make full` green, pass logged » item met since `f1e5837` |

**Thirty instruments, sixteen priced — 53 %.** The number that matters is the
other one: **six lines are classified without being priced**, and counting them
would inflate the claim to 73 %. `COVERAGE_INSTRUMENTS.md` renders both, every
figure computed and none typed; nothing has touched it since D-154.

### M1 — §6.1, and what its scope is

* **The SFA is built from its published components**, `F_ASS + ORADJ + K61 + KX +
  YA3` from Eurostat `gov_10dd_edpt3` (`eurostat_gov_10dd_edpt3_fr_sfa.json`,
  manifested). Both dataset codes first announced were wrong: `gov_10dd_sfa` is a
  404 and `gov_10dd_edpt1` has no stock-flow item (D-163).
* **Window 2021→2025, one vintage** (D-167). The notifications carrying 2019–2020
  are on another vintage: the 2019 adjustment changes sign between them.
* **Tolerance ±0.10 pt of GDP, pre-registered at `c6c5db4` before any residual.**
* **Result: five years in the band, largest residual +0.039 pt (2022)** (D-168).
  2025's +0.001 pt is two errors cancelling: an own-year error of −0.031 pt
  against the +0.031 pt carried from 2024. The vintage term, measured apart, is
  +0.031 pt too.
* **Out of scope, stated:** 2019 and 2020, so the +69 md€ Covid adjustment.
  Reopening them needs a current-vintage source that neither Eurostat nor the two
  notifications examined provide.
* **The snowball hinge** (D-170): the 2025 carry factor is 0.9998, so the backtest
  window never left the damping regime that §3 projects beyond. Two tests on
  constructed paths cover both sides of the hinge and the `r = g` limit.

### M2 — the anchors, verified rather than assumed

Of the nine receipts-scaling instruments, **three have a line in the Voies et
moyens tome I**: TSN (line 1430, 785 M€, exécution 2024), TTF (1797, 1 332 M€) and
TGAP (1756, 1 150 M€); TVA nette and the accises énergies are there as aggregates
(D-166). **Six are not, by construction**: taxe sur les salaires and forfait social
go to the Sécurité sociale, taxe d'apprentissage to France compétences, versement
mobilité, DMTO and TASCOM to local authorities.

The CCSS report (`ccss_mai2026_comptes_secu_resultats2025.pdf`) is **sourced**, not
quarantined (D-169, correcting D-166). It gives a usable net series for the forfait
social; the taxe sur les salaires and the tabacs and alcools accises sit in tables
that need a parse. That parse is M2 work, and M2 is frozen by instruction
(D-166, D-169). `docs/M2_ANCHORS.md` carries the corrected table and the revised
download list.

### What Phase 8 refuses, and where each refusal lives

* **A debt path without a named spending scenario** — `dette/path.py`.
* **A distributional output from an aggregate instrument** — `agregats/engine.py`.
* **A banded objective or constraint** — `explorer.py`.
* **A structural-transformation outcome** — `reindustrialisation.py`.
* **A receipts anchor from memory** — `agregats/anchors.py`. The euros live in a
  generated table, never in code.

## Blocked on downloads

| what | for | state |
|---|---|---|
| COICOP consumption split (R5) | TVA per-rate base | not manifested |
| CCTN / DGEC / DGDDI / OFDT volumes | the accises' bases | not manifested |
| **Eurostat `gov_10a_taxag`** | **M5's benchmark** | **not manifested** |
| GECIR / MESR publications | the CIR gate | not manifested |
| DGFiP / DGCL local-tax statements | versement mobilité, DMTO, TASCOM anchors | no candidate in the manifest (D-166) |
| `ccss_mai2026_comptes_secu_resultats2025.pdf` | taxe sur les salaires, tabacs, alcools | **sourced** — needs a table parse, M2 work |
| `rei_2025.zip` | TH RS / TF recon | sourced |

## Owner calls, on the record and not to be chased

* **The reviewer's verdict on Phase 8** is not in the review file, whose last
  addendum is 2026-09-17. Its recommendations reached the work — D-162 cites « A »
  (the PLF dry run first), D-166 cites « D » (the M2 anchor list), D-163 the SFA
  route — but nothing is appended.
* **The §2.4 coverage threshold.** §9 expects it in the decision log; it is in
  neither `M0_PHASE8.md` nor `DECISIONS.md`. Without it there is no universe, so
  `COVERAGE_INSTRUMENTS.md` counts **lines** and says so.
* **Skip versus fail for the data-dependent tests.** No longer a CI blocker: the
  chain fetches and builds what they read before the suite runs. Without the
  files, some still **fail** — `test_accuracy`, `test_top_tail` and
  `test_trajectoires` among them — each naming the command that produces its
  file; the population tests skip. Which
  of the two is right stays the owner's call.
* **`population/calibrate.py`, fenced to Phase 7 (§8).** A margin cell whose
  published target is **zero** is skipped by both `_apply_margin` and `_fit`, so it
  is never measured: a four-household rake with a zero target keeps 2.0 households
  there, converges, and D-150's own guard accepts it (D-157). Whether any published
  target is zero has not been checked.
* **ERFS documentation location** (D-135): left in the delivery with its digests
  recorded, rather than copied under `data/raw/`. Defensible either way; the
  reviewer's to rule.

## Armed and waiting

* **PLF 2027 — registered and graded (D-204).** Published 2026-10-01 (AN text 3210);
  the 33 fiscal articles triaged, 3 priceable (D-174, D-175). On 2026-10-14 the owner
  ran the full pass and the three registrations, one commit each (`be5b5f6`,
  `e449490`, `25b2a61`). The annex was then manifested and the cases graded: **art. 3
  within (−17,7 %), art. 15 within (−28,3 %), art. 2 outside (−30,3 % against 20 %)**.
  Art. 2's published figure is a first-year budget effect (2027 notices plus PAS),
  against our one income year; art. 15's grade rests on counting the 0,5 Md€ of shifted
  closings in 2028. Both are written up in D-204, with what remains. Since 2026-10-15
  `grade` refuses a comparator whose sign contradicts its amount (D-206). Art. 3 lands
  17,7 % above the annex although its tolerance declared only downward biases: the
  population puts the 400,4 Md€ of declared pensions on 12,24 M foyers, against 15,09 M
  beneficiaries of the 10 % abatement in the Voies et moyens, and the whole abatement
  costs 11 % too much against that independent line (D-207,
  `scripts/verify_pensions_art3.py`). The three leads D-207 named — retirees in
  institutions, the age rule for pensions, cohabiting couples in one foyer — are
  measured in D-209 (`scripts/verify_pensions_foyers.py`): together they bring the
  pension foyers to 12,83 M and take 3,7 % off what art. 3 removes, a quarter of the gap.
  The rest is the level (D-210, `scripts/verify_pensions_masse.py`): the target mixes
  374,4 Md€ of retirement pensions (boxes 1AS-1DS) with 26 Md€ of invalidity, alimony,
  foreign pensions, capital and annuities, all drawn onto retirees. Scaled to the
  retirement boxes, art. 3 lands at 1,119 Md€, +1,8 %. Since D-211 the population is
  calibrated on those boxes: on a 20 000-household sample the IR barème line moves from
  +11,0 % to +6,7 % of the DGFiP, and foyers imposés from −1,6 % to −4,5 %. The
  registered chiffrages keep their commit and their grades.
* **ERFS 2022 (FPR, lil-1696) — the interrupt ran, E3 is « nothing ».** E0 rails
  (D-134), E1 inventory (D-135), E2 validation table (D-137), and the two
  re-examination gates (D-141) are done. No recalibration is drawn; the E2 table
  goes to the reviewer. A3 is not measured, because it is the one level-sensitive
  axis and its deflation choice must be pre-registered. ERFS bytes and row-derived
  outputs never transit the cloud (addendum 2026-09-17). *The 2026-09-22 version
  of this document called ERFS « dormant »; it was not.*
* **L2, the take-up layer**: dormant. Both DREES non-recours files sit in D-026
  quarantine. Wakes on a sourced, manifested take-up file.

## Directions open — the owner picks

* **Lift M2's freeze**, and the anchors in hand become rows: TSN, TTF and TGAP from
  the Voies et moyens, the forfait social from the CCSS report. Then the CCSS table
  parse for three more, and the local-tax statements for the last three.
* **Finish M3** the day the files land: the CIR verdict and the TH/TF recon.
* **TVA per-rate and the accises' bases**, blocked on COICOP and the volume series.
* **§6.1 beyond 2021**, if a current-vintage source for 2019–2020 appears.
* **F1b's build: the RCM imputation.** Built (D-248), opt-in, and imputed by itself for
  a PFU reform, aged on the wage index after 2024 (D-249); the CDHR it reaches is a
  receipt since D-250. Left: the top-tail rake beside it, which needs capital and
  earnings raked apart.
* **F7 — succession/DMTG.** Gate only, never past it without the owner.
* **F8 — aggregate VAT.** Still waiting on Budget de Famille 2026 (~2027-28).
* **The CAF cross-check.** 30 minutes at a browser, owner-only. **No reCAPTCHA
  circumvention under any circumstances.**
* **The household calculator's open items**, each in its entry's « Ce qui reste »:
  - claiming the ASPA beside an AAH holder: both figures, and the claim owed by a holder
    born before 1955 (D-203);
  - `aspa`, `ass` and `aeeh` in `STATE_TRANSFERS`, on a `make full`;
  - a rented dwelling beside a child at the AAH or a person in case R, refused for now;
    a case R person's own incomes; a child of 20 or more at 50 to 79 % (D-202);
  - alternating residence's benefit side: the allocataire, the housing aid and the RSA
    (D-201);
  - case 7DG for a third-category invalidity pensioner without the card, whose category
    the format does not carry (D-196);
  - case L, for a parent who raised a now-adult child alone for five years, and the year
    of the death (D-197);
  - the N-3 RFR, which also keeps the 3.8 % CSG rate (CSS art. L. 136-8, III, 2°) and
    openfisca does not read (D-199);
  - the population's widowed parent, who keeps case T because the population carries no
    situation de famille (D-195).
* **The upstream dossier** and **all publication and deployment**: owner's,
  deferred. The input-hardening pass the reviewer made a precondition is done for
  strings, paths and reform JSON (D-173). The four points it left are done and closed
  by default (D-295): no third-party CORS origin, a key for every computation, a rate
  per client, one population pass at a time. Deploying, and its settings, is the owner's.

## What the next session does if nobody says otherwise

**The goal decides** (`docs/BUT.md`, D-286, revised in D-296). The goal open is **goal
31**, « the households' population on the ERFS 2022 » (D-730, D-760), on `claude/but31`
(from `claude/but30`, PR #135 not merged). The decision numbers are reserved by D-730:
D-731 to D-739 the builder (all used); D-740 to D-744 the calibration (D-740, D-742 and D-743 used,
D-741 reserved for a calibrated ERFS); D-745 to D-754 the measure (D-745 its preregistration,
D-746 the J5 rerun's result, D-747 the acceptance case's result, D-748 the other results,
D-749 to D-752 used); D-755 to D-759 disclosure (D-755 used); D-760 and on for the
junction (D-760 to D-762 used). Pushed under a number outside this list on
`claude/but31-factice`, an entry is renumbered when it is brought over (D-752).

**The rules that bind every step of this goal.** No ERFS byte, and no output derived from
its rows, in a container or in git (D-134, D-140): a session writes code and tests on the
synthetic population (`erfs/factice.py`), the owner runs the passes. `calibrate.py` is open
for this goal only, each margin naming its source in a preregistration. D-745's
tolerances, cases, judges and forecast do not change. Anything that leaves the owner's
machine goes through `diffusion.liberer`. No `make full` without the owner.

**What waits on the owner, by what it unblocks.**

1. **Download the delivery again** from the ADISP space (convention n° 38715), then run
   `verify_erfs.py` (D-761). Without the individuals' table nothing of goal 31 runs.
2. **The dictionary**: `scripts/schema_erfs.py` (or `--partiel` meanwhile) and
   `scripts/liste_variables_erfs.py`, the files read over, then a line each in
   `ERFS_NAME_ALLOWED` and filed under `docs/erfs/` (D-760, D-761). Then
   `factice.confronter()` lists the gaps, the provisional names are fixed in `SCHEMA`,
   and the 15 unwired columns get their variables (D-732 to D-734).
3. **The Drees workbook**: check that his copy has the manifest's fingerprint; if the Drees
   changed its version, a D-entry (D-750).
4. **The passes**, on his machine, detached, once 1 and 2 are done:
   `scripts/mesure_erfs.py acceptation`, result in D-747; then `tout`, results in D-748.
   And the J5 rerun of D-739, result in D-746.
5. **What may be published** (D-730, D-755, D-752): a decision in
   `DECISIONS_DE_PUBLICATION` (`publier` holds every table back until then), each written
   table read and added to `ERFS_NAME_ALLOWED`, the notice's final wording. The floor is
   50 (D-745). Until then nothing public derives from the ERFS.
6. **Commit 70a9187** (D-761): keep it in the history, or rewrite the history of
   `claude/but31` before the goal's PR.
7. **The prime of 2022 and 2023** (D-762): they stay validation lines, served by a take-up
   solved on 2024; mark them as calibration too, or leave them half-independent.
8. **`claude/but31-factice`**: it has diverged from `claude/but31`. Close it, or have its
   session start again from `claude/but31`.

**What a session can do alone, in a container, meanwhile.**

1. **Volet 2's code is written** (D-742, D-743): lines C1 to C6, and the runner's rule on
   `menages` split (only the observed alimony is kept). On the ERFS, `menages` still
   waits for the dictionary: the wage's exempt share and the tenure (D-743). A frame
   without any accédant divides by zero in the loan-interest draw, a known gap.
2. **Bring the goal to its PR**: `make impact` and the heavy tests once, before the PR,
   which waits for the owner's passes (D-747, D-748).
3. **The CPI download** (BDM 001768695): its fingerprint changes at each request (D-735),
   like D-681's BDM files; a check on the observations rather than the bytes, decided and
   recorded.

**Publishing the site** stays the owner's decision, two settings away (D-304): Pages on
« GitHub Actions », `SITE_PUBLIE=oui`. Any case whose year is not its population's needs an
indices set (`--vieillir`). The list that stood here until 2026-12-08 dated from goal 10
(the prime d'activité's gap, the PLF 2027, phases 9 to 11); every item is in its D-entries,
and the list itself in git at `455f708`. `docs/OPUS_HANDOFF_DATA_CHAIN.md` is a completed
brief, kept for its record: its mission closed with D-159 and D-160.

## Standing, unchanged

ERFS microdata is not redistributable; only aggregates leave it. `data/` is
committed by allowlist only. Do not fabricate the numbers. Calibration inputs via
files only (D-026); a figure from memory is a recollection. Banded or absent,
never confidently wrong. The review file's addenda, all of them, including the
five standing questions and « reality beats every spec, on the record ».
