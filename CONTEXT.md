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
activity X with activity Y, optionally only at venue types Z, for people
matching criteria C, at compliance rate R", scoped either to a symptom
(**symptom policy**) or to a date range (**temporal policy**).

A Policy is the engine's vocabulary, not the government's. Several
government announcements may collapse into one Policy, and one announcement
may need several.

### Leisure

The activity a person performs at a **pub**, **cinema**, **gym**, **grocery**
or **care home** — those five, and no others, in the GB world.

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

### Shielded

A person told, from 22 March 2020, to remain at home entirely for roughly
twelve weeks — no work, no shopping, no leisure — because they were
clinically extremely vulnerable.

The world carries no clinically-extremely-vulnerable flag, so the group is
approximated from `comorbidities`. Measured prevalences in the GB world:

| | share | people |
| --- | --- | --- |
| cancer | 5.686% | 3.70m |
| immunosuppression | 0.564% | 0.37m |
| either | 6.199% | 4.03m |
| any comorbidity | 29.956% | 19.5m |

The real shielding list was about **2.2%**, or 1.5m. So the criterion alone
selects nearly three times too many, and the size match is made by the
policy's compliance rate rather than by the criterion — see
`shielding_cancer` in `policies.yaml`, where the rate carries both
"is genuinely on the list" and "complies with it".

Earlier versions of this entry claimed the union was ~2.0% and any-comorbidity
~20%. Both were wrong; the figures above are measured.

Distinct from the **over-70s stringency advice** of 16 March, which asked a
much larger and differently-defined group to be "particularly stringent"
rather than to stay at home outright. The two were separate interventions with
separate compliance, and are never merged.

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
