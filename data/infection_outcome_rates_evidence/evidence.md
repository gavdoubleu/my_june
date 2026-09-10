# Evidence by outcome column

Statistics gathered so far, organised by the CSV's eight columns (see
[Outcome rate](../../CONTEXT.md#outcome-rate)). `source_id`s refer to
`sources.csv`, which records extraction status and full notes per source.
Ten of the thirty sources now have tables in `sources/`; the rest are still
search snippets or abstracts, and each figure below says which it is.

## The source to start from

**`knock_stm_2021`** (Knock et al., *Sci. Transl. Med.* 2021) fits this
table's structure more closely than anything else found. One fitted model for
England 2020 produces, in 5-year age bands, the probability of ICU admission,
of death in a general ward, of death in ICU, of death in stepdown care, and of
death across all hospital pathways — with care home residents carried as a
separate risk group throughout. The hospital pathway is fitted to
individual-level CHESS records for 17,702 patients admitted 18 March – 31 May
2020, inside the Wave window.

Headline figures:

| Quantity | England | Note |
| --- | --- | --- |
| IFR, start of first wave | 1.00% (0.85–1.21) | 0.63% in London |
| IFR, end of first wave | 0.79% (0.63–0.99) | fell ~30–45% across the wave, varying by region |
| IHR | 2.55% (2.17–3.04) | 1.94% in London |
| IFR, care home residents | 23.3% (14.7–35.2) | vs 7.9% (5.9–10.3) for 80+ in the community |
| IHR, care home residents | 18.8% (4.9–34.6) | vs 30.7% (24.1–38.9) for 80+ in the community |
| Ever infected, care home residents | 29.8% (17.6–44.0) | vs 7.6% (South West) to 22.3% (London) generally |
| IFR, 80+ | 4.7% (London) to 10.7% (North East and Yorkshire) | regional spread at one age |

Two of its findings bear directly on the current CSV's defects:

- **Care home residents have a higher IFR but a *lower* IHR than the 80+ in
  the community.** They died in place rather than transferring to hospital.
  That asymmetry is exactly what `ch_`-prefixed columns would have to encode,
  and it is not something a general-population rate scaled up by age can
  produce.
- **The probability of ICU admission *decreases* with age above 65.** Any
  reconstruction that extrapolates an ICU rate monotonically upward into the
  oldest brackets will be wrong, and would inflate the nested `icu` share of
  `hospital` precisely where `severe` currently goes negative.

Its limit: 80+ is modelled as a single risk group for IFR/IHR, and the 80+
brackets are where the current CSV breaks.

### Table S9, extracted

Pulled from the published supplement (recovered via the Wayback Machine — see
`sources.csv`) into
[`sources/knock_stm_2021_table_s9_severity_by_age.csv`](sources/knock_stm_2021_table_s9_severity_by_age.csv).
Proportion of infections hospitalised (IHR) and proportion of infections who
died (IFR), England, **5-year bands plus a care-home-resident row** — the
table's own age scheme, matching the CSV's, and the closest thing to a
drop-in `hospital` and combined-IFR column found anywhere:

| Age | IHR | IFR |
| --- | --- | --- |
| [0, 5) | 0.23% (0.18, 0.29) | 0.009% (0.006, 0.014) |
| [5, 10) | 0.25% (0.20, 0.32) | 0.010% (0.007, 0.015) |
| [10, 15) | 0.077% (0.061, 0.097) | 0.003% (0.002, 0.005) |
| [15, 20) | 0.033% (0.026, 0.041) | 0.001% (0.001, 0.002) |
| [20, 25) | 0.057% (0.045, 0.072) | 0.002% (0.002, 0.004) |
| [25, 30) | 0.29% (0.23, 0.37) | 0.013% (0.009, 0.019) |
| [30, 35) | 0.40% (0.31, 0.50) | 0.020% (0.014, 0.028) |
| [35, 40) | 0.57% (0.45, 0.72) | 0.031% (0.022, 0.043) |
| [40, 45) | 0.92% (0.72, 1.2) | 0.057% (0.040, 0.078) |
| [45, 50) | 1.4% (1.1, 1.8) | 0.106% (0.076, 0.145) |
| [50, 55) | 1.8% (1.4, 2.3) | 0.165% (0.118, 0.222) |
| [55, 60) | 2.9% (2.3, 3.7) | 0.331% (0.242, 0.441) |
| [60, 65) | 6.7% (5.3, 8.5) | 0.939% (0.693, 1.247) |
| [65, 70) | 7.9% (6.2, 9.9) | 1.344% (0.996, 1.759) |
| [70, 75) | 17% (13, 21) | 3.359% (2.524, 4.396) |
| [75, 80) | 30% (23, 37) | 6.761% (5.047, 8.841) |
| 80+ | 30% (24, 38) | 7.622% (5.722, 10.024) |
| **Care home residents** | **19% (4.8, 35)** | **23.133% (14.434, 35.381)** |

Four things this settles:

- **It diagnoses the current CSV's defect 2 outright.** The malformed file
  carries `hospital` ≈ 0.70–0.75 for the 90-94 and 95-99 male brackets.
  Knock's IHR tops out at **30%** and is flat from 75 upward. The current
  value is more than double any UK estimate, and since the same rows carry
  `asymptomatic` 0.192 + `mild` 0.461 = 0.653, adding a `hospital` of 0.70
  forces `severe` to −0.41. The negative `severe` is an inflated `hospital`,
  not a broken residual.
- **IHR does not keep rising with age.** 30% at [75, 80) and 30% at 80+.
  Anything that extrapolates hospitalisation upward through the oldest
  brackets is manufacturing the defect.
- **The care-home row is the `ch_` evidence in one line.** IFR 23.1% against
  IHR 19% — the only row in the table where IFR exceeds IHR, because
  residents died without transferring. No general-population row can produce
  that ordering.
- **The IFR curve is not log-linear at the young end.** [10, 15) through
  [20, 25) dip *below* [0, 5) and [5, 10). `levin_lancet_2022`'s smooth
  log-linear fit would miss this, so the two should not be blended naively.

**Vintage caveat**: S9 is evaluated at the **end of the second wave**
(December 2020), not the first. The main text's first-wave England IFR is
1.00% falling to 0.79%; S9's aggregate sits at the later, lower point. Against
the mission's wild-type-preferred scope this is the wrong end of 2020 — the
figures need scaling to the first wave, or the scope decision needs revisiting
explicitly. The care-home IFR is the exception: 23.1% here against 23.3%
quoted for the end of the first wave, so that row is effectively vintage-free.

### Tables S8 / data files S3-S4, extracted

Also pulled, into `sources/`:

- `knock_stm_2021_table_s8_age_carehome_scaling.csv` — the age and care-home
  scaling factors applied to each pathway probability: hospitalisation if
  symptomatic, triage to ICU, death for general inpatients, death in ICU,
  death in stepdown, death in the community. **Triage to ICU peaks at 1.000
  in [55, 60) and collapses to 0.107 at 80+** — the numeric form of the
  paper's remark that ICU admission falls with age above 65.
- `knock_stm_2021_data_file_s4_support_severity.csv` — the model's severity
  prior inputs in 5-year bands: `p_C` (probability symptomatic), `p_H`,
  `p_ICU`, `p_ICU_D`, `p_H_D`, `p_W_D`, `p_sero_pos`, `p_G_D`, `p_star`.
- `knock_stm_2021_data_file_s3_support_progression.csv` — Erlang shape and
  rate parameters for length of stay in each ward.

Two things from these bear on the rebuild:

- **`p_C` gives an age-banded symptomatic fraction**: 0.25 at [0, 5), rising
  through 0.269, 0.325, 0.419 to **0.55 flat from age 20 upward**. As an
  `asymptomatic` complement that is 0.75 in infants falling to **0.45 for
  every adult band**. The current CSV instead runs `asymptomatic` *down* to
  0.192 by age 90 — a shape Knock does not support at all. Note this figure
  changed between preprint versions (v1 used a flat `p_sympt` of 0.6), so cite
  the v2/published value.
- **Care-home residents inherit the 80+ in-hospital scalings exactly**
  (triage to ICU 0.107, death general 1.000, death in ICU 0.918, death in
  stepdown 1.000 — all identical to the 80+ row). Only their hospitalisation
  probability and community-death probability are fitted separately
  (`p_H_CHR`, `p_G_D_CHR`). So this source supports distinct `ch_` values for
  `hospital` and `home_ifr`, but gives no independent evidence for `ch_icu`
  or `ch_icu_ifr` — those would just be the 80+ values by construction.

## The observational counterweight

**`react2_ward_2021`** (REACT-2) is the other pillar: not a fitted model but a
seroprevalence survey of 105,651 tested adults in England, 20 June – 13 July
2020, giving 6.0% adjusted prevalence and 3.36 million ever infected. Because
that measurement sits at the *end* of the Wave window, it measures cumulative
infection *across* it — the denominator every count-based UK source here
lacks.

### Tables 2a and 2b, extracted

Pulled via the Europe PMC REST full-text endpoint (see below) into
[`sources/react2_ward_2021_table2a_ifr_by_age_sex.csv`](sources/react2_ward_2021_table2a_ifr_by_age_sex.csv)
and
[`sources/react2_ward_2021_table2b_ifr_by_age_sex_ethnicity.csv`](sources/react2_ward_2021_table2b_ifr_by_age_sex_ethnicity.csv).

Table 2a, **excluding care home residents**, deaths from PHE:

| Group | Population (000s) | Seroprevalence % | Deaths | IFR % [95% CI] |
| --- | --- | --- | --- | --- |
| All adults 18+ | 56,287 | 5.96 | 30,180 | **0.90 [0.86, 0.94]** |
| Male | 27,828 | 6.17 | 18,575 | 1.07 [1.00, 1.15] |
| Female | 28,459 | 5.75 | 11,600 | 0.71 [0.67, 0.75] |
| 15–44 | 21,335 | 7.20 | 524 | 0.03 [0.03, 0.04] |
| 45–64 | 14,406 | 6.18 | 4,657 | 0.52 [0.49, 0.55] |
| 65–74 | 5,576 | 3.16 | 5,663 | 3.13 [2.65, 3.61] |
| 75+ | 4,778 | 3.30 | 19,330 | 11.64 [9.22, 14.06] |

Table 2b, **including care home deaths**, deaths from ONS to 17 July 2020,
split by sex × age(<65/65+) × ethnicity. Its white rows: female <65 IFR 0.12%,
female 65+ **10.44%**, male <65 0.18%, male 65+ **17.05%**.

Four things this settles or sharpens:

- **The sex split is roughly 1.5×**, 1.07% male against 0.71% female overall,
  and it survives within age: 0.18% vs 0.12% for the under-65s, 17.05% vs
  10.44% for the 65+. The CSV stratifies on sex already; this is the
  observational warrant for the size of that gap.
- **It is an independent check on Knock's fitted IFR curve.** REACT-2's 75+
  IFR of 11.64% excludes care homes; `knock_stm_2021`'s 80+ community IFR is
  7.9% and its S9 80+ row is 7.6%. The bands differ (75+ vs 80+) and the
  vintages differ, but REACT-2 sits meaningfully *above* Knock at the top of
  the age range, and the rebuild has to choose rather than average blindly.
- **2a and 2b are not the same quantity.** Different death series (PHE vs
  ONS), different dates, and 2b includes care home residents while 2a excludes
  them. Mixing rows across the two panels would repeat exactly the
  stitching error that produced the current defect.
- **Four age bands, and 75+ is one group.** REACT-2 does not reach 5-year
  resolution and does not cover children at all (18+). It anchors the level
  and the sex ratio; it cannot supply the shape.

**Route note**: nature.com serves this behind `idp.nature.com` and
`pmc.ncbi.nlm.nih.gov` now answers non-browser clients with a reCAPTCHA, but
`https://www.ebi.ac.uk/europepmc/webservices/rest/PMC<id>/fullTextXML` returns
the full text of any open-access paper without either. That route unblocked
three sources this pass and generalises — it is the first thing to try, ahead
of the Wayback Machine route that recovered the Knock supplement (and
`web.archive.org` is in any case not fetchable from this environment).

## asymptomatic / mild

**Settled 2026-08-25**, by the investigation the rebuild plan referred out
(mission `/tmp/mission-asymptomatic-fraction.md`). Three questions were open —
which quantity the column means, what its level is, and whether it has an age
structure — and all three now have answers. The decision is recorded in
[CONTEXT.md's **Asymptomatic** entry](../../CONTEXT.md#asymptomatic); the
evidence for it is here.

**The column is `0.467 / 0.321 / 0.197` over 0–18 / 19–59 / 60+**, taken whole
from `sah_pnas_2021`. That is roughly 0.32 once weighted by England's age
structure (the source's own all-age pool is 0.351, study-weighted), against the
0.19 flat the rebuild plan carried in. The old figure was not wrong about the
*definition*; it was the lowest reading in the evidence base, taken with the
most sensitive symptom instrument, and read as if it were the consensus.

| Source | Quantity | Asymptomatic fraction |
| --- | --- | --- |
| `react1_elliott_symptoms_2021` | no symptom in the **week before the swab** | **63.1%** (rounds 2–7, Jun–Dec 2020; 4,168 positives) |
| `ons_infection_survey_characteristics_2020` | any evidence of symptoms **at the time of test** | ~**66%** (28 Sep – 11 Oct 2020) |
| `ons_infection_survey_characteristics_2020` | …**around** the time of test (visit either side) | **55%**, same cohort, same weeks |
| `ons_infection_survey_pouwels_2021` | no symptoms reported at the visit | 50–81% across cross-sections |
| `react2_ward_2021` | **never symptomatic** (no symptoms recalled at serology), England, first wave | **32.2%** (31.0–33.4; 1,785 of 5,544 seropositives) |
| `react2_ward_2021` | the same, by age | 30.0% at 18–34, 29.1% at 35–64, **48.9% at 65+** |
| `se_england_asymptomatic_2020` | never symptomatic, **any of 14** prospectively logged app symptoms | **19%** (95% CI 9–33; 9 of 48 seropositives) |
| `se_england_asymptomatic_2020` | never had **fever, cough or anosmia** — REACT-2's three | **27%** (16 of 48) |
| `sah_pnas_2021` | **never symptomatic**, index cases removed, ≥7 d follow-up required | **35.1%** (30.7–39.9); **46.7 / 32.1 / 19.7%** at 0–18 / 19–59 / 60+ |
| `buitrago_garcia_living_review_2022` | never symptomatic, contact/outbreak investigations | 19% (95% CI 15–25; 46 studies) |
| `buitrago_garcia_living_review_2022` | never symptomatic, screening studies | IQR 20–65% (84 studies) |
| `asymptomatic_meta_analysis_2022` (Wang et al.) | never symptomatic, global, two-thirds hospitalised cohorts | 44.1% pooled; spline 36.2% at 13.5 → 8.1% at 90.5 |

### The definition: whole-course, and the argument is now evidential

The engine settles which quantity is wanted. `asymptomatic` selects a
trajectory at the moment of infection and runs it to recovery
(`configs/config_2020_covid/disease.yaml:101`), and the eight columns partition
an infection's *course*. So the column is **never symptomatic**, and the
at-swab figures are the wrong quantity. That much was already argued; what was
missing was any test of the argument against the sources.

Three tests, all passed:

- **The ladder inside one instrument.** ONS's October 2020 edition measures the
  same cohort in the same weeks at two window widths: 66% asymptomatic at the
  test, 55% asymptomatic across the visits either side. Widen the ascertainment
  window and the fraction falls. It is the same cohort, so nothing but the
  window can be moving it.
- **The confound is measured, not assumed.** `sah_pnas_2021` isolates the
  studies that recorded symptoms both at test and ≥7 days later: **31.8%** of
  those silent at test went on to develop symptoms. Presymptomatic infections
  are a third of the at-swab silent group.
- **The conversion lands where it should.** Apply that progression rate to
  REACT-1: 63.1% × (1 − 0.318) = **43%** never symptomatic — the right order,
  and above the 35.1% pooled figure by about what REACT-1's 26-symptom
  one-week recall window would be expected to add.

So the gap between 63.1% and the low thirties is definitional, and the
definitional argument is no longer a bare reading of the glossary.

### The instrument, not the country, drives the spread

Three UK measurements of the *same* quantity in the *same* wave differ by a
factor of 1.7, and the difference is what counts as a symptom:

| instrument | figure |
| --- | --- |
| prospective app log, any of **14** symptoms over months (`se_england_asymptomatic_2020`) | 19% |
| the same 48 people, **three core** symptoms (fever, cough, anosmia) | 27% |
| recalled symptom history at serology, 5,544 people (`react2_ward_2021`) | **32.2%** |

The 19% is the most sensitive instrument in the evidence base and the least
like the engine's `mild`, which gates `isolate_when_mild` — the 12 March advice
about a new continuous cough or fever, not a logged day of fatigue. One line of
the same extract, on the same 48 people, gives 27% on exactly the three
symptoms REACT-2 asks about.

`buitrago_garcia_living_review_2022`'s 19% is a real number and a **design
stratum, not a consensus**: the same review's 84 screening studies run IQR
20–65%, and it declines to pool overall at all (IQR 14–50%, prediction interval
2–90%). An earlier draft of this file quoted the 19% as if it were the review's
answer. It is not.

### `react2_ward_2021`'s symptom panel, missed on the first pass

The strongest UK source for this column was already in the databank, catalogued
for IFR, with its symptom result unread. Extracted this pass to
[`sources/react2_ward_2021_symptom_status_of_seropositives.csv`](sources/react2_ward_2021_symptom_status_of_seropositives.csv):
of 5,544 IgG-positive people, 3,406 (61.4%) reported one or more typical
symptoms, 353 (6.4%) atypical only, and **1,785 (32.2%, 31.0–33.4) none**. A
serosurvey samples infections rather than test-seekers, and the window is the
first wave.

It is also **age-stratified**, which this file had recorded as non-existent for
any UK source — 30.0% (27.6–32.4) at 18–34, 29.1% (27.6–30.6) at 35–64, 48.9%
(45.4–52.4) at 65+, p < 0.001.

Its adult figures are why `sah_pnas_2021`'s 19–59 class is used **unscaled**:
30.0% and 29.1% against 32.1% is agreement, not a calibration problem, and
rescaling the international table to a UK anchor would move that band by about
0.02 while costing the consistency of taking level and gradient from one place.

Its 65+ figure is **not** used. It runs the wrong way — up, against Sah's fall
to 19.7% and against every long-term-care finding — and the likeliest reason is
survivorship: a postal survey of community-dwelling adults cannot sample the
65+ who died, were hospitalised, or lived in a care home, which is to say the
symptomatic ones. The conflict is recorded here rather than averaged away.
REACT-2 also covers no children, so the paediatric class has no UK counterpart
at all.

### The age structure: banded, international, used as published

`sah_pnas_2021` — a different paper from `asymptomatic_meta_analysis_2022`
despite the near-identical title, catalogued this pass — reports the
never-symptomatic fraction in three age classes with CIs, extracted to
[`sources/sah_pnas_2021_table1_asymptomatic_by_age_and_setting.csv`](sources/sah_pnas_2021_table1_asymptomatic_by_age_and_setting.csv):

| class | studies | never symptomatic | 95% CI |
| --- | ---: | ---: | --- |
| 0–18 | 18 | 46.7% | 32.0–62.0 |
| 19–59 | 17 | 32.1% | 22.2–43.9 |
| 60+ | 17 | 19.7% | 12.7–29.4 |

Trend across classes p < 0.01. Two design choices make it the one to use:
**index cases are removed** (they are symptomatic by construction, and their
inclusion biases every naive pool towards symptomaticity), and **223 studies
were excluded for not following symptoms up for at least 7 days** — the exact
confound that disqualifies the at-swab figures.

The 19 bands map by majority of years: `0-4` … `15-19` take the child value,
`20-24` … `55-59` the adult, `60-64` … `90-120` the elderly. A step function is
deliberate. Interpolating between class midpoints would claim a curve shape
only `asymptomatic_meta_analysis_2022`'s spline supports, and that spline is
two-thirds hospitalised cohorts with no UK study in it — kept as a direction
check (it also falls with age) rather than as a source of numbers.

Prefer `sah_pnas_2021` to Wang et al. throughout: banded, open access, index
cases removed, follow-up enforced, and its per-age values actually tabulated
rather than drawn only as a figure.

One dissenting shape, recorded rather than reconciled: `knock_stm_2021`'s `p_C`
is the only age-structured symptomatic fraction fitted to UK data, and it is
**flat from age 20 upward** (0.55 symptomatic, i.e. 0.45 asymptomatic) with a
0.75 paediatric value. It agrees that children are more often asymptomatic and
disagrees that adults and the elderly differ. It is a model prior rather than a
measurement, and it sits above every observed level here, so it is not used —
but a reader who expects the two to agree should know they do not.

Still true, and still worth recording as settled rather than unfinished: **no
UK source gives a *paediatric* fraction.** `react1_elliott_symptoms_2021` was
the last candidate for a full UK age curve, and this pass pulled all six of its
supplementary files (S1–S6). Every one is about which symptoms predict
positivity; there is no asymptomatic-fraction-by-age table in the paper or its
supplement. The negative is now checked to the bottom of the paper.

### Two things the age table also settles

- **No sex split.** `sah_pnas_2021` tests it: log IRR 0.09 (−0.07 to 0.25,
  p = 0.27). The column is the same for men and women. Extracted to
  [`sources/sah_pnas_2021_covariate_log_irr.csv`](sources/sah_pnas_2021_covariate_log_irr.csv),
  along with its comorbidity effect (log IRR −0.43, −0.82 to −0.04, p = 0.03),
  which the world has no way to key on.
- **No separate care-home figure needed.** Its long-term-care-facility setting
  gives 17.8% (9.7–30.3), against 19.7% (12.7–29.4) for its own 60+ class.
  Residents sit where their age already puts them, so the `ch` rows take the
  60+ value rather than a number of their own.

### What the change costs

Nothing fatal moves: the three fatal columns are sourced independently, `mild`
absorbs the whole revision, the effective IFR is untouched and the eleven
Ignitions with it. `mild` stays positive everywhere — its tightest cell is the
80+ bands, where it lands near 0.20.

What does move is **transmission**, and unlike the 0.19 draft this is not
mean-preserving: the population-weighted asymptomatic fraction rises from 0.19
to about 0.32, so roughly an eighth of all infections shift from
`infectiousness_factor` 1.0 and inside `isolate_when_mild` to 0.5 and outside
every symptom policy. Aggregate transmission falls materially. The
transmissibility sweep must be re-run for this as well as for the table and the
seeds — which the rebuild plan already requires.

**Acted on, 2026-08-25.** `buitrago_garcia_living_review_2022` puts the
secondary attack rate from asymptomatic against symptomatic index cases at
**0.32 (0.16–0.64, 8 studies)**, where `disease.yaml` carried 0.5 unsourced.
`infectiousness_factor` on the `asymptomatic` trajectory is now **0.32**, in
`config_2020_covid` and all nine `sweep_transmissibility_2020` arms. Under
Trajectory-Driven the factor scales the whole gamma profile uniformly
(`src/epidemiology/disease.cpp:285`, applied once at infection creation), and
`mild` and `severe` carry no factor, so the parameter is that ratio directly.

One caveat, recorded rather than corrected: the published ratio is
**behaviour-inclusive** — the symptomatic index cases in those 8 studies were
isolating to whatever degree people did — while the engine models symptomatic
isolation separately through `isolate_when_mild` (compliance 0.4 from
2020-03-12). So the engine's *emergent* ratio will not be 0.32: above it
outside the household, where asymptomatic people alone stay in circulation, and
below it inside, where isolation redirects the symptomatic to `residence` and
concentrates their exposure. Matching the emergent ratio to the observed one
would need a lower factor, and the size of that gap is not estimated here. The
change is still an improvement on 0.5, which was neither sourced nor within the
CI. It bites harder now that the asymptomatic share is larger, and it is a
third reason the transmissibility sweep must be re-run.

On the **Feb–Apr 2020 gap** (every survey source starts in late April or later):

- **`react2_ward_2021`** and **`se_england_asymptomatic_2020`** both look back
  across the whole first wave — serology is cumulative — so the never-symptomatic
  figures are Wave-window figures even though the fieldwork is May–July.
- **`menni_naturemed_2020`** remains the only UK community-symptom source
  covering March–April at scale — 2,450,569 UK app users reporting 24 Mar –
  21 Apr 2020, 32.2% reporting one or more potential COVID-19 symptoms. It is
  a self-selected cohort measuring symptom prevalence *among users*, not
  symptom status among the infected, so it cannot yield an asymptomatic
  fraction on its own. Note it is the **same app** as
  `se_england_asymptomatic_2020`'s symptom instrument, so the two are not
  independent on the symptom side.

### Route notes from this pass

Two of the databank's standing route notes were wrong and are corrected in
`sources.csv`:

- **medRxiv does not 403 on the PDF path.** `…/content/<doi>v1.full.pdf`
  returns 200 with a browser User-Agent; only the HTML `.full` view refuses.
  That recovered the whole of `asymptomatic_meta_analysis_2022`, previously
  held at abstract-only for institutional access.
- **PLOS serves supplements directly**, at
  `journals.plos.org/<journal>/article/file?type=supplementary&id=<doi>.s00N`.
  That closed the REACT-1 age question.

And one process note worth more than either: the decisive source, `react2_ward_2021`,
was **already catalogued**. It was found by re-reading a source row for a
column it was not filed under. Before searching outward, re-read what is here.

## severe (direct estimates, not just the residual)

Nothing found reports "symptomatic, at home, not hospitalised" as its own
prevalence figure. Every UK source that touches severity does so via hospital
or ICU admission — defining severity by what happened next rather than by
symptoms alone. This is now a reasonably well-tested negative rather than an
unfinished search: treat "no direct `severe` source exists" as a finding.

## hospital (total IHR — see mission's Scope decision)

- **`knock_stm_2021`**: England IHR 2.55% (2.17–3.04), by age band and by NHS
  region, care home residents separate. The best-matched source.
- **`ukhsa_ihr_ifr_23months_2023`**: England-wide IHR 2.6% for 2020, all-age —
  independently agreeing with Knock's 2.55% to within rounding, which is a
  genuine cross-check since the two use different methods. Two-band age split
  only (≤64 / 65+).
- **`react2_ward_2021`**: not an IHR itself, but the **denominator** — 6.0%
  seroprevalence in England, 3.36 million ever infected by end June 2020.
  Every count-based UK source needs this to become a rate.
- **`isaric_ccpuk_20133_2020`**: 20,133 UK hospital patients, 6 Feb – 19 Apr
  2020. Hospitalised-patient *characteristics*, not an admission rate. 17%
  (3001/18183) needed HDU/ICU — useful for the `icu`-within-`hospital` split.
- **`nature_realtime_ihr_ifr_2024`**: still behind the same login wall on a
  second attempt. Less critical now that `knock_stm_2021` covers 2020.

### The UKHSA archive does not contain admissions by age

A negative result that closes `ukhsa_dashboard_archive`, and worth recording
because the row was catalogued specifically for the age-banded admission
series. The archive is served as five per-theme zips, not only the 1.4 GB
bundle — `healthcare.zip` is 29 MB — so the size objection was wrong. But
**every age-stratified metric in it is an empty column**:
`newAdmissionsByAge`, `cumAdmissionsByAge` and `cumDischargesByAge` at nation,
region, NHS-region and trust level, and
`nation_newDeaths28DaysByDeathDateAgeDemographics`, all export date, area and
metric name with a blank value on every row. The dashboard held those
breakdowns as a nested payload and the archive's flattening dropped it. Do not
re-download it looking for one.

What is present, and is extracted to
[`sources/ukhsa_dashboard_archive_nation_daily_hospital_admissions_2020.csv`](sources/ukhsa_dashboard_archive_nation_daily_hospital_admissions_2020.csv):
daily new hospital admissions by UK nation over the Wave window — England
113,100, Wales 12,542, Scotland 6,023, Northern Ireland 830. Two caveats make
this a weak source. The England series starts **17 March 2020**, so the
February-to-mid-March head is missing entirely. And the Wales figure is
implausible against its 2,225 COVID-19 deaths, because Wales counted suspected
as well as confirmed cases: **the nations' admission definitions are not
comparable** and this series should be used for England alone.

## icu

- **`knock_stm_2021`**: probability of ICU admission by 5-year age band,
  fitted to CHESS. Note the decrease above age 65 (above).
- **`phe_sariwatch_severity_2021`**: SARI-Watch *is* CHESS, the mandatory
  reporting system for all ICU/HDU admissions at English NHS trusts. So it and
  Knock are **one evidence stream, not two independent confirmations** —
  do not treat their agreement as corroboration.
- **`icnarc_first200_2020`**: first 200 UK critical-care patients. Mean age
  62.6, 8% aged 80+, 70.5% male, ~50.5% 60-day mortality. Not age-banded in
  what was extracted.

### The independent ICU series, extracted

`icnarc_ongoing_report`'s 30 July 2020 edition was recovered (via a trust
board paper on royalpapworth.nhs.uk) and its **national comparator column**
extracted to
[`sources/icnarc_ongoing_report_national_critical_care_mortality_by_age_sex.csv`](sources/icnarc_ongoing_report_national_critical_care_mortality_by_age_sex.csv).
The document is a unit report (N = 102) but its Table 4 sets each subgroup
against *all* critical care units in the Case Mix Programme, and that column
is the national figure:

| Subgroup | Died in critical care |
| --- | --- |
| 16–49 | 18.9% |
| 50–69 | 40.4% |
| 70+ | **59.2%** |
| Female | 35.1% |
| Male | 41.7% |
| Basic respiratory support only | 19.5% |
| Advanced respiratory support | 48.0% |

This is the **CHESS-independent** ICU case-fatality gradient the databank
wanted: an audit series, not the surveillance stream Knock and SARI-Watch
share. Three caveats: it is mortality *within* the critical care cohort, so it
maps to `icu_ifr` only after multiplying by an ICU-admission rate per
infection; the bands are coarse (three); and the report warns its own sample
is biased toward short stays, i.e. toward patients who died or recovered
quickly, which pulls the percentages in an unsigned direction.

- **`icnarc_cmp_firstwave_2020`** (new this pass) is the peer-reviewed version
  of the same audit: 10,834 confirmed-COVID critical care admissions across
  289 units, 1 Feb – 31 Aug 2020, 39.1% critical care mortality and 42% acute
  hospital mortality, 72% receiving advanced respiratory support. **Its
  age-banded mortality is published only as a figure**, so the tabulated
  by-age numbers above remain the usable ones.
- **`isaric_ccpuk_20133_2020`**, read in full this pass, has the same shape of
  limitation: its age-stratified mortality and ICU/HDU proportions live in
  Fig 3 and in hazard ratios, not in a table. The HRs against a <50 reference
  — 2.63 (50–59), 4.99 (60–69), 8.51 (70–79), 11.09 (80+), and 0.81 for female
  sex — are usable as a **gradient check**, never as levels. Its cohort
  percentages are also censored: at extraction 34% were still in care.

Recording both as negative results: **no UK source found publishes ICU
outcomes by 5-year age band in extractable form.** Getting finer than three
bands means digitising a figure or going back to `knock_stm_2021`'s fitted
values, which are not independent.

## home_ifr / hospital_ifr / icu_ifr

The split between these three is a **place-of-death** question, and UK
official statistics answer it directly rather than by modelling. All three
place-of-death releases are now extracted.

### The split is strongly age-dependent

`ons_weekly_deaths_place_of_occurrence_2020`, Table 10 of the monthly
*Deaths involving COVID-19, England and Wales* reference tables, extracted to
[`sources/ons_weekly_deaths_place_of_occurrence_2020_table10_deaths_by_place_age_sex_month.csv`](sources/ons_weekly_deaths_place_of_occurrence_2020_table10_deaths_by_place_age_sex_month.csv).
46,736 deaths **due to** COVID-19 in England and Wales, **by date of
occurrence**, March–June 2020, crossed by place of death, age group and sex:

| Age | Deaths | Hospital | Care home | Home | Hospice |
| --- | --- | --- | --- | --- | --- |
| Under 65 | 4,928 | 84.1% | 3.1% | 10.3% | 1.0% |
| 65–69 | 2,551 | 82.4% | 8.7% | 6.7% | 1.3% |
| 70–74 | 4,258 | 77.6% | 15.6% | 4.6% | 1.4% |
| 75–79 | 6,189 | 71.2% | 23.7% | 3.6% | 0.9% |
| 80–84 | 8,910 | 64.8% | 30.4% | 3.2% | 0.9% |
| 85–89 | 9,605 | 57.7% | 37.7% | 3.2% | 0.7% |
| 90+ | 10,295 | 44.8% | 50.8% | 2.9% | 0.7% |
| **All ages** | **46,736** | **64.0%** | **30.1%** | **4.3%** | **0.9%** |

**This is the finding of the pass.** The hospital share falls from 84% to 45%
across the age range while the care-home share rises from 3% to 51%. The
all-age 64/30 split that this databank has been quoting is an average over a
quantity that moves by a factor of two, and it moves precisely across the
brackets where the current CSV goes negative. A single fixed
`home_ifr`-to-`hospital_ifr` ratio applied at every age would be wrong at both
ends.

Note the "Home" column stays flat at 3–4% above 65 and only rises for the
under-65s — dying at home of COVID-19 was rare at every age, and the CSV's
`home_ifr` is therefore mostly a *care home* quantity in the old brackets, not
a private-home one. Whether `home_ifr` in this table means "not in hospital"
or "in a private residence" changes its value by an order of magnitude at 90+,
and the mission's Scope does not settle which; the extract keeps the six
places separate so either reading can be built.

### Wales does not diverge; Scotland does

Table 10 carries England-only and Wales-only panels, which closes the README's
Wales gap for this column: **Wales 64.6% hospital / 29.0% care home** against
**England 63.9% / 30.2%**. Wales is not distinguishable from England on place
of death.

Scotland is. `nrs_scotland_covid_deaths_2020` is extracted to
[`sources/nrs_scotland_covid_deaths_2020_table4_deaths_by_location_of_death.csv`](sources/nrs_scotland_covid_deaths_2020_table4_deaths_by_location_of_death.csv)
(weekly, by location of death) and
[`sources/nrs_scotland_covid_deaths_2020_table9_covid_deaths_by_age_sex.csv`](sources/nrs_scotland_covid_deaths_2020_table9_covid_deaths_by_age_sex.csv)
(weekly, by age and sex), both from the consolidated NRS 2020–2024 workbook —
the 2020 weekly report PDFs are gone from nrscotland.gov.uk.

**The definitional trap does not bite here, and that had to be checked.** NRS
publishes both a "mentioned on the certificate" and an underlying-cause count,
and the latter is the same basis as ONS's "due to". Over the Wave window:

| Basis | Deaths | Care home | Hospital | Home |
| --- | --- | --- | --- | --- |
| Scotland, mentions | 4,204 | 46.5% | 46.3% | 7.0% |
| Scotland, underlying cause | 3,907 | 48.1% | 45.5% | 6.2% |
| England and Wales, due to | 46,736 | 30.1% | 64.0% | 4.3% |

The two Scottish bases differ by under 3 points; Scotland and England differ
by nearly 19. **The Nation-level divergence is real, not an artefact of the
four incompatible death definitions** — which is what the README's second trap
warned would have to be established before differencing, and it now has been.
Scotland is its own XLGU (see [Nation](../../CONTEXT.md#nation)) and needs its
own place-of-death split.

### The hospital numerator, independently

`nhs_england_covid_deaths_archive_2020` is extracted to
[`sources/nhs_england_covid_deaths_archive_2020_daily_hospital_deaths_by_age.csv`](sources/nhs_england_covid_deaths_archive_2020_daily_hospital_deaths_by_age.csv)
and
[`sources/nhs_england_covid_deaths_archive_2020_weekly_hospital_deaths_by_age_sex.csv`](sources/nhs_england_covid_deaths_archive_2020_weekly_hospital_deaths_by_age_sex.csv),
from the final cumulative archive release rather than the daily-announced
files — one download carries the whole series back to March 2020 by date of
death. England, deaths on or before 31 July 2020:

| | 0–19 | 20–39 | 40–59 | 60–79 | 80+ | Total |
| --- | --- | --- | --- | --- | --- | --- |
| In-hospital deaths | 20 | 213 | 2,284 | 11,201 | 15,737 | 29,455 |

By sex, 17,885 male against 11,532 female — 60.8%/39.2%, which matches
`react2_ward_2021`'s own death counts (18,575 of 30,180 male, 61.5%) closely
enough to be a genuine cross-check on two independent series.

Cross-check against ONS: England, due to COVID-19, hospital, March–June by
occurrence is **28,397**. The two agree to within the July tail and the
"due to" versus "tested positive" definitional gap — so the two series can be
used together. Its limit is the age banding: five bands, 80+ among them, so it
cannot reach the resolution where the CSV breaks.

Levels and gradients:

- **`react2_ward_2021`**: overall England IFR **0.90% (0.86–0.94)**, now
  extracted in full — 0.03% (15–44), 0.52% (45–64), 3.13% (65–74), 11.64%
  (75+) excluding care homes, and 1.07% male against 0.71% female. 20 Jun –
  13 Jul 2020, adults 18+ only. See "The observational counterweight" above,
  including why its 75+ figure sits above Knock's 80+ figure.
- **`knock_stm_2021`**: 1.00% falling to 0.79% across the first wave.
- **`cebm_ifr_england_2020`**: 0.49% (0.36–0.67), all-age, as of 4 Aug 2020.
- **`phe_disparities_2020`**: among people already diagnosed, those 80+ were
  ~70× more likely to die than those under 40. A *case*-fatality relative risk,
  not an IFR — usable as a shape check on the age gradient, never as a rate.
- **`ons_deaths_registered_2020`**: age/sex mortality *rates* per 100,000
  population, full-year 2020. Needs restricting to Wave-window occurrences and
  dividing by an infection-prevalence estimate.
- **`odriscoll_nature_2021`** / **`levin_lancet_2022`** (international
  gap-fillers): 0.001% at age 5 rising to ~8.3–8.4% at age 80, doubling
  roughly every 7 years of age.
- **`isaric_ccpuk_20133_2020`** / **`phe_sariwatch_severity_2021`**:
  within-hospital case-fatality, not infection-fatality.

Note the spread: **0.49%, 0.79%, 0.90%, 1.00%** for what is nominally the same
England IFR. Part of that is real — hospitalised case-fatality fell fivefold
inside 2020 (`phe_sariwatch_severity_2021`: 31.9% in March to 10.9% in
June–August, back to 25.7% in December) — and part is vintage and definition.
A single fixed IFR for the Wave window is an average over a moving quantity,
and the rebuild should say which point in the wave it is claiming to represent.

## Care home (`ch`)

- **`knock_stm_2021`**: resident IFR 23.3%, IHR 18.8%, 29.8% ever infected.
  Modelled, England, 2020.
- **`cqc_care_home_excess_deaths_2020`**: all-cause excess ~6.5% of care-home
  beds. Primary release still not located; now low priority, since the ONS
  release below covers the same ground from a located primary source.

### The observed resident cohort, extracted

`uk_carehomes_active_surveillance_2021` — 179 UK care homes, 8,713 residents
with individual electronic records, 2 March – 14 June 2020 — is extracted to
three files in `sources/`
([mortality by age and sex](sources/uk_carehomes_active_surveillance_2021_table3_allcause_mortality_by_age_sex.csv),
[infection by age and sex](sources/uk_carehomes_active_surveillance_2021_table2_confirmed_infection_by_age_sex.csv),
[mortality by infection status](sources/uk_carehomes_active_surveillance_2021_table3_mortality_by_infection_status.csv)).

**It resolves the open question on its own headline number.** The 35.7% is an
*infection*-fatality among lab-confirmed residents — denominator 607 =
133 confirmed asymptomatic + 474 confirmed symptomatic — not a case-fatality
over the 2,075 symptom-defined cases. And it splits:

| Confirmed residents | Deaths | n | Fatality |
| --- | --- | --- | --- |
| Symptomatic | 202 | 474 | **42.6%** |
| Asymptomatic | 15 | 133 | **11.3%** |
| Both | 217 | 607 | **35.7%** |

So which figure the `ch_` rows want depends on whether the CSV's care-home
pathway is keyed on infection or on symptomatic disease — the headline 35.7%
is a blend of two quantities that differ fourfold.

**A second finding, and an unexpected one: inside a care home, age drives
outcome but not exposure.** Confirmed-infection incidence is essentially flat
across the age bands (6.0% under 75, 7.3% at 75–84, 7.1% at 85–94, 6.7% at
95+) while all-cause mortality over the same window rises monotonically
(14.1% / 18.2% / 21.0% / 26.7%). Male all-cause mortality was 22.9% against
17.6% female, adjusted HR 1.46. The paper bands age only for all-cause
mortality and for infection risk, never for COVID case-fatality, so there is
still no age-banded resident IFR from observation.

The cohort's 10.2% lab-confirmed-infected sits far below Knock's modelled
29.8% ever-infected, and the paper's own conclusion is that many infected
residents were never tested — so **35.7% is an upper bound on the true
resident IFR**, and the gap to Knock's 23.3% is largely that missing testing.

### The resident death split, and the denominator

`ons_care_home_weekly_deaths_2020` is extracted to three files from the
consolidated care-sector dataset, which supersedes the individual 2020 article
editions:
[weekly deaths by place of death](sources/ons_care_home_weekly_deaths_2020_table4_covid_deaths_by_place_of_death.csv),
[resident deaths by age and sex](sources/ons_care_home_weekly_deaths_2020_table2_resident_deaths_by_age_sex.csv),
and
[the care home population](sources/ons_care_home_weekly_deaths_2020_care_home_population_by_age_sex.csv).

Over the whole Wave window (registration weeks 12–31, through w/e 31 July
2020), resident COVID-19 deaths split **75.1% in a care home / 24.5% in
hospital / 0.3% elsewhere** — against the 72.2%/27.5% previously hand-noted
from the 1 May 2020 edition. The split moved as the wave went on, so the
vintage matters and the earlier figure should not be re-quoted.

**Do not confuse this with Table 10 above.** This counts deaths of care home
*residents* wherever they died; Table 10 counts deaths *occurring* in a care
home whoever the person was. They answer different questions and their
denominators are different populations.

The third file is the more valuable find: the ONS ad-hoc *Care home and
non-care home populations* release gives **418,710 care home residents in
England by age and sex** — 210,603 of them 85+ — alongside the matching
non-care-home population. That is the `ch_` denominator this databank has been
missing for every care-home count, and the general-population denominator that
goes with it.

One caveat carried by all three: the care-sector series is "involving
COVID-19" by date of **registration**, where Table 10 is "due to" by date of
**occurrence**. They are not directly differenceable (see
[Deaths by occurrence](../../CONTEXT.md#deaths-by-occurrence)).

### Reconciling the fatality figures

35.7% observed infection-fatality (upper bound, undertested), 23.3% modelled
IFR, 42.6% among the confirmed symptomatic, 11.3% among the confirmed
asymptomatic, and 27.3% of all resident deaths involving COVID-19. These are
five different quantities, not five estimates of one. Now that the care-home
population denominator exists, the reconciliation is arithmetic rather than
guesswork — but it is the rebuild's job, not this databank's.

## B.1.1.7 (Alpha) severity multiplier

New 2026-09-10, for the second-wave mission
([mission_second_wave_sources.md](../../docs/missions/mission_second_wave_sources.md)).
Everything above this section is a wild-type **level**; this is a
second-wave **relative multiplier** on it, folding into ADR 0003's
time-varying effective IFR as a further phase rather than a new mechanism —
see
[ADR 0003](../../docs/adr/0003-seed-infections-are-converted-through-a-time-varying-attack-weighted-ifr.md).
No table has been extracted to `sources/`: these are hazard/risk ratios read
straight off each paper's text, not banded data files.

**`nervtag_b117_severity_update_2021`** is the source to start from — the
government's own 11 Feb 2021 synthesis, presented to SAGE, of eleven
independent UK analyses of SGTF (the PCR proxy used for B.1.1.7 over this
window) against non-SGTF. Its conclusion: "it is likely that infection with
VOC B.1.1.7 is associated with an increased risk of hospitalisation and death
compared to infection with non-VOC viruses" — stated as *likely*, and it
notes absolute per-infection risk stays low.

| Study | Outcome | Estimate (95% CI) |
| --- | --- | --- |
| LSHTM | death, corrected for misclassification | HR 1.71 (1.48–1.97) |
| LSHTM | death, uncorrected | HR 1.58 (1.40–1.79) |
| LSHTM | death, **care home residents** | HR 2.43 (1.72–3.35) |
| LSHTM | death, **general population** | HR 1.53 (1.35–1.74) |
| Imperial | CFR ratio, case-control weighting | 1.36 (1.18–1.56) |
| Imperial | CFR ratio, standardised CFR | 1.29 (1.07–1.54) |
| Exeter | death | HR 1.7 (1.3–2.2) |
| PHE matched cohort | death | RR 1.65 (1.21–2.25) |
| PHE matched cohort | hospitalisation | OR 1.07 (0.86–1.33, ns) |
| PHS REACT-SCOT | death | HR 1.08 (0.78–1.49, ns) |
| PHS REACT-SCOT | death or admission | HR 1.40 (1.28–1.53) |
| PHS EAVE-II | hospitalisation | RR 1.63 (1.48–1.80) |
| PHS EAVE-II | death | RR 1.37 (1.02–1.84) |
| HOCI (hospital-onset) | in-hospital death | HR 1.09 (0.86–1.36, ns) |
| HOCI | ITU admission | HR 1.15 (0.86–1.53, ns) |
| ICNARC/QRESEARCH | ICU admission | HR 1.44 (1.25–1.67) |
| ICNARC/QRESEARCH | ICU mortality | HR 0.94 (0.82–1.09, ns) |
| CO-CIN (in-hospital only) | in-hospital CFR | OR 0.63–0.67 (both ns) |

Three things this settles:

- **The excess risk acts on who becomes severely ill, not on prognosis once
  hospitalised.** Every community/population-level analysis (LSHTM, Imperial,
  Exeter, PHE, EAVE-II) finds elevated risk; every in-patient-only analysis
  (HOCI, ICNARC, CO-CIN) finds none. The note reads this as compatible, not
  contradictory (para 5) — B.1.1.7 raises the chance of reaching hospital or
  dying, not the chance of dying given you are already there.
- **There is a real care-home/general-population split**, statistically
  significant: LSHTM's interaction term gives 2.43 for care home residents
  against 1.53 for the general population. If a second-wave multiplier is
  built, it should carry the same `ch_` asymmetry the wild-type IFR already
  has (see "Care home (`ch`)" above), not a single flat factor.
- **The age gradient is roughly flat across adult bands** — both LSHTM and
  Imperial report the CFR increase as consistent across 1–54/55–69/70–84/85+,
  with absolute risk not materially raised below 55. That argues for a single
  multiplicative factor by age (unlike the hospitalisation multiplier below,
  which is not flat), simplifying a fold into `effective_ifr`.

**`davies_nature_2021`** is the LSHTM analysis at its later, peer-reviewed
data cut — Nature, 2,245,263 community tests linked to 17,452 deaths within
28 days over 1 Sep 2020 – 14 Feb 2021, 4,945 with known SGTF status, Cox model
adjusted for age, sex, ethnicity, deprivation, care home residence, local
authority and test date. Hazard of death 55% higher (39–72%) unadjusted for
misclassification, 61% higher (42–82%) corrected — close to, but not
identical to, the NERVTAG note's 71%/58% read on an earlier cut of the same
core dataset; the numbers move between data cuts and the note above should be
treated as the more complete synthesis, not this as a contradiction of it.
For a 55–69-year-old man the absolute 28-day death risk rises from 0.6% to
0.9% (0.8–1.0%). Paywalled on nature.com via `idp.nature.com`; read via the
medRxiv preprint or PMC7872389 instead, per the standing route note above.

**`nyberg_bmj_2021`** (Public Health England, BMJ) is the hospitalisation
companion, largely the same authorship and evidence base: 839,278
laboratory-confirmed community cases, 23 Nov 2020 – 31 Jan 2021, matched on
age, sex, ethnicity, deprivation, specimen week and local authority; 36,233
hospitalised within 14 days. Stratum-adjusted hospitalisation HR 1.52
(1.47–1.57) overall, but **not flat by age**: 0.93–1.21 under 20, 1.29 at
20–29, 1.45–1.65 at 30+. That is a materially different shape from the
mortality multiplier's near-flat adult gradient above, so a single second-wave
multiplier applied to both `hospital` and the fatal columns would be wrong —
the two need separate age profiles if the effective-IFR extension goes that
far. Full text not yet read past the search-snippet level.

What is not yet done: no source here gives an absolute Alpha-specific IFR or
IHR level, only a multiplier on the wild-type level already catalogued above.
Whether ADR 0003's `effective_ifr` wants a third sigmoid phase (importation →
wave-one → Alpha) or a flat multiplicative factor applied on top of the
existing two phases is a modelling decision for whoever encodes this, not
settled here.

## Provenance of the current table

**`verity_lancet_id_2020`** is catalogued not as a UK source but as the likely
origin of the malformed CSV: 10-year bands (0-9 to 80+), China-based, roughly
1 in 5 of the infected 80+ needing hospitalisation versus ~1% of under-30s.
If the current CSV carries 5-year bands, someone interpolated them, and that
interpolation is a candidate explanation for the 80+ brackets summing above 1.
Worth confirming before the rebuild, so the same mistake is not repeated.

## What to do first

1. ~~Pull `knock_stm_2021`'s table S9~~ — **done**, in
   `sources/`, along with table S8 and data files S3-S4. Remaining from this
   source: the Fig. 3 panel data (the fitted splines themselves), and a
   decision on the end-of-second-wave vintage.
2. ~~Pull `react2_ward_2021`'s age- and sex-specific IFRs~~ — **done**, both
   panels in `sources/`. Its 75+ IFR of 11.64% against Knock's 7.6% at 80+ is
   the open reconciliation.
3. ~~Pull the ONS and NRS place-of-death tables~~ — **done**, all three, plus
   the NHS England hospital-death numerator. See the `home_ifr` /
   `hospital_ifr` / `icu_ifr` section: the split is age-dependent, Wales
   matches England, Scotland genuinely does not.
4. ~~Extract `asymptomatic_meta_analysis_2022`'s age structure~~ — **done**,
   and this pass recovered the full preprint (the medRxiv PDF path works), which
   mostly served to downgrade it: two-thirds hospitalised cohorts, no UK study,
   per-age values only in a figure. Superseded by `sah_pnas_2021`.
5. ~~Settle the `asymptomatic` definition and level~~ — **done**, 2026-08-25.
   Never-symptomatic, and **0.467 / 0.321 / 0.197** over 0–18 / 19–59 / 60+
   from `sah_pnas_2021`, not the 0.19 flat this file previously implied. Two
   sources added (`sah_pnas_2021`, `buitrago_garcia_living_review_2022`) and
   one already-catalogued source re-read: `react2_ward_2021`'s symptom panel,
   32.2% of 5,544 seropositives, which is the UK check on the adult class. The
   oldest unresolved item in this file is closed; see the `asymptomatic / mild`
   section and [CONTEXT.md](../../CONTEXT.md#asymptomatic).
6. **Settle what `home_ifr` means** — "not in hospital" or "in a private
   residence". At 90+ the two readings differ by more than an order of
   magnitude (50.8% of deaths in a care home against 2.9% at home), and the
   mission's Scope does not decide it. Nothing in the care-home columns can be
   built until it is.
7. **Decide the 80+ structure.** No source found bands above 80 finely.
   `levin_lancet_2022`'s continuous fit is the only way to get 80-84/85-89/90+
   shape, and it is international — so this is a judgement call to make
   explicitly, not one to let an interpolation make silently. Note that ONS
   Table 10 *does* band place of death to 90+, so the place-of-death split
   has finer age resolution than any rate in the databank.
8. **Reconcile the male excess.** NHS England's in-hospital deaths run
   60.8% male; `react2_ward_2021`'s own death counts run 18,575 of 30,180
   male, 61.5%, so the two agree — but
   `uk_carehomes_active_surveillance_2021` gives an adjusted mortality
   HR of 1.46 for men *within* care homes, where the population is 65% female.
   ONS Table 10, which includes care homes, runs only 55.3% male (25,822 of
   46,736) — so the male share of deaths drops by six points as soon as care
   homes are counted in. The sex effect and the setting effect are entangled,
   and the CSV stratifies on sex without stratifying on setting.
