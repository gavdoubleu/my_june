# Plan: February 2020 seeding schedule

> Source PRD: `docs/prd-february-2020-seeding-schedule.md`
> Approved 2026-08-21. All five phases complete.

## Context

`configs/config_2020_covid/infection_seeds.yaml` still carries the template's
uniform seed: ~195,000 infections at once on 2020-02-01. The wave peaks before
the 23 March lockdown, so every Policy acts on a receding curve and no output of
the scenario reads as the first wave. The Wave window covers seeding, wave,
lockdown, reopening; only the last three are represented.

Replace it with eleven **Ignitions** — one clustered seed per XLGU, all in
February — sized from each XLGU's March deaths and its effective IFR, dated from
its own death curve minus a 16-day lag. Seeds are the initial condition, not a
fit; March deaths are the validation target and transmissibility closes the gap.

The evidence is already committed (`2379c4b`): `data/infection_seeds_evidence/`
(primary daily occurrence series, `source_id = ukhsa_archive_nso_daily`, all
eleven XLGUs) and `data/infection_fatality_by_xlgu.csv`
(`infections_per_death`). What is missing is the arithmetic, the estimator
choice the mission deliberately left open, and the config.

**Constraint fixed with the user:** no simulation runs are available in this
environment. Every acceptance criterion below is therefore static — script
self-check, committed table, or config lint. The run-dependent requirements
(peak still rising on 23 March; March deaths per XLGU vs ONS) are specified as a
handoff for whoever can run the world, not silently dropped.

## Architectural decisions

- **Seed form**: eleven entries in `infection_seeds:`, `type: "clustered"`,
  `geo_level: "XLGU"`, `parameters.units: {"<XLGU>": <cases>}`. Unit ids are the
  world's XLGU names exactly as `policies.yaml` uses them in
  `geo_unit.XLGU` (`London`, `East of England`, `Yorkshire and The Humber`, …).
  Parsed at `JUNE2/src/epidemiology/infection_seed.cpp:328-360`.
- ~~**No `age_groups`** on any Ignition. The PRD assumes a flat attack rate, and
  one unlabelled budget per unit avoids the contested-budget shortfall path
  (ADR 0013, `lost_to_earlier_declared` in
  `JUNE2/include/epidemiology/seeding/seed_shortfall.h`).~~
  **Reversed 2026-08-26 by [ADR 0003](../docs/adr/0003-seed-infections-are-converted-through-a-time-varying-attack-weighted-ifr.md).**
  Each Ignition now carries eight disjoint, gapless bands. The shortfall path
  guarded against needs *overlapping* target groups to fire — a budget can only
  lose people to another budget of the same unit that also matches them — so
  disjoint bands cannot trigger it.
- **The uniform seed is deleted, not disabled.** `global_parameters` keeps
  `default_seed_strength: 1.0`; `base_cases_per_capita` goes with it, as nothing
  structured reads it.
- **Derivation script**: new `scripts/build_ignition_schedule.py`. Network-free,
  reads only committed CSVs, no world file — deliberately *not* folded into
  `scripts/build_seeding_reference.py`, which needs the 24GB world and should
  stay rare to run.
- **Committed table**: `data/ignition_schedule.csv`, one row per XLGU:
  `xlgu, march_deaths, infections_per_death, implied_infections, anchor_date,
  lag_days, growth_rate_per_day, doubling_time_days, fit_r_squared,
  fit_non_zero_days, ignition_date, ignition_cases, basis`
  where `basis` is `derived` or names what was assumed. This is the traceability
  artefact the PRD's "a reader can tell where every number came from" asks for.
- **Fixed parameters**: lag = 16 days; growth rate `r` fitted per XLGU from the
  log-linear slope of its own March daily deaths (self-consistent — the same fit
  that dates the Ignition discounts it), never an imported doubling time and no
  pooled fallback. Fit quality per XLGU is reported in the table so a noisy
  sparse-region `r` is visible rather than hidden.
- **Death basis**: deaths *involving* COVID-19, the primary series as published.
  The ~0.94 involving→due-to ratio is **not** applied — the evidence README
  declined to synthesise a regional underlying-cause column, and the model's
  `dead_home + dead_hospital + dead_icu` is nearer *involving* in any case. The
  config comments state the basis.
- **Anchor**: March 2020 deaths only. Pre-lockdown, so least contaminated by
  policy effects the seeds do not answer for.
- **Interim IFR, by the user's decision**: derive against today's
  `ifr_realised` and ship a regeneration handoff, per
  `docs/negative_severe_outcome_rates.md`.

---

## Phase 1: Estimator settled, one Ignition end-to-end

**User stories**: "A reader can tell where every number came from"; the arrival
estimator the mission left open.

### What to build

`scripts/build_ignition_schedule.py` reading `deaths_by_xlgu.csv` filtered to
`source_id = ukhsa_archive_nso_daily`, `date_basis = occurrence`,
`place_of_death = All`, plus `infection_fatality_by_xlgu.csv`. Implement the
three candidate estimators — first non-zero death, 7-day-total threshold,
log-linear back-extrapolation — and pick one on the evidence, not on taste:

- Scotland is the only cross-check that exists (Scottish Government: infections
  from ~16 Feb, ~890 infected by 1 March). Score each estimator against both
  the date and the 1 March infection count implied by the fitted curve.
- Reject any estimator that puts the origin in the South East on the strength of
  the isolated 30 Jan / 2 Feb imported deaths (`arrival_evidence.md`).

Record the comparison and the choice in the script's docstring and in
`data/ignition_schedule.csv`'s header comment. Emit the London row and hand it
into `infection_seeds.yaml` as the first Ignition, replacing the uniform seed.

### Acceptance criteria

- [x] Script runs offline, no world file, and reproduces its output byte-for-byte.
- [x] All three estimators computed for all eleven XLGUs; the Scotland scoring
      table is printed and committed.
- [x] Chosen estimator puts Scotland's Ignition within ~1 week of 16 Feb and its
      implied 1 March infections inside 400–1,650.
- [x] `infection_seeds.yaml` contains one clustered London Ignition and no
      uniform seed; YAML parses and uses only keys the loader reads.
- [x] London's case count is reconstructible by hand from the numbers in its
      config comment.

---

## Phase 2: All eleven Ignitions

**User stories**: seeding stops end of February; England-led sequence; deaths of
the right order in the right places (derivation half).

### What to build

Extend the script to the full eleven and write `data/ignition_schedule.csv`.
Per XLGU: `implied_infections = march_deaths × infections_per_death`, anchored at
the estimator's date, discounted back over the lag at that XLGU's fitted `r` to
give `ignition_cases`. Floor at 1 case; flag any XLGU whose death series is too
sparse to fit and fall back to the shared England-wide date the PRD allows,
marking `basis` accordingly. Regenerate the whole `infection_seeds:` block.

### Acceptance criteria

- [x] Eleven rows, eleven Ignitions, names matching
      `infection_fatality_by_xlgu.csv` and `policies.yaml`'s `geo_unit.XLGU`
      values exactly.
- [x] Every `ignition_date` falls in 2020-02-01 … 2020-02-29 inclusive
      (2020-02-08 South East … 2020-02-21 Yorkshire and The Humber).
- [~] London's Ignition is the largest — **not as case count**, and by design.
      A common threshold makes the counts near-identical (48-53) and London's
      is 48. London is largest where the phylogenetic evidence bears: implied
      March infections (157,565, four times the next XLGU) and infections
      present on 1 March (36% of the national total). Reworking the counts into
      a deaths-proportional split is the error the PRD's IFR table exists to
      prevent; the criterion is recorded as read against the table, not the
      seed counts.
- [x] Total seeded cases are order 10^2–10^3, not 10^5 (547).
- [x] No XLGU is on a fallback date: all eleven series fit, R2 0.82-0.97, so
      `basis` reads `derived` throughout and no fallback path was written. The
      fit raises rather than guessing if re-sourced evidence ever goes sparse.

---

## Phase 3: Constraint checks and config traceability

**User stories**: England-led sequence; no March seeding; every number traceable.

### What to build

A `--check` mode on the script that re-derives and diffs against the committed
CSV *and* against the YAML, so drift between table and config is a hard failure.
Assert the PRD's own invariants and exit non-zero on any breach: no date outside
February; earliest English Ignition strictly precedes both Wales's and
Scotland's; eleven units, no duplicates, no unknown names; no `age_groups` key.

Rewrite the config header: what an Ignition is, the 16-day lag with the
`disease.yaml` trajectory arithmetic, the estimator and why, the interim-IFR
caveat with a pointer to `negative_severe_outcome_rates.md`, and a per-Ignition
one-line derivation (`deaths × infections_per_death × discount`).

### Acceptance criteria

- [x] `--check` passes on the committed state and fails if any single case count
      or date in the YAML is edited by hand. Exercised against six hand-edits —
      count, date into March, added `age_groups`, renamed seed, renamed XLGU,
      edited `basis` in the table — all exit 1 with a truncated diff.
- [x] England-led assertion is executed, not asserted in prose: `check` reads
      the earliest English date off the committed config and compares it with
      Wales's and Scotland's.
- [x] The old "NOTE ON REALISM" placeholder block is gone (went with the uniform
      seed in Phase 1).
- [x] Every Ignition comment names its death figure and its basis, its
      `infections_per_death` and its 16-day lag, and says the date comes from the
      tuned threshold while the count is derived.

---

## Phase 4: Validation handoff (run-dependent requirements)

**User stories**: epidemic peaks after lockdown; right deaths in right places;
seed placement verified at load.

### What to build

`docs/missions/mission_seeding_validation_run.md` — a mission statement, not a
restatement of this plan: what to run, what to measure, what would falsify the
schedule. Contents: run the Wave window unchanged; check the engine's per-event
seeded totals and the shortfall report (a filled budget is a precondition for
every other number); check incidence still rising on 23 March as the gate;
compare March deaths per XLGU, summing `dead_home + dead_hospital + dead_icu`
by date of occurrence, against `deaths_by_xlgu.csv`'s primary series — **ranking
first, magnitude second**; and state that if seeding moves with rank count that
is a JUNE2 regression, not a config fault.

Include the per-XLGU expected-death table so the comparison needs no re-derivation.

### Acceptance criteria

- [x] Mission names its target series by `source_id`, not by description.
- [x] Ranking test is specified as the primary regional test; magnitude framed
      as transmissibility-bound and explicitly out of scope for this work.
- [x] Shortfall check specified as a gate ahead of any output analysis.
- [x] Expected-deaths table committed with it — in the mission, in rank order,
      and stated to be a transcription of `data/ignition_schedule.csv`'s
      `march_deaths` column, which stays authoritative. Not a second table.

---

## Phase 5: Regeneration handoff and glossary

**User stories**: cheap rework once the outcome-rates table is re-sourced.

### What to build

`docs/missions/mission_regenerate_ignitions.md`: the trigger (outcome rates
re-sourced, or the world rebuilt), the order — rerun
`build_seeding_reference.py`, then `build_ignition_schedule.py`, then
`--check` — and the one thing that makes it expensive, namely anything tuned
against the interim IFR, with a statement that nothing has been. Update
`CONTEXT.md`'s **Ignition** entry to point at the committed table, and note the
resolved estimator question against `mission_early_2020_regional_data.md`.

### Acceptance criteria

- [x] Handoff is a mission statement: points at files, does not copy them, does
      not prescribe the arithmetic.
- [x] Regeneration reduced to two script runs and a check —
      `build_seeding_reference.py`, then `build_ignition_schedule.py`, then
      `check`, with the threshold question settled inside the second.
- [x] `CONTEXT.md` Ignition entry names `data/ignition_schedule.csv`.
- [x] Estimator question recorded as closed against
      `mission_early_2020_regional_data.md`'s own out-of-scope note, naming
      back-extrapolation to a common threshold calibrated on Scotland.
- [!] **This phase's "nothing has been tuned against the interim IFR" is not
      true as written and the mission says so instead.** Nothing *downstream*
      has been — transmissibility is untouched, no parameter was fitted to
      these seeds. But `INITIAL_INFECTIONS_THRESHOLD` is expressed in
      infections, and infections are deaths x `infections_per_death`, so the
      one tuned number in the schedule is numerically conditioned on the IFR
      table the regeneration trigger replaces. Worse, `check` cannot see it:
      it re-derives from the committed constant, so a stale threshold passes
      cleanly and only `compare` prints the drift. That is the mission's
      central warning.

---

## Verification

No simulation runs are available, so verification is:

1. `python3 scripts/build_ignition_schedule.py build` → clean working tree
   afterwards (idempotent).
2. `python3 scripts/build_ignition_schedule.py --check` → exit 0; then hand-edit
   one case count in the YAML and confirm exit non-zero; revert.
3. YAML lint: config parses, keys restricted to those
   `infection_seed.cpp` reads, XLGU names cross-checked against
   `infection_fatality_by_xlgu.csv`.
4. Hand-recompute two Ignitions (London, Scotland) from their comments alone.
5. Everything run-dependent is deferred to Phase 4's mission.

## Settled questions

Growth rate: per-XLGU fit, no pooled fallback. Cause basis: *involving*, ratio
not applied. Anchor: March only. Granularity: five phases. Sequencing: interim
IFR now, regeneration handoff in Phase 5. Runs: none available here.

## Unresolved

None blocking. One risk carried openly: a sparse XLGU (North East, Wales) may
yield a poorly-conditioned `r`, and by the decision above it keeps that `r`
rather than borrowing a pooled one. If a fit is degenerate — non-positive slope,
or fewer than ~7 non-zero days — Phase 2 falls back to the shared England-wide
date the PRD permits and marks `basis` accordingly, rather than inventing a
growth rate.
