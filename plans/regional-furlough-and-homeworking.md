# Plan: Regional furlough and homeworking

> Source PRD: `docs/prd-regional-furlough-and-homeworking.md`
> Approved 2026-11-03.

## Context

The `wfh_*` Policies in `configs/config_2020_covid/policies.yaml` use one
national ONS rate, ignore furlough, and give every English region the same
level. Replace five of them with twelve `away_from_work_<band>_<phase>`
Policies. Each targets W + F, the share of a band's workers away from their
workplace. Every rate is traceable to a committed table.

**Constraint:** no simulation runs on this machine. Every acceptance criterion
is static. The output check that needs a run is written as a handoff (phase 5).
Reading the world file here is allowed.

## Architectural decisions

- **Bands**: London, South East, North East, Wales, Scotland, and Rest of
  England (the other six English regions). Band names in snake case:
  `london`, `south_east`, `north_east`, `wales`, `scotland`,
  `rest_of_england`.
- **Phases**: spring 2020-03-23 to 2020-06-04 and summer 2020-06-04 to
  2020-07-31, the same for every band. Dates follow the file's existing
  start/end convention.
- **Rate**: r = ((W_band + F_band) × N − H) / M, clamped to [0, 1].
  - W_band is weighted by each member XLGU's N.
  - F_band = summed furloughed ÷ summed eligible employments. Summer is
    multiplied by the UK time-average factor.
- **Two derivation stages**, kept separate so the cheap stage never opens the
  world:
  - World stage: a world-reading step writes a committed per-XLGU workforce
    table (N, H, M). It is run rarely, like `build_seeding_reference.py`.
  - Evidence stage: `build_regional_adherence_evidence.py build` reads only
    committed tables plus its cache. It writes the UK daily furlough table and
    the band × phase derivation table.
- **World file**: `/home3/klcn31/Work/MAY/my_2020/my_2020/output/gb_2020/world_state_gb_2020.h5`
  (gb_2021 was the original target and is deprecated as of 2026-12-04). It is
  read for `work_mode` and the `primary_activity` venue type only.
- **Derivation table**: one row per band × phase, 12 rows. Columns: band,
  phase, member XLGUs, W_band, F_band, summer factor, N, H, M, unclamped rate,
  chosen rate. XLGU names match the world's exactly.
- **Policy mechanics**:
  - `override_activities: [primary_activity, commute]`
  - `override_venue_types: [company, office]`
  - `replacement: residence`
  - `applies_to`: `work_mode == Normal` plus `geo_unit.XLGU in [members]`
  - The Policies sit in the slot the `wfh_*` Policies occupy now.
  - `wfh_advisory_uk` and `wfh_hybrid_uk` are untouched.
- **Tags**: assumptions are tagged `[ASSUMED]` or `[GUESS]`, as elsewhere in
  the file. Known assumptions:
  - the UK factor is applied to GB bands;
  - the PAYE denominator is applied to all workers;
  - the eligible base is roughly constant over summer.

---

## Phase 1: UK daily furlough series and summer factor

**User stories**: F summer; derived rates live in a committed table (HMRC
Table 2 part); a reader can trace every number.

### What to build

Fetch Table 2 of the final HMRC CJRS release
(`hmrc_cjrs_statistics_2021-12-16`). Commit the UK daily counts for 23 Mar -
31 Jul 2020 as their own table under `sources/`, with a `sources.csv` row.
The evidence build derives the summer factor from this table.

### Acceptance criteria

- [x] The daily table is committed and covers 2020-03-23 to 2020-07-31 with no
      missing days.
- [x] The build reproduces a factor of 1.209 (mean 6,521,357 over 4 Jun -
      31 Jul ÷ 5,393,100 on 31 Jul). The spring mean is 8.37m and the peak is
      8.86m on 8 May.
- [x] `sources.csv` and `README.md` list the new table.

---

## Phase 2: World workforce by XLGU

**User stories**: conversion definitions N, H, M.

### What to build

Add a world-reading step that counts, for each of the 11 XLGUs:

- N: people with a `work_mode`;
- H: `From_Home` plus `Hybrid`;
- M: `Normal` workers whose `primary_activity` is at an `office` or `company`.

Also count `Normal` workers based in other venues, or none. Commit
the result as a CSV that the evidence build reads.

### Acceptance criteria

- [x] The committed table has 11 rows, and its XLGU names equal the world's.
- [x] The sums reproduce the figures in the existing `wfh_relaxed_england`
      comment: N 27,439,507, H 1,641,067, M 25,673,635.
      - Deviation: these are **GB** totals, and the comment's M is all
        `Normal` workers. User chose M = `Normal` at office or company
        (19,553,131 GB) on 2026-11-03.
      - Superseded 2026-12-04 (docs/adr/0004): M = `Normal` whose
        `primary_activity` venue is an office, matching the Policies'
        `primary_activity.venue_type == office` selector. Column renamed
        `normal_office`. `company` is nobody's primary venue, so no count moves.
- [x] `Normal` workers outside office and company venues: 2.7% at other venues
      plus 21.1% with no `primary_activity`, 23.8% in all (not ~4%). Recorded
      in the PRD and the README.
- [x] The step is re-runnable and documented, like `build_seeding_reference.py`:
      `scripts/build_world_workforce_by_xlgu.py`.

---

## Phase 3: Band × phase derivation table

**User stories**: levels differ only where the evidence separates them; people
away from work are counted once; W; F; conversion; derived rates live in a
committed table.

### What to build

Extend the evidence build to join three inputs per band and phase:

- W from OPN subnational Table 3 "All workers";
- F from HMRC (spring: ever furloughed by 30 Jun; summer: 31 Jul × factor);
- N, H and M from phase 2.

It writes the 12-row derivation table, with clamping recorded per row, and
runs its self-checks on every build.

### Acceptance criteria

- [x] There are 12 rows. Every XLGU is in exactly one band, and every name
      resolves against the phase 2 table.
- [x] Every chosen rate is in [0, 1]. Clamped rows are flagged.
- [x] W + F ranks London highest, the South East second, and the North East
      lowest. The build fails otherwise.
- [x] London spring has W + F ≈ 0.91 (0.908). GB summer F ≈ 0.208 (0.2085).
      - Deviation: London spring r is 1.127 unclamped, clamped to 1, not
        ≈ 0.94. With M = office/company (phase 2 ruling), (H + M) / N caps
        London's at-home share at 0.81. Only clamped row; South East spring
        0.99.

---

## Phase 4: Swap the Policies in `policies.yaml`

**User stories**: furlough is a named, sourced Measure; naming and order;
policy count; a reader can trace every number; the static checks.

### What to build

Delete `wfh_lockdown_{england,wales,scotland}`, `wfh_relaxed_england` and
`wfh_relaxed_scotland`. Add the 12 `away_from_work_*` Policies in the same
slot. The derivation comment cites:

- both the ONS and HMRC sources;
- the derivation table;
- one worked example.

It also states these caveats:

- the cumulative spring F overstates by about 2 points;
- the pooled summer overstates late July by about 6 points, with the
  fallback ratios;
- Scotland is redrawn on 4 Jun;
- the venue mix is wrong even when the total is right;
- any clamps.

Update the header's capacity note from 26 to 33 temporal Policies, with the
raised cap.

### Acceptance criteria

- [x] The YAML compliance rates equal the derivation table's chosen rates.
      Checked by `scripts/check_away_from_work_policies.py`.
- [x] In each band, the two phases tile 23 Mar - 31 Jul with no gap or
      overlap.
- [x] No `wfh_lockdown_*` or `wfh_relaxed_*` Policy remains.
      `wfh_advisory_uk` and `wfh_hybrid_uk` are unchanged.
- [x] All XLGU names in `applies_to` match the world.
- [x] The YAML parses. The header count matches the actual Policy count (33).

---

## Phase 5: Handoff for the output check

**User stories**: output check when a run exists; regional ranking.

### What to build

Write a short handoff, saved in `plans/` next to this plan, for whoever runs the scenario. For each band and phase,
the share of workers whose `primary_activity` resolved to `residence` should
equal W + F from the derivation table, within sampling noise. The ranking
should hold: London first, the South East second, the North East last. It
states what a failure points to: ordering, gating or names.

### Acceptance criteria

- [x] The handoff names the table holding the targets, the quantity to measure
      from a run, and the tolerance.
- [x] It points at files rather than restating them.

---

## Unresolved questions

None.
