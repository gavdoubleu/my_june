# Infection seeds evidence

Sourced case and death series for the eleven XLGUs of the GB world, gathered so
that every seed count in the February-2020 seeding schedule can be traced back
to a published figure. Raised by
[mission_early_2020_regional_data.md](../../docs/missions/mission_early_2020_regional_data.md);
definitions fixed by
[ADR 0002](../../docs/adr/0002-death-series-definition-for-seed-derivation.md);
consumed by
[prd-february-2020-seeding-schedule.md](../../docs/prd-february-2020-seeding-schedule.md).

## Second-wave extension (2026-09-10)

[mission_second_wave_sources.md](../../docs/missions/mission_second_wave_sources.md)'s
category 6 (validation series) widened `deaths_by_xlgu.csv`'s primary series and
`cases_by_xlgu.csv` from 2020-only to **2020-01-01–2021-04-30**, on the same
`source_id`s, definitions and area conventions ADR 0002 already fixed — no new
directory, no new decision, just more of the same daily archive extract. All
eleven XLGUs now have daily deaths and cases through 30 April 2021.

This also closed a gap the first-wave build recorded as unsolved: `cases_by_xlgu.csv`
was nine English regions only, because the first-wave build assumed no Welsh or
Scottish case series existed at comparable footing. It does —
`nation_newCasesBySpecimenDate.csv` is in the same archive `cases.zip` the regional
file came from, giving Wales and Scotland daily specimen-date cases (`source_id =
ukhsa_archive_cases_specimen_nation`). Northern Ireland remains out of scope.

Not extended: the corroborating series (`ons_lahb_occurrences`,
`ons_local_area_deprivation_2020-08-15`, `nomis_nm161_2020`, the NRS age/location
tables) are first-wave-vintage releases with no equivalent second-wave edition
gathered here — they stay as first-wave corroboration only, unlabelled beyond
what they already say.

## Layout

| File | What it is |
| --- | --- |
| `deaths_by_xlgu.csv` | derived, long: one row per XLGU × period × basis × place of death |
| `deaths_by_xlgu_age.csv` | derived, the same cut by age band and sex |
| `cases_by_xlgu.csv` | derived, English regions by specimen date |
| `arrival_evidence.md` | corroborating arrival evidence per XLGU, closed source list |
| `sources.csv` | one row per release: producer, title, table, URL, vintage, basis |
| `sources/` | the extracts the derived tables are built from |

`scripts/build_infection_seeds_evidence.py` builds everything. `fetch`
re-downloads the publishers' releases and rewrites `sources/`; `build` reads
`sources/` and writes the three derived tables, and needs no network. The build
fails if an area name is not one of the eleven XLGUs, if the primary series is
missing an XLGU, or if the two vintages of the March figure disagree by more
than 5%.

## The primary series

**`deaths_by_xlgu.csv`, `source_id = ukhsa_archive_nso_daily`.** All eleven
XLGUs, **daily**, by **date of occurrence**, **involving** COVID-19, by area of
**usual residence** — the definition ADR 0002 asks for, at the resolution the
PRD's 16-day lag needs, in one consistent series.

This did not exist when ADR 0002 was written, or rather it was not found: the
ADR records that "no single release carries region, day and cause basis
together" and builds a three-release merge around that. The UKHSA archive of the
retired coronavirus dashboard carries the ONS and NRS death-certificate series
redistributed as `newDailyNsoDeathsByDeathDate`, published for the nine English
regions and for each nation. See the ADR's second amendment.

It reconciles against the ONS release the ADR was built on. Deaths involving
COVID-19 occurring in March 2020, by XLGU:

| XLGU | daily series | ONS Aug 2020 vintage | revision |
| --- | ---: | ---: | ---: |
| London | 1,667 | 1,659 | +0.5% |
| West Midlands | 681 | 679 | +0.3% |
| South East | 596 | 590 | +1.0% |
| North West | 480 | 476 | +0.8% |
| East of England | 403 | 400 | +0.8% |
| Scotland | 297 | — | — |
| East Midlands | 245 | 245 | 0.0% |
| Yorkshire and The Humber | 203 | 203 | 0.0% |
| South West | 194 | 191 | +1.6% |
| Wales | 174 | 174 | 0.0% |
| North East | 132 | 132 | 0.0% |

Scotland has no ONS row; NRS Table 11 independently gives 297 for March 2020 by
date of occurrence, matching the UKHSA figure exactly.

## The other series, and why each is carried

- **`ons_lahb_occurrences`** — ten XLGUs, weekly, by **place of death**. This is
  the `dead_home` / `dead_hospital` validation axis. Local authority rows summed
  to region; Welsh health board rows dropped because they duplicate the Welsh
  local authorities.
- **`nrs_table4_location`** — Scotland's place-of-death counterpart, on the
  **registration** basis, because NRS publishes no location cut against
  occurrence. Labelled per row.
- **`ons_local_area_deprivation_2020-08-15`** — ten XLGUs, monthly. Superseded on
  counts, kept because it is the vintage the ADR and the timeline quote, so the
  revision above is checkable rather than asserted, and because it is the only
  monthly sex cut.
- **`nomis_nm161_2020`** — ten XLGUs by age band and sex, **annual 2020**,
  **underlying** cause, **registration** basis. Three steps from the primary
  series and labelled as such on every row.
- **`nrs_table9_age_sex`** — Scotland by age band and sex, weekly, registration.

## Raggedness, and how the tables encode it

Long format, because coverage is uneven and a wide table would encode absence as
a blank that reads as zero. Read `cause_basis`, `date_basis` and `source_id`
before summing anything; rows from different `source_id`s are different series,
sometimes of the same deaths, and adding them double counts.

Known gaps:

- **No February rows outside the primary and LAHB series.** The ONS monthly
  release begins 1 March 2020. February deaths exist only in the daily UKHSA
  series and the weekly LAHB one — three deaths, and they are the most direct
  evidence of arrival that exists.
- **No region × age cut at sub-annual resolution.** ONS does not publish one.
  `nomis_nm161_2020` is a whole-year profile and so mixes the first wave with
  the second; the PRD should read it as a bound on the flat-attack-rate bias,
  not as an early-wave age profile.
- **The UKHSA archive's own age files are empty.** Every value in
  `region_newDeaths28DaysByDeathDateAgeDemographics.csv` and its nation
  counterpart is blank, for all 10,920 rows. They are not extracted.
- ~~No Welsh or Scottish case series here~~ **Closed 2026-09-10.** See the
  second-wave extension note above: `nation_newCasesBySpecimenDate.csv` gives
  both, on the same specimen-date basis as the regional series.
- **Northern Ireland** appears in the UKHSA extracts verbatim and in none of the
  derived tables.

## Cause basis

Involving is primary at XLGU level because underlying cause is not published at
that level; the ADR's second amendment sets this out. The national pair, for
March 2020, is 4,486 due to against 4,763 involving — a ratio of ~0.94, recorded
so the PRD may apply it, and deliberately not used to synthesise a regional
underlying-cause column.

## Vintages

Every 2020-vintage occurrence figure undercounts, because registrations were
still arriving. The releases here span vintages from August 2020 to 2023 and
each row's `source_id` identifies which. Prefer the primary series.
