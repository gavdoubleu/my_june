# 4. Stay-away Measures select by primary-activity venue, never by venue gate

Date: 2026-12-04

## Status

Accepted

## Context

Working from home, furlough, and closing schools and universities were encoded
as temporal Policies overriding `primary_activity` and `commute`, with a
[venue gate](../../CONTEXT.md) on the workplace or school
(`override_venue_types: ["company", "office"]` and similar). The intent was
that people sent home would not still travel to a workplace they never reach.

The engine tests a venue gate against the venue the person **occupies in the
current slot** (`PolicyAction::passesVenueGate`, JUNE2 `slim-events-output`
4589299). In the gb_2020 world every commute occupies a `bus_line`, `tube_line`
or `train_line`, so the gate never passed in a commute slot and the commute
override never fired. About 2.45M office commuters kept travelling through
every lockdown, at the full compliance rate of the Policy that had sent them
home. The `primary_activity` half worked, because there the occupied venue is
the workplace.

## Considered options

- **Engine change**: a gate mode that tests the person's primary-activity
  venue instead of the occupied one. Rejected: it needs engine work for a
  problem the existing selector already solves.
- **A second, commute-only Policy**: rejected. Compliance is drawn per person
  per Policy, so the two halves would be drawn independently, and some people
  would stay home but still commute, or the reverse.

## Decision

A Measure that keeps people away from their workplace or place of study is
stated with a **primary-activity-venue selector**
(`applies_to: activities.primary_activity.venue_type == <type>`) and no venue
gate. The selector is a fixed fact about the person, so one compliance draw
covers every activity tied to that place, commute included.

Venue gates stay the right tool for closing places people *visit* (pubs, gyms,
cinemas, care-home visits).

## Consequences

- The selector supports only `==` on venue-type names, and criteria are ANDed,
  so "office or company" cannot be written as one Policy. Each venue type that
  people actually have as their primary venue needs its own Policy. Of the
  workplace and study types, gb_2020 has only `office`, `classroom` and
  `uni_groups_by_year` as anyone's primary venue; `company`, `school` and
  `university` exist as types but are nobody's primary venue. (Amended
  2026-12-04: in gb_2020 some workers' primary venue is a leisure type:
  `pub`, `gym`, `cinema` or `grocery`. Pub, gym and cinema staff are sent home
  by their own per-type Policies, the `*_staff_home_*` Policies in the 2020
  config.)
- A selector naming a type that exists but that nobody has as their primary
  venue loads cleanly and reaches no one. `scripts/build_world_workforce_by_xlgu.py`
  fails when a selector value reaches zero people in the run world.
- `scripts/check_away_from_work_policies.py` refuses a venue gate on any
  temporal Policy that overrides `primary_activity` or `commute`, and requires
  such a Policy (other than an override of everything, such as shielding) to
  carry a primary-activity-venue selector.
- The away-from-work denominator M is defined by the same venue types as the
  selector, so the derivation and the Policies cannot drift apart.
