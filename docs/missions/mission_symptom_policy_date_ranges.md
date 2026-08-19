# Mission: date ranges for symptom policies (JUNE2)

## Status

**Delivered**, JUNE2 `main` — 2026-08-19.

- `63c34a2` Give symptom policies a date range
- `a8f0804` Date config_2021's self-isolation policies

Shipped as a shared `ActiveWindow` loaded by `loadActiveWindow`
(`include/loaders/policy_loader.h:208`), so symptom and temporal policies now
take `start_date`/`end_date` on identical terms, with the same
`start_time`/`end_time` numeric fallbacks. The 12 Mar 2020 isolation start in
`configs/config_2020_covid/policies.yaml` depends on it.

**Not** delivered, and out of scope here: a *duration* on a symptom policy —
"isolate for 7 days from onset". The window bounds when a policy is in force
across the simulation, not how long it holds an individual, so isolation
length still equals symptom length. See `docs/inexpressible_measures.md` §2.

## The problem

In JUNE2, a symptom-triggered behaviour change is either in force for the
entire simulation or not at all. There is no way to say "from this date
onward, people with a cough stay at home".

`SymptomPolicy` (`include/epidemiology/policy.h`, around lines 342–409) carries
`name`, `trigger_symptoms`, `follow_up_policy_name`, the inheritance flags,
a `PolicyAction`, and `applies_to` selection criteria. It has **no time
bounds**. Only its sibling `TemporalPolicy` (same file, around lines 415–466)
has `start_time` / `end_time` and an `isActive(current_time)` predicate.

The evaluation loop reflects this: `PolicyManager::getOverride`
(`src/epidemiology/policy.cpp:56`) runs symptom policies as "Priority 1" with
no time check at all, then temporal policies as "Priority 2" gated on
`policy.isActive(current_time)` (`src/epidemiology/policy.cpp:210`).

The mission is to give symptom policies the same time-bounding that temporal
policies already have.

## Why it matters

The driver is a modelling task in the sibling repo
`/home/gavin/Documents/June_plus_plus/my_june`: rewriting
`configs/config_2021/policies.yaml` to reproduce actual UK government
COVID-19 interventions over **2020-02-01 to 2020-07-31**, documented in
`my_june/docs/covid_uk_policy_timeline.txt`.

Symptomatic self-isolation is not a background condition of that period — it
is a dated intervention. On **12 March 2020** the UK moved from "contain" to
"delay" and, for the first time, instructed anyone with a new continuous cough
or fever to self-isolate for 7 days. Before that date there was no such
instruction and symptomatic people behaved normally.

The existing config declares `isolate_when_mild` (compliance 0.4) and
`isolate_when_severe` (compliance 0.8) with no dates, so in a run starting
1 February those behaviours are in force from day 0 — roughly six weeks before
the policy they represent existed.

This is not a rounding error in the run being built. The configuration seeds a
large number of infections at simulation start (see
`my_june/configs/config_2021/infection_seeds.yaml`), so February carries
substantial infection in this model. Six weeks of anachronistic self-isolation
therefore acts on a large infected population and materially changes the shape
of the wave the policy timeline is meant to reproduce.

The same limitation blocks other dated symptom-linked measures in the source
timeline — for example the shift in isolation duration and the introduction of
household isolation — none of which can currently be dated.

## Key files

| Path (relative to `JUNE2/`) | Relevance |
| --- | --- |
| `include/epidemiology/policy.h` | `SymptomPolicy` and `TemporalPolicy` struct definitions; `TemporalPolicy::isActive`; `PolicyManager::resolveAll`, `addSymptomPolicy` |
| `src/epidemiology/policy.cpp` | `PolicyManager::getOverride` symptom loop (from line 74) and temporal loop (from line 203); `suppressesParticipation` mirrors both (from line 248); `precomputePolicyApplicability` (around line 320) |
| `include/loaders/policy_loader.h` | `loadSymptomPolicies` (around line 203) and `loadTemporalPolicies` (around line 249); the latter shows the existing `start_date`/`end_date` → `start_time`/`end_time` conversion against `simulation_start_date`, including the `start_time`/`end_time` numeric fallbacks and the `-1.0` "no end" sentinel |
| `my_june/configs/config_2021/policies.yaml` | the config that needs the feature |

## Behaviour that interacts with this

- **Sticky compliance.** A person's participation in a symptom policy is
  latched on first evaluation and cleared when the policy stops triggering
  (`src/epidemiology/policy.cpp:87-127`). Whatever "inactive" comes to mean for
  a symptom policy has to compose with that latch, and with the follow-up
  inheritance (`inherit_compliance` / `inherit_refusal`) that the same branch
  drives.
- **Freeze/unfreeze.** The same not-triggered branch is what releases a person
  frozen mid-travel by a policy hop (`frozen_states_`,
  `src/epidemiology/policy.cpp:113-122`). A person frozen by a symptom policy
  that then leaves its date window must not be stranded.
- **Two call sites, one meaning.** `getOverride` and `suppressesParticipation`
  must agree on whether a policy applies; the latter is documented as a
  question that must not commit the consequences the former does
  (`include/epidemiology/policy.h:539-547`, and `docs/adr/0009`).
- **Applicability precompute.** `precomputePolicyApplicability` caches per
  person which policies *can* apply, based on selection criteria only. It runs
  once, not per timestep.
- **32-policy cap.** `applicable_symptom_policy_mask` is a `uint32_t`
  (`include/core/types.h:235`) and the loops shift `1u << i`, so there are at
  most 32 symptom policies. Any approach that expresses date ranges by
  multiplying the number of policies runs into this.
- Temporal policies interpret dates relative to `time.start_date` in
  `simulation.yaml`, which is passed down as `simulation_start_date`.

## Definition of done

A symptom policy in `policies.yaml` can be given a date range in the same
vocabulary temporal policies already use, and takes effect only inside it —
verified by a run over the Feb–Jul 2020 window in which symptomatic isolation
demonstrably does not act before 12 March 2020.

## Related work

A separate, independent mission adds ancestor-geography filtering
(`geo_unit.<LEVEL>`) to `SelectionCriterion`:
`docs/missions/mission_geo_level_selection_criterion.md`. Both are prerequisites for the
same `policies.yaml` rewrite, but they touch different code and need not be
sequenced.

## Out of scope

Writing the COVID-19 policy timeline itself, and revisiting the infection
seeding — the large day-0 seed is a deliberate, separately-owned decision.
