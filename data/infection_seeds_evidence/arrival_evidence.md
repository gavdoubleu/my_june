# Arrival evidence by XLGU

Arrival dates are *derived from the death series* — first sustained deaths minus
the infection-to-death lag — and the estimator is the PRD's to choose. This
document does not choose one and commits no `arrival_date` column. It exists to
corroborate whatever the PRD derives, and to say plainly which XLGUs have no
independent evidence at all.

The source list was fixed before searching, per the mission, and is now
exhausted:

1. first regional case dates, UKHSA archive of the retired dashboard;
2. the published phylogenetic reconstruction of importation lineages into the UK;
3. the Scottish Government's modelling of the Scottish epidemic;
4. a Welsh equivalent, if one exists.

## What the committed series say

Descriptive statistics of `deaths_by_xlgu.csv` and `cases_by_xlgu.csv`, not
estimates. The third column is one arbitrary "sustained" rule (seven-day death
total first reaching seven) shown so the ordering is visible; it is illustrative
and is **not** a recommendation of that estimator.

| XLGU | first death by occurrence | 7-day death total ≥ 7 | March 2020 deaths | first case by specimen date |
| --- | --- | --- | ---: | --- |
| London | 4 Mar | 12 Mar | 1,667 | 31 Jan |
| North West | 8 Mar | 14 Mar | 480 | 2 Feb |
| West Midlands | 8 Mar | 14 Mar | 681 | 2 Feb |
| South East | **30 Jan** | 15 Mar | 596 | 3 Feb |
| East of England | **2 Feb** | 16 Mar | 403 | 31 Jan |
| East Midlands | 11 Mar | 17 Mar | 245 | 5 Feb |
| South West | 11 Mar | 17 Mar | 194 | 3 Feb |
| Scotland | 12 Mar | 18 Mar | 297 | — |
| North East | 15 Mar | 21 Mar | 132 | 12 Feb |
| Wales | 15 Mar | 21 Mar | 174 | — |
| Yorkshire and The Humber | 15 Mar | 21 Mar | 203 | 30 Jan |

The two February deaths, and the 30 January one, are corroborated across two
independent releases. The weekly local-authority occurrences release puts one
death in each of ONS weeks 5, 6 and 9; the daily series places them on 30 January
(South East, in hospital), 2 February (East of England, at home) and 22 February
(East of England, at home). Same three deaths, two releases, two geographies,
consistent.

Note what the first two columns do *not* agree on. On first death the South East
and East of England lead by five weeks; on first sustained deaths London leads
and both fall to fourth and fifth. Isolated early deaths are imported cases, not
established transmission, and an estimator built on first non-zero death will
put the epidemic's origin in the South East. That is the choice the PRD has to
make, and it changes the regional ordering the model is meant to reproduce.

## Independent evidence

### England regions — first case dates

The retrospective specimen-date series begins **30 January 2020**, not 6 March.
6 March is when regional figures began being *published*; the archive carries
the earlier specimens. All nine regions record a first case between 30 January
and 12 February, before any region records a death.

This is weak corroboration and should be read as such: early testing was
travel-history triggered, so a first case date largely records where a traveller
was swabbed, not where transmission began. Its value is as an upper bound —
no region's arrival can postdate its first case — and every region's bound falls
in early February.

### Phylogenetics — du Plessis et al., *Science* 2021

"Establishment and lineage dynamics of the SARS-CoV-2 epidemic in the UK"
(<https://doi.org/10.1126/science.abf2946>) identifies **1,179 UK transmission
lineages** (95% HPD 1,143–1,286), with lineage TMRCAs clustering in March and
early April 2020, median **21 March** (IQR 14–29 March). Importation intensity
peaked in **mid-March**; attributed sources were approximately 33% Spain, 29%
France, 12% Italy, 26% elsewhere.

Regionally it reports that Greater London and the adjacent counties carried the
highest lineage diversity, attributed to international connectedness, and that
Scottish areas carried markedly lower diversity.

What this does and does not support: it corroborates **many independent
introductions concentrated in March**, and it corroborates **London as the most
heavily seeded region**. It does not give a per-region arrival date, and its
lineage TMRCAs are not arrival dates — a lineage's TMRCA postdates its
importation. Do not read the 21 March median as an arrival estimate for anywhere.

### Scotland — Scottish Government modelling

*Coronavirus (COVID-19): modelling the epidemic, issue no. 10*
(<https://www.gov.scot/publications/coronavirus-covid-19-modelling-epidemic-scotland-issue-no-10/>)
back-calculates from death data that the **first infections in Scotland took
place around 16 February 2020**, and that by Scotland's first confirmed case on
1 March, **890 people (400–1,650) had already been infected**.

This is the strongest single piece of independent evidence in the list, and it
is directly comparable to what the PRD is doing: same method, same data, same
quantity. The committed series puts Scotland's first death on 12 March; 16
February is 25 days earlier, against the PRD's 16-day lag. Whichever estimator
the PRD picks, Scotland is the XLGU where it can be checked against someone
else's answer, and a Scottish arrival date much later than mid-February should
be treated as evidence against the estimator.

### Wales — no equivalent found

The list is exhausted without one. The Welsh Government's Technical Advisory
Cell and Group published modelling and death analyses from 2020 onward, but
nothing back-calculating the arrival of infection in Wales was found. The
constraint on Wales is therefore what the series themselves say — first death by
occurrence 15 March, no February deaths, first confirmed case 28 February in the
Swansea area, imported from Italy — and no independent estimate.

## Which XLGUs cannot be independently evidenced

| XLGU | independent evidence |
| --- | --- |
| Scotland | modelled arrival ~16 Feb, with an infection count |
| London | phylogenetics: highest lineage diversity, heaviest seeding. No date. |
| Wales | none |
| the eight other English regions | first case date only, which is an upper bound and a weak one |

So: one XLGU of eleven has an independent arrival estimate, one has an
independent statement about relative seeding intensity, and nine have nothing
beyond a first-case upper bound. Any per-XLGU arrival date the PRD derives is
carried almost entirely by the death series itself. That is not a reason not to
derive it — the death series is real, dated and regionally located — but the
derivation cannot be cross-checked outside Scotland, and the confidence attached
to the other ten arrival dates should reflect that.
