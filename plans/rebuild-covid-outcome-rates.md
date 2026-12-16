# Plan: rebuild the covid19 infection outcome rates table

Replaces `data/data/infection_outcome_rates_covid19.csv`, diagnosed as malformed
(see [Why the old table was replaced](#why-the-old-table-was-replaced)),
from the databank at
[data/infection_outcome_rates_evidence/](../data/infection_outcome_rates_evidence/).
Scope settled by grill 2026-08-25. Terms used here are defined in
[CONTEXT.md](../CONTEXT.md): [Outcome rate](../CONTEXT.md#outcome-rate),
[Residence setting](../CONTEXT.md#residence-setting),
[Wave window](../CONTEXT.md#wave-window), [XLGU](../CONTEXT.md#xlgu).

## Why the old table was replaced

The old table had negative values in its `severe` column and rows summing to
as much as 1.33. This section is the diagnosis of that table, not a
description of the rebuilt one.

`configs/config_2020_covid/disease.yaml` defines eight trajectories —
`asymptomatic, mild, severe, hospital, icu, home_ifr, hospital_ifr, icu_ifr` —
matched 1:1 by the CSV's eight value columns. They are mutually exclusive
paths (`hospital` is "admitted, recovers on the ward, never ICU, does not
die"), so each row's eight weights must sum to 1.

### Defect 1, structural: `hospital` held a superset

Two identities held exactly in all 40 old rows:

- `severe = 1 − asymptomatic − mild − hospital − home_ifr`
- `row sum = 1 + icu + hospital_ifr + icu_ifr`

So the CSV was built to a *five*-way partition
`{asymptomatic, mild, severe, hospital, home_ifr}`, with `icu`,
`hospital_ifr`, `icu_ifr` nested *inside* `hospital` (every row had
`hospital ≥ icu + hospital_ifr + icu_ifr`; 90-94 male: 0.703 vs 0.306). The
engine reads them as eight siblings, so the subdivisions leak out beside their
parent and the row sum overshoots by their total. Fixable by rearrangement.

### Defect 2, numerical: columns from incompatible sources

Even un-nested, the four columns the residual subtracts exceed 1 at older
ages — males:

| age | asym | mild | asym+mild | hospital | home_ifr | sum | severe |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 70-74 | 0.214 | 0.523 | 0.737 | 0.150 | 0.006 | 0.893 | 0.107 |
| 75-79 | 0.214 | 0.523 | 0.737 | 0.243 | 0.016 | 0.996 | 0.004 |
| 80-84 | 0.192 | 0.461 | 0.653 | 0.376 | 0.023 | **1.052** | −0.052 |
| 90-94 | 0.192 | 0.461 | 0.653 | 0.703 | 0.058 | **1.414** | −0.414 |

`asymptomatic + mild` is flat at 0.653 over 80, leaving 0.347 for all severe
outcomes, while `hospital` alone claims 0.703: the symptom fractions and the
hospitalisation rate came from different sources and were never reconciled.
**This is what made `severe` negative, and no rearrangement fixes it** —
renesting by subtraction gives `severe = severe_old + icu_ifr`, −0.408 instead
of −0.414 at 90-94.

### Consequence in the engine

The sampler sums the weights, divides through if the sum exceeds 1, and takes
the first index whose cumulative sum exceeds the draw
(`JUNE2/src/epidemiology/disease.cpp:423`, `:449`). Nothing clamped
negatives, so per row:

- every column realised at `nominal / row_sum`, except —
- a negative `severe` realised at **exactly zero** (the cumulative sum dips,
  so no draw first-hits it);
- `hospital` absorbed the deficit: realised `= (hospital + severe) / row_sum`,
  only because it follows `severe` in `disease.yaml` — reordering the
  trajectory list changed the results.

90-94 male: hospitalisation simulated at 0.22 against a nominal 0.70, and
nobody followed the severe-at-home trajectory.

Realised IFR was `(home_ifr + hospital_ifr + icu_ifr) / row_sum`. Realised
over nominal, males: 0.92 at 70-74, 0.87 at 80-84, 0.82 at 85-89, 0.77 at
90-94; females similar but shallower; equal below ~55. So the model ran
10–25% under its own nominal IFR in exactly the bands supplying nearly all
deaths, and neither figure was a defensible IFR — the nominal columns are only
one if the table is a partition. No correct number to divide deaths by meant
no calibration against real death counts.

### What the fix requires

Defect 2 means the table is replaced, not patched: the age-specific
asymptomatic and mild fractions and the hospitalisation rate must be
re-sourced together, consistent by construction — hence the two-source
structure below. Given consistent inputs, defect 1 is arithmetic:

```
hospital := hospital − icu − hospital_ifr − icu_ifr
icu      := icu − icu_ifr
severe   := 1 − asymptomatic − mild − hospital − icu
                − home_ifr − hospital_ifr − icu_ifr      (residual)
```

Rows then sum to 1, nothing is negative, the sampler's renormalisation never
fires, and the fatal columns become the IFR. **This raises the mortality of
every earlier COVID run.** `DiseaseLoader::validateOutcomeRowSums`
(`JUNE2/src/loaders/disease_loader.cpp:534`) must throw on bad sums and
negative rates rather than warn.

Two related findings:

- **No care-home split.** The loader read only `file:` from `disease.yaml`'s
  `outcome_rates_csv:` block; its `gp`/`ch` populations and care-home rule were
  inert, so a 90-year-old care-home resident drew the same row as one in a
  private household. A `filter.activities.residence.venue_type` column fixes
  this — hence residence setting as a key below.
- **Vaccine interaction.** `applyVaccineEfficacyShift`
  (`JUNE2/src/epidemiology/disease.cpp:464`) runs on unclamped weights and
  moves mass the wrong way when one is negative. Inert for 2020; live for any
  vaccinated scenario. Not addressed by this plan.

## Two sources carry the table

Everything else is corroboration, and the file says so per column.

- **`knock_stm_2021`** — one fitted model for England 2020, 5-year age bands,
  care home residents as a separate risk group. Supplies IHR, IFR, and the
  pathway ratios inside hospital. Table S9 and data file S4, both extracted.
- **`ons_weekly_deaths_place_of_occurrence_2020`** — Table 10, 46,736 deaths
  due to COVID-19 by occurrence, place of death crossed with age and sex.
  Splits the sourced IFR into its three fatal columns.

Two supporting numbers, one each:

- **`sah_pnas_2021`** — 46.7 / 32.1 / 19.7% never symptomatic at 0–18 / 19–59 /
  60+, the whole of the `asymptomatic` column. Settled 2026-08-25, replacing the
  0.19 flat this plan carried in; see adjustment 5 and
  [CONTEXT.md](../CONTEXT.md#asymptomatic).
- **`ons_care_home_weekly_deaths_2020`** — 75.1%/24.5%, the resident
  in-place/transferred split the ch rows need and Table 10 cannot give.

Plus two ratio-only borrowings: `react2_ward_2021`'s 1.5x sex gap, and
`nrs_scotland_covid_deaths_2020`'s Scottish hospital share as a ratio against
England's.

## Shape of the file

Keyed on three things — age, sex, and residence setting — with one geography
exception. Rows are matched **first to last**
(`JUNE2/src/epidemiology/disease.cpp:26`), so the order below is load-bearing.

```csv
filter.age,filter.sex,filter.geo_unit.XLGU,filter.activities.residence.venue_type,asymptomatic,mild,severe,hospital,icu,home_ifr,hospital_ifr,icu_ifr
65-120,male,Scotland,care_home,...      <- 2 rows, Scottish residents
65-120,female,Scotland,care_home,...
65-120,male,,care_home,...              <- 2 rows, residents elsewhere
65-120,female,,care_home,...
0-4,male,,,...                          <- 38 rows, general population
...
90-120,female,,,...
```

**42 rows**: 38 general population (19 bands x 2 sexes) and 4 care home.

Three structural changes from the current file:

- **`filter.activities.residence.venue_type`** is new. Supported today, no
  engine change — `JUNE2/src/core/config.cpp:1002` lists the path. The
  precedent is `policies.yaml`, which gates on `activities.residence.venue_type
  == care_home` in several places, **not**
  `infection_outcome_rates_plague.csv`, which an earlier draft cited: that file
  filters on `infector_symptom` and `transmission_mode` and carries no venue
  type at all. Both configs go through the same `filtering::matchesCriteria`,
  so the mechanism is proven — just one config away from where the plan claimed
  it. This is the first venue type in an *outcome rates* CSV. The inert
  `populations: gp/ch` block in `disease.yaml` stays inert and is not the route.

  **A typo here fails silently**, and that is the one thing about this column
  worth remembering. `resolveOrThrow` validates the geo path and throws on a
  bad XLGU name; it does not validate venue types
  (`JUNE2/src/core/config.cpp:991`), so an unresolvable name keeps
  `target_code = -1`, matches nobody, and raises nothing. Mistype `care_home`
  and all four ch rows match zero residents, every resident falls through to
  the gp rows, and the effective IFR that sizes the Ignitions is wrong — with
  the rows still summing to 1.0, so item 4's promoted check stays quiet too.
  Referred to the engine as
  `JUNE2/tmp/june2-missions/mission-05-selection-criterion-venue-type-silent.md`.
  Until that lands, **the ch rows must be checked against a non-zero
  population** rather than the token being trusted — in the read-only check
  beside the sex shares, not in the build script, which stays a pure function
  of the databank (see Validation).
- **`filter.geo_unit.XLGU`** is new, and matches by *ancestor unit name*
  (`GEO_ANCESTOR`, `JUNE2/include/core/config.h`), so Scotland costs two rows
  rather than one per SGU. A dash in the value is **not** the trap an earlier
  draft claimed: `parseCriterionFromKeyValue`
  (`JUNE2/src/utils/filtering.cpp:152`) does try a range split on the first
  dash, but both halves must parse as integers, and the `stoi` throw falls
  through to a plain string comparison. `Yorkshire and The Humber` is safe, and
  so would a hyphenated name be. The real constraint is narrower: the value
  must not look like `<int>-<int>`, and none of the eleven does.
- **Above 80: flat levels, sourced splits.** `80-84`, `85-89` and `90-120`
  replace the current `80-84/85-89/90-94/95-99`. All three carry the **same**
  IHR and IFR — Knock's S9 stops at `80+` and no source bands a rate above it,
  so inventing a gradient there is precisely what drove the current file's
  `hospital` to 0.75 and `severe` to -0.41.

  They differ only in `h`, the ONS home share, which **is** sourced above 80:
  Table 10 bands 80-84 / 85-89 / 90+ and its hospital share falls 84.1% ->
  44.8%, most of that fall happening inside this range. Collapsing to one
  `80-120` row would discard that, and would break the place-of-death check in
  Validation for a structural reason rather than a data one — the simulated
  90+ hospital share too high, 85-89 too low, with no way to tell the collapse
  from the table.

  Level and split are separable, and only the level is unsourced. Effective
  IFR is unchanged either way, since IFR is identical across the three and only
  its distribution over `home_ifr`/`hospital_ifr`/`icu_ifr` moves — so the
  Ignitions are untouched and item 7 keeps its 1.30%.

  **The header comment must say the three rows share one IFR by construction**,
  or a later reader will take the repeated figures for a copy-paste error and
  helpfully interpolate them.

## How each column is built

Per general-population band, in this order. `IHR` and `IFR` are the S9 columns.

| Column | Construction |
| --- | --- |
| `asymptomatic` | `0.467` / `0.321` / `0.197` by age class — see adjustment 5 |
| `home_ifr` | `IFR x h`, `h` = ONS home share, care home column dropped and renormalised. `h` varies by age at Table 10's own resolution, including above 80 |
| `hospital_ifr` | `IFR x (1-h) x (1 - icu_share)` |
| `icu_ifr` | `IFR x (1-h) x icu_share` |
| `icu` | `IHR x p_ICU - icu_ifr` |
| `hospital` | `IHR - icu - icu_ifr - hospital_ifr` |
| `severe` | sized at `IHR` — same magnitude, disjoint group; see adjustment 3 |
| `mild` | `1 -` everything above |

where `icu_share` is the ICU share of in-hospital deaths, from Knock's own
pathway probabilities as a **ratio only** — level always comes from the sourced
IFR:

```
icu_share = p_ICU(p_ICU_D + (1-p_ICU_D)p_W_D) / [ same + (1-p_ICU)p_H_D ]
```

`p_H_D` is general-ward death and `p_W_D` is stepdown death, established by
checking S4 against S8's named scaling columns (the S4 names are ambiguous on
their own; `p_H_D` 55-59 / 80+ = 0.238 matches S8's `death_general_inpatients`,
`p_W_D` matches `death_in_stepdown`). Deaths after stepdown from ICU count as
`icu_ifr`, because the engine has no stepdown state and the person's path went
through ICU.

Five adjustments layered on:

1. **Vintage: `IFR x 1.266`, `IHR` untouched.** S9 is evaluated at the end of
   the *second* wave. 1.00/0.79 is Knock's own main text, so the correction
   introduces no new source. IHR stays put because UKHSA independently gives
   2.6% for 2020 against Knock's 2.55% — a level check at the right vintage,
   not a claim about why IFR moved.

   **Applied uniformly to all three fatal columns, with no mechanism claimed.**
   Knock's 0.79 is one fitted scalar over a whole model; it is not decomposed
   into better treatment and better ascertainment, and attributing it to either
   claims more than the source says. An earlier draft justified it by PHE
   SARI-Watch's fall in hospitalised case-fatality (31.9% in March against
   10.9% in June-August). That was the wrong evidence: it is a hospital
   mechanism, and it would argue for exempting `home_ifr`, where nobody
   occupies a bed. Scaling only the in-hospital columns was rejected for a
   sharper reason — it shifts the place-of-death mix, which is precisely the
   quantity ONS Table 10 is held back to check. Tuning it would move that
   panel from out-of-sample to in-sample. Uniform scaling leaves the mix
   untouched and keeps the check honest.
2. **Sex: 1.5x on IFR only**, normalised so the band mean returns Knock's
   published figure exactly:

   ```
   rate_male = IFR x 1.5 / (f_m x 1.5 + f_f)
   ```

   IHR is sex-neutral; no source measures it by sex. Corroborated three ways —
   REACT-2's death counts 61.5% male, NHS England's 60.8%, care-home adjusted
   HR 1.46.

   **`f_m` comes from ONS mid-2020 England, not from the world file.** The
   normaliser is not a detail: at 80+, `f_m` is near 0.35, so the same 1.5x
   yields materially different rates depending on which sex shares feed it.
   Reading them off `world_state.h5` would make a table of published evidence
   partly a readout of the world — swap or regenerate the world and a "sourced"
   number moves with no source changing. ONS also matches Knock's own England
   denominator. The world is built from census data on exactly this split, so
   the two should agree to within rounding; that agreement is asserted here and
   **checked**, not assumed (see Validation).

   Consequence worth naming: sex-splitting IFR while leaving IHR sex-neutral
   makes `hospital` sex-dependent by subtraction, males lower. That is the
   right direction — equal admissions, more male deaths, so fewer male ward
   recoveries — and it is derived, not asserted.
3. **`severe` sized at `IHR`**, the table's one unsourced number. Nothing in 30
   sources measures symptomatic-at-home-not-hospitalised; the databank records
   that as a tested negative, not an open search. So the column is *estimated
   as equal in size to* IHR — roughly as many severely ill at home as admitted.
   Not an identity: the two groups are disjoint, and no source says they are
   the same size. Borrowing IHR's age gradient beats inventing one, and it can
   never drive `mild` negative, since IHR peaks at 0.30. **Mark it `[GUESS]`**
   in the file header, the way `policies.yaml` marks `isolate_when_severe`'s
   0.8.
4. **Care home rows** take `IHR` 0.19 and `IFR` 0.23133 flat, **unscaled** —
   Knock's resident figure is 23.1% at end-of-second-wave against 23.3% quoted
   for end-of-first-wave, so that row is vintage-free **by measurement**. Note
   the footing: residents are exempt because Knock separately measured them at
   both vintages and the figure did not move, *not* because their deaths happen
   outside hospital. The latter would be a mechanism claim, and adjustment 1
   makes none. Place of
   death is 75.1% in place / 24.5% transferred; for Scotland the transfer rate
   is multiplied by 45.5/64.0 = 0.711, giving 17.5% transferred. `icu` and
   `icu_ifr` use the 80+ pathway values, which residents inherit by
   construction in S8 and are therefore not independent evidence.
5. **`asymptomatic`: `sah_pnas_2021` used whole — 0.467 / 0.321 / 0.197** at
   0–18 / 19–59 / 60+. Settled 2026-08-25 by the investigation this plan
   referred out; decision in [CONTEXT.md](../CONTEXT.md#asymptomatic), evidence
   in the databank's `evidence.md`. **This replaces the 0.19 flat**, and it
   roughly doubles the column: about 0.35 population-weighted.

   The column means **never symptomatic**, which the engine forces — the
   trajectory is picked at infection and run to recovery — so the at-swab
   figures (63.1% REACT-1, ~66% ONS) are a different quantity, not a rival
   estimate. What changed is the *level*: 0.19 was the lowest reading in the
   evidence base, taken on the most sensitive symptom instrument in it (any of
   14 app symptoms logged over months, n = 48), and quoted as though it were the
   consensus. The same 48 people give 27% on the three core symptoms, and
   `react2_ward_2021`'s 5,544 seropositives give 32.2%.

   Level and gradient come from **one table on purpose**. The UK check is
   `react2_ward_2021`'s adult figures — 30.0% at 18–34, 29.1% at 35–64 —
   against Sah's 32.1% for 19–59, so anchoring on the UK would move that band by
   ~0.02 and cost the internal consistency. Its 65+ figure of 48.9% is not used:
   it runs against every other source and is most likely survivorship in a
   postal survey of community-dwelling adults. It covers no children.

   Mapping: `0-4` … `15-19` child, `20-24` … `55-59` adult, `60-64` … `90-120`
   elderly; care home rows take the elderly value, the same source measuring
   long-term-care settings at 17.8% against its own 19.7%. **Not sex-split** —
   `sah_pnas_2021` tests it and finds nothing (p = 0.27). A step function is
   deliberate: interpolating between class midpoints would claim a curve shape
   only `asymptomatic_meta_analysis_2022`'s spline supports, and that spline is
   two-thirds hospitalised cohorts with no UK study in it.

   **Consequence, and it is not small.** `mild` absorbs the whole change, the
   fatal columns are sourced independently, so the effective IFR and the eleven
   Ignitions do not move — item 7 keeps its 1.30%. But this is *not*
   mean-preserving: the population-weighted asymptomatic fraction goes 0.19 →
   ~0.32, so roughly an eighth of all infections move from
   `infectiousness_factor` 1.0 and inside `isolate_when_mild` to 0.32 and
   outside every symptom policy. Aggregate transmission falls materially, which is one
   more reason the sweep re-run is mandatory rather than tidy-up.

**The Scottish number is a ratio, never a level.** NRS's 48.1% is all Scottish
deaths *occurring in* a care home; ONS's 75.1% is deaths *of residents*
wherever they occurred. Substituting one for the other inverts the finding and
makes Scots residents look more likely to be hospitalised.

## The table this produces

General population, sex-averaged. Rows sum to 1.0000 throughout; smallest cell
is 1e-6; nothing is negative. `asym` and `mild` carry adjustment 5's values —
0.4670 below 20, 0.3210 from 20 to 59, 0.1970 from 60 up — with `mild` absorbing
the difference band for band. Every other column is unchanged from the 0.19
draft, which is the point: the revision touches two columns and no total.

| band | asym | mild | severe | hospital | icu | home_ifr | hosp_ifr | icu_ifr | IFR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0-4 | 0.4670 | 0.5284 | 0.0023 | 0.0020 | 0.0002 | 0.00001 | 0.00004 | 0.00006 | 0.00011 |
| 20-24 | 0.3210 | 0.6779 | 0.0006 | 0.0004 | 0.0001 | 0.00000 | 0.00000 | 0.00002 | 0.00003 |
| 45-49 | 0.3210 | 0.6509 | 0.0140 | 0.0080 | 0.0048 | 0.00014 | 0.00019 | 0.00101 | 0.00134 |
| 60-64 | 0.1970 | 0.6677 | 0.0670 | 0.0332 | 0.0232 | 0.00128 | 0.00257 | 0.00804 | 0.01189 |
| 70-74 | 0.1970 | 0.4607 | 0.1700 | 0.0977 | 0.0321 | 0.00234 | 0.01966 | 0.02053 | 0.04252 |
| 75-79 | 0.1970 | 0.1989 | 0.3000 | 0.1870 | 0.0315 | 0.00407 | 0.05512 | 0.02641 | 0.08559 |
| 80+ | 0.1970 | 0.1980 | 0.3000 | 0.2006 | 0.0079 | 0.00505 | 0.08392 | 0.00753 | 0.09649 |

**The 80+ line is provisional and stands for three rows**, `80-84` / `85-89` /
`90-120`. It is the pre-split figure, carried over from the draft that
collapsed them. `asym`, `severe`, `hospital`+`icu`+fatal (i.e. IHR) and the
`IFR` total are identical across all three by construction; the three fatal
columns redistribute between them as `h` moves with Table 10's own bands, and
`hospital` and `icu` follow by subtraction. The build script produces the
actual figures — this row is not one of them.

Care home, 65-120:

| rows | asym | mild | severe | hospital | icu | home_ifr | hosp_ifr | icu_ifr |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| elsewhere | 0.1970 | 0.2486 | 0.1900 | 0.1280 | 0.0051 | 0.1744 | 0.0522 | 0.0047 |
| Scotland | 0.1970 | 0.2321 | 0.1900 | 0.1431 | 0.0065 | 0.1909 | 0.0371 | 0.0033 |

The ch/gp asymmetry Knock found falls out rather than being asserted:
residents carry roughly triple the IFR of the community 80+ and a *lower*
hospital branch, and three quarters of their deaths land in `home_ifr`.

## Work items

1. **Extract ONS mid-2020 England population by 5-year band and sex** into the
   databank, with its own `sources.csv` row. Nothing there carries it today:
   the nearest is the care-home ad-hoc's non-care-home denominator, whose bands
   (0-15 / 16-24 / ... / 85+) are far too coarse for the sex weights. The
   figure is already used elsewhere in the project — `CONTEXT.md`'s shielded
   3.949% is against it — but has never been committed as an extract.
   Prerequisite for item 2.
2. **`scripts/build_outcome_rates.py`** — new. Reads the extracts in
   `data/infection_outcome_rates_evidence/sources/` and writes the CSV. **Does
   not read the world file**: with item 1 landed, the table is a pure function
   of the databank, and that is the property worth protecting. Every constant
   not read from an extract (1.266, 1.5, k=1, 0.711) declared at the top
   with its source. The file must be generated, not hand-written, for the same
   reason `ignition_schedule.csv` is.
3. **CSV header comments** naming, per column, the source and any borrowing.
4. **Make the loader throw.** `DiseaseLoader::validateOutcomeRowSums`
   (`disease_loader.cpp:534`) detects a bad row sum and only warns — and it
   *already fires today*, on 5 of the current file's 40 rows, worst sum 1.326.
   The warning was printed and ignored, so the fix is to make that check
   throw; rejecting negative rates is a second net, not the first one.
5. **Delete the dead `calculated_outcomes` block** from `disease.yaml`, or wire
   it up. The loader reads only `file:` from `outcome_rates_csv`, so its
   `severe: 1.0 - asymptomatic - mild - hospital - home_ifr` formula is inert
   and contradicts what the new CSV does.
6. **Teach `scripts/build_seeding_reference.py` the residence-setting key.**
   Must land before item 7, which consumes its output.

   `load_outcome_rates` (`:63`) keys every row on `(low, high, sex)` parsed
   from `filter.age` alone, and reads no other filter column. Against the new
   38-row file that fails three ways, worst first:

   - **The two care home rows per sex collide silently.** Scotland and
     elsewhere are both `65-120,male`; the dict write at `:69` is
     last-wins, so Scotland's rates would be applied to every resident in
     Great Britain. No error, no warning — the run just uses the wrong table.
   - **`65-120` enters `bands` as a band in its own right**, overlapping
     `65-69` through `80-120`. Whatever weights the bands are combined with,
     residents get counted twice and the 65+ community once too often.
   - **Residents draw general-population rates** where the collision does not
     already dominate, understating the effective IFR.

   So the key has to become `(low, high, sex, venue_type, xlgu)` and the
   population weighting has to read each person's residence venue type and
   XLGU from the world file, not their age and sex alone. The world already
   carries both — `activities.residence.venue_type` and the `XLGU` geo level
   `load_world_population` reads at `:78`.

   Match rows the way the engine does: **first to last, first match wins**
   (`disease.cpp:26`). Reimplementing the precedence as "most specific wins"
   would agree with the engine on this file and diverge on the next one.
7. **Regenerate the eleven Ignitions.** Flat-weighted effective IFR moves from
   1.60% to **1.30%**, so infections per death goes 62 -> 77 and **seeds rise
   about 24%**. The PRD already anticipates this
   (`february-2020-seeding-schedule.md:139`). Separate commit, after the
   table lands.

## Validation, before the seeds are touched

- Every row sums to 1 within 1e-9; no negative cell. Mechanical, in the build
  script.
- **The care home rows match somebody.** Count the world's people whose
  `activities.residence.venue_type` is `care_home` and confirm it is the
  expected 328,062, not zero. Guards the silent-typo failure above, which no
  other check in this plan can see. Same read-only script as the next check.
- **Sex shares: world against ONS.** Per 5-year band, compare the world file's
  male share with the ONS mid-2020 England figure the table is normalised on.
  They should agree closely — the world is built from census data on this very
  split — and the check exists to catch the case where they do not, since a
  divergence would mean the simulated band mean no longer returns Knock's
  published figure. A read-only check, outside the build script: the build
  must stay a pure function of the databank.
- **Place of death.** Run the Wave window and compare simulated deaths by place
  and age against ONS Table 10 — all-ages **64.9% hospital-or-hospice** / 30.1%
  care home / 4.3% home, and the 84.1% -> 44.8% hospital gradient. Note the
  target is hospital **plus hospice**, because hospice folds into
  `hospital_ifr`; comparing against Table 10's bare 64.0% would show a standing
  0.9pp overshoot that is an artefact of our own classification, and send
  someone hunting a bug that is not there. This is the real test of the gp/ch
  split, and it is a genuine out-of-sample check: Table 10's *care home* column
  was never used to build the gp rows.
- **ICU mortality** against ICNARC's 18.9 / 40.4 / 59.2% by band. Independent
  of CHESS, so it corroborates rather than restates.
- **Sex.** Simulated deaths should run 55-61% male depending on whether care
  homes are counted in — the six-point swing between ONS Table 10 and REACT-2
  is a diagnostic that the ch rows are doing something.

## Known gaps, carried forward deliberately

- **`severe` is unsourced.** One assumed multiplier. Nothing measures it.
- **`asymptomatic`'s gradient is international, and its two ends are the
  weakest part of it.** Settled at 0.467 / 0.321 / 0.197 (adjustment 5), but
  what the UK evidence actually pins is the middle: `react2_ward_2021` covers
  18–64 well (5,544 seropositives), covers **no children at all**, and gives a
  65+ figure that runs the wrong way and is discarded as survivorship. So the
  paediatric class — the largest single value in the whole table — rests on 18
  international studies with a CI of 32–62%, and the elderly class rests on a
  judgement about which of two conflicting sources to believe.

  Bounded: the fatal columns are sourced independently, so the whole revision
  lands in `mild`, the effective IFR does not move, and the Ignitions are safe.
  Transmission is exposed and this time not trivially — see adjustment 5.
- **The Scottish general population draws England's place-of-death split**,
  though it measurably should not. Scotland's divergence is not confined to
  care homes, which is what giving it `care_home` rows alone implies. Over NRS
  weeks 12-31, Scotland is 46.3% hospital / 46.5% care home / 7.1% home against
  Table 10's 64.0 / 30.1 / 4.3 — and *excluding* care homes the gap survives:
  86.4% of non-resident Scottish COVID deaths were in hospital against 92.5%
  in England and Wales, so the Scottish gp home share is close to double.

  Measured and left, not overlooked. Correcting it means 38 more rows (19 bands
  x 2 sexes), taking the file to 80 and making the geography exception the rule.
  Against that: the effective IFR does not move either way, so the Ignitions and
  everything fitted downstream are untouched; the place-of-death validation runs
  against ONS *England and Wales*, so the 38 rows would be untestable by any
  check in this plan; and Scotland is ~8% of GB, so the GB-aggregate mix shifts
  by tenths of a point.

  Note this is decided the opposite way from the 80+ split, which preserves the
  same quantity across age. The difference is checkability, not principle: the
  80+ split buys a correction Table 10 can verify, this one buys a correction
  nothing here can. If a Scottish place-of-death check ever enters the
  validation set, this gap should be reopened first.
- **Care home rows have no age structure**, because no age-structured resident
  IFR exists anywhere. A 66-year-old and a 99-year-old resident draw the same
  row.
- **Residents under 65 draw general-population rates.** ONS counts 69,878 in
  England (17% of residents); this world has 10,324 (3%), so it
  under-represents working-age homes. Not something this table can fix.
- **Wales gets no rows of its own** and needs none: it is indistinguishable
  from England on every place-of-death panel (64.6% against 63.9% hospital).
  What is missing for Wales is a severity *rate*, and no source has one.
- **The table represents one point in a moving quantity.** Hospitalised
  case-fatality fell fivefold inside 2020. A single Wave-window table averages
  over that; the vintage scaling picks the start of the first wave and says so.

## Settled by grill, 2026-08-25

The questions this plan previously left open, now closed. The reasoning is kept
rather than just the answer, because in each case the obvious route to it was
the wrong one. Decisions that changed the construction itself — the vintage
scaling and the sex denominator — are recorded where they bite, above.

- **`hospice` (0.7-1.0% of deaths) folds into `hospital_ifr`.** Not a
  judgement about institutional deaths — the glossary decides it. `home_ifr` is
  defined by *residence* ("death at the person's own residence", never "died
  outside hospital"), and a hospice is not a residence. The looser reading was
  already rejected because it double-counts once residents carry their own
  rows. Nothing is left over. **This moves the validation target**: see below.
- **The `severe` multiplier stays at `k = 1` and is never fitted.** Settled by
  grill; the reason is not the one that first suggests itself. There is no
  calibration loop to cut: `severe` is not a fatal column and
  `selection_key: severe` selects a trajectory that recovers
  (`disease.yaml:141`), so `k` cannot move the effective IFR and the Ignitions
  do not depend on it. Only `mild` absorbs a change.

  What `k` does move is transmission, because `severe` gates
  `isolate_when_severe` (`policies.yaml:122`) — and there it is **degenerate
  with transmissibility**, the knob already swept across nine arms in
  `80fef8d`. Fitting `k` against hospital occupancy would not recover a true
  severe rate; it would recover whatever value pairs with the transmissibility
  that happened to be held fixed. That is one free parameter fitted against
  another, and it would launder an assumption into a fitted number.
  Transmissibility carries the calibration; everything else holds still.

- **The Ignitions are regenerated in a later commit.** Checked, not assumed:
  nothing has been tuned against the interim seed values. `1fc9c72` is HEAD,
  and the working tree carries no config or seed change — only `CONTEXT.md`,
  two analysis notebooks and this plan. So the table can land on its own.

  The consequence the plan had missed is downstream, not upstream. Every arm of
  the nine-arm transmissibility sweep (`80fef8d`) repoints only `disease_file`
  and shares `configs/config_2020_covid`'s seeds, contact matrices and
  policies. So all nine arms read the *same* outcome rates table and the *same*
  `infection_seeds.yaml` — and both change here. **The sweep goes stale on both
  counts and must be re-run after item 7.** Its arms were fitted against a table
  with negative rates in seven rows; whatever transmissibility they selected is
  not a result about this table. That re-run is out of scope for this plan, but
  it is the thing that must happen next, and no conclusion from the existing
  sweep should be carried across.

  Adjustment 5 adds a third count. The asymptomatic fraction roughly doubles,
  moving about an eighth of all infections onto a trajectory that no symptom
  policy touches. Whatever transmissibility the sweep would have chosen against
  the 0.19 table is not the one this table wants.

  A fourth count landed alongside it, from outside this plan: the
  `asymptomatic` trajectory's `infectiousness_factor` moved 0.5 → **0.32**
  (`buitrago_garcia_living_review_2022`'s asymptomatic-vs-symptomatic secondary
  attack rate; see the databank's `asymptomatic / mild` section), in
  `config_2020_covid` and in all nine sweep arms. It compounds with the third —
  more infections on the asymptomatic trajectory, each transmitting less.

## Implemented, 2026-08-25

Items 1-6 landed; item 7 follows in its own commit, as this section's
predecessor requires. Everything the plan asserted about the engine was
checked against `JUNE2` rather than taken on trust, and it held: first match
wins (`disease.cpp:26`), an empty filter cell yields no criterion
(`filtering.cpp:246`), `care_home` falls through the range split to a string
compare, `#` comment lines are skipped by the CSV reader
(`filtered_csv.cpp:41`), and an unresolvable venue type leaves `target_code`
at -1 without raising. The plague table's three rows already sum to 1, so
making the loader throw does not break the plague configs.

**The predicted numbers came out.** Population-weighted effective IFR is
**1.301%**, i.e. **76.9 infections per death**, against the 1.30% and 77 this
plan forecast. `ifr_realised` now equals `ifr_nominal` in all 42 rows: the
sampler's renormalisation never fires and nothing is clamped.

Five things the plan had slightly wrong or left open, and how they were
settled:

- **The venue-type precedent is `vaccines.yaml`, not `policies.yaml`.**
  `policies.yaml` gates on `override_venue_types`, which is a different
  mechanism; `vaccines.yaml` is the config that puts
  `activities.residence.venue_type` through `filtering::matchesCriteria`. The
  plan had already moved this claim once, off
  `infection_outcome_rates_plague.csv`; this is its second and, being checked
  by grep rather than by memory, its last.
- **Care home sex is normalised on residents, not on England.** Adjustment 2
  says the normaliser must return the published figure as the *band* mean, and
  for the care home rows the band is residents, who are 29.1% male against
  England 65+'s 45%. Using England's shares there would not return Knock's
  23.1%. The sex gap among residents is real and if anything larger than the
  1.5x borrowed from REACT-2: ONS Table 10 puts 42.9% of
  care-home-occurring deaths on men, which against a 29.1% male resident
  population is a ratio of 1.83.
- **Table 10's `Other` and `Elsewhere` are dropped too**, alongside
  `Care home`, and `h` is renormalised over `Home` + `Hospital` + `Hospice`.
  The plan named only the care home drop. The two are 0.78% of deaths between
  them and are neither a residence nor a hospital, so inventing a column for
  them would claim more than the table says.
- **The world holds 328,054 care home residents, not 328,062.** The larger
  figure comes from walking care home venues' subset-0 membership; the engine
  reads `activities.residence.venue_type`, and by that route eight fewer
  people are residents. 10,316 of them are under 65 and draw
  general-population rates, which is the plan's known gap measured exactly.
  Those are gb_2021 figures. On gb_2020, the run world (2026-12-05): 328,040
  by residence activity, 328,048 by subset-0 membership, 10,302 under 65; the
  sex shares and band IFR displacements below are unchanged to the printed
  precision.
- **The world's sex shares do diverge from ONS**, by up to 0.045 at 90-120 and
  0.021 at 25-29, so the plan's "agree to within rounding" is too strong. What
  matters is the consequence, and it is small: the largest displacement of a
  band mean IFR off Knock's published figure is **+1.94%** at 90-120, with
  -1.17% at 85-89 and everything else inside 1%. The check therefore sets its
  tolerance on that displacement rather than on the share, and reports the
  England-only world share alongside the GB one to show the gap is the world's
  own age-sex structure and not a GB-against-England artefact.

**Still outstanding.** The three validation panels that need a simulation run -
place of death against Table 10, ICU mortality against ICNARC, and the male
share of deaths - have not been run; they need the Wave window executed, not a
readout. And the nine-arm transmissibility sweep is stale on all four counts
named above and must be re-run after item 7.
