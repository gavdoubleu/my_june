# Mission: early-2020 regional case and death data for Great Britain

## Status

**Closed.** Raised 2026-08-20. Scope settled 2026-08-21. Delivered 2026-08-21 in
`data/infection_seeds_evidence/`; see its
[README](../../data/infection_seeds_evidence/README.md) and
[ADR 0002](../adr/0002-death-series-definition-for-seed-derivation.md),
whose second amendment records what extraction changed. Unblocks
[prd-february-2020-seeding-schedule.md](../prd-february-2020-seeding-schedule.md).

Two of this document's premises turned out to be wrong, both in the same
direction — more is published than it assumed:

- **A single daily regional death series exists**, in the UKHSA archive, on
  exactly the definition ADR 0002 asks for. The three-release merge described
  below was unnecessary; those releases are kept for the dimensions the daily
  series lacks.
- **Scotland is published by date of occurrence**, daily, by NRS. The
  registration-basis concession below is withdrawn for the primary series and
  survives only for the location and age cuts, which NRS publishes on
  registration only.

What was *not* found: any region-by-age cut of COVID deaths at sub-annual
resolution. The age table is annual 2020 for the ten English and Welsh XLGUs,
which mixes the first wave with the second, and weekly for Scotland.

## The problem

The February-2020 seeding schedule needs, for each of the eleven XLGUs in the
GB world, two numbers: **when** infection arrived there, and **how many**
deaths it had caused by the end of March. The repository has neither at that
resolution.

What it has is `docs/covid_uk_case_numbers_timeline.txt` — a narrative
timeline, assembled from press notices and inquiry documents, giving UK and
four-nation figures on scattered dates. It is explicit that England's regional
and local-authority series did not begin publication until 6 March 2020, and
that the four-nation breakdown it does carry for 17-23 March comes from the
COVID Inquiry's reconstruction rather than from a machine-readable source. It
names the two archives it believes hold the underlying data but does not
contain their contents.

So the timeline supports a three-nation story. The PRD commits to an
eleven-unit one, and that gap is this mission.

## What is needed

**A death series by XLGU, covering February to December 2020.** Definitions
are fixed by ADR 0002 as amended: by date of occurrence, involving cause at
XLGU level because underlying cause is not published there, area of usual
residence because no region-of-death-location cut exists, and the latest
vintage rather than the 2020-vintage monthly bulletins. Place of death is
carried as a setting — hospital, care home, home — because it maps onto the
engine's `dead_home` / `dead_hospital` split.

No single release carries region, day and cause basis together. Three do
between them, and all three are already located: the local-area and
deprivation reference tables (regions monthly, involving), the June 2020
bulletin Table 4 (England and Wales daily, due to), and the local-authority
occurrences release (LA weekly by place of death, involving).

Resolution matters more than totals. The PRD's 16-day lag maps a death date
onto an infection date, so a March total has no date to subtract from. Daily
where published, weekly otherwise. The load-bearing rows are the earliest
ones: a death occurring on 16 March implies infection around 29 February, so
only deaths before roughly mid-March fall inside the seeding window at all,
and the February rows — few, and regionally located — are the most direct
evidence of arrival that exists. Everything from late March onward is the
PRD's validation target, and the run to December is gathered now because later
validation work will want it and the releases are the same.

**An age breakdown of those deaths**, crossed with XLGU and period, plus sex
where the same table carries it. This is deliberately beyond the PRD's stated
method: the PRD assumes attack rate flat across ages and records the resulting
under-seeding as an accepted one-directional bias, having rejected an early-
wave age profile as invented precision. Observed regional deaths by age are
not invented, and they make that bias measurable. The PRD remains free to
ignore the table.

**Scotland is on a different definition and stays that way.** National Records
of Scotland published by registration date, not occurrence. That row is
labelled per-row and not adjusted onto the occurrence basis.

**Corroborating arrival evidence, from a closed list.** Arrival dates are
*derived from the death series*, not from this strand — first sustained deaths
minus the lag, with the estimator chosen by the PRD. This strand exists to
corroborate those dates and to flag XLGUs where independent evidence
disagrees. The list is fixed before searching: first regional case dates from
the UKHSA archive once the 6 March series begins; the published phylogenetic
reconstruction of importation lineages into the UK; the Scottish Government
modelling the timeline already quotes; a Welsh equivalent if one exists. The
search stops when that list is exhausted, not when the topic is. Where an XLGU
has no independent evidence, saying so plainly is the result.

**A regional case series, England, by specimen date, February to December
2020.** Nine regional series from the UKHSA archive. Lower-tier local
authority data is out of scope — XLGU is the coarsest level any consumer here
reads, and nothing needs finer.

**Northern Ireland must be removable.** The GB world has no NI. It stays in
the raw extracts verbatim and is excluded from the derived tables.

## Why it matters

Seed counts are the only absolute quantity in a scenario config, and the whole
epidemic scales with them. The eleven Ignitions are meant to be *derived*
numbers whose provenance a reader can follow back to a real death figure — the
PRD makes that a requirement, and distinguishes derived numbers from tuned
ones. Without this data the eleven counts would be invented, the derivation
would be decoration, and the resulting first wave would carry a regional
structure that came from nowhere.

The arrival dates carry a second, sharper consequence. The epidemic's
regional ordering — England leading, the rest following — is meant to be an
*input* the model reproduces. If arrival dates cannot be evidenced per region
they collapse to one England-wide date, and the model's regional ordering
becomes an artefact of population size and age structure instead.

## Where to look

The timeline document's own citations are the start, and full URLs are in the
reference list at the foot of each of its sections.

- the ONS deaths-involving-COVID-19 series, reconstructed from death
  certificates by date of occurrence — the primary source, in its latest
  consolidated form rather than the 2020-vintage monthly bulletins;
- National Records of Scotland for the Scotland XLGU;
- the UKHSA COVID-19 archive of the retired coronavirus dashboard, for the
  English regional case series by specimen date.

The UK COVID-19 Inquiry's Module 2 report reproduces contemporaneous dashboard
figures by nation, and is useful for the narrative rather than as a data
source.

## Deliverable

Data and documentation together under one folder, so that a reader arriving at
a seed count finds the series, its sources and the reasoning in one place:

```
data/infection_seeds_evidence/
├── README.md                   what this is, which release each table came from
├── deaths_by_xlgu.csv          derived, long: one row per xlgu × period × basis
├── deaths_by_xlgu_age.csv      derived, the same cut by age band and sex
├── cases_by_xlgu.csv           derived, English regions by specimen date
├── arrival_evidence.md         corroborating evidence per XLGU, closed source list
├── sources.csv                 one row per release: producer, title, table, URL, download date
└── sources/                    raw extracts, publisher's headers verbatim, release date in filename
```

Plus one script in `scripts/` building the derived tables from the raw
extracts — mirroring `build_seeding_reference.py`.

`deaths_by_xlgu.csv` is long rather than wide because coverage is ragged:
Scotland has no residence/occurrence pair and no daily rows, and long format
makes that absence visible instead of encoding it as a blank that a careless
consumer reads as zero. Columns: `xlgu`, `period_start`, `period_end`,
`deaths`, `cause_basis`, `date_basis`, `place_of_death`, `source_id`.

## Constraints worth knowing

**Provenance is part of the deliverable.** These are 2020-vintage datasets
that were revised repeatedly, and several have been retired into archives. A
number without a named release and table is not usable, because the PRD
requires a reader to be able to trace every seed count back to its source.
This is why raw extracts are committed alongside the derived tables: the merge
across three producers, the region renaming and the NI removal all have to be
re-checkable without redownloading a retired archive.

**The units must be the world's units.** Region names in the derived tables
must match the eleven XLGU names exactly as the world file spells them,
including `Yorkshire and The Humber`. `data/infection_fatality_by_xlgu.csv`
carries the authoritative spellings. Raw extracts keep the publisher's names.

**The 2020-vintage figures undercount, and the timeline has been corrected.**
Later vintages revise March 2020 for England and Wales upward by 22% on the
involving basis (3,912 → 4,763) and 33% on the underlying basis
(3,372 → 4,486). `docs/covid_uk_case_numbers_timeline.txt` now carries a
correction saying so; keep `sources.csv` consistent with it, and treat any
other 2020-vintage occurrence figure in that document as an undercount until
checked.

**Beware the two death series.** Contemporaneous reported deaths and
retrospective deaths by occurrence differ by roughly a factor of two. Data
gathered on the reported definition is not a substitute.

## Definition of done

Committed, sourced data from which each of the eleven XLGUs can be given a
March-2020 death count on the agreed definition and an estimated arrival date
— or, where the evidence does not exist, an explicit statement of which of the
eleven cannot be evidenced and what the best available constraint on them is.

## Out of scope

Writing the seeding config, and computing the seed counts. Both belong to the
PRD this blocks.

**Choosing the arrival-date estimator.** "First sustained deaths" needs an
operational definition — first non-zero period, a run of non-zero periods, or
log-linear back-extrapolation of the regional death curve — and the choice
belongs next to the seed arithmetic that shares it. This mission commits no
`arrival_date` column; it commits the series at a resolution that supports
any of them.

**Closed 2026-08-21**, next to that arithmetic as intended: log-linear
back-extrapolation of the fitted infection curve to a common threshold, the
threshold calibrated on Scotland's modelled arrival. Both alternatives were
computed for all eleven XLGUs and rejected on the evidence — the comparison is
committed at `data/ignition_estimator_comparison.txt` and the reasoning is in
the docstring of `scripts/build_ignition_schedule.py`.

Lower-tier local authority data, and Northern Ireland.
