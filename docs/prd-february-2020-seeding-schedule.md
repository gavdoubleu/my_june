# PRD: February 2020 seeding schedule for the COVID scenario

## Problem Statement

`configs/config_2020_covid/infection_seeds.yaml` seeds roughly 195,000
infections simultaneously on 1 February 2020, by a uniform per-capita draw
inherited unchanged from a template. The file's own header records this as a
deliberate placeholder: the resulting wave is at or past its peak before the
23 March lockdown, so every Policy in `policies.yaml` acts on a receding
curve, and no output of this configuration can be read as a model of the first
wave.

The real epidemic began from a small number of importations spread across late
January and February, arriving in different parts of Great Britain at
different times, and grew for about six weeks before lockdown. Reproducing
that shape is a precondition for the scenario being worth running: the
[Wave window](../CONTEXT.md) exists to cover seeding, the first wave, lockdown
and reopening, and at present only the last three are represented.

The scenario needs a seeding schedule whose consequence — the number of deaths
in each part of Great Britain by the end of March 2020 — approximates what
actually happened.

## Solution

Eleven **Ignition** events, one per XLGU, placed through February 2020, after
which the simulation runs to 31 July with no further seeding.

Each Ignition is a `clustered` infection seed at `geo_level: XLGU`, carrying a
date and a case count. Clustered rather than exact so that cases land in
households, which is the transmission structure the early epidemic actually
had; XLGU because that is the coarsest level the death evidence supports and
the level `policies.yaml` already speaks in.

Sizes are derived, not fitted. For each XLGU:

```
infections implied  =  March deaths in that XLGU  /  effective IFR of that XLGU
ignition date       =  date of those deaths  -  infection-to-death lag
ignition size       =  implied infections, discounted back to the ignition date
```

The seeds set the **initial condition only**. They are not expected to
reproduce the March death curve by themselves — every seeded person also
transmits, so a schedule sized to trace the implied infection curve would
overshoot without bound. March deaths are the **validation target**, and the
parameter that closes the remaining gap is transmissibility in
`contact_matrices.yaml`, not seed counts.

Two reference tables, derived in this repository and committed alongside, turn
the death data into seed counts:

- `data/infection_fatality_by_xlgu.csv` — each XLGU's effective IFR and its
  inverse, `infections_per_death`.
- `data/infection_fatality_by_age_sex.csv` — the per-band rates behind it,
  nominal and realised.

Both are produced by `scripts/build_seeding_reference.py` from the GB world
file and `data/data/infection_outcome_rates_covid19.csv`.

## User Requirements

**The scenario produces approximately the right deaths in approximately the
right places.** By 31 March 2020, deaths per XLGU — summing `dead_home`,
`dead_hospital` and `dead_icu`, by date of occurrence — are of the same order
as the ONS by-occurrence series, with the ranking between regions preserved
and London leading.

**The epidemic peaks after lockdown, not before it.** Incidence is still
rising on 23 March. This is the requirement the current config fails, and it
is checkable without any regional data at all.

**Seeding stops at the end of February.** No seed event carries a March date.
Everything after 29 February is the model's own transmission.

**The geographic sequence is England-led.** England's Ignitions precede
Wales's and Scotland's, reproducing the observed arrival order rather than
assuming it emerges.

**A reader can tell where every number came from.** Each Ignition's case count
is traceable to a death figure, an IFR and a lag, all of which are either in a
committed reference table or stated in the config's own comments. A number
that was tuned rather than derived says so.

## Implementation Decisions

**Death series: as fixed by
[ADR 0002](adr/0002-death-series-definition-for-seed-derivation.md)** — by date
of occurrence, region of usual residence, final vintage, with the cause basis
and the Scotland exception as that ADR and its amendment set out. The *Deaths
by occurrence* entry in [CONTEXT.md](../CONTEXT.md) defines the term and the
things it is confused with.

What this PRD adds is only the model side: the comparable quantity is
`dead_home + dead_hospital + dead_icu` summed by date of occurrence, which is
what the engine natively emits. The contemporaneous series could not be
matched without discarding `dead_home` and modelling a reporting lag the
engine has no representation of.

**Infection-to-death lag: 16 days**, from the trajectory means in
`configs/config_2020_covid/disease.yaml`:

| Fatal trajectory | Stage means (days) | Total |
| --- | --- | --- |
| `home_ifr` | 4.66 + 8.10 + 3.00 | 15.8 |
| `hospital_ifr` | 4.66 + 5.82 + 4.99 | 15.5 |
| `icu_ifr` | 4.66 + 5.82 + 2.46 + 10.58 | 23.5 |

The ICU route is a week longer but carries the smallest share, so a single
16-day lag is used rather than a route-weighted mixture. A death on 31 March
therefore implies infection around 15 March — which is *after* the seeding
window, and is exactly why the seeds are an initial condition rather than a
curve.

**Effective IFR is population-weighted per XLGU, from the world's own
demography.** Computed from `population/ages`, `population/sexes` and the
XLGU ancestor of each person's `geo_unit_id` in the GB world file, against the
outcome rates table. The eleven values, and the operational inverse:

| XLGU | population | 70+ | effective IFR | infections per death |
| --- | ---: | ---: | ---: | ---: |
| London | 8,798,704 | 8.38% | 1.058% | 94.5 |
| South West | 5,700,685 | 16.66% | 1.908% | 52.4 |
| Wales | 3,107,336 | 15.59% | 1.781% | 56.1 |
| North East | 2,647,360 | 14.69% | 1.702% | 58.8 |
| South East | 9,279,413 | 14.46% | 1.685% | 59.3 |
| East of England | 6,335,166 | 14.59% | 1.689% | 59.2 |
| Scotland | 5,439,762 | 14.24% | 1.666% | 60.0 |
| East Midlands | 4,880,458 | 14.30% | 1.649% | 60.7 |
| West Midlands | 5,950,871 | 13.84% | 1.610% | 62.1 |
| Yorkshire and The Humber | 5,480,506 | 13.87% | 1.608% | 62.2 |
| North West | 7,418,055 | 13.62% | 1.578% | 63.4 |

London needs 1.8x the infections per death that the South West does, purely
from age structure. An allocation of seeds proportional to regional deaths
without this correction would under-seed London badly, and London led the
epidemic.

**The IFR used is the realised one, not the CSV's fatal columns** — and this
is a stopgap, not a resolution. The eight outcome weights sum to about 1.3 in
the oldest bands, so `Infection::computeTrajectoryRates` renormalises and every
outcome including death is scaled down; the divergence reaches 23% at 90-94
male, the bands that produce nearly all March-2020 deaths. The realised figure
is what the engine does today, so a schedule calibrated against it will produce
roughly the right death counts *in this engine as configured*.

But [negative_severe_outcome_rates.md](negative_severe_outcome_rates.md) has
since established that the table is malformed in two independent ways, and that
**neither the nominal nor the realised figure is a defensible IFR** — the
nominal columns are not a partition, and the realised ones are an artefact of
trajectory ordering that changes if the list in `disease.yaml` is reordered.
Its conclusion is that the table needs re-sourcing, not patching, and that
doing so **raises the mortality of every existing COVID run**.

The sequencing consequence is direct: seed counts derived against today's
realised IFR will be wrong by 10-25% once that table is replaced, and the
eleven Ignitions will have to be recomputed. The cheaper order is to fix the
outcome rates first and derive the seeds once. If seeding proceeds first, the
regeneration is a rerun of `scripts/build_seeding_reference.py` and a rescale
of eleven numbers — cheap, but only if nothing downstream has been tuned
against the interim values.

**Attack rate is assumed flat across ages, and this biases the result one
way.** ~~A population-weighted IFR loads the oldest bands far more heavily than
the real early wave did — the importations were ski returnees and business
travellers, and the epidemic reached care homes weeks later. The GB-wide
figure of ~1.6% accordingly sits above the ~0.5-1.0% usually quoted for
wild-type 2020. The consequence is a conservative IFR, hence a low estimate of
infections, hence under-seeding. It is one-directional and the calibration
loop absorbs it; an age profile for early infections was considered and
rejected as inventing precision the method cannot use.~~

**Resolved 2026-08-26 by [ADR 0003](adr/0003-seed-infections-are-converted-through-a-time-varying-attack-weighted-ifr.md).**
An age profile was adopted after all, in `data/infection_attack_profile.csv`.
Two corrections to the reasoning above are worth keeping:

- The GB-wide figure is **1.291%**, not ~1.6%; that number predates the
  outcome-rates rebuild in `f061a8c`.
- The bias is not mainly in the *level*. A realistic whole-wave profile moves
  the effective IFR only 7%, because the elderly community deficit and the
  care-home excess nearly cancel. It is in the IFR not being *constant* across
  the fitted window, which the closed form could not express at all. That is
  worth ×2.4, and it is the reason the deferral to the calibration loop was
  the wrong call: the loop was being handed a factor of two, not a trim.

**Ignition dates are anchored to estimated arrival, not confirmation.**
Scotland confirmed its first case on 1 March, but Scottish Government
modelling puts infections beginning around 16 February with ~890 already
present by 1 March. Confirmation dates therefore lag arrival by roughly two
weeks and cannot be used directly. Each XLGU's date must be offset backwards,
and the offset stated.

**Eleven dates, one per XLGU.** When this was chosen, the only evidence in the
repository was `docs/covid_uk_case_numbers_timeline.txt`, which records
national first-cases only and notes that England's regional series began
publication on 6 March — so nine distinct English dates looked unanchorable,
and the choice was made against the evidence rather than from it.

[mission_early_2020_regional_data.md](missions/mission_early_2020_regional_data.md)
has since established that the 6 March limit applies to *cases*, not deaths,
and that ONS publishes deaths by month of occurrence for all nine English
regions and Wales. Eleven dates are therefore anchorable after all, derived
from each XLGU's first sustained deaths minus the lag, with independent
arrival evidence used to corroborate rather than to set them. The fallback of
one shared England-wide date stands only for an XLGU whose death series turns
out too sparse to date.

**Great Britain only.** The world has eleven XLGUs and no Northern Ireland.
Every UK-level figure in the timeline document includes NI and must have it
removed before use; NI's share was ~2% of confirmed cases on 31 March.

## Testing Decisions

**Peak timing before regional accuracy.** The cheapest check is that incidence
is still rising on 23 March, and it needs no external data. A schedule failing
it is wrong regardless of its regional split, so it gates the rest.

**Compare on the ranking first, the magnitude second.** Getting eleven
absolute death counts right depends on transmissibility, contact matrices and
policy compliance as much as on seeding. Getting their *order* right depends
mostly on seeding, and is the sharper test of this work.

**Seed placement is verified at load, not inferred from output.** The engine
reports the seeded total per event, and reports budgets nothing could fill.
An Ignition that silently placed fewer cases than requested would otherwise be
invisible.

**Rank-count independence is assumed, not retested.** Structured seeds place
their stated count once at any rank count as of JUNE2 `main`
(`docs/prd-globally-exact-structured-seeds.md`). If seeding results move with
rank count, that is a JUNE2 regression, not a config problem.

## Out of Scope

Fitting transmissibility. Seeds set the initial condition; closing the
remaining gap to observed deaths is a `contact_matrices.yaml` exercise and a
separate piece of work.

Repairing `data/data/infection_outcome_rates_covid19.csv`. Diagnosed in
[negative_severe_outcome_rates.md](negative_severe_outcome_rates.md), which
owns the fix; this PRD consumes the table as it is and accepts the rework
described above.

Care-home mortality. `disease.yaml` declares a `gp`/`ch` population split that
the loader never reads, and the CSV has no care-home columns, so a 90-year-old
care-home resident draws the same row as one in a private household. Care homes
drove a large share of the deaths this scenario calibrates against, so the
effective IFRs here understate the oldest bands' real mortality. Same document,
same fix.

Northern Ireland, and any period outside the Wave window.

## Further Notes

The reference tables are cheap to regenerate but not free — the world file is
24GB and the script reads all 65,038,316 people. Regenerate on a world rebuild
or an outcome-rates change, not routinely.

`infections_per_death` is the column to use. It is the inverse of the realised
IFR, pre-computed so that a seed count is one multiplication from a death
figure.
