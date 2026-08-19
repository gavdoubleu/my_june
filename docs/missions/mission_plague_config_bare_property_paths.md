# Mission: bare person-property paths in the plague configs

## The problem

The `config_plague*` configs select people on bare person-property names —
`occupation`, `num_travel_days`, `num_sailing_days` — where
`SelectionCriterion` requires the `properties.` namespace. The recognised
forms are:

- `age`, `sex`, `geo_unit_id`, `id`, `is_alive`
- `properties.<name>`
- `activities.<name>.length`, `activities.<name>.venue_type`
- `networks.<name>.length`, `partner_in_network(<name>)`
- `geo_unit.<LEVEL>` (added on JUNE2 branch `geo_level_selection`)

A bare name matches none of these, so until now it left `cached_type ==
UNKNOWN` and evaluated **false for every person**: the filter selected nobody
and the block it guarded quietly did nothing.

JUNE2 commit `08bde0c` ("Address people by an ancestor geographical unit")
routed all eight criterion-resolution sites through
`SelectionCriterion::resolveOrThrow`, so the same paths now abort at config
load with a message naming the block. **Those configs therefore no longer
load.** The change surfaced the defect; it did not cause it.

## Why it matters

Two distinct consequences, and only one of them is cosmetic.

**Live, and wrong today.** `policies.yaml` line 40 gates the
freeze-in-place symptom policy on `num_travel_days > 0`. Nothing else selects
its population. So the policy that is supposed to freeze severely ill
travellers where they stand has never applied to anyone, in every plague run
to date. Every result produced from these configs carries that.

**Dead fallback.** The `selection:` blocks in `schedules.yaml` (`merchant`,
`traveller`, `sailor`) are the documented CSV-absent fallback — the file's own
comment says "falls back to explicit `occupation == merchant` property if the
CSV is absent". `schedules.csv` is present, is wired up via
`schedule_csv:`, and already spells the filters correctly
(`filter.properties.num_travel_days`, `filter.properties.num_sailing_days`).
Schedule assignment has therefore always come from the CSV, and these blocks
have never been reached in a way that mattered. They still have to stop
failing the load.

## What is true today (verified)

- `schedules.csv` header:
  `filter.sex, filter.age, filter.properties.num_travel_days, filter.properties.num_sailing_days, schedule.merchant, schedule.standard_worker, schedule.traveller, schedule.sailor`
  — the correct namespaced form, in the file that does the real work.
- `schedules.yaml:22` (`config_plague`) sets
  `schedule_csv: "configs/config_plague/schedules.csv"`. Every plague variant
  points at that same path, including the two variants that carry no
  `schedules.csv` of their own (`config_plague_fitting`,
  `config_plague_fitting_short`).
- No plague config uses `properties.<name>` in a live criterion anywhere; the
  only occurrences are in the CSV and in commented-out policy examples
  (`policies.yaml:214`).

## Affected files

Representative offending lines in `configs/config_plague/`; the other variants
repeat the same four sites at shifted line numbers.

| File | Line | Path used | Kind |
| --- | --- | --- | --- |
| `policies.yaml` | 40 | `num_travel_days` | live `applies_to` |
| `schedules.yaml` | 348 | `occupation` | fallback `selection` (merchant) |
| `schedules.yaml` | 448 | `num_sailing_days` | fallback `selection` (sailor) |
| `schedules.yaml` | 2959 | `num_travel_days` | fallback `selection` (traveller) |

Variants to fix — `JUNE2/configs/`: `config_plague`, `config_plague_dummy`,
`config_plague_fitted`, `config_plague_fitted_2`, `config_plague_fitted_3`,
`config_plague_fitted_sparse`, `config_plague_fitting`,
`config_plague_fitting_short`, `config_plague_norat`, `config_plague_pneu`.
And `my_june/configs/`: `config_plague`, `config_plague_fitted`.

## Do not touch

`hop_on_activity:` entries carry a `property:` key too
(`schedules.yaml:466`, `:2979`), e.g.

```yaml
hop_on_activity:
  begin_sailing:
    property: "num_sailing_days"
    schedule_template: "sailing_{value}day_trip"
```

That is the property-dispatch schema, not a `SelectionCriterion`. It reads a
person property directly and a bare name is correct there. Namespacing it
would break working behaviour.

Nor are the `.yaml~` editor backups in scope.

## Constraints and hazards worth knowing

- **Fixing the policy filter changes results.** Prefixing
  `policies.yaml:40` switches the freeze-in-place policy on for the traveller
  population for the first time. That is a modelling change, not a config
  typo fix, and any fitted parameters in `config_plague_fitted*` were fitted
  without it.
- **Fixing the schedule fallbacks should change nothing**, because the CSV
  wins. If a run's schedule mix shifts after the change, the CSV is not
  matching every person and the fallback is doing real work — investigate
  rather than accept.
- **`occupation` needs a value registry.** `properties.occupation ==
  "merchant"` interns the target against
  `world.person_property_value_registries`; a world that stores occupation
  without a registry will intern nothing. Worth confirming against the plague
  world before assuming the prefixed form works.
- `resolveOrThrow` now also rejects an unsupported operator and a
  `properties.<name>` the world does not carry, so a fix that names a
  property absent from the plague world fails loudly too. Check the world's
  property names, not just the spelling.
- The two `_fitting*` variants have no `schedules.csv` of their own, so the
  fallback `selection:` blocks may be the only assignment path there. Confirm
  before treating those blocks as dead.

## Definition of done

Every `config_plague*` variant in both repos loads against the plague world
on the current JUNE2 `main`; every live filter names `properties.<name>`; the
freeze-in-place policy's new coverage is deliberate and recorded; and a short
run of `config_plague` reproduces the previous schedule mix (proving the
fallback blocks were indeed dead).

## Out of scope

The `SelectionCriterion` engine itself — the recognised forms and the
fail-loud behaviour are as intended. Any wish to accept a bare property name
as sugar for `properties.<name>` is a separate argument, and would reopen
exactly the silent-no-op class of bug this mission exists to clean up.
