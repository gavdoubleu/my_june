# Mission: validate the February 2020 seeding schedule against a run

## Status

**Open.** Raised 2026-08-21 by Phase 4 of
[plans/february-2020-seeding-schedule.md](../../plans/february-2020-seeding-schedule.md).
Blocked on nothing but a machine that can run the world.

## The problem

The eleven Ignitions are derived, checked and committed —
[`configs/config_2020_covid/infection_seeds.yaml`](../../configs/config_2020_covid/infection_seeds.yaml),
with the full working at
[`data/ignition_schedule.csv`](../../data/ignition_schedule.csv) and the
reasoning in the header of each. `scripts/build_ignition_schedule.py check`
passes.

That check is static. It re-derives the arithmetic and diffs table against
config; it cannot tell you whether the schedule produces an epidemic. Three of
the PRD's user requirements are consequences of a run and none has ever been
observed:

- the epidemic still rising on 23 March, not past its peak — the requirement
  the replaced uniform seed failed, and the reason all of this exists;
- March deaths of the right order in the right places;
- the seeds actually landing, in the units and numbers the config asks for.

No simulation run was available in the environment that built the schedule.
This mission is that run.

## What to measure

**The seeds landed.** The engine prints a seed audit at startup, one
`[INFECTION SEED] Seeded N` line per seeding step, and a shortfall report block
when a budget could not be filled
(`JUNE2/src/simulation/simulator.cpp:783-810`,
`JUNE2/include/epidemiology/seeding/seed_shortfall.h`). A filled budget is a
**precondition for every other number here**: an under-seeded XLGU makes the
death comparison meaningless, and reading the deaths first will send you to
retune seeds that were never placed. Check this before any output analysis.

**Incidence on 23 March.** The gate. It needs no regional data at all.

**March deaths per XLGU.** Sum `dead_home + dead_hospital + dead_icu` by date
of occurrence and compare with the table below. **Ranking first, magnitude
second** — see below.

## The comparison target

Deaths involving COVID-19 by date of occurrence, March 2020, area of usual
residence, `source_id = ukhsa_archive_nso_daily` in
[`data/infection_seeds_evidence/deaths_by_xlgu.csv`](../../data/infection_seeds_evidence/deaths_by_xlgu.csv).
The involving/due-to ratio is not applied; that decision and its basis are in
[ADR 0002](../adr/0002-death-series-definition-for-seed-derivation.md) and
CONTEXT.md's **Deaths by occurrence** entry.

Transcribed here in rank order so the comparison needs no re-derivation. This
is the `march_deaths` column of `data/ignition_schedule.csv`, which stays
authoritative if the two ever disagree.

| Rank | XLGU | March 2020 deaths | Ignition date |
|-----:|------|------------------:|---------------|
| 1 | London | 1,667 | 2020-02-09 |
| 2 | West Midlands | 681 | 2020-02-14 |
| 3 | South East | 596 | 2020-02-08 |
| 4 | North West | 480 | 2020-02-13 |
| 5 | East of England | 403 | 2020-02-13 |
| 6 | Scotland | 297 | 2020-02-16 |
| 7 | East Midlands | 245 | 2020-02-16 |
| 8 | Yorkshire and The Humber | 203 | 2020-02-21 |
| 9 | South West | 194 | 2020-02-17 |
| 10 | Wales | 174 | 2020-02-17 |
| 11 | North East | 132 | 2020-02-20 |

Great Britain total 5,072.

## Why ranking is the test and magnitude is not

Seed counts are the initial condition, not a fit. Every seeded person also
transmits, so what closes the gap between 547 seeded cases and 5,072 March
deaths is **transmissibility** — `contact_matrices.yaml` — and that is out of
scope for this work. A run whose March deaths are the right shape but the wrong
size is the expected outcome and falsifies nothing here.

What the schedule does claim is the regional pattern, and it carries that in
the *dates*, not the counts: the eleven counts are near-identical (48-53) by
construction, and London's is not the largest. That is correct and settled;
Phase 2 of the plan records why, at length. Do not relitigate it, and do not
read the counts as a deaths-proportional split.

So: rank correlation against the table above is the primary regional test.
London leading is the sharpest single claim. Absolute magnitude is recorded,
not judged.

## What would falsify the schedule

- Incidence past its peak on 23 March. The schedule has failed at the thing it
  was built for.
- Regional ranking badly out of order, London in particular not leading, with
  seed budgets confirmed filled. The dates are wrong, or the lag is.
- Ranking that *moves* when seed counts move. That is a JUNE2 regression, not
  a config fault — under this schedule the counts are near-constant across
  XLGUs and cannot be what orders the regions. Raise it against the engine.

## Obstacles worth knowing before starting

- **No analysis tooling exists.** `scripts/` holds derivation scripts only.
  Run output is `runs/<id>/simulation_events.h5` (`JUNE2/src/main.cpp:332`).
- **`geo_unit_id` on a person record is SGU-level**, not XLGU
  (`JUNE2/include/core/types.h:260`). Rolling deaths up to the eleven XLGUs
  needs the world's geography tree; the XLGU spellings the config and every
  committed table use are in `data/infection_fatality_by_xlgu.csv`.
- **Run the Wave window unchanged** — 2020-02-01 to 2020-07-31,
  `configs/config_2020_covid/simulation.yaml`. Changing the window, the
  policies or the seeds makes the result unattributable.

## Out of scope

Retuning anything. Not seed counts, not transmissibility, not the IFR table.
This mission observes and reports. Re-deriving the schedule — when the outcome
rates are re-sourced or the world rebuilt — is
[mission_regenerate_ignitions.md](mission_regenerate_ignitions.md).
