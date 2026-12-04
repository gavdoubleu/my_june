# Regional adherence in Great Britain: mask wearing and working from home, 2020-21

How far did working from home differ across the eleven XLGUs of Great Britain
(the nine English regions, Wales, Scotland), and mask wearing across England's
nine regions, between March 2020 and April 2021? The first-wave working-from-home
findings (spring and summer 2020) are the part that feeds
`configs/config_2020_covid/`; see
[docs/prd-regional-furlough-and-homeworking.md](../../docs/prd-regional-furlough-and-homeworking.md).
Sources are catalogued in [sources.csv](sources.csv). Tables and figures are in
[sources/](sources/) and are rebuilt by `scripts/build_regional_adherence_evidence.py`.

## Sources

| Source | Measure | Geography | Period |
| --- | --- | --- | --- |
| ONS Opinions and Lifestyle Survey, subnational dataset (`ons_opn_subnational_2021-04-27`) | worked from home / unable to / did not, among workers | GB, three nations, nine English regions | spring 2020, summer 2020, Jan - Mar 2021 |
| ONS OPN weekly homeworking series (`ons_opn_weekly_homeworking_2020-2022`) | % working from home in the past seven days | GB only | weekly from 28 Apr 2020 |
| ONS Labour Market Survey homeworking tables (`ons_lms_homeworking_2020-04`) | did any work from home in the reference week, among people in employment | UK, four nations, nine English regions | Apr 2020 |
| ONS Annual Population Survey, homeworking article (`ons_aps_homeworking_2020`) | did any work from home (mainly, in the reference week, or occasionally), among workers | UK, four nations, nine English regions | calendar 2020 |
| Imperial-YouGov COVID-19 Behaviour Tracker (`imperial_yougov_tracker`) | avoided working outside home; mask wearing outside home, in supermarkets, on public transport | eleven XLGUs (working from home); nine English regions (masks); respondent level | Apr 2020 - Apr 2021, monthly |
| HMRC Coronavirus Job Retention Scheme statistics (`hmrc_cjrs_statistics_regional_releases`) | % of eligible employments on furlough (context for working from home, not adherence) | three nations and nine English regions, by home address | cumulative to Jun 2020; month ends Jul 2020 - Apr 2021 |
| Understanding Society COVID-19 Study, Felstead and Reuschke (`felstead_reuschke_2020`) | worked always/exclusively at home | published figures only (London, Wales, UK) | Apr - Jul 2020 |
| Ability to work from home (`ons_which_jobs_from_home_2020`, `cardiff_wales_homeworking_capacity_2020`) | share of jobs that could be done from home | context only | pre-pandemic job mix |
| ONS OPN user requested data on face coverings (`ons_opn_face_coverings_public_transport_*`) | face covering on public transport, among users | England only | Jun 2020, Dec 2020 |
| ONS OPN COVID-19 module microdata (`ons_opn_covid_module_microdata`) | all OPN items, incl. face coverings | respondent level, Secure Access | microdata not accessed; public variable catalogue read |

ONS published no regional face-covering estimates, so YouGov is the only
regional mask source here. The England-wide ONS figures serve as a check on its
level. For working from home, the OPN subnational table is the headline measure.
LMS, APS, YouGov and Understanding Society corroborate the regional pattern;
none of them sets a level.

## Method

- **Baseline.** Regional differences in working from home are taken against
  **Great Britain**, the world's whole extent, which every source publishes as
  a row of its own (HMRC's GB is summed from the three nations). England is
  kept as a reference row.
- **ONS OPN**: Table 3 "All workers" column, as published, with ONS's 95%
  intervals. "Worked from home if able" is worked from home / (worked from
  home + did not). It is computed from the rounded published percentages, and
  its intervals are not propagated.
- **ONS LMS**: Table 2 as published. No intervals are given: the whole sample
  is 4,118, so a region has roughly 150-500 respondents.
- **YouGov**: respondents in the eleven XLGUs, pooled by calendar month, or by
  ONS period. The tables give the share answering "Always" (and, separately,
  "Always" or "Frequently"), weighted by the supplied national weight. 95%
  intervals come from a Kish effective sample size; the survey design is
  otherwise ignored. The working-from-home item is restricted to full- and
  part-time employed respondents.
- **HMRC**: take-up = employments on furlough / eligible employments.

## Findings: mask wearing

*To be filled in from `sources/yougov_mask_by_region_monthly.csv` and the
`yougov_i12_health_{1,22,25}_by_region.png` figures. England's nine regions
only.*

### Outside the home

<!-- TODO -->

### Supermarkets

<!-- TODO -->

### Public transport

<!-- TODO: the YouGov item is asked of all respondents, not only travellers -
read regional differences as partly public transport use, not adherence. -->

### Check against ONS England-wide figures

<!-- TODO -->

## Findings: working from home

The source tables are:

- `sources/working_from_home_by_xlgu_first_wave.csv`: one row per XLGU and
  phase, all inputs side by side.
- `sources/ons_opn_working_from_home_by_xlgu.csv`
- `sources/ons_opn_working_from_home_great_britain_weekly.csv`
- `sources/ons_lms_homeworking_by_xlgu_2020-04.csv`
- `sources/yougov_working_from_home_by_xlgu_monthly.csv`
- `sources/yougov_working_from_home_by_ons_period.csv`
- `sources/hmrc_furlough_take_up_by_xlgu.csv`
- `sources/yougov_i12_health_9_by_region.png`

**Summary.**

- **London is the one clear outlier.** It is 1.3-1.4 times GB's
  working-from-home share in every ONS period, and highest in every source.
- **The North East is lowest in the first wave**, at 0.7-0.8 times GB in OPN.
  APS 2020 agrees (lowest of all twelve UK regions); LMS alone disagrees (see
  below).
- **Wales and Scotland sit below GB but inside the English spread.** In spring
  2020 Wales is 36% and Scotland 39%, against GB's 44%; both are about 0.8-0.9
  times GB. They are lower even among workers who could work from home
  (57% each, against 63%), although both had stricter rules for longer than
  England.
- **Change over time is larger than the regional spread** and moves all XLGUs
  together. YouGov GB "always": 62% Apr 2020, 27% Sep 2020, 52% Jan 2021.
- **Furloughed workers are in ONS's base**, counted as not working from home.
  The share of workers away from their workplace is therefore W + F, not
  F + (1 − F)·W; the two differ by 9-18 points (see "Furlough and the ONS base"
  below).

### ONS: worked from home, by XLGU and period

Share of workers who worked from home in the past seven days because of the
pandemic, with ONS's 95% interval, Table 3 "All workers". The bracketed figure
after each interval is the share as a percentage of GB's.

| XLGU | 20 Mar - 31 May 2020 | 4 Jun - 2 Aug 2020 | 7 Jan - 28 Mar 2021 |
| --- | --- | --- | --- |
| Great Britain | 44 (42-45) | 38 (37-40) | 44 (43-45) |
| England | 44 (43-46) | 39 (37-40) | 45 (44-46) |
| London | 61 (56-66) [139] | 50 (45-55) [132] | 63 (61-65) |
| South East | 48 (44-52) [109] | 43 (38-47) [113] | 46 (44-48) |
| Yorkshire and The Humber | 43 (38-48) [98] | 36 (30-42) [95] | 41 (38-43) |
| North West | 40 (36-45) [91] | 36 (32-41) [95] | 38 (36-41) |
| South West | 40 (35-45) [91] | 33 (28-38) [87] | 38 (36-40) |
| East of England | 39 (34-45) [89] | 35 (30-40) [92] | 45 (43-47) |
| West Midlands | 39 (34-45) [89] | 32 (26-38) [84] | 39 (37-41) |
| Scotland | 39 (34-44) [89] | 36 (31-41) [95] | 40 (36-43) |
| East Midlands | 37 (30-43) [84] | 37 (31-43) [97] | 38 (36-41) |
| Wales | 36 (31-42) [82] | 36 (29-42) [95] | 38 (32-43) |
| North East | 32 (25-40) [73] | 31 (24-38) [82] | 36 (33-40) |

**London.** London exceeds GB by 17 points in spring 2020, 12 in summer 2020
and 19 in early 2021.

**Spring 2020.** Apart from London, only the North East's interval excludes
GB's. Wales's upper bound (42) and Scotland's (44) touch GB's lower bound (42)
without clearly separating from it.

**Spring to summer.** The fall was largest in London (-11) and in England as a
whole (-5). It was smaller in Scotland (-3) and absent in Wales (0). This is
consistent with the later easing in both nations: Scotland's working-from-home
default held until 10 Jul, and Wales's stay-local rule until 6 Jul (see
`docs/covid_uk_policy_timeline.txt`). Every interval overlaps, though, so the
difference is suggestive, not established.

**Sample sizes.** OPN respondents of all ages per XLGU in spring 2020 range
from 800 (North East) to 1,980 (South East): Wales 1,240, Scotland 1,470. The
working-age worker base is roughly half that.

### Ability versus adherence

"Not able to work from home" is 19-20% in London against 28-39% elsewhere,
stable across all three periods. Wales has the highest share in spring 2020
(36%). Regional differences in the headline share are therefore partly job mix.

Restricting to workers who could have worked from home:

| XLGU | spring 2020 | summer 2020 | early 2021 |
| --- | --- | --- | --- |
| Great Britain | 63 | 55 | 63 |
| England | 64 | 56 | 63 |
| London | 75 | 63 | 77 |
| South East | 67 | 61 | 65 |
| North West | 63 | 53 | 56 |
| Yorkshire and The Humber | 62 | 54 | 59 |
| East Midlands | 59 | 57 | 57 |
| South West | 59 | 54 | 58 |
| East of England | 58 | 52 | 64 |
| West Midlands | 58 | 47 | 58 |
| Scotland | 57 | 53 | 62 |
| Wales | 57 | 52 | 56 |
| North East | 49 | 46 | 56 |

- Conditioning on ability narrows London's lead over GB (12-19 points
  headline, 8-14 conditional) but does not remove it. The North East's
  shortfall also persists (7-12 headline, 7-14 conditional).
- Wales and Scotland are 6 points below GB in spring 2020 on this measure,
  against 8 and 5 points headline. Their gap is therefore not job mix as
  OPN's respondents assess it.
  - Two pre-pandemic estimates of capacity both put Wales lowest in the UK, at
    a little under two-fifths of jobs: the ONS O*NET-based estimate
    (`ons_which_jobs_from_home_2020`) and Cardiff University's
    (`cardiff_wales_homeworking_capacity_2020`). That would show up in the
    "not able" share, which is high in Wales.
- The residual is not cleanly "compliance". "Able" is self-assessed, and
  sector mix within the able group (office versus hybrid roles) still differs
  between XLGUs.

### Furlough and the ONS base

The question was whether OPN's "workers" include furloughed employees, who
could only have answered "not able" or "did not". It decides which of the
PRD's two homeworking formulas applies.

**Answer: they are included.** Settled 2026-10-27 from two primary sources,
read together:

1. **There is only one homeworking item.** The SN 8635 Complete Variable
   Catalogue (`ons_opn_covid_module_microdata`) lists, for every 2020 OPN wave
   from A (20 Mar) to T (2 Aug), exactly one working-from-home question: "In
   the past seven days, have you worked from home because of the Coronavirus
   (COVID-19) outbreak?", answers Yes / Not able to work from home / No (`COV_34`,
   `COV_B69`, `COV_C83`, `COV_D77`, `COV_E77`, then `COV_WrkHom`). Subnational
   Table 3 is therefore this item.
2. **ONS's own decomposition of that item puts furlough in the base.** The
   30 Apr 2020 bulletin (`ons_opn_social_impacts_2020-04-30`, wave F,
   24-27 Apr) splits adults "in employment" into 44.6% who worked from home,
   25.7% who only travelled to work, and 29.7% who did neither. The three sum
   to 100, and ONS attributes the "neither" group to people on leave, sick,
   "furloughed or off-shift". Its definition of "in employment" is Table 3
   note 7's definition of "working", word for word.

Supporting:

- The variable catalogue separates `Wrking` ("Whether had paid job in reference
  week") from `WrkRef` ("Whether did any work in paid job"). Note 7 defines
  working by the first, so a furloughed employee, who has a paid job but did no
  work, is working for this item.
- The 29.7% "neither" share is close to HMRC's ever-furloughed share (29.7% GB
  by 30 Jun), which a base without the furloughed could not produce.
- The 19 Jun 2020 bulletin (`ons_opn_social_impacts_2020-06-19`) also lists
  "being furloughed" among reasons the employed neither worked from home nor
  travelled to work.
- The LMS, from the same ONS division, defines "in employment" in the LFS way,
  including people temporarily absent from a job.

**Not found, and not needed:** a questionnaire or routing script. SN 8635
deposits variable lists and labels only (its catalogue page renders only with
JavaScript; the files are under `https://doc.ukdataservice.ac.uk/doc/8635/mrdoc/`).

**Consequence.** Let F be HMRC's ever-furloughed share to 30 Jun and W the OPN
share. The share of workers away from their workplace is W + F. The rejected
reading, F + (1 − F)·W, is kept in
`working_from_home_by_xlgu_first_wave.csv` for comparison:

| | spring, in base | spring, excluded | gap | summer gap |
| --- | --- | --- | --- | --- |
| Great Britain | 74 | 61 | 13 | 11 |
| London | 91 | 73 | 18 | 15 |
| Wales | 65 | 55 | 10 | 10 |
| Scotland | 69 | 57 | 12 | 11 |
| North East | 62 | 52 | 10 | 9 |

- The gap is 9-18 points, larger than every difference between XLGUs other
  than London's. It scales with W, so the confirmed reading gives London a
  17-point lead over GB in spring, not 12.
- Relative ordering does not depend on the reading, because F is nearly flat
  across XLGUs (29-32%).
- PRD Gate 1 is closed: the "in base" formula applies.

### Within the window: the GB weekly series

OPN weekly share working from home, GB (`ons_opn_working_from_home_great_britain_weekly.csv`;
one date per survey wave as ONS's chart gives it):

| Wave | 28 Apr | 5 May | 15 May | 22 May | 29 May | 5 Jun | 12 Jun | 19 Jun | 26 Jun | 3 Jul | 10 Jul | 17 Jul | 24 Jul | 31 Jul |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| % | 44 | 42 | 41 | 39 | 41 | 40 | 49 | 41 | 37 | 39 | 36 | 35 | 33 | 32 |

- **Spring is flat.** From 28 Apr to 5 Jun it stays between 39% and 44%,
  matching the pooled spring figure of 44%. England's 13 May "Stay Alert" move
  shows at most a 2-3 point dip. A single spring value is a fair summary.
  - The series starts on 28 Apr, so it says nothing about the ramp from 16 Mar
    advice to 23 Mar lockdown.
- **Summer is not flat.** It falls steadily from about 40% in early June to 32%
  at the end of July (excluding the 12 Jun outlier at 49%). The pooled summer
  figure of 38% is roughly the midpoint: it overstates late July by about 6
  points and understates early June by about 2.
- No source in this catalogue resolves this within-summer decline by XLGU.
  YouGov's Jun to Jul monthly drop for GB (50% to 38% "always") has the same
  direction.
  - YouGov's Jul/Jun ratio by XLGU runs from 0.50 (Wales) and 0.58 (North East)
    to 0.83 (London, South East) and 0.87 (East of England), against 0.75 for
    GB. Samples are 87-340 per XLGU-month, and the item counts furlough, which
    fell over the same weeks. That rules it out as a source of levels, as
    decided.
- Over the ONS summer period (waves 5 Jun - 31 Jul) the weekly series averages
  41.9% in June (39.5% without 12 Jun) and 35.3% in July. The mean of all nine
  waves is 38.2%, matching the pooled 38%.
- **Decision (2026-10-27): no split.** The summer phase keeps one pooled rate per
  XLGU. It overstates late July by about 6 points of GB's 38 and understates
  early June by about 2. This is accepted because:
  - no source gives the decline by XLGU, so a split would apply GB's ratio
    (June ×1.10, July ×0.92) to every XLGU as an assumption;
  - a split adds 11 Policies on top of a count already over the 32 cap;
  - without the persistent-cohort draw (out of scope in the PRD), a 1 Jul
    boundary also redraws who is at home in the middle of the summer.
  Revisit once the cap is raised and the persistent cohort lands; the uniform
  GB ratio above is the fallback.
- The chart labels this series "adults who report working from home". Its
  levels match OPN's worker-based figures, so it is read as the same item and
  base. That reading is not confirmed by ONS.

### LMS, April 2020: a second ONS instrument

Did any work from home in the reference week, % of people in employment
(`ons_lms_homeworking_by_xlgu_2020-04.csv`):

| XLGU | LMS Apr 2020 | OPN spring 2020 |
| --- | --- | --- |
| United Kingdom / GB | 46.6 | 44 |
| London | 57.2 | 61 |
| South East | 49.4 | 48 |
| North West | 49.4 | 40 |
| North East | 49.1 | 32 |
| East of England | 47.3 | 39 |
| East Midlands | 45.1 | 37 |
| South West | 45.1 | 40 |
| Scotland | 44.0 | 39 |
| Wales | 40.7 | 36 |
| Yorkshire and The Humber | 37.6 | 43 |
| West Midlands | 35.3 | 39 |

- **London is highest in LMS too.** Wales and Scotland are below the UK figure
  in both instruments.
- **The North East disagrees sharply**: average in LMS (49%), lowest in OPN
  (32%). Across the eleven XLGUs the two instruments correlate at 0.54, or
  0.69 without the North East.
  - LMS is experimental, publishes no intervals and has about 150 North East
    respondents. OPN's North East has the widest OPN interval (25-40).
  - The OPN figure is supported by YouGov's summer 2020 North East (36% against
    GB 43%), though not by its spring figure (56% against 59%).
- **The two questions differ.** LMS counts "any" work from home in the week.
  OPN counts working from home "because of the pandemic". In LMS, 86% of UK
  homeworkers gave COVID-19 as the main reason, ranging from 77% (East
  Midlands) to 92% (London).
- LMS is corroboration only, as decided.

### APS 2020: a third ONS instrument, and the North East

The Annual Population Survey for calendar 2020 (`ons_aps_homeworking_2020`,
`ons_aps_homeworking_by_xlgu_2020.csv`) gives the share of workers who did any
work from home. It is the largest of the three ONS samples, but it covers the
whole year, including Jan - Mar before lockdown, and counts homeworking for any
reason:

| XLGU | APS any, 2020 | APS, industry-standardised | APS in reference week | OPN spring 2020 | LMS Apr 2020 |
| --- | --- | --- | --- | --- | --- |
| London | 43.1 | 40.5 | 23.7 | 61 | 57.2 |
| South East | 42.2 | 41.6 | 20.9 | 48 | 49.4 |
| East of England | 38.5 | 38.5 | 18.9 | 39 | 47.3 |
| South West | 37.9 | 38.3 | 18.6 | 40 | 45.1 |
| East Midlands | 35.5 | 36.8 | 18.4 | 37 | 45.1 |
| Yorkshire and The Humber | 35.2 | 35.9 | 15.2 | 43 | 37.6 |
| West Midlands | 33.0 | 33.7 | 16.3 | 39 | 35.3 |
| Wales | 31.8 | 32.2 | 14.7 | 36 | 40.7 |
| North West | 30.8 | 31.2 | 15.6 | 40 | 49.4 |
| Scotland | 27.4 | 27.7 | 11.3 | 39 | 44.0 |
| North East | 26.5 | 27.0 | 12.5 | 32 | 49.1 |

- **The North East is lowest of all twelve UK regions in APS**, below Northern
  Ireland (26.2%), and stays lowest after standardising for industry mix.
- Across the eleven XLGUs APS correlates 0.76 with OPN spring 2020 (0.70
  without the North East) but only 0.38 with LMS. LMS is the outlier, and its
  North East figure (about 150 respondents) most of all.
- Scotland is also low in APS (second lowest), as it is relative to GB in OPN.
- **Decision (2026-10-27): the North East uses OPN as published**, 32 in
  spring and 31 in summer. It stays the PRD's lower anchor for the ranking
  test. LMS's 49% is recorded, not used.

### Understanding Society (published figures only)

Felstead and Reuschke (`felstead_reuschke_2020`) report the share of UK
workers working exclusively at home:

- UK: 5.7% in Jan/Feb 2020, 43.1% in April 2020, around 26% "always" in July
  2020.
- London: over 50% by June 2020.
- Wales: 32% in June 2020.

The rise was concentrated among the highest paid and those living in London
and the South East. Wales's 32% in June is about 0.65 times London's
"over 50%", which is close to OPN's Wales/London summer ratio (36/50 = 0.72).
No Scotland figure is published.

### Agreement between ONS and YouGov

YouGov pooled over the ONS periods (`yougov_working_from_home_by_ons_period.csv`;
YouGov's spring starts on 1 Apr, not 20 Mar):

| | spring 2020 | summer 2020 | early 2021 |
| --- | --- | --- | --- |
| ONS GB, worked from home | 44 | 38 | 44 |
| YouGov GB, "always" | 59 | 43 | 49 |
| ONS London − GB | +17 | +12 | +19 |
| YouGov London − GB | +10 | +9 | +6 |
| ONS Wales / Scotland − GB | −8 / −5 | −2 / −2 | −6 / −4 |
| YouGov Wales / Scotland − GB | +3 / −1 | +2 / +2 | −6 / 0 |
| correlation across the eleven XLGUs (Pearson, "always") | 0.77 | 0.77 | 0.62 |
| smallest / largest YouGov XLGU sample | 186 / 710 | 155 / 575 | 121 / 435 |

**Ranking.** Both sources rank London first in every period. Across the
eleven XLGUs they agree well in 2020 and less well in early 2021.

**Wales and Scotland.**

- YouGov does not reproduce OPN's Wales and Scotland shortfall. Wales is at or
  above GB in both 2020 periods (n = 258 and 160).
- Furlough is the likely reason. YouGov's item counts furloughed employees as
  "always" avoiding work outside the home. Wales and Scotland had furlough
  take-up equal to or above GB's from July 2020 (Wales 17.7%, Scotland 17.6%,
  GB 17.2% at 31 Jul; Wales 9.7% against GB 7.8% at 31 Oct). That would lift
  their YouGov share relative to OPN's.
- This is consistent with the "furlough in base" reading of OPN, but it does
  not prove it.

**Levels.**

- YouGov is 15 points higher than OPN in spring 2020 and 5 higher later.
- The two questions differ: YouGov asks whether the respondent "avoided
  working outside your home", and OPN whether they "worked from home because
  of the coronavirus".
- Furloughed employees can answer "always" to the YouGov item without working
  at all, which plausibly inflates spring 2020. Furlough began on 1 Mar 2020
  and peaked at 8.9 million employments on 8 May 2020, falling to 2.4 million
  by 31 Oct 2020 (`hmt_cjrs_announcement_2020-03-20`,
  `hmrc_cjrs_statistics_2021-12-16`).
- YouGov has no "not able" option, so its share, like ONS's headline, mixes
  ability and adherence.

**Which to use.** For relative factors between XLGUs, ONS is the better
source: larger samples, published intervals, and the ability split. YouGov's
value is the monthly shape, including autumn 2020, where ONS has no regional
estimate.

### YouGov: autumn 2020 and local restrictions (England)

Share of employed respondents in England who "always" avoided working outside
the home: 62% Apr 2020 → 28% Sep → 30% Oct → 32% Nov → 43% Dec → 52% Jan 2021
→ 41% Apr 2021.

**National measures barely moved it.** The 22 Sep 2020 return to work-from-home
advice and the 5 Nov second lockdown made little difference: the series went
from 30% in 1 Aug - 21 Sep to 33% in the November lockdown. The rise came in
December-January, with Tier 4 and the third lockdown.

**No regional signal from local restrictions.** The North West, North East and
Yorkshire and The Humber had the strictest local measures and Tier 3 in
Sep-Oct 2020, yet are not consistently above England:

| Window | North West | North East | Yorkshire and The Humber | England |
| --- | --- | --- | --- | --- |
| 1 Aug - 21 Sep | 26% | 20% | 31% | 30% |
| 22 Sep - 13 Oct | 33% | 30% | 23% | 30% |
| 14 Oct - 4 Nov | 26% | 25% | 34% | 30% |

Samples are 37-150 per region in each window, with intervals of ±8-15 points.
Tiers were also set for areas smaller than a region, so data at region level
could not detect a local effect of plausible size.

**London stays highest through autumn**, at 39-42% against England's 30%. Its
lead disappears only in November (33% against 33%, n = 74).

### Furlough by XLGU

From `sources/hmrc_furlough_take_up_by_xlgu.csv`: % of eligible employments
on furlough (HMRC administrative data, not a survey). The GB row is summed from
the three nations.

| XLGU | ever by 30 Jun 2020 | 31 Jul 2020 | 31 Oct 2020 | 31 Jan 2021 | 31 Mar 2021 |
| --- | --- | --- | --- | --- | --- |
| Great Britain | 29.7 | 17.2 | 7.8 | 15.4 | 14.2 |
| England | 29.7 | 17.2 | 7.7 | 15.5 | 14.3 |
| London | 29.8 | 20.4 | 10.4 | 18.0 | 16.9 |
| West Midlands | 31.8 | 17.8 | 7.7 | 14.9 | 13.5 |
| South West | 30.6 | 16.8 | 6.6 | 15.9 | 14.6 |
| Scotland | 29.8 | 17.6 | 8.2 | 15.4 | 14.1 |
| Wales | 28.8 | 17.7 | 9.7 | 14.1 | 13.0 |
| South East | 28.6 | 16.8 | 7.3 | 15.7 | 14.3 |
| North West | 29.7 | 16.7 | 7.8 | 15.0 | 14.0 |
| East of England | 28.7 | 16.3 | 7.2 | 15.1 | 13.8 |
| East Midlands | 29.7 | 15.8 | 6.7 | 14.0 | 12.9 |
| Yorkshire and The Humber | 29.6 | 15.7 | 6.8 | 14.1 | 13.3 |
| North East | 29.6 | 15.4 | 6.5 | 14.0 | 13.2 |

**Spring 2020.**

- Furlough reached 29-32% of employments in every XLGU, and London was no
  higher than GB.
- It therefore cannot explain London's working-from-home excess in the ONS
  spring period, or the Wales and Scotland shortfall.

**From July 2020.**

- London is consistently highest, 2.6-3.2 points above GB (1.2-1.35 times).
  Wales is second in autumn 2020 (9.7% at 31 Oct, against GB's 7.8%).
- The North East, East Midlands and Yorkshire and The Humber are lowest.
- The full spread across XLGUs (about 5 points) is small next to London's
  12-19 point working-from-home gap in ONS.
- In YouGov, extra furlough would add to an XLGU's "avoided working outside
  home" share (see Wales and Scotland above).

**National shape.**

- 17% of employments were furloughed at the end of July, 8% at the end of
  October, and 15-16% again in January - February 2021.
- This tracks the YouGov series' fall and rise. YouGov's "avoided working
  outside home" therefore partly measures furlough, more so in spring 2020
  and early 2021.

**Data notes.**

- Region is the employee's home address, not their workplace, so London
  commuters living in the South East and East of England are counted there.
- Eligible-employment denominators are revised between releases. Each month
  end is taken from the release that gives it as final. The 30 Apr 2021 figure
  is provisional.

## Caveats

- **Self-report.** All sources are self-reported, and online panels likely
  overstate adherence.
- **Weights.** YouGov weights are national, not designed for regional
  estimates.
- **Small samples.** Some XLGU-months are small, particularly the North East,
  Wales and the single November 2020 wave. Check `n` and `effective_n` before
  reading a single month's difference.
- **Mask rules changed within the window** in England: public transport from
  15 June 2020, shops from 24 July 2020. Before then the mask series measures
  voluntary uptake, not compliance.
- **Policy differed between nations throughout**, and between English areas
  from autumn 2020 (local restrictions, then tiers). See
  `docs/covid_uk_policy_timeline.txt`.

## Not covered

- Mask wearing in Wales and Scotland (YouGov has the respondents; out of
  scope here).
- Working from home by XLGU within the summer 2020 period. OPN pools it, and
  only GB is weekly. Accepted: the summer phase is not split (see "Within the
  window").
- The OPN questionnaire routing script itself. SN 8635 does not deposit it;
  the furlough base was settled without it (see "Furlough and the ONS base").
- Other regional OPN tables in the same ONS workbook (avoiding physical
  contact, leaving home to meet people) and other YouGov distancing items.
- ONS Secure Access microdata (`ons_opn_covid_module_microdata`) and
  Understanding Society microdata (End User Licence).
