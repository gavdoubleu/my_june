# Measures the engine cannot express

Real COVID-19 interventions that `configs/config_2020_covid/policies.yaml`
omits because JUNE2 has no vocabulary for them. Omitted rather than
approximated, so a reader can tell absence from oversight. See CONTEXT.md,
"Expressible".

Verified against JUNE2 at commit `47e8193`.

## What a policy can do

`PolicyAction` (`JUNE2/include/epidemiology/policy.h`) carries exactly:

- `override_activities` — activities to replace (or `*`)
- `override_venue_types` / `exempt_venue_types` — a venue gate, one direction
  only, capped at 64 venue types
- `replacement_activity` or `replacement_schedule` — what to substitute
- `compliance_rate` — drawn once per person per policy, latched for that
  policy's lifetime
- `applies_to` — selection criteria, **precomputed once** into a bitmask
  (`src/epidemiology/policy.cpp:323`)

Everything below fails against one of those limits.

---

## 1. Whole-household isolation (16 Mar 2020)

**Measure.** From 16 March, if one household member had a new continuous cough
or fever, the *entire* household isolated for 14 days — including members with
no symptoms.

**Why it cannot be expressed.** It needs a criterion meaning "shares a
household with someone currently symptomatic". That is dynamic: it changes as
infection spreads. `applies_to` is precomputed into
`applicable_temporal_policy_mask` / `applicable_symptom_policy_mask` before the
run and never re-evaluated, so criteria can only read static person attributes.
`partner_in_network(<name>)` tests static membership, not a partner's state.

Symptom policies do not help: they act on the symptomatic person alone.

**Consequence.** The config isolates index cases only. Household secondary
attack rates are therefore modelled with no isolation of asymptomatic or
pre-symptomatic housemates, so within-household transmission is overstated
relative to the policy as written — though real compliance with household
isolation was well below compliance with individual isolation, so the gap is
smaller than the measure's nominal scope suggests.

**What would fix it.** A criterion evaluated per-timestep against household
members' symptom state, which means abandoning the precomputed applicability
mask for at least that criterion type.

---

## 2. Fixed-duration isolation from symptom onset

**Measure.** From 12 March, symptomatic people isolated for **7 days** from
onset (extended to 10 days on 30 July, one day before this window closes).
A fixed clock, started by symptoms.

**Why it cannot be expressed.** `SymptomPolicy` applies while the person
*currently has* a triggering symptom. There is no timer: no "for N days after
onset", and no way to keep isolating someone whose symptoms have resolved, nor
to release someone still symptomatic on day 8.

Date ranges on symptom policies (added in `63c34a2`) bound when a policy is in
force across the *simulation*, not how long it holds an individual.

**Consequence.** Isolation duration equals symptom duration, and diverges from
7 days in both directions:

- Symptoms shorter than 7 days → person returns to work early; isolation
  under-modelled.
- Symptoms longer than 7 days → person stays home past the instruction;
  isolation over-modelled.

Net effect depends on the mild-symptom duration distribution in `disease.yaml`
and is not obviously biased either way. It is not a small effect: the whole
point of a 7-day rule is that it covers the infectious period regardless of how
the individual feels.

**What would fix it.** A duration on `SymptomPolicy` — latch an end time when
the trigger first fires, rather than testing the symptom each timestep.

---

## 3. Contact-intensity measures

None of these remove contact; they scale its transmission risk. `PolicyAction`
has no multiplier of any kind, so none can be approximated by replacement.

| Measure | Dates | Needs |
| --- | --- | --- |
| Face coverings, transport | 15 Jun England, 22 Jun Scotland | transmission multiplier |
| Face coverings, shops | 10 Jul Scotland, 24 Jul England | transmission multiplier |
| Face coverings, expanded indoor settings (cinemas, places of worship, etc.) | from 24 Sep England, similar dates other nations | transmission multiplier |
| 2m rule, and 23 Jun relaxation to "1m+" | throughout, incl. second wave | contact scaling |
| Rule of 6 and gathering-size limits (indoor/outdoor caps varying by tier/level) | 14 Sep onward, reappears each roadmap step | group-size cap |
| Hospitality curfews (10pm England/Scotland/Wales, 11pm NI) | from 22 Sep 2020, tier-dependent thereafter | intra-day (partial-day) venue closure — `ActiveWindow` grants whole days only, so a venue can be open or closed for a day, never open until a clock time and closed after it |

---

## 4. Contact tracing and bubbles

| Measure | Dates | Needs |
| --- | --- | --- |
| NHS Test & Trace contact isolation | 28 May onward | contact tracing; isolating a person because of *another* person's test result |
| Household support bubbles | 13 Jun England | a household-pairing concept, and dynamic criteria as in §1 |
| Christmas bubbles (up to 3 households mixing indoors) | 23–27 Dec 2020 (England/Scotland/Wales; NI similar) | same household-pairing concept as support bubbles, plus a 3-way (not pairwise) grouping |

All three fail the same precomputed-criteria limit as whole-household isolation.

---

## 5. Indoor vs outdoor operation

**Measure.** Scotland permitted outdoor-only hospitality from 6 Jul 2020, Wales
from 13 Jul — indoor pubs following on 15 Jul and 3 Aug respectively. Only
England opened both at once (4 Jul).

**Why it cannot be expressed.** A venue has one type. `pub` is a single venue
type with a single contact matrix; there is no way to say "this venue is
operating at reduced risk" or to split its beer garden from its bar.

**How the config handles it.** Outdoor-only phases are modelled as **closed**
— Scottish and Welsh pubs stay shut until their indoor dates. Outdoor drinking
is a far lower-risk setting than the indoor pub the `pub` venue represents, so
treating those phases as open overstates transmission more than treating them
as closed understates it. This is a deliberate approximation, not an omission,
and it is the one place in the config where a real reopening is knowingly
ignored.

The same limitation applies to England's "COVID-secure" reopening conditions
from 4 Jul (table service, 1m+ distancing, capacity limits): venues reopen at
full pre-pandemic contact intensity because there is no dial to turn them down.

**Care-home visiting is the third case, and the starkest.** Wales permitted
outdoor visits from 25 Jun 2020 and Scotland from 3 Jul — but one named
visitor, outdoors, screened, pre-booked, and only at homes meeting 28-day and
testing criteria. The engine can only readmit that as an ordinary `care_home`
leisure visit at full contact intensity. Both are therefore modelled as
closed to 31 Jul. England needs no such judgement: it gave no national
permission before the window closes.

---

## 6. Absent from the world, not the engine

Not an engine limitation — the venue types simply do not exist in this world,
which offers only `pub`, `gym`, `cinema`, `grocery` for leisure.

- **Non-essential retail reopening** (15 Jun England, 22 Jun Wales, per the
  timeline; Scotland late Jun, uncited). No retail venue distinct from
  `grocery`, and `grocery` was never closed. The measure is therefore
  invisible.
- **Restaurants, cafes, hairdressers, hotels** (4 Jul England). Folded into
  `pub` where they behave similarly, otherwise absent.

Adding these needs world-building changes, not policy changes.

---

## 7. Tier and alert-level systems (Oct 2020 – Apr 2021)

**Measure.** England's 3-tier system (14 Oct), then Tier 4 (20 Dec); Scotland's
0–4 local-levels system (Nov 2020); Wales's 4-level alert system (21 Dec) —
each assigns a bundle of restrictions per local authority area, reviewed and
reassigned periodically as case rates changed. See
`docs/covid_uk_policy_timeline.txt`, "Autumn 2020 – April 2021 extension".

**What is expressible.** Area assignment itself is not the problem: `applies_to`
supports `geo_unit.<LEVEL>` (`geo_unit.XLGU` and equivalents), a static
per-person ancestor-geography criterion resolved once and cached
(`config.h:66`, `buildGeoAncestorMask`). A `TemporalPolicy` scoped to the local
authorities in Tier 3 for the weeks they were in Tier 3 is a legitimate
`applies_to` + `ActiveWindow` pairing, the same shape as any other policy in
`policies.yaml`.

**Why the bundle still cannot be expressed.** A tier is not one restriction but
several, layered: venue closures (expressible — override_venue_types), plus a
household-mixing ban and a hospitality curfew, which hit limits already
recorded above:

- No household mixing indoors — the same dynamic, per-timestep criterion
  problem as §1 (whole-household isolation) and §4 (bubbles): "mixing" needs
  to know who a person is currently near, not a static attribute.
- Hospitality curfew (10pm/11pm) — partial-day venue closure, §3.
- Gathering-size caps carried into tiers (Rule of 6 remains the baseline in
  the lowest tier) — group-size cap, §3.

So a tier can be *approximated* only by its venue-closure component (as the
config already does for indoor/outdoor operation, §5); the mixing-ban and
curfew components are omitted the same way household isolation and bubbles
are, not approximated.

**Scale problem, separate from expressibility.** Tiers were reassigned by area
roughly fortnightly (England) or more often (Scotland's local levels).
Expressing that faithfully means one `TemporalPolicy` per area per tier-window,
which is exactly what [ADR 0001](adr/0001-nation-divergence-as-policy-filters.md)'s
29/32-slot count is already straining against for the *first* wave's nation-filtered
policies alone. This mission does not resolve the cap (see its "Out
of scope"); flagged here because tiers make the cap binding in a new way —
not one national policy needing one slot, but potentially dozens of
area-scoped ones.

**What would fix it.** The curfew and mixing-ban components need the same
engine changes as §1, §3 and §4 (dynamic per-timestep criteria, a time-of-day
gate on `PolicyAction`, a group-size cap). The area-assignment mechanism
itself needs nothing new.
