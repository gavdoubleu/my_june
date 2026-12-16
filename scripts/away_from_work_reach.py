"""Who the away-from-work Policies can reach, defined once.

The away_from_work_* and wfh_* Policies select Normal workers by
`activities.primary_activity.venue_type == MOVABLE_VENUE_TYPE`
(docs/adr/0004), and the rate derivation's M counts exactly those workers.
Both scripts/build_world_workforce_by_xlgu.py and
scripts/check_away_from_work_policies.py read this, so the two cannot drift.

The engine compares venue-type names with == only, so this is one type, not a
list. In both GB worlds the company venue type is nobody's primary venue.
"""

PRIMARY_VENUE_SELECTOR = "activities.primary_activity.venue_type"
MOVABLE_VENUE_TYPE = "office"
