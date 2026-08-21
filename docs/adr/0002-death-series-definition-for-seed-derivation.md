# 2. Derive seeds from the final-vintage, residence-based, underlying-cause death series

Date: 2026-08-21

## Status

Accepted. Amended 2026-08-21 after extraction — see *Amendment* below. The
cause-basis decision was reversed; the region-basis decision was confirmed for
a different reason than the one originally given.

## Context

[The February 2020 seeding PRD](../prd-february-2020-seeding-schedule.md)
sizes each [Ignition](../../CONTEXT.md) from the deaths that followed it, so
every seed count in `infection_seeds.yaml` inherits whatever death series is
chosen. "COVID deaths in March 2020" is not one quantity, and the choices are
not small relative to the regional signal being chased:

- **Date basis.** Contemporaneous reported deaths (1,789 UK hospital deaths by
  31 March) against retrospective deaths by date of occurrence — roughly a
  factor of two apart, and only the latter has a date the 16-day
  infection-to-death lag can be subtracted from.
- **Cause basis.** For England and Wales in March 2020,
  `docs/covid_uk_case_numbers_timeline.txt` records **3,912** deaths
  *involving* COVID-19 against **3,372** with COVID-19 as the *underlying
  cause* — a 14% band.
- **Region basis.** Region of usual residence against region of place of
  occurrence. These diverge wherever patients crossed a boundary for
  treatment, which in March 2020 meant flow into London.
- **Revision vintage.** The 2020-vintage monthly bulletins were snapshots
  taken while registrations were still arriving; later consolidated releases
  revise them upward.

Great Britain also has no single producer: England and Wales come from ONS,
Scotland from National Records of Scotland, whose 2020 series is by
registration rather than occurrence.

## Decision

**By date of occurrence, underlying cause primary, region of usual residence
primary, final consolidated vintage.**

Both cause bases and both region bases are extracted and committed where
published, so the width of each band stays measurable; the primaries above are
what the PRD derives from.

Scotland is committed on the NRS registration-date definition, labelled as
such per row, and is not adjusted onto the occurrence basis.

## Consequences

Underlying cause matches what the engine actually emits: JUNE2 kills only
people the infection killed, drawn from an IFR, with no representation of
dying of something else while infected. The involving-cause column is carried
because the outcome rates the IFR comes from were plausibly estimated against
involving-style ascertainment, and a reader needs to see both to judge that.

Residence matches the world: a simulated person's XLGU is where they live, and
cross-boundary hospital transfer is not represented at all. Validating against
an occurrence-based cut would inflate London and deflate the South East and
East of England purely from a mechanism the engine lacks.

The final vintage means **the committed March figure will not equal the 3,912
and 3,372 that `docs/covid_uk_case_numbers_timeline.txt` quotes.** That
document is 2020-vintage and now superseded on this point. The reconciliation
is recorded in the sources file so the discrepancy reads as documented rather
than as an error.

Scotland's row is knowingly on a different definition from the other ten
XLGUs. Scottish registration is required within 8 days, so the bias is a few
days' shift on a doubling curve — real, one-directional, and preferred to
manufacturing an adjustment, because the PRD distinguishes derived numbers
from tuned ones and an adjusted figure would be a tuned number wearing a
derived one's clothes.

If a later mission concludes a different cause or region basis is right, the
derived table already carries the alternative column and only the seed
arithmetic is rerun; changing the *vintage* or the *date basis* means
re-extracting from source.

## Amendment, 2026-08-21

Extraction established what ONS actually publishes, and two of the decisions
above were made against an assumed menu rather than a real one.

**Region basis: confirmed, but the alternative does not exist.** ONS's
`Place of death` is a *setting* — Hospital, Care home, Home, Hospice, Other
communal establishment, Elsewhere — not a region. Every regional cut ONS
publishes is area of **usual residence**. There is no region-of-occurrence
column to carry alongside, so the "both bases" instruction is satisfied
vacuously.

The setting dimension is kept in its place, and is worth more than the column
it replaces: `Death registrations and occurrences by local authority and health
board` gives deaths by local authority × week × place of death, which maps onto
the engine's `dead_home` / `dead_hospital` split and gives the PRD a validation
axis it did not previously have.

**Cause basis: reversed. Involving is now primary at XLGU level.** The regional
tables carry a single COVID category, footnoted as "underlying cause **or**
mentioned on the death certificate as a contributory factor" — that is the
involving definition. Underlying cause is published only England-and-Wales-wide.
Since every seed count is computed per XLGU, underlying cause is not available
at the level that matters, and the original decision was unimplementable.

The national pair remains measurable and is recorded rather than applied: for
March 2020, **4,486** deaths due to COVID-19 against **4,763** involving, a
ratio of ~0.94. That ratio is documented in the sources file as a correction the
PRD may apply if it chooses.

It is deliberately *not* used to synthesise a regional underlying-cause column.
The ratio tracks care-home share and age structure, which are precisely the
things that vary most between XLGUs — London against the South West differs
nearly two-fold on 70+ share alone. A flat national ratio applied per region
would manufacture regional variation that is known to be wrong, in the same
direction as the flat-attack-rate bias the PRD already carries.

**Vintage: confirmed, and larger than assumed.** The 2020-vintage March figures
in `docs/covid_uk_case_numbers_timeline.txt` were registered only to 4 April
2020. Later vintages of the same by-occurrence series revise March upward by
22% on the involving basis (3,912 → 4,763, registered to 15 August 2020) and by
33% on the underlying basis (3,372 → 4,486, registered to 4 July 2020). That
document now carries a correction recording this.

The three usable releases, all by date of occurrence:

| Series | Level | Cause | Vintage |
| --- | --- | --- | --- |
| Local area and deprivation, Table 1 | 9 English regions + Wales, monthly, by sex | involving | reg. to 15 Aug 2020 |
| June 2020 bulletin, Table 4 | England and Wales, daily | due to | reg. to 4 Jul 2020 |
| LA and health board, occurrences | Local authority, weekly, by place of death | involving | reg. to 19 Jun 2021 |

No single release carries region, day and cause basis together. The regional
split comes from the first, the curve shape from the second, and the
home/hospital split and the finest geography from the third.

## Second amendment, 2026-08-21

The three-release merge above is superseded. It was built on a claim about what
is published — "no single release carries region, day and cause basis together"
— and that claim is false.

**A single daily regional series exists.** The UKHSA archive of the retired
coronavirus dashboard republishes the ONS and NRS death-certificate series as
`newDailyNsoDeathsByDeathDate`, for the nine English regions and for each
nation separately. That is date of occurrence, involving cause, area of usual
residence, daily, for all eleven XLGUs at once — every primary in the Decision
above, in one series, at the resolution the PRD's 16-day lag needs. It is
`deaths_by_xlgu.csv`'s primary `source_id`, and the three releases in the table
above are demoted to corroboration and to the dimensions it lacks: place of
death, sex, and the August 2020 vintage the revision is measured against.

It reconciles. March 2020 by region agrees with the local-area-and-deprivation
figures to within 0 to 1.6%, in the expected direction for a later vintage. The
build fails if that gap exceeds 5%.

**Scotland: the concession was unnecessary.** The Decision commits Scotland on
the NRS registration definition, "labelled as such per row", on the grounds that
NRS's 2020 series is by registration rather than occurrence. NRS Table 11 of
*Deaths registered weekly in Scotland 2020 to 2024* gives Scotland **daily by
date of occurrence**, from 12 March 2020. Its March 2020 total, 297, matches the
UKHSA nation figure exactly.

So Scotland goes into the primary series on the same date basis as the other ten
XLGUs, and the "knowingly on a different definition" consequence is withdrawn.
Registration-basis Scottish rows survive only where NRS publishes no occurrence
cut — location of death (Table 4) and age and sex (Table 9) — and those rows
carry `date_basis = registration` as the Decision requires.

**Cause basis: unchanged.** Involving remains primary at XLGU level for the
reason the first amendment gives. The one addition is `nomis_nm161_2020`, which
does carry underlying cause by region — annual, by registration, whole-year
2020. It is committed and labelled, and it is not a substitute for a first-wave
underlying-cause regional series, which still does not exist.

**Vintage: unchanged, and larger again.** The daily series is the 2023 archive
freeze, later than any vintage in the table above.

What would have to change to reopen this: the date basis and the region basis
are now settled by what is published rather than by preference, and only a
different *cause* basis remains a live choice. That one is still a matter of
rerunning the seed arithmetic, not re-extracting.
