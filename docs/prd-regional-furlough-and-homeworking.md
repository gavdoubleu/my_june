# PRD: Regional furlough and homeworking for the 2020 COVID scenario

## Problem Statement

`configs/config_2020_covid/policies.yaml` keeps workers out of their workplace
through the `wfh_lockdown_*` and `wfh_relaxed_*` policies. All of them are
calibrated from one national ONS figure (45.8%, 27 Mar - 6 Apr 2020). Two
things are wrong with that.

**Furlough is missing.** By 30 Jun 2020 about 30% of eligible employments in
every GB area had been furloughed under the Coronavirus Job Retention Scheme.
The world has no sector or occupation property, so most hospitality and
retail staff go to generic `office` venues. Closing pubs does not send pub
staff home, and nothing else in the file does either. (Amended 2026-12-04:
written against the now-deprecated gb_2021 world. In gb_2020, 275,322 Normal
workers are based at a pub, gym or cinema, and the `*_staff_home_*` Policies
now send them home for as long as their venue is closed.) The ONS homeworking share
counts the furloughed as not working from home, so the config undercounts
people away from work in spring by roughly three in ten workers.

**Regional variation is missing.** The evidence in
`data/regional_adherence_evidence/` shows that homeworking varied by area.
London was about 1.4× Great Britain and the North East about 0.75×. At present
every English region shares one rate, and Wales and Scotland reuse the English
lockdown value.

## Solution

One layer of Policies: one per [Homeworking band](../CONTEXT.md#homeworking-band)
and phase, 6 × 2 = 12 in all. Each sends a band's workers home at a rate that
reproduces the band's **share of workers away from their workplace**, W + F:

- W: the ONS homeworking share.
- F: the HMRC furlough take-up.

Furlough and homeworking are merged into one target, not stacked as two
layers. This is exact, not an approximation. ONS counted the furloughed in
its base as not working from home (Gate 1, below), so the two shares are
disjoint and add. Both Measures also send the same people to the same place
through the same venues.

The Policies use the mechanics the existing homeworking Policies already use:

- `override_activities: [primary_activity, commute]`
- `override_venue_types: [company, office]`
- `replacement: residence`
- `applies_to: work_mode == Normal` plus `geo_unit.XLGU in [<band members>]`

## User Requirements

**Furlough is a named, sourced Measure.** Every Policy cites both the ONS
figure and the HMRC figure it was converted from, even though one Policy
carries both Measures.

**Levels differ only where the evidence separates them.** London and the North
East are the only XLGUs the OPN intervals separate cleanly from GB. The South
East is kept as the second-highest. Wales and Scotland are kept because they
are Nations. The other six English regions share one level.

**People who are away from work are counted once.** In each band the combined
share at home matches W + F of workers.

**A reader can tell where every number came from.** Each rate can be traced
to a committed table and to the arithmetic in the config comment. Any rate
that is assumed rather than derived is marked `[GUESS]` or `[ASSUMED]`,
following the file's existing convention.

## Implementation Decisions

**Gate 1: how ONS treated furloughed workers. Closed 2026-10-27: they are in
the base.**

- Every 2020 OPN wave has a single homeworking item (SN 8635 variable
  catalogue), and ONS's 30 Apr 2020 bulletin splits its "in employment" base,
  defined as in Table 3 note 7, into worked from home / travelled only /
  neither, naming furlough as a reason for "neither".
- Evidence: `evidence.md` § "Furlough and the ONS base";
  `ons_opn_covid_module_microdata` and `ons_opn_social_impacts_2020-04-30` in
  `sources.csv`.
- Consequence: the share away from work is W + F, which is what makes a single
  merged layer possible.

**Window: unchanged, 1 Feb - 31 Jul 2020.**

**Bands (decided 2026-10-27).**

| Band | XLGUs |
| --- | --- |
| London | London |
| South East | South East |
| North East | North East |
| Wales | Wales |
| Scotland | Scotland |
| Rest of England | Yorkshire and The Humber, North West, South West, East of England, West Midlands, East Midlands |

- Rejected: one band per XLGU (22 Policies). Most XLGU differences sit inside
  overlapping OPN intervals, so a separate level per XLGU would be noise.
  Rejected: three bands (London, North East, rest of GB). It would hide the
  Nations and the South East.
- The 32-policy cap played no part in this choice; it is being raised
  separately.

**Phases: the same two for every band, matching the ONS periods.**

| Phase | Dates | ONS period |
| --- | --- | --- |
| spring | 23 Mar - 3 Jun | 20 Mar - 31 May |
| summer | 4 Jun - 31 Jul | 4 Jun - 2 Aug |

- The nation-specific relaxation dates (England 13 May, Scotland 10 Jul) are
  dropped as boundaries. W and F are measured over fixed survey periods. The
  differences between Nations show in the data: Wales 36 → 36, Scotland
  39 → 36, England 44 → 39. England's 13 May shows at most a 2-3 point dip in
  GB's weekly series.
- Summer is not split at 1 Jul (decided 2026-10-27). GB's weekly series falls
  from about 42% in June to 35% in July, but no source gives that by XLGU, and
  without a persistent cohort a split redraws who is at home mid-phase. The
  pooled rate overstates late July by about 6 points; say so in the config
  comment. Fallback if revisited: GB's ratio, June ×1.10 and July ×0.92,
  applied to every band.
- People in Scotland are redrawn on 4 Jun rather than 10 Jul. That is
  accepted, for the same reason as above.

**W: the ONS regional share, OPN subnational Table 3 "All workers", as
published.**

- The North East uses OPN as published, 32 in spring and 31 in summer
  (decided 2026-10-27). LMS's 49% is recorded, not used.
- YouGov is not used to set levels. Its "avoided working outside home" item
  includes furloughed respondents, which would double-count furlough.

**F: HMRC take-up, matched to each phase (decided 2026-10-27).**

- **Spring:** ever furloughed by 30 Jun 2020, per band. The UK daily series
  averages 8.37m over 23 Mar - 3 Jun, against a peak of 8.86m on 8 May, so
  the cumulative measure overstates the spring average by roughly 2 points.
  Accepted; state it in the config comment.
- **Summer:** the band's 31 Jul month-end take-up, rescaled by the UK daily
  series:

  F_summer(band) = F_31Jul(band) × mean_UK(4 Jun - 31 Jul) / UK(31 Jul)

  - Source: Table 2, "CJRS time series: number of employments on furlough",
    in the final release's reference tables (`hmrc_cjrs_statistics_2021-12-16`,
    `CJRS_Statistics_16_December_2021_-_Extension_2_reference_tables.xlsx`).
    It gives daily counts from 1 Mar 2020, all marked final.
  - Checked 2026-11-03: mean 6,521,357 over the 58 days, against 5,393,100
    on 31 Jul, so the factor is **1.209**. GB summer F ≈ 0.172 × 1.209 =
    0.208.
  - The table gives counts only, with no eligible denominator. None is
    needed, because the factor is a ratio of counts. That assumes the
    eligible base was roughly constant over the eight weeks.
  - Table 2 is UK-wide, including Northern Ireland and "Unknown" address.
    Applying the UK ratio to GB bands is `[ASSUMED]`.
  - Table 5 gives the same series by region, but only from 1 Jul 2020, so it
    cannot cover June. Not used.
  - The window is the same as ONS's pooled summer W. The regional pattern
    comes from 31 Jul, the earliest regional point-in-time figure. That keeps
    London's higher furlough from July onwards (about 1.2× GB).
  - Rejected: cumulative-to-30-Jun for summer. It overstates by 8-13 points,
    which is bigger than every band difference except London's.
- The scheme ran UK-wide and was backdated to 1 Mar. The spring phase starts
  at lockdown, 23 Mar, which is when mass furloughing took effect in
  practice.

**Conversion to compliance rates.** Per band and phase. Definitions, summed
over the band's member XLGUs from the GB world file:

- N: workers, meaning everyone with a `work_mode`.
- H: workers already at home, meaning `From_Home` plus `Hybrid`. Hybrid workers
  are sent home by `wfh_hybrid_uk`.
- M: `Normal` workers whose `primary_activity` is at an `office` or `company`.
  The draw also falls on `Normal` workers based in a classroom, care home or
  hospital (2.7% of `Normal` workers) or with no `primary_activity` venue at
  all (21.1%), but the venue gate excludes them. These shares are for the
  deprecated gb_2021 world. In gb_2020, the world now used: 2.7% at a care
  home, classroom or hospital, 2.0% at a pub, gym, cinema or grocery, and
  19.1% with no venue, 23.9% in all. The old
  `wfh_relaxed_england` comment divided by all `Normal` workers instead, and
  its N, H and M were GB totals, not England's.

Band inputs:

- W_band: the member XLGUs' W averaged, each weighted by its world N.
  Weighting by the world's workers makes the band's target headcount equal the
  sum of its members'.
- F_band: HMRC furloughed ÷ eligible employments, each summed over the
  members. For summer, apply the GB time-average factor to that.

Rate:

- r = ((W_band + F_band) × N − H) / M, clamped to [0, 1].
- Any clamp is recorded in the derivation table and in a YAML comment.
- Outcome (2026-11-03): London spring gives W + F ≈ 0.91 but r = 1.127
  unclamped, so it clamps to 1. Moving every office `Normal` worker home
  reaches only (H + M) / N = 0.81 of London's workers, because 23.8% of
  `Normal` workers are outside the Policies' primary-activity-venue selector. South East spring is
  0.99; every other row is below 0.91.
- Rebuilt on the gb_2020 world (2026-12-05), gb_2021 being deprecated: London
  spring is 1.134 unclamped, still clamped to 1, with (H + M) / N = 0.81.
  South East spring is 0.991 and London summer 0.914; every other row is
  below 0.90. The largest move is Scotland, down about 0.009 in both phases.

**Derived rates live in a committed table, not only in comments.**

- Add the UK daily furlough series (Table 2 of the final HMRC release, 23 Mar
  - 31 Jul 2020) to `sources/` as a table of its own, and derive the summer
  factor from it.
- Extend `scripts/build_regional_adherence_evidence.py` to:
  - read N, H and M for each XLGU from the GB world file;
  - write one table with one row per band and phase. Columns: member XLGUs,
    W_band, F_band, the summer rescaling factor, N, H, M, the unclamped rate
    and the chosen rate.
- Config comments then cite the table plus one worked example, as the
  shielding derivation does.

**Area names must match the world's XLGU names exactly**, for example
"Yorkshire and The Humber". A mismatch aborts at load. Fix it in the table,
not in the YAML.

**Naming and order.**

- Names: `away_from_work_<band>_<phase>`, where `<band>` is the band name in
  snake case. For example: `away_from_work_london_spring`,
  `away_from_work_rest_of_england_summer`. The prefix is not `wfh_` because
  each Policy carries two Measures.
- These replace `wfh_lockdown_{england,wales,scotland}`,
  `wfh_relaxed_england` and `wfh_relaxed_scotland`.
- `wfh_advisory_uk` (16-23 Mar) and `wfh_hybrid_uk` stay as they are. There is
  no overlap with `wfh_hybrid_uk`, which selects `Hybrid` workers only.
- Position: after the closure Policies and `wfh_hybrid_uk`, before the
  `stay_at_home_*` Policies. That is the slot the `wfh_*` Policies occupy now.

**Policy count.** 12 replace 5, so the temporal count goes from 26 to 33. The
32 cap has been raised. Update the capacity note in the `policies.yaml` header
to match.

## Testing Decisions

**Static checks only on this machine.**

- Every rate is in [0, 1].
- Every XLGU name resolves, and every XLGU is in exactly one band.
- Phases tile 23 Mar - 31 Jul without gaps or overlaps within each band.
- The derivation table reproduces the YAML values.

Simulations are run elsewhere.

**Output check, when a run exists.** For each band and phase, the share of
workers whose `primary_activity` resolved to `residence` should equal W + F,
within sampling noise. This catches mistakes in ordering, gating or names.

**Regional ranking before levels.** London should be highest and the North
East lowest, as in the evidence, with the South East second.

## Out of Scope

- Making the same people stay at home across phases (a persistent cohort
  draw). Each phase currently redraws who is at home; that change is handled
  separately.
- Anything after 31 Jul 2020.
- Splitting furlough by age or sector.
- Partial ("flexible") furlough, which began 1 Jul. A person is either at home
  for a whole phase or not.
- Extra leisure for furloughed people, which the engine cannot express.

## Further Notes

**Which venues empty is wrong, even when the total is right.** Furlough fell
mostly on hospitality and retail, but those workers sit in generic `office`
venues in this world. The exception is gb_2020's pub, gym and cinema staff,
whom the `*_staff_home_*` Policies send home on top of these rates. That
overshoots each band's target by about 1 point of N, and the overshoot is
recorded in the policies file's CAVEATS rather than derived away. `company`
venues carry a SIC industry code (section I, accommodation and food, is about
2.1m office workers), but Policies cannot select on venue properties, so those
workers are reached only through F. The merged rate puts the right number of people at home
in each band, drawn uniformly from office workers. It cannot say
which kinds of workplace emptied.

**Geography matches.** HMRC and ONS both assign people by home address, and so
does the world's `geo_unit`. Commuters into London are therefore counted in
the South East and the East of England in all three.

**The furlough denominator is approximate.** HMRC's denominator is eligible
PAYE employments. That excludes the self-employed, and people with more than
one job are counted more than once. Applying F to all workers overstates
furlough slightly. This is recorded as `[ASSUMED]` rather than corrected,
because the world has no employee/self-employed split.

**Evidence and sources:**

- `data/regional_adherence_evidence/evidence.md`
- `data/regional_adherence_evidence/sources.csv`
- `data/regional_adherence_evidence/sources/`
