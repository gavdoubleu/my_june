# The covid19 infection outcome rates table is malformed

`data/data/infection_outcome_rates_covid19.csv` has negative values in its
`severe` column, and its rows sum to as much as 1.33. It should be rebuilt.

> **Resolved, 2026-08-25.** The table was rebuilt from the evidence databank
> by `scripts/build_outcome_rates.py`, along the lines
> `plans/rebuild-covid-outcome-rates.md` sets out. This document is kept as
> the diagnosis, not as a description of the current file: the rebuilt table
> has 42 rows keyed on age, sex, residence venue type and — for care home
> residents — XLGU, every row sums to 1 and nothing is negative.
> `DiseaseLoader::validateOutcomeRowSums` now throws on both conditions, and
> `disease.yaml`'s dead `calculated_outcomes` block is gone. The remaining
> finding below — the vaccine interaction — is untouched.

## Setup

`configs/config_2020_covid/disease.yaml` defines eight trajectories, keyed
`asymptomatic, mild, severe, hospital, icu, home_ifr, hospital_ifr, icu_ifr`.
The CSV has exactly those eight value columns — the correspondence is 1:1, no
column is orphaned. The eight trajectories are mutually exclusive paths:
`hospital` is "admitted, recovers on the ward, never ICU, does not die", and
`icu`, `hospital_ifr`, `icu_ifr` are separate paths, not refinements of it. So
the eight weights must sum to 1.

## Two independent defects

### 1. Structural: `hospital` holds a superset

Two identities hold exactly for all 40 rows:

- `severe = 1 − asymptomatic − mild − hospital − home_ifr`
- `row sum = 1 + icu + hospital_ifr + icu_ifr`

The second follows from the first. Together they show the CSV was built to a
*five*-way partition — `{asymptomatic, mild, severe, hospital, home_ifr}` — in
which `hospital` means the entire hospital branch and `icu`, `hospital_ifr`,
`icu_ifr` are subdivisions *inside* it. Consistent with this,
`hospital ≥ icu + hospital_ifr + icu_ifr` in every row (90-94 male: 0.703 vs
0.306).

The engine consumes it as eight siblings. The three subdivisions therefore leak
out alongside their own parent, and the row sum overshoots by exactly their
total. This part is fixable by rearrangement.

### 2. Numerical: the columns come from incompatible sources

Even setting the nesting aside, the four columns the residual subtracts already
exceed 1 at older ages — males:

| age | asym | mild | asym+mild | hospital | home_ifr | sum | severe |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 70-74 | 0.214 | 0.523 | 0.737 | 0.150 | 0.006 | 0.893 | 0.107 |
| 75-79 | 0.214 | 0.523 | 0.737 | 0.243 | 0.016 | 0.996 | 0.004 |
| 80-84 | 0.192 | 0.461 | 0.653 | 0.376 | 0.023 | **1.052** | −0.052 |
| 90-94 | 0.192 | 0.461 | 0.653 | 0.703 | 0.058 | **1.414** | −0.414 |

`asymptomatic + mild` is flat at 0.653 for everyone over 80, leaving 0.347 of
the infection pool for all severe outcomes, while `hospital` alone claims 0.703.
The asymptomatic/mild fractions and the hospitalisation rate were evidently
taken from different sources and never reconciled against each other.

**This is what makes `severe` negative, and it cannot be fixed by
rearrangement.** Renesting the hospital branch by subtraction leaves
`severe = severe_old + icu_ifr` — −0.408 instead of −0.414 at 90-94.

## Consequence

The engine treats the columns as competing weights over trajectories: it sums
them, divides through if the sum exceeds 1, then samples by walking the
cumulative sum and taking the first index the draw falls under
(`JUNE2/src/epidemiology/disease.cpp:423` and `:449`). Nothing clamps
negatives. Per row this gives:

- every column realises at `nominal / row_sum`, except —
- `severe` realises at **exactly zero** whenever negative: the cumulative sum
  dips, so no draw can first-hit it;
- `hospital` absorbs the whole deficit — realised `= (hospital + severe) / row_sum`.

The absorption falls on `hospital` only because it happens to follow `severe`
in `configs/config_2020_covid/disease.yaml`. Reordering the trajectory list
changes the results.

### Worked example — 90-94, male

| column | nominal | realised |
| --- | ---: | ---: |
| asymptomatic | 0.1920 | 0.1470 |
| mild | 0.4610 | 0.3529 |
| **severe** | **−0.4140** | **0.0000** |
| **hospital** | 0.7026 | **0.2210** |
| icu | 0.0166 | 0.0127 |
| home_ifr | 0.0584 | 0.0447 |
| hospital_ifr | 0.2835 | 0.2170 |
| icu_ifr | 0.0061 | 0.0046 |
| row sum | 1.3062 | 1.0000 |

Hospitalisation is simulated at 0.22 against a nominal 0.70. No 90-94 male ever
follows the severe-at-home trajectory.

## Effect on mortality

Realised infection fatality rate is `(home_ifr + hospital_ifr + icu_ifr) / row_sum`,
not the sum of the three fatal columns. Ratio of realised to nominal, males:

| age | nominal | realised | ratio |
| --- | ---: | ---: | ---: |
| 70-74 | 0.0690 | 0.0633 | 0.92 |
| 80-84 | 0.1643 | 0.1426 | 0.87 |
| 85-89 | 0.2390 | 0.1955 | 0.82 |
| 90-94 | 0.3479 | 0.2664 | 0.77 |

Females follow the same pattern, less steeply. Below ~55 the rows sum to ≤1 and
nominal equals realised. So the model runs 10–25% below its own nominal IFR in
precisely the bands that supply nearly all COVID deaths — and neither number is
a defensible IFR estimate: the nominal columns would only be one if the table
were a partition, which defect 1 says it is not.

This blocks any calibration against real death counts, because there is no
correct number to divide deaths by.

## Fix

The table needs replacing, not patching. Defect 2 means no rearrangement of
the existing columns yields a valid partition: the age-specific asymptomatic
and mild fractions and the hospitalisation rate have to be re-sourced together,
from data that is mutually consistent by construction.

Once consistent inputs are in hand, the nesting of defect 1 is arithmetic:

```
hospital := hospital − icu − hospital_ifr − icu_ifr
icu      := icu − icu_ifr
severe   := 1 − asymptomatic − mild − hospital − icu
                − home_ifr − hospital_ifr − icu_ifr      (residual)
```

Rows then sum to 1, nothing is negative, the sampler's renormalisation never
fires, and the fatal columns become the IFR. **This raises the mortality of
every existing COVID run.**

Supporting changes: make `DiseaseLoader::validateOutcomeRowSums`
(`JUNE2/src/loaders/disease_loader.cpp:534`) throw rather than warn — it
already detects this condition and is being ignored — and reject negative rates
at load.

## Two related findings

- **No care-home split.** `disease.yaml`'s `outcome_rates_csv:` block declares
  `gp`/`ch` populations with a care-home selection rule, but the loader reads
  only `file:` from that block; everything else (`populations`, `sexes`,
  `outcomes`, `calculated_outcomes`) is inert. The CSV filters on age and sex
  only, so a 90-year-old care-home resident draws the same row as one in a
  private household. Care homes drove a large share of March 2020 deaths. The
  mechanism to fix this already exists — add a
  `filter.activities.residence.venue_type` column, as
  `infection_outcome_rates_plague.csv` does for other criteria.
- **Vaccine interaction.** `applyVaccineEfficacyShift`
  (`JUNE2/src/epidemiology/disease.cpp:464`) runs on the unclamped weights and
  moves mass the wrong way when one is negative. Inert for the 2020 scenario;
  live for any vaccinated one.
