# Mission: ancestor-geography filtering in `SelectionCriterion` (JUNE2)

## Status

**Delivered**, JUNE2 `main` — 2026-08-19.

- `08bde0c` Address people by an ancestor geographical unit
- `5217508` Make the geo-ancestor mask self-contained
- `0e10e83` Reject a criterion list value the property cannot read
- `47e8193` Warn only about units people actually inhabit

Shipped as `geo_unit.<LEVEL>`, the spelling this brief assumed
(`src/core/config.cpp:43`; `PropertyType::GEO_ANCESTOR`). Compared by unit
name; `==`, `!=` and `in` all supported. A bad level name or a bad unit name
aborts at load naming the block, and a name that exists at a different level
says so — fail-loud as required. Used throughout
`configs/config_2020_covid/policies.yaml`.

## The problem

JUNE2's `SelectionCriterion` cannot express "this person is in Scotland".

`SelectionCriterion` is the shared filter type used by `applies_to` blocks in
`policies.yaml`, `selection` blocks in `schedules.yaml`, activity-preference
profiles, coordinated-encounter eligibility, and the schedule-assignment CSV.
It recognises these property paths only:

- `age`, `sex`, `geo_unit_id`, `id`, `is_alive`
- `properties.<name>`
- `activities.<name>.length`, `activities.<name>.venue_type`
- `networks.<name>.length`, `partner_in_network(<name>)`

`geo_unit_id` compares against **the person's own** `geo_unit_id` — a flat
integer, with no walk up the geography hierarchy (`src/core/config.cpp`,
`PropertyType::GEO_ID` in both `resolve` and `evaluate`). In a GB world that
id is at SGU (output-area) level, so there is no way to write a filter meaning
"any person whose region/nation is X".

The mission is to make ancestor-level geography addressable from a
`SelectionCriterion`, e.g. an XLGU-level filter matching `"Scotland"`.

## Why it matters

The immediate driver is a modelling task in the sibling repo
`/home/gavin/Documents/June_plus_plus/my_june`: rewriting
`configs/config_2021/policies.yaml` to reproduce the actual UK government
COVID-19 interventions of Feb–Sep 2020 (documented in
`my_june/docs/covid_uk_policy_timeline.txt`), run against the Great Britain
world at

```
/home/gavin/Documents/MAY2/MAY/output/2021/world_state_gb_2021.h5
```

UK health policy was devolved. From roughly May 2020 onward England, Scotland
and Wales ran materially different timetables for household mixing, retail,
hospitality, travel and face coverings. A policy file that cannot say
"this rule applies in Scotland but not England" cannot represent the period at
all — which makes this a blocker for that work, not a nicety.

More generally, any future regionally-differentiated intervention (tiered
restrictions, local lockdowns, regional shielding) needs the same capability.

## What the world file already provides

Verified against `world_state_gb_2021.h5`, and re-checked on the run world
`world_state_gb_2020.h5` (2026-12-05): every figure below is identical there.

- 65,038,316 people.
- Geography registry `metadata/registries/geo_levels` = `["XLGU", "LGU", "MGU", "SGU"]`.
- 244,215 geographical units: 11 XLGU, 363 LGU, 8,598 MGU, 235,243 SGU.
- The 11 XLGUs are the 9 English regions plus `Wales` and `Scotland`.
- Every person's `geo_unit_id` is an SGU id; the SGU → MGU → LGU → XLGU chain
  is in `geography/parent_ids`.
- Unit names are in `metadata/names/geography`.

## What the engine already provides

- `WorldState::ancestorAtLevel(GeoUnitId, std::string_view level_name)` —
  declared `include/core/world_state.h:260`, implemented
  `src/core/world_state.cpp:139`. Walks the parent chain and returns the
  nearest ancestor (or self) at the named level, or `-1`. Currently its only
  caller is `src/activity/on_the_fly_venue_allocator.cpp:127`.
- `WorldState::geo_units` carries `id`, `name`, `level_id`, `parent_id`;
  `geo_unit_index` maps id → index; `geo_level_names` holds the level names.
- `DomainLoader::loadGeography` (`src/loaders/domain_loader.cpp`, around
  lines 119–145) reads the **entire** `/geography/*` tree, names included, on
  every rank — independent of MPI domain chunking, because `loadDomain` needs
  the full id set before it can chunk. So ancestor resolution and name lookup
  are available on every rank for every person, including halo persons.

In short, the data and the lookup already exist; they are simply not reachable
from a `SelectionCriterion`.

## Key files

| Path (relative to `JUNE2/`) | Relevance |
| --- | --- |
| `include/core/config.h` | `SelectionCriterion` declaration; the private `PropertyType` enum and the `cached_*` / `target_code` members |
| `src/core/config.cpp` | `SelectionCriterion::resolve` (property-path recognition, ~lines 39–70; target-code interning, ~lines 88–180), `::evaluate` (per-type value extraction, ~lines 190–300; operator handling incl. `in`, ~lines 281–300), `::resolveOrThrow` (~line 832) |
| `include/core/world_state.h` | `ancestorAtLevel`, `geo_units`, `geo_unit_index`, `geo_level_names` |
| `src/core/world_state.cpp` | `ancestorAtLevel` implementation |
| `src/loaders/domain_loader.cpp` | proof that full geography is loaded per rank |
| `include/loaders/policy_loader.h` | parses `applies_to` in `policies.yaml` |
| `include/epidemiology/policy.h` | `SymptomPolicy::resolve` / `TemporalPolicy::resolve` call criterion resolution |

## Constraints and hazards worth knowing

- **Silent-failure asymmetry.** An unrecognised property path leaves
  `cached_type == UNKNOWN`. `resolveOrThrow` turns that into a hard error and
  its message enumerates the known forms — but the policy path does **not**
  use it: `SymptomPolicy::resolve` and `TemporalPolicy::resolve`
  (`include/epidemiology/policy.h:393` and `:461`) call plain
  `crit.resolve(world)`. A misspelt filter in `policies.yaml` therefore
  evaluates false for everyone and the policy quietly does nothing. This
  contrasts sharply with the venue gate in the same file
  (`PolicyAction::resolveVenueTypeMask`, `include/epidemiology/policy.h:246`),
  which throws on an unknown venue type precisely to prevent that class of
  bug, and with the deliberate gate-poisoning immediately below it. The
  codebase has a clear stated position on silent no-op filters.
- **Names vs ordinal ids.** The XLGU ids in the current GB world happen to be
  244204–244214, and the SGU ids happen to be contiguous per nation
  (England 0–178604, Wales 178605–188879, Scotland 188880–235242). These are
  artefacts of the MAY world-builder's emission order, are not guaranteed
  across rebuilds, and a wrong-but-valid id filter fails silently.
- **Hot path.** `SelectionCriterion::evaluate` is called per person, and
  policy applicability is precomputed per person
  (`PolicyManager::precomputePolicyApplicability`). Whatever is added should
  respect the file's existing pattern of interning/caching at `resolve` time
  rather than doing string work per evaluation.
- **Operators.** The supported set is `> < >= <= == != in contains`
  (`src/core/config.cpp:851`). `in` is implemented and works over lists.
  There is no `not in`.
- **Level names are world data**, not a fixed enum — `geo_level_names` comes
  from `metadata/registries/geo_levels` in the world file, so `XLGU`/`LGU`/
  `MGU`/`SGU` are this world's names rather than universal ones.
- `ancestorAtLevel` returns `-1` when no ancestor exists at the requested
  level (or the level name is unknown), and it is the caller's job to
  distinguish those.

## House convention for geography in YAML

The configs in this ecosystem already have a settled way of talking about
geography, and the maintainer has asked explicitly that the `.yaml` files read
the same way. Two existing examples:

`MAY/configs/2021/config.yaml` (the world builder), lines 49–56:

```yaml
filter:
  level: LGU
  codes: ["County Durham", "Darlington"]
```

`JUNE2 configs/*/infection_seeds.yaml`:

```yaml
geo_level: "MGU"
units:
  "E02004292": [5, 10, 2]
```

The shared elements are: a **level named from the world's own
`metadata/registries/geo_levels`** (`SGU`, `MGU`, `LGU`, `XLGU`), and units
identified by **human-readable code or name** — never by raw integer
`geo_unit_id`. Whatever this mission adds should read as a member of that
family. `SelectionCriterion`'s own internal convention for structured property
paths is `<namespace>.<name>` (`properties.x`, `activities.x.length`,
`networks.x.length`).

**The maintainer has chosen the spelling `geo_unit.<LEVEL>`**, e.g.:

```yaml
applies_to:
  - property: "geo_unit.XLGU"
    operator: "=="
    value: "Scotland"
```

The reasoning, which the implementation should not silently overturn:
`geo_unit` is the established term across these repositories (~1,726
occurrences, against 0 for a bare `geo.` namespace), and the new path extends
an attribute the person already has — `geo_unit_id` is "this person's geo unit
id", so `geo_unit.XLGU` is "this person's geo unit at XLGU level". The sibling
term `geo_unit_level` already exists. `geography` was considered and rejected
because it is used almost exclusively for a *section or dataset* name (MAY's
`geography:` block, the world's `/geography/*` group) rather than for a person
attribute.

The consuming config, `my_june/configs/config_2020_covid/policies.yaml`, is
already written against this spelling.

The consuming config will need to express both "is in Scotland" (a single
XLGU) and "is in England" (a named list of the nine English XLGUs), so
list-valued matching via the existing `in` operator matters as much as
equality.

## Definition of done

`configs/*/policies.yaml` (and any other `SelectionCriterion` consumer) can
select people by an ancestor geographical unit at a named level — the
motivating case being an XLGU filter that picks out `Scotland`, `Wales`, or a
named list of the nine English regions — with the failure mode for a bad level
name or a bad unit name being loud rather than silent, and with the GB world
above as the verification target.

## Out of scope

Writing the COVID-19 policy timeline itself. That work lives in
`my_june/configs/config_2021/policies.yaml` and is blocked on this.
