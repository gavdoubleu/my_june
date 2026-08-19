# 1. Encode nation divergence as filters on shared policies

Date: 2026-08-18

## Status

Accepted

## Context

`configs/config_2021/policies.yaml` must reproduce UK COVID-19 interventions
for the [wave window](../../CONTEXT.md) of Feb–Jul 2020. UK health policy is
devolved, so England, Wales and Scotland ran different timetables — but only
from roughly 10 May onward. Everything up to and including the 23 March
national lockdown was genuinely UK-wide.

Three constraints shaped the choice:

- The engine caps temporal policies at **32**. `Person::applicable_temporal_policy_mask`
  is a `uint32_t` and the evaluation loop shifts `1u << i`, with no guard
  above 32 (`JUNE2/include/core/types.h:236`, `JUNE2/src/epidemiology/policy.cpp:204`).
- Temporal policies **layer**: the loop returns on the first active policy
  whose action applies, and actions are gated by activity *and* venue type, so
  policies covering different venues coexist without interfering.
- Compliance is **latched per policy for that policy's lifetime**, cleared only
  when the policy goes inactive. Splitting one measure into more policies makes
  people redraw their compliance at each boundary.

The alternative considered was a separate block of policies per nation running
the full timeline.

## Decision

One policy per (measure × period), with nation expressed as an `applies_to`
filter on the ancestor XLGU. Policies are duplicated across nations **only for
periods where the nations actually diverged**; the Feb–March period is written
once, UK-wide.

Wales is treated as its own nation throughout, not bundled with England.

## Consequences

The Feb–March lockdown reads as what it was — a single UK-wide measure — rather
than as three coincidentally identical rules. Total policy count lands near 17,
leaving headroom under the cap of 32.

Because policies are ordered and the first match wins, **file order carries
meaning**. Any two policies targeting the same activity and venue type must be
ordered deliberately; the later one is dead code.

Treating Wales separately costs roughly three extra policies but avoids
misrepresenting May–July, which is the majority of the post-peak window.

This depends on a filter that can address a person's ancestor geographical
unit. No such filter exists yet: `SelectionCriterion` only compares a person's
own SGU-level `geo_unit_id`. Adding a `geo_unit.<LEVEL>` property path to JUNE2 is
a prerequisite, briefed in `docs/missions/mission_geo_level_selection_criterion.md`.

The rejected per-nation-block alternative was not merely more verbose — it
would have tripled the pre-divergence period for no modelling benefit and
landed at or past the 32-policy cap, where failure is silent.
