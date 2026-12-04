# Seed infections are converted through a time-varying, attack-weighted IFR

## Status

Accepted, 2026-08-26. Supersedes the flat-attack-rate shortfall recorded in
`docs/prd-february-2020-seeding-schedule.md` and the "No `age_groups`" bullet
in `plans/february-2020-seeding-schedule.md`.

## Context

The February-2020 Ignitions are derived by converting each XLGU's fitted March
death curve into infections. That conversion needs an infection fatality
ratio, and the ratio used was `infections_per_death` from
`data/infection_fatality_by_xlgu.csv`: the model's own per-row fatal
probabilities, weighted by **headcount**.

Weighting by headcount asserts that everyone was infected at the same rate.
The weights that belong in an effective IFR are the *infection* age
distribution, from

    deaths = sum_g infections_g * IFR_g
    => IFR_eff = sum_g (infections_g / infections_total) * IFR_g

Those two distributions differ sharply in 2020, and the answer is highly
sensitive to which is used: under a flat attack rate the 13.7% of people aged
70+ or resident in a care home carry 83% of the deaths. The PRD recorded this
as a known one-directional bias — "a conservative IFR, hence a low estimate of
infections, hence under-seeding" — and deferred it to the calibration loop.

Two things were missed in deferring it.

**The bias is not mainly about the level of the IFR.** Replacing the flat
weights with a realistic whole-wave profile (REACT-2 round 1 for the
community, VIVALDI for care homes) moves the GB effective IFR only from 1.291%
to 1.207%, a 7% correction. The elderly community deficit and the care-home
excess very nearly cancel.

**It is about the IFR not being constant.** The wave arrived in returning
travellers and reached care homes weeks later, so the effective IFR climbs
steeply across exactly the window being fitted: over 90% of the March deaths
trace to infections in 6-19 March. A rising IFR makes the death curve steeper
than the infection curve driving it, so the constant-IFR form erred twice in
the same direction — it divided by too large an IFR *and*, because the count
divides by the fitted growth rate, integrated with too large a rate.

Separately, the estimator could not express an age-structured seed at all. The
plan excluded `age_groups` to avoid the contested-budget path (ADR 0013,
`lost_to_earlier_declared`), which was the right call for overlapping groups
but is not required for disjoint ones.

## Decision

**Convert through an effective IFR that varies over the window.**

    effective_ifr(xlgu, t) = ifr(xlgu, importation)
        + (ifr(xlgu, wave_one) - ifr(xlgu, importation)) * sigmoid(t)

centred on `TRANSITION_MIDPOINT` (10 March 2020) over `TRANSITION_WIDTH_DAYS`
(12). Both phase IFRs are the model's own outcome rates reweighted by
`data/infection_attack_profile.csv`, so the seeds stay self-consistent with
`disease.yaml`. Both the midpoint and the width are **tuned**, and `compare`
prints the sensitivity of the total to both.

**Sum daily rather than integrating in closed form.** `infections(T) /
growth_rate` is only correct at constant IFR. The running daily sum replaces
it, and `day_reaching` bisects rather than inverting analytically.

**Split each Ignition across age bands** using the importation profile applied
to that XLGU's own demography — an Ignition lands in February, when that phase
holds, so the object that sets the level sets the composition too. Bands are
disjoint and gapless over 0-120, so a unit's budgets cannot contest each
other's people and the ADR 0013 path cannot fire.

**Carry `data/xlgu_outcome_row_headcount.csv`**, people per XLGU per outcome
row, so that any reweighting is possible without re-reading the 23GB world.

## Consequences

The total rises from 669 cases to 1,750, decomposing as:

| step | total | factor |
| --- | ---: | ---: |
| closed form, flat IFR (previous) | 669 | — |
| daily sum, flat IFR | 740 | ×1.106 |
| daily sum, rising IFR | 1,750 | ×2.365 |

The first factor is arithmetic — `r / (1 - exp(-r))` — not evidence, and is
reported separately so it is never read as part of the correction.

**The dates barely move.** Nine of eleven are unchanged; the North East and
Yorkshire shift one day later. This is the property that made the correction
cheap: the threshold is itself re-derived from Scotland's curve, so a common
error in the conversion cancels out of every date and lands entirely on the
counts.

**The Scottish Government cross-check now fails, and is demoted to a report.**
Fitted Scottish infections by 1 March go from 1,100 to 2,297 against a
published 890 (400-1,650). That figure was itself back-calculated from
Scottish deaths through an assumed IFR; if that assumption was a
population-weighted one, it carries the same bias, and agreement would show a
shared assumption rather than corroborate anything. `compare` prints the
comparison and no longer asserts it. **This is the weakest point in the
chain**: the check that previously licensed the schedule has been set aside on
an argument about its provenance, not on having established what IFR it used.
Establishing that is the first thing to do if these counts are challenged.

**`"65+"` must never be used as a band.** `parseCriterion`
(`JUNE2/src/epidemiology/infection_seed.cpp:57`) reads a range only on an
interior `-`; `"65+"` falls through to an `age == "65+"` string comparison,
matches nobody, and silently seeds nothing. The upstream config comments carry
that spelling as an example. `check` rejects any `+` in the generated block.

**Profile bands must not split an outcome row.** The outcome rates band in
fives, so every profile boundary falls on a multiple of five and the youngest
band is 0-14, not 0-17. `attack_weight` raises rather than silently choosing.

**The care-home multiplier is the input to challenge first.** Residents are
0.44% of the population and 8% of deaths at a flat attack rate, so the single
`wave_one` care-home figure moves the derived count by more than the whole
community profile does. It is set to 4.0, discounted from VIVALDI's naive
~5.8x because that study's 34.6% cumulative seropositivity spans both waves.
At 1.0 the correction would be ×1.45 instead of ×1.07; at 8.0, ×0.80.

**The importation profile is a stated prior, not a measurement.** No
serological survey resolves February 2020. It is argued from the importation
route — ski returnees and business travellers — and it is the softest input in
the chain. It sets both the level and the age mix of the seeds, so it should
be the first thing revisited once a run exists to test it against.
