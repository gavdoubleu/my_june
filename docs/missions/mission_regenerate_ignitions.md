# Mission: regenerate the Ignitions

## Status

**Standing.** Raised 2026-08-21 by Phase 5 of
[plans/february-2020-seeding-schedule.md](../../plans/february-2020-seeding-schedule.md).
Not work to do now — work to do *when* one of the triggers below fires.

## The trigger

Two things, either of which invalidates the committed schedule:

- **The infection outcome rates are re-sourced.** `data/data/infection_outcome_rates_covid19.csv`
  is malformed — negative `severe`, rows summing to 1.33 — and
  [docs/negative_severe_outcome_rates.md](../negative_severe_outcome_rates.md)
  says why and what a rebuilt table has to satisfy. Every Ignition was sized
  against the *realised* fatality this broken table implies, by the user's
  explicit decision to ship on the interim figure rather than wait.
- **The world is rebuilt.** The effective IFR of an XLGU is population-weighted
  over that XLGU's own age and sex structure, so a new world moves it even if
  the rates do not.

## Why it should be cheap, and the one place it is not

Nothing downstream has been tuned against these seeds. Transmissibility in
`contact_matrices.yaml` is untouched; no policy, no trajectory and no contact
parameter was fitted to make this schedule produce a particular epidemic. The
Ignitions are a derived initial condition and nothing has been bent to meet
them. So regeneration is re-running the derivation, not re-doing the work.

**The exception, and it is the whole risk of this mission.** The schedule
contains exactly one tuned number, `INITIAL_INFECTIONS_THRESHOLD` in
`scripts/build_ignition_schedule.py`, calibrated so Scotland ignites on the
only independently estimated arrival date that exists. It is expressed in
*infections*, and infections are deaths times `infections_per_death` — so it is
numerically conditioned on the very IFR table the trigger above replaces. A new
IFR table moves the curve underneath a threshold that does not move with it,
and every Ignition date drifts.

**`check` will not catch this.** It re-derives from the committed constant and
diffs against the committed table and config: it verifies internal consistency,
not calibration. A stale threshold passes `check` cleanly. The `compare` mode
is what recalibrates and prints the recomputed value against the committed one;
that comparison is the only place the drift is visible.

## The order

`scripts/build_seeding_reference.py` first — it needs the world file and is the
only step here that does — then `scripts/build_ignition_schedule.py`, then its
`check`. The script docstrings carry the usage and the arithmetic; do not
re-derive either from this document. Within the second step the threshold
question above has to be settled before the table is written.

## What must not be re-opened

These were fixed with the user and are recorded in the plan's **Settled
questions** and in ADR 0002:

- growth rate fitted per XLGU, no pooled fallback and no fallback path;
- deaths *involving* COVID-19, the involving/due-to ratio not applied;
- March 2020 as the sole anchor month;
- the estimator — back-extrapolation to a common threshold, chosen on evidence
  against two rejected alternatives, the comparison committed at
  `data/ignition_estimator_comparison.txt`.

Regeneration re-runs this method on new inputs. It is not an invitation to
choose a different one.

## Related

The counts these produce have never been observed in a run:
[mission_seeding_validation_run.md](mission_seeding_validation_run.md). If that
mission has since reported, read it before regenerating — it may have found the
schedule wrong in a way no new IFR table will fix.
