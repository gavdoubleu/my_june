# Infection outcome rates evidence

Sourced statistics for rebuilding `data/data/infection_outcome_rates_covid19.csv`,
whose current rows sum to as much as 1.33 and go negative in `severe` above
age 80 — see
[docs/negative_severe_outcome_rates.md](../../docs/negative_severe_outcome_rates.md)
for the diagnosis. Raised by
[mission_covid_outcome_rates_evidence.md](../../docs/missions/mission_covid_outcome_rates_evidence.md),
whose Scope section fixes the definitions used here (`hospital` = total IHR
including later ICU/death, `severe` sourced directly as well as calculated,
care home in scope, UK-first, wild-type-preferred). See also
[Outcome rate](../../CONTEXT.md#outcome-rate) in the glossary.

**This is a source catalogue, not a rebuilt table.** No arithmetic has been
done here to reconcile these sources against each other or against the CSV's
5-year age bands. That is `scripts/build_outcome_rates.py`'s job: it reads
`sources/` and writes `data/data/infection_outcome_rates_covid19.csv`, and
`plans/rebuild-covid-outcome-rates.md` carries the argument behind every
choice it makes.

## Layout

| File | What it is |
| --- | --- |
| `sources.csv` | one row per release/study: producer, title, URL, period, geography, age bins, sex split, gp/ch, outcomes covered, extraction status, notes |
| `evidence.md` | narrative: what each source actually says, organised by outcome column, with the caveats that block using it as-is |
| `sources/` | extracted tables, one flat CSV per source table (naming follows [`infection_seeds_evidence/sources/`](../infection_seeds_evidence/README.md)) |

`sources/` holds extracts from thirteen sources:

- `knock_stm_2021` — S9 (IHR and IFR by 5-year age band plus care-home
  residents), S8 (age/care-home scaling factors per pathway), data files S3-S4
  (the model's progression and severity prior inputs).
- `react2_ward_2021` — Table 2a (IFR by four age bands and by sex, excluding
  care homes), Table 2b (by sex × age × ethnicity, including care homes), and
  the symptom status of its 5,544 seropositives, overall and by age.
- `se_england_asymptomatic_2020` — symptom status among seropositives.
- `icnarc_ongoing_report` — national critical care mortality by age and sex.
- `ons_weekly_deaths_place_of_occurrence_2020` — deaths by place of death, age,
  sex and month of occurrence, England and Wales / England / Wales.
- `ons_care_home_weekly_deaths_2020` — weekly resident deaths by place of
  death, resident deaths by age and sex, and the care home population.
- `nrs_scotland_covid_deaths_2020` — weekly Scottish deaths by location of
  death (two death definitions) and by age and sex.
- `nhs_england_covid_deaths_archive_2020` — daily in-hospital deaths by age,
  and weekly by age and sex.
- `uk_carehomes_active_surveillance_2021` — resident infection and mortality
  by age and sex, and mortality by infection status.
- `asymptomatic_meta_analysis_2022` — pooled never-symptomatic fraction and
  the age-spline endpoints (Wang et al.; superseded on both count and quality
  by `sah_pnas_2021`).
- `sah_pnas_2021` — never-symptomatic fraction by age class and by study
  setting, plus the sex and comorbidity covariate effects.
- `buitrago_garcia_living_review_2022` — never-symptomatic fraction split by
  study design, and the asymptomatic/symptomatic secondary attack rate ratio.
- `ons_mid2020_population_estimates` — England population by single year of age
  and sex. A denominator, not an outcome: it supplies the sex shares the 1.5x
  male IFR ratio is normalised on, so that the rebuild stays a pure function of
  this databank rather than partly a readout of whichever world file is to
  hand. Its England total of 56,550,138 is the same 56.55m
  `docs/shielding_criterion_findings.md` measures the shielded 3.949% against.

Plus `ukhsa_dashboard_archive`, extracted only as a nation-level admissions
series — see "Status of the search" for why nothing else in it is usable.

Every other row of `sources.csv` is still citation + URL + hand-noted
statistics.

## Status of the search

**Thirty sources catalogued** across four passes, ten of them now with tables
in `sources/`. The second pass was a deliberate sweep for UK
official-statistics sources — ONS, NHS England, PHE/UKHSA, NRS Scotland,
SAGE/SPI-M-O — plus the England-fitted modelling literature those bodies' data
feeds. The third pass extracted rather than searched. **The fourth pass took
the five official-statistics dataset downloads and the two remaining papers,
and finished the search**: no row of `sources.csv` is now waiting on a
download that exists.

**Routes.** `https://www.ebi.ac.uk/europepmc/webservices/rest/PMC<id>/fullTextXML`
returns the complete text of any **open-access** paper, and is not subject to
the `idp.nature.com` login wall or the reCAPTCHA that `pmc.ncbi.nlm.nih.gov`
now serves to non-browser clients. It unblocked three sources in one pass and
a fourth in the next. Its limit was found this pass: it 404s for closed-access
papers and for medRxiv preprints, where the `resultType=core` search endpoint
still yields the full abstract. `web.archive.org`, the route that recovered
the Knock supplement, is not fetchable from this environment at all.

For ONS, the `/data` JSON endpoint was **decommissioned on 2 February 2026**
and now 404s with a message saying so. `https://api.beta.ons.gov.uk/v1/search`
works and is the way to find a release; the release's own HTML page then
carries the `/file?uri=...` links. Note that ONS bulletins link *chart* data,
not the reference tables — the tables live on the separate dataset landing
page reachable through the bulletin's `/relateddata` page. NRS no longer hosts
the 2020 weekly COVID-19 report PDFs; one consolidated 2020–2024 workbook
replaces them. UKHSA serves the dashboard archive as five per-theme zips
(healthcare 29 MB, deaths 74 MB), not only the 1.4 GB bundle.

**One source now leads the rebuild**: `knock_stm_2021` (Knock et al., *Sci.
Transl. Med.* 2021, open access). It fits one model to England 2020 and
reports, in 5-year age bands, the probability of ICU admission, of death in a
general ward, of death in ICU, of death in stepdown, and of death across all
hospital pathways — with **care home residents carried as a separate risk
group**. Its hospital pathway is fitted to individual-level CHESS records for
17,702 patients admitted 18 March – 31 May 2020, inside the Wave window. It is
closer to a ready-made version of this table than anything else found.

**Its table S9 is now extracted** to `sources/` — IHR and IFR per infection by
5-year age band plus a care-home-resident row. It diagnoses the current CSV's
defect directly: Knock's IHR tops out at **30%** and is flat from age 75
upward, where the malformed file carries `hospital` ≈ 0.70–0.75 for the 90-94
and 95-99 brackets. With `asymptomatic` 0.192 + `mild` 0.461 already summing
to 0.653 in those rows, a `hospital` of 0.70 is what drives `severe` to −0.41.
**The negative `severe` is an inflated `hospital`, not a broken residual.**
See `evidence.md` for the full table and the three caveats that come with it
(80+ is one risk group; probability of ICU admission *decreases* above age 65;
S9 is evaluated at the end of the **second** wave, not the first).

**The second pillar is `react2_ward_2021`** (REACT-2, DHSC-commissioned):
109,076 adults in England, 20 June – 13 July 2020, 6.0% seroprevalence, 3.36
million ever infected, overall IFR 0.90%. Being a seroprevalence measured at
the *end* of the Wave window, it measures cumulative infection *across* it —
the denominator every count-based UK source here is missing. Adults 18+ only.
**Both IFR panels are now extracted**: 0.03% (15–44) / 0.52% (45–64) / 3.13%
(65–74) / 11.64% (75+) excluding care homes, and 1.07% male against 0.71%
female. Its 75+ IFR sits meaningfully *above* Knock's 7.6% at 80+, and
reconciling the two — different bands, different vintages, one observed and
one fitted — is now the open question at the top of the age range.

**The independent ICU series is extracted too.** `icnarc_ongoing_report`'s
30 July 2020 edition carries a national comparator column giving critical care
mortality of 18.9% (16–49), 40.4% (50–69), 59.2% (70+), 35.1% female / 41.7%
male. ICNARC is an audit, not the CHESS surveillance stream `knock_stm_2021`
and `phe_sariwatch_severity_2021` share, so this is genuine corroboration
rather than the same data twice.

**The place-of-death question is now answered, and the answer has age
structure.** All three official place-of-death releases plus the NHS England
hospital numerator are extracted. ONS's Table 10 (deaths by place of death,
age, sex and month of occurrence; 46,736 deaths due to COVID-19 in England and
Wales, March–June 2020) shows the hospital share falling from **84.1% under 65
to 44.8% at 90+** while the care-home share rises from **3.1% to 50.8%**. The
all-age 64/30 figure this databank had been quoting is an average over a
quantity that moves by a factor of two, and it moves across exactly the
brackets where the current CSV goes negative. Dying at a private home stays
flat at 3–4% above 65 throughout, so `home_ifr` in the old brackets is
overwhelmingly a *care home* quantity.

**Two Nation-level results.** Wales has its own Table 10 panel and is
**indistinguishable from England** (64.6% hospital / 29.0% care home against
63.9% / 30.2%). Scotland is not: 45.5% hospital / 48.1% care home. That
divergence was checked against the death-definition trap and survives it — NRS
publishes both a "mentioned on the certificate" and an underlying-cause count,
the two differ by under 3 points inside Scotland, and the England-Scotland gap
is nearly 19.

**The care-home denominator now exists.** The ONS ad-hoc release behind the
care-sector article gives 418,710 care home residents in England by age and
sex (210,603 of them 85+) with the matching non-care-home population — the
denominator every `ch_` count in this databank was missing.

**`uk_carehomes_active_surveillance_2021` is extracted and resolves its own
headline.** The 35.7% is infection-fatality among 607 lab-confirmed residents,
and it splits 42.6% among the confirmed symptomatic against 11.3% among the
confirmed asymptomatic. Its age bands cover all-cause mortality and infection
risk but never COVID case-fatality; within a care home, infection incidence is
flat across age (6.0–7.3%) while mortality is not (14.1% to 26.7%).

**Two negative results close two rows.** `ukhsa_dashboard_archive`: every
age-stratified metric in the archive is an **empty column** — the dashboard
held those breakdowns as a nested payload and the flattening dropped it — so
the admissions-by-age series the row was catalogued for does not exist there.
`asymptomatic_meta_analysis_2022`: the published version is closed access, but
the medRxiv **PDF** path serves the preprint in full (the standing "medRxiv
403s" note applied only to the HTML view). Reading it downgraded the source —
two-thirds hospitalised cohorts, no UK study, per-age values only in a figure.

**Still blocked**: `nature_realtime_ihr_ifr_2024` hit the same
`idp.nature.com` login wall on a second attempt, and it has no PMC id to route
around — but it matters less now that `knock_stm_2021` covers 2020 England
openly. `cqc_care_home_excess_deaths_2020` is still unlocated and now low
priority. `asymptomatic_meta_analysis_2022`'s full spline curve is tabulated
nowhere — it exists only as Fig 2 — and is no longer wanted, since
`sah_pnas_2021` supplies a banded age structure openly.

## Known gaps against the Wave window (2020-02-01 to 2020-07-31)

- **February–April 2020 community symptom status.** Narrowed, not closed.
  `se_england_asymptomatic_2020` logs symptoms from 24 March 2020 and takes
  serology retrospectively over the whole first wave, so its 19%
  never-symptomatic *is* a Wave-window figure — but on 48 seropositives, 85%
  female, in one region. The population-scale surveys still all start in late
  April or later (ONS Infection Survey 26 April; REACT-1 1 May; REACT-2
  20 June), and `menni_naturemed_2020` covers March–April only as symptom
  prevalence among self-selected app users, which is not an asymptomatic
  fraction. Note it is also the same app instrument as
  `se_england_asymptomatic_2020`, so the two are not independent.
- **Nothing splits `severe` from `hospital` above age 75.** S9 closes the
  `hospital` and combined-IFR columns at 5-year resolution, but its 80+ row is
  still one group and it says nothing about the `icu` nesting for care-home
  residents (table S8 gives them the 80+ in-hospital scalings by construction,
  so they carry no independent ICU evidence).
- **The `asymptomatic` column is settled** (2026-08-25) and its value changed.
  It means **never symptomatic**, and it is **0.467 / 0.321 / 0.197** over
  0–18 / 19–59 / 60+, taken whole from `sah_pnas_2021` — about 0.32 once
  weighted by England's age structure, against the 0.19 flat the rebuild plan
  carried in. The at-swab figures (63.1% REACT-1, ~66% ONS) remain a different quantity, and the
  difference is now measured rather than asserted: ONS's own cohort falls from
  66% to 55% when the window widens by one visit either side, and 31.8% of the
  at-swab silent go on to develop symptoms.

  The old 0.19 was the lowest reading available, on the most sensitive symptom
  instrument (any of 14 app symptoms logged over months), quoted as if it were
  the consensus. The same 48 people give **27%** on the three core symptoms, and
  `buitrago_garcia_living_review_2022`'s matching 19% is one design stratum out
  of a review whose screening studies run 20–65% and which declines to pool at
  all. Full argument in `evidence.md`; the decision is in
  [CONTEXT.md](../../CONTEXT.md#asymptomatic).
- **A UK age split existed all along, in a source already catalogued.**
  `react2_ward_2021` was filed for IFR and its symptom panel went unread: 32.2%
  (31.0–33.4) of 5,544 seropositives reported no symptoms across the first wave,
  30.0% at 18–34, 29.1% at 35–64, 48.9% at 65+. Its adult figures are what
  license using `sah_pnas_2021`'s 19–59 class of 32.1% unscaled. Its 65+ rise is
  *not* used — it contradicts every other source and is most likely survivorship
  in a postal survey of community-dwelling adults — and it covers no children.
  So the paediatric class still has no UK counterpart, and
  `react1_elliott_symptoms_2021` is now excluded as one: all six of its
  supplementary files were pulled and none breaks the fraction down by age.
  `knock_stm_2021`'s `p_C` remains the only age-structured symptomatic fraction
  fitted to UK data, it is a model prior, and it runs flat above 20 where both
  meta-analyses keep falling.
- **No UK source publishes ICU outcomes by 5-year age band in extractable
  form.** Both `icnarc_cmp_firstwave_2020` and `isaric_ccpuk_20133_2020` put
  their age-stratified mortality in figures and hazard ratios rather than
  tables. Three coarse bands (from `icnarc_ongoing_report`) is what the
  independent series yields; finer means digitising a figure or falling back
  on `knock_stm_2021`, which is not independent.
- **Nothing bands *rates* finely above 80.** Every source of a rate treats
  80+ as one group, `knock_stm_2021` included — and the 80+ brackets are
  exactly where the current CSV goes negative. Only `levin_lancet_2022`'s
  continuous log-linear fit gives 80-84/85-89/90+ shape, and it is
  international. The *counts* now go finer than the rates do: ONS Table 10
  bands place of death to 85-89 and 90+, and it is at 90+ that the
  hospital/care-home split inverts.
- **No single study spans all eight columns for the general population.**
  `knock_stm_2021` comes closest but is a fitted model, not observation.
  Stitching remains necessary — which is what produced the current CSV's
  defect 2 — so each source's denominator has to be made explicit rather than
  assumed compatible.
- **Wales, narrowed.** ONS Table 10 has a Wales-only panel, so Wales *is*
  isolated for place of death — and it turns out not to differ from England
  (64.6% vs 63.9% hospital), which is a result rather than a gap. What is
  still missing for Wales is a severity *rate*: no Wales-specific IHR or IFR
  source was found, only academic first-wave ICU studies for South Wales, and
  the UKHSA admissions series counts suspected cases in Wales so it cannot
  supply one. Wales is its own XLGU and its policy diverged (see
  [Nation](../../CONTEXT.md#nation)).
- **Nothing gives a `ch_` fatality rate by age.** The care-home columns now
  have a place-of-death split, a resident population denominator, and an
  all-ages infection-fatality — but `uk_carehomes_active_surveillance_2021`
  bands age for all-cause mortality and infection risk only, and
  `knock_stm_2021` carries residents as a single risk group. An age-structured
  resident IFR would have to be assembled, not sourced.

## Two traps the second pass turned up

- **CHESS is not an independent confirmation of itself.**
  `phe_sariwatch_severity_2021` and `knock_stm_2021`'s hospital pathway both
  come from the CHESS/SARI-Watch reporting system. Their agreement is not
  corroboration. `icnarc_ongoing_report` is the genuinely independent series.
- **"COVID-19 death" means four different things across these sources.** ONS
  counts deaths *due to* COVID-19 (registration-based); NRS Scotland counts
  any mention on the certificate including suspected cases; the UKHSA
  dashboard counts deaths within 28 days of a positive test; NHS England
  counts in-hospital deaths of patients who tested positive. These are not
  interchangeable, and differencing across them without checking the basis
  will produce wrong place-of-death splits. **The fourth pass navigated this
  rather than avoiding it**, and the two places it bit are recorded above: NRS
  publishes both bases so the England–Scotland comparison could be made
  like-for-like (it survives), while the care-sector series is "involving" by
  registration where Table 10 is "due to" by occurrence, so those two are
  *not* differenceable. A third trap of the same shape: ONS Table 10 counts
  deaths *occurring in* a care home, the care-sector series counts deaths of
  care home *residents* wherever they occurred. Different denominators,
  different questions.

## Definitional traps to carry into the rebuild

- **IHR vs in-hospital case-fatality.** Several sources here (ISARIC, ICNARC)
  report proportions *within* an already-hospitalised or already-in-ICU
  cohort — case-fatality-in-hospital, not infection-fatality. Converting
  these to the CSV's per-infection basis needs multiplying by an independent
  infection-hospitalisation-rate, not using them as `hospital_ifr` directly.
- **Registered vs occurred, and vintage.** `ons_deaths_registered_2020` is
  full-year 2020 by registration; restricting to Wave-window occurrences and
  checking the vintage against
  [Deaths by occurrence](../../CONTEXT.md#deaths-by-occurrence)'s
  by-occurrence/by-registration distinction is necessary before using it.
- **Rates vs counts.** Mortality-rate sources (deaths per 100,000 population)
  need dividing by an infection-prevalence estimate to become infection
  outcome rates; count sources (e.g. weekly care-home deaths) need a
  denominator entirely. Neither is a drop-in replacement for the others.
