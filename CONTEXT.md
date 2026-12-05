# Context

Run configurations, reference data and documentation for JUNE++ simulations.
The engine itself lives in `../JUNE2`; this repository holds only the inputs
that drive it and the source material those inputs are derived from.

## Glossary

### Nation

One of **England**, **Wales**, or **Scotland** — the unit at which COVID-19
public-health policy was actually set, because health policy is devolved.

A Nation is *not* a level of the world's geography tree. The tree's top level
is the **XLGU**, of which there are eleven: the nine English regions plus
Wales and Scotland. England is therefore a *set* of XLGUs, while Wales and
Scotland are each a single XLGU.

Wales is a Nation in its own right, never bundled with England. Through
May–July 2020 Welsh policy tracked Scotland far more closely than England:
Wales retained "stay home / stay local" when England moved to "Stay Alert",
and lifted stay-local only on 6 July.

Contrast with **Region**, which we do not use as a policy term — the nine
English regions are geography, not policy-setting bodies, in the period
modelled.

### XLGU

The top tier of the world's geography tree, and the unit every regional figure
here is keyed on. There are eleven: the nine English regions plus Wales and
Scotland.

The world names its four tiers **XLGU**, **LGU**, **MGU**, **SGU**,
coarse to fine — so "XLGU" is the world's own word, not a label imposed on it.
Analysis tooling that speaks of a generic `region` or `area` level is using
placeholder vocabulary; the level names belong to the world being read.

The eleven XLGU names agree character-for-character with the `xlgu` column of
`data/infection_seeds_evidence/deaths_by_xlgu.csv` — *Yorkshire and The Humber*
included, capital *The*. Nothing needs mapping between the simulated and the
observed side, and a mismatch is a fault rather than a naming convention to
absorb.

Contrast with **Great Britain**, which is the eleven summed and is what "the
whole world" means for a run of these configurations. It is never "global" —
these configurations model no country outside GB, so a worldwide comparison has
no counterpart in the simulation.

### Measure

A single real-world intervention that the timeline records — closing pubs,
closing schools, advising working from home, shielding. A Measure is a
statement about the world, drawn from [the policy
timeline](docs/covid_uk_policy_timeline.txt).

Distinct from a **Policy**, which is the encoding of one Measure for one
period, in the form the engine can execute. One Measure spanning three
Nations on different timetables becomes several Policies.

### Policy

One entry in a `policies.yaml` file: an instruction of the form "replace
activity X with activity Y, optionally only while the person is at venue
types Z, for people matching criteria C, at compliance rate R", scoped either
to a symptom (**symptom policy**) or to a date range (**temporal policy**).

A Policy is the engine's vocabulary, not the government's. Several
government announcements may collapse into one Policy, and one announcement
may need several.

### Venue gate

The "only while at venue types Z" part of a Policy: the override fires only in
a slot where the person **occupies** a venue of a listed type (or, in the
exempt direction, does not). It is a question about where the person is at
that moment, not about who they are.

It suits closing places people visit — pubs, gyms, care-home visits — where
whoever is inside should be elsewhere. It cannot reach an activity that
happens somewhere else: a commute occupies a transit venue, never the
workplace, so a venue gate on the workplace never stops the commute to it.
A venue gate on `pub` sends home the pub's customers. Its staff are reached
separately, by a primary-activity-venue selector on `pub`.

_Avoid_: reading "at venue types Z" as "people who work or study at Z" — that
is a **primary-activity-venue selector**.

### Primary-activity-venue selector

A selection criterion that picks people by the venue type of their **primary
activity** — where they work or study. It is a fixed fact about the person, so
it holds in every slot, whatever venue they occupy.

It suits "stay away from your workplace or school" Measures, where every
activity tied to that place, the commute included, should stop for the same
people. A Measure of that shape is stated with a primary-activity-venue
selector, not a **venue gate**.

### Leisure

The activity a person performs at a **pub**, **cinema**, **gym**, **grocery**
or **care home** — those five, and no others, in the GB world (measured on
gb_2020, 2026-12-05).

The last is the trap. A leisure trip to a `care_home` is a **visit to a
resident**, not the resident's own life there, so the venue is simultaneously
someone's residence and someone else's destination. It carries no weight in
the activity-preference profiles, which makes it invisible to a reader of the
configs alone; it was found only by inspecting the world file.

Consequences: closing "leisure" without qualification closes care-home
visiting, and any policy meaning "close hospitality" must name its venues
rather than gating on the activity.

Contrast with **retail**, which does not exist here. `grocery` is the only
shop, and it never closed — so the reopening of non-essential retail is
invisible in this world.

### Wave window

**2020-02-01 to 2020-07-31** — the period these configurations model. Chosen
to cover seeding, the first wave, the 23 March lockdown, and the initial
divergent reopening, while stopping before the autumn measures (Rule of 6,
face coverings, the "1m+" rule) that the engine has no vocabulary to express.

### Ignition

The single seeding event that starts the epidemic in one XLGU: a date and a
number of cases, split across eight age bands. There are eleven, one per XLGU,
all within February 2020, and nothing is seeded after them. The eleven are
committed at `data/ignition_schedule.csv` — one row per XLGU carrying the
March deaths it was sized from, the fitted growth rate, the two phase IFRs,
the date and the count — and written into
`configs/config_2020_covid/infection_seeds.yaml` from there by
`scripts/build_ignition_schedule.py`. Neither is hand-edited; the script's
`check` mode fails if either is.

The age split is the importation [Attack profile](#attack-profile) applied to
the XLGU's own demography, so an Ignition is young-weighted: 72% of its cases
fall between 15 and 55, and 1.8% above 75. The bands are
disjoint and gapless, which is what makes them safe as separate seed budgets.

An Ignition is an **initial condition, not a target**. It is sized from the
deaths that followed it, but it is not expected to reproduce them on its own —
every seeded person also transmits, so a schedule sized to trace the implied
infection curve would overshoot without bound. What closes the gap between an
Ignition and the observed epidemic is transmissibility, not case counts.

Distinct from the **effective IFR** of an XLGU, which converts between the two.
See [Effective IFR](#effective-ifr): it is *attack-weighted* and varies over
the seeding window, and the population-weighted `infections_per_death` in
`data/infection_fatality_by_xlgu.csv` is no longer what an Ignition is sized
with. That column survives in `ignition_schedule.csv` for comparison only.

The word carries the claim that arrival was a discrete event at a discrete
place and time. That is a simplification of continuous importation through
February, adopted because arrival dates are the part of the early epidemic the
evidence can speak to and within-February trajectories are not.

### Deaths by occurrence

A count of deaths indexed by **the date the person died**, as reconstructed
later from death certificates — the definition an [Ignition](#ignition) is
sized from, and the one the engine structurally emits.

Distinct from two things it is routinely confused with:

- **Deaths by registration or by report date**, indexed by when the death
  entered a system rather than when it happened. The contemporaneous 2020
  series (1,789 UK hospital deaths by 31 March) is of this kind, counts only
  hospitalised patients who had tested positive, and differs from the
  by-occurrence figure by roughly a factor of two. It is not a substitute.
- **Place of death**, which is a *setting* — hospital, care home, home,
  hospice — not a date and not a place on the map. ONS also calls this "place
  of occurrence"; the collision of words is theirs, not ours.

Every regional cut ONS publishes is on **area of usual residence**, and no
region-of-death-location cut exists to set against it. That happens to be the
cut the model can be compared against anyway: a simulated person's XLGU is
where they live, and the world has no representation of crossing a boundary to
be treated, so `dead_hospital` is charged to their home XLGU whatever hospital
would have taken them.

Place of death is instead the axis that maps onto the engine's fatal tags —
`dead_home` against `dead_hospital` — and is published by local authority and
week.

Orthogonal again is the **cause basis**: a death *involving* COVID-19 has it
anywhere on the certificate, a death *due to* COVID-19 has it as the underlying
cause. Involving is the wider count — 4,763 against 4,486 for England and Wales
in March 2020. Only involving is published per region, so it is the basis every
per-XLGU figure is on.

Great Britain has no single producer of this quantity. England and Wales come
from ONS; Scotland comes from National Records of Scotland, whose 2020 series
is by registration. Where a row is not on the by-occurrence definition it says
so in the data rather than being adjusted onto it, because an adjusted figure
would be a tuned number wearing a derived number's clothes.

### Shielded

A person told, from 22 March 2020, to remain at home entirely for roughly
twelve weeks — no work, no shopping, no leisure — because they were
**clinically extremely vulnerable**: on the NHS **Shielded Patient List**,
assembled from clinical criteria (solid-organ transplant, active chemotherapy
or radical radiotherapy, blood cancers, severe respiratory disease,
immunosuppressive therapy) plus GP clinical judgement.

Membership of the list, not compliance with it. Whether a Shielded person
actually stayed home is a separate factor, and the two are multiplied
together in `policies.yaml` rather than confused.

The list was not fixed: 1.5m at announcement, growing to **2,233,288** in
England by 18 June 2020 — 3.949% of the ONS mid-2020 England population.
The extract is committed at
`data/shielded_patient_list_england_2020-06-18.csv`. Its demography:

| | 0–18 | 19–69 | 70+ | female |
| --- | --- | --- | --- | --- |
| Shielded Patient List | 4.21% | 52.60% | 43.19% | 52.85% |

The world carries no clinically-extremely-vulnerable flag, so the group is
approximated from `comorbidities`. Measured prevalences in the gb_2020 world,
over its whole population (2026-12-05):

| | share | people |
| --- | --- | --- |
| cancer | 5.671% | 3.69m |
| immunosuppression | 0.560% | 0.36m |
| either | 6.178% | 4.02m |
| any comorbidity | 29.957% | 19.5m |

The criterion is **cancer ∪ immunosuppression**, chosen because that union's
demography matches the list's — 43.78% aged 70+ against 43.19%, 54.39%
female against 52.85% — not because it names the list's clinical categories.
It does not: the world's `crd` token covers all chronic respiratory disease
where the list took only the severe forms, so including it would name a real
category while halving the 70+ share. The engine sees only demography, since
outcome rates key on age, sex and care-home residence alone.

The criterion still selects more people than the list, and the size match is
made by the policy's compliance rate rather than by the criterion — see
`shielding_cancer` in `policies.yaml`, where the rate carries both
"is genuinely on the list" and "complies with it". Because that rate is drawn
from a person-id hash, independent of every attribute, the thinning is uniform
and preserves the union's demography exactly. Who shields is arbitrary between
individuals; the shielded population is not.

Earlier versions of this entry claimed the union was ~2.0% and any-comorbidity
~20%; later ones gave 6.199% and 29.956%. All were drawn from the head of a
geographically ordered world file, which is a regional slice rather than a
random sample. A 10m-person random sample of the deprecated gb_2021 world
then gave 5.998% and 29.496%. The whole-population gb_2020 figures above
replace them all.

Distinct from the **over-70s stringency advice** of 16 March, which asked a
much larger and differently-defined group to be "particularly stringent"
rather than to stay at home outright. The two were separate interventions with
separate compliance, and are never merged.

### Outcome rate

One column of `data/data/infection_outcome_rates_covid19.csv`, feeding one of
`disease.yaml`'s eight trajectories: [`asymptomatic`](#asymptomatic), `mild`, `severe`,
`hospital`, `icu`, `home_ifr`, `hospital_ifr`, `icu_ifr`. The eight are a
mutually exclusive partition over an infection's outcome, keyed on age, sex,
[Residence setting](#residence-setting) and — for the four care home rows
only — [XLGU](#xlgu). They are not competing weights and not independent
risks, so a valid table's eight columns sum to 1 in every row. The table that
preceded the 2026-08 rebuild did not, reaching 1.33 and going negative above
80; the diagnosis is in
[docs/negative_severe_outcome_rates.md](docs/negative_severe_outcome_rates.md),
the rebuild is `scripts/build_outcome_rates.py`, and `DiseaseLoader` now
throws on a bad row sum rather than warning.

**`hospital` is the ward-only residue**, not the whole hospital branch. The
whole branch is the [IHR](#ihr), and `icu`, `hospital_ifr` and `icu_ifr` are
subdivisions *inside* it — so the column is what remains once those three are
nested out by subtraction. The two readings differ by a factor of three at the
oldest bands, and the column name is the one that misleads: sourcing `hospital`
directly from a published hospitalisation rate double-counts every escalation
and every in-hospital death.

**`mild` is the residual column** — whatever the other seven leave. Nothing
sources it, and nothing needs to: it is large enough at every age that the
arithmetic never pushes it negative.

`severe` — symptomatic, not hospitalised, not dead — is the one column no
source measures. No UK study estimates severe-at-home prevalence; the evidence
databank records that as searched and settled, not as an open question. It is
therefore **estimated as equal in size to the [IHR](#ihr)**: a judgement that
roughly as many people are severely ill at home as are admitted. The equality
is a chosen magnitude, not an identity — the two groups are disjoint, as all
eight columns are, and no source says the populations are the same size. It
borrows IHR's age gradient because a sourced gradient beats an invented one,
and it is marked as a guess wherever it appears.

**`home_ifr` means death at the person's own residence**, whichever venue that is —
a private household for the general population, the care home itself for a
resident. It is not "died outside hospital": with care home residents carried
as their own rows, that reading would count resident deaths twice. The
asymmetry Knock et al. found — residents died in place rather than
transferring — is therefore expressed by the table rather than asserted
alongside it.

### Asymptomatic

One [Outcome rate](#outcome-rate) column, and the one whose name hides a
choice: it means **never symptomatic** — an infection that produced no symptom
of any kind at any point in its course — not "had no symptoms when swabbed".

The engine forces the reading. The `asymptomatic` trajectory
(`configs/config_2020_covid/disease.yaml:101`) is selected at the moment of
infection and runs to recovery, and the eight columns partition an infection's
whole course, so a point-in-time snapshot has nowhere to live in the table.

**The values are 0.467 / 0.321 / 0.197** over 0–18 / 19–59 / 60+, taken whole
from `sah_pnas_2021` — 350+ studies, index cases removed, at least 7 days of
symptom follow-up required. Level and gradient come from one table on purpose;
anchoring the level on UK evidence and borrowing only the gradient was
considered and rejected, because it would move the adult band by about 0.02
and cost that internal consistency. The 19 bands map by majority of years:
`0-4` … `15-19` take the child value, `20-24` … `55-59` the adult, `60-64` …
`90-120` the elderly. Care home rows take the elderly value — the same source
measures long-term-care settings at 17.8% against its own 19.7% for 60+ — and
nothing varies by sex, which that source tests and finds null (p = 0.27).

**The UK evidence sets the adult band and cannot set the rest.** REACT-2's
5,544 seropositives give 32.2% reporting no symptoms across the first wave
(`react2_ward_2021`) — 30.0% at 18–34 and 29.1% at 35–64, within 0.03 of
Sah's 19–59 class, which is why that class is used unscaled. Two UK figures sit
lower and one sits higher, and the spread is the **instrument** rather than the
country: `se_england_asymptomatic_2020` gives 19% counting any one of 14
prospectively logged app symptoms over months, and 27% on the three core
symptoms REACT-2 asks about. The 19% is the most sensitive instrument in the
evidence base and the least like what `mild` means here — `mild` gates
`isolate_when_mild`, which encodes the 12 March advice about a new continuous
cough or fever, not a logged day of fatigue.

The two ends of the age range are where UK evidence runs out. REACT-2 covers
**no children**. It also has 65+ *rising* to 48.9%, against Sah's fall to
19.7%; that rise is most likely survivorship — a postal survey of
community-dwelling adults misses the 65+ who died, were hospitalised or lived
in care homes, which is to say the symptomatic ones — so the international fall
is used and the conflict is recorded rather than averaged away.

The distinction between the two definitions is worth a factor of two, and it is
measured rather than argued. England's at-swab figures are ~63% (REACT-1, 4,168
positives) and ~66% (ONS Infection Survey). The same ONS cohort in the same
weeks gives **55%** once the window widens to the visits either side of the
positive one, and `sah_pnas_2021` finds **31.8%** of the at-swab silent go on to
develop symptoms — which converts REACT-1's 63.1% to 43%. A cross-sectional
swab catches most infections outside their symptomatic days; that is the gap.

What the column moves is **transmission, not deaths**. The three fatal columns
are sourced independently, so a revision here is absorbed entirely by `mild`,
and the effective IFR and the eleven [Ignitions](#ignition) do not move.
Asymptomatic people carry `infectiousness_factor: 0.32` and fall outside every
symptom policy, so the *level* is degenerate with transmissibility in the way
the `severe` multiplier is — but the *age structure* is not, because no scalar
transmissibility can reproduce a change in who transmits.

### IHR

**Infection-hospitalisation rate**: the share of infections that reach a
hospital bed at all, by any route and to any end. It is what published
hospitalisation studies report, and it spans four of the eight
[Outcome rates](#outcome-rate) — `hospital`, `icu`, `hospital_ifr`, `icu_ifr`
— rather than corresponding to any one of them.

Do not read it off the `hospital` column, which is IHR with the other three
subtracted out. The gap is wide: at the oldest bands IHR is near 0.30 while
`hospital` is near 0.20.

Its fatal counterpart is the **IFR**, the share of infections that end in
death — the sum of the three `_ifr` columns, and the quantity an
[Ignition](#ignition) is sized from once it is population-weighted. IHR and
IFR are sourced independently and are not scaled together: a correction
applied to one is a claim about hospital outcomes, not about both.

### Residence setting

The venue type a person lives in, and the third key of an
[Outcome rate](#outcome-rate) row alongside age and sex. Two values matter for
COVID-19: **care home** and everything else, the general population.

The distinction is not cosmetic. Care home residents had roughly three times
the infection fatality rate of the community 80+ (23.1% against 7.6%) but a
*lower* hospitalisation rate (19% against 30%), and three quarters of them
died in the home rather than in hospital. No general-population rate scaled up
by age reproduces that ordering, so the two settings need separate rows.

In the GB world file the setting is `activities.residence.venue_type`, and
care homes are genuine residence venues: 12,585 of them holding 328,040
residents of median age 85 — 11.6% of the 85-94 population and 13.3% of the
95+ (gb_2020, counted off `activities.residence.venue_type`). Rows filtered on it are matched first-to-last, so care home rows must
precede the general rows they would otherwise be shadowed by.

Distinct from the **effective IFR** an [Ignition](#ignition) is sized from —
see [Effective IFR](#effective-ifr) — which the outcome rate table determines
but does not itself carry as a column.

### Attack profile

The relative rate at which each age band and residence setting was infected,
committed at `data/infection_attack_profile.csv` for two phases:
**importation** (February to early March 2020 — returning travellers, so
working-age dominant and care homes untouched) and **wave_one** (the wave as a
whole, from REACT-2 round 1 for the community and VIVALDI for care homes).

Only ratios within a phase matter; the level cancels out of an effective IFR.
The importation phase is a stated prior rather than a measurement — no
serological survey resolves February 2020 — and the `wave_one` care-home
multiplier is the single most consequential number in the file. Both are
flagged as such in it.

Profile bands must not split an [Outcome rate](#outcome-rate) row, which is why
every boundary falls on a multiple of five and the youngest band is 0-14.

### Effective IFR

The share of *infections* that end in death, for a whole XLGU: a weighted mean
of its [Outcome rate](#outcome-rate) rows' three `_ifr` columns. The weights
are the [Attack profile](#attack-profile) times headcount, not headcount alone
— deaths do not come from a cross-section of the population, and at a flat
attack rate the 13.7% of people aged 70+ or in a care home would carry 83% of
them.

It is **not a constant over the seeding window**. Each XLGU has one under each
phase, and an [Ignition](#ignition) is derived by blending them along a
sigmoid centred on 10 March: the wave arrived in travellers and reached care
homes weeks later, so the ratio climbs steeply across exactly the days the
death curve is fitted on. Assuming it constant understated the seeds by a
factor of about 2.4 — see
[ADR 0003](adr/0003-seed-infections-are-converted-through-a-time-varying-attack-weighted-ifr.md).

The headcounts it is computed from are committed at
`data/xlgu_outcome_row_headcount.csv`, so reweighting needs no world file.

### Homeworking share

The share of an XLGU's **workers** who worked from home in the past seven days
*because of the pandemic*, as the ONS Opinions and Lifestyle Survey measures it.
It is the headline measure of working from home here, and it is compared
between XLGUs against **Great Britain**, not against England.

It is distinct from three neighbouring quantities that are easily confused with
it:

- **Any homeworking** (ONS Labour Market Survey) counts a single day at home
  for any reason, so it runs higher.
- **Avoided working outside home** (YouGov) counts furloughed people, who
  avoided the workplace without working at all.
- **Homeworking if able** divides by workers who could have worked from home.
  It is closer to adherence, but "able" is self-assessed.

**Furlough** is a separate Measure, not part of the share. Furloughed
employees *are* in the share's denominator, counted as workers who did not
work from home, so the share of workers away from their workplace is the
homeworking share plus the furlough share, not a product of the two. Evidence
in
[the regional evidence](data/regional_adherence_evidence/evidence.md#furlough-and-the-ons-base).

### Homeworking band

A group of XLGUs that share one level of time away from the workplace
(homeworking plus furlough). There are six: **London**, **South East**,
**North East**, **Wales**, **Scotland**, and **Rest of England** (Yorkshire
and The Humber, North West, South West, East of England, West Midlands, East
Midlands).

London and the North East are the only XLGUs the survey evidence separates
cleanly from Great Britain. The South East is kept apart as the
second-highest. Wales and Scotland are kept apart because they are Nations,
not because their levels are statistically distinct. The remaining six cannot
be told apart and share a level.

A band is a grouping for levels only. It is not a policy-setting body; the
policy-setting unit is still the Nation.

### Expressible

A Measure is Expressible when it can be stated as a Policy. The engine's only
verb is activity replacement, gated by venue type and selection criteria — so
closures and stay-at-home orders are Expressible, while anything that scales
contact intensity rather than removing it (face coverings, distancing rules,
gathering-size caps, indoor-versus-outdoor operation) is not.

Two further limits bite. Selection criteria are **precomputed once**, so a
Measure conditioned on another person's changing state — whole-household
isolation, contact tracing, support bubbles — is Inexpressible however it is
phrased. And a symptom policy holds only while the symptom lasts, so a Measure
with a **fixed duration from onset** (isolate 7 days) cannot be stated either.

Inexpressible Measures are recorded rather than approximated, so that a reader
can tell absence from oversight. The full list, with mechanism and
consequence, is [docs/inexpressible_measures.md](docs/inexpressible_measures.md).
