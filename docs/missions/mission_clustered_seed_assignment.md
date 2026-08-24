# Mission: re-examine clustered seed assignment

## Status

**Open.** Raised 2026-08-24, out of the audit recorded in
`analysis/growth_rate_decay/FINDINGS.md`. That document is the evidence; this
one is the brief. Do not re-derive its measurements.

## Why this needs solving

The clustered seeding path does not do what it says. Every one of the 547
February-2020 Ignitions landed in a student dormitory, on an 18-year-old, in all
eleven XLGUs — against a config header that said "cases land in households" and
an implementation whose comment says it orders households densest-first. None of
the 547 produced a single household infection.

The consequence was not cosmetic. It set the 2020 COVID scenario's initial
condition inside a closed student population, which saturated over three weeks
and dragged the per-infector reproduction number from 3.94 to 1.60 between 8
February and 10 March with no policy acting. That decay was the open question in
`mission_declining_growth_rate.md`, and it is very likely also most of the
scenario's infection-fatality shortfall, since an epidemic held inside
15–24-year-olds cannot reach the 70+.

Every arm of `configs/sweep_transmissibility_2020` carries this initial
condition, so the whole sweep answered a question about a broken world. Whatever
is concluded about transmissibility, policy timing, or seed magnitude in that
scenario is not yet evidence.

## What the defect is

`JUNE2/src/epidemiology/infection_seed.cpp`, `InfectionSeeder::applyClusteredSeed`,
the `densest_first` comparator. Households are ordered by `matched² / members`.
`matched` counts household members accepted by some declared budget, and
`SeedBudget::accepts` (`JUNE2/include/epidemiology/infection_seed.h`) returns
true for everyone when a seed declares no target groups. The Ignitions declare
none, so `matched == members.size()` for every household and the comparator
reduces to `a.members > b.members`: strictly largest-residence-first. The
largest residence venues in the GB world are student dormitories, and
`uni_groups_by_year` groups students by year, which is where the single age
comes from.

Verified present and unchanged at both the engine SHA the sweep ran
(`693d849`, on branch `fix-formatdate-truncation-warning`, recorded in each run's
`manifest.yaml`) and current `main` — the two differ only by clang-format in
this file. Note that `693d849` is *not* an ancestor of `main`.

## Why it is a re-examination rather than a fix

The comparator is one symptom, and repairing it alone would leave the
surrounding design unexamined:

- "Densest first" is asserted by comment but nowhere specified. What density is
  meant to achieve for a seeding event, and against what evidence, is not
  written down in the PRD
  (`docs/prd-february-2020-seeding-schedule.md`) or in the ADRs.
- The normalisation is unmotivated. An earlier form of this code scored
  `matched / sqrt(members)`; the current one is `matched² / members`. Neither
  choice is justified anywhere, and they are not equivalent.
- Clustering keys on `getActivityVenues(person, "residence")[0]`, so whatever
  the world calls a residence is a "household". Student dormitories clearly
  qualify. Whether care homes and boarding schools do, and whether seeding
  should be able to select them at all, has not been established.
- The degenerate no-target-groups case is the *normal* case for these seeds, not
  an edge case, and nothing in the code, the config schema, or the test suite
  flags it.
- Nothing caught this. The seeder has a shortfall-reporting path
  (`seed_shortfalls_`) that reports under-fill but says nothing about *who* was
  filled, and no test asserts anything about the demographic or venue-type
  composition of a clustered seed.
- Any change must hold the MPI-reproducibility contract the offer/pool exchange
  exists to satisfy — see the comments in `applyClusteredSeed` and
  `applyExactSeed`, and ADRs 0011 and 0012.

## What has already been changed, and what has not

Changed, as a stopgap only:

- `scripts/build_ignition_schedule.py` now emits `type: "exact"` instead of
  `type: "clustered"`, and its `check` mode fails on a clustered Ignition. The
  regenerated `configs/config_2020_covid/infection_seeds.yaml` and
  `data/ignition_schedule.csv` are committed; counts and dates are unchanged, so
  the derivation is untouched. `exact` draws the count uniformly at random
  across the XLGU with no size-based ordering.
- The commented-out clustered examples in `configs/config_2020_covid/`,
  `configs/config_2021/` and `configs/config_2021_butchured/` are marked broken.

This is a stopgap, not a decision that seeding should be unclustered. Household
clustering is epidemiologically right for an imported-case seed and is meant to
come back.

Deliberately **not** changed:

- No engine code. The defect is untouched in `JUNE2`.
- The two statements `mission_declining_growth_rate.md` lists as falsified — the
  **Ignition** entry in `CONTEXT.md`, the matching claim in the
  `infection_seeds.yaml` header, and `configs/sweep_transmissibility_2020/README.md`
  — still stand. They assert that transmissibility, not case counts, closes the
  gap to the observed epidemic. The sweep that was supposed to establish that ran
  on the broken initial condition, so the claim is currently unsupported in
  either direction. Correcting the wording before a clean rerun would replace one
  unsupported claim with another.
- No rerun. Nothing has been re-simulated since the config change, so the
  scenario's behaviour under unclustered seeding is at present unknown.

## Key files

- `JUNE2/src/epidemiology/infection_seed.cpp` — `applyClusteredSeed`,
  `applyExactSeed`, and the YAML parse path that builds budgets from
  `parameters.units`.
- `JUNE2/include/epidemiology/infection_seed.h` — `SeedBudget::accepts`,
  `SeedTargetGroup`, `UnitCases`, `StructuredSeedConfig`.
- `my_june/analysis/growth_rate_decay/` — FINDINGS.md and the three measurement
  scripts, which take a run directory and reproduce every number quoted above.
- `my_june/configs/config_2020_covid/infection_seeds.yaml` — the Ignitions and
  the reasoning behind their sizing and dating.
- `my_june/scripts/build_ignition_schedule.py` — generator and `check`.
- `my_june/docs/prd-february-2020-seeding-schedule.md` — what the seeding
  schedule is specified to do.
- Runs: sibling `june_analysis/data/runs/full_gb_m*`, each with a config
  snapshot and a `manifest.yaml` carrying the engine SHA and effective seed.

## Out of scope

The infection outcome rates table (`docs/negative_severe_outcome_rates.md`),
which is separately owned and separately malformed. Care-home mortality. The
sizing and dating of the Ignitions, which are closed — this mission concerns
where the cases are placed, not how many there are or when.
