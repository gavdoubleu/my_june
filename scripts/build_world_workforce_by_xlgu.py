"""Count the GB world's workforce per XLGU, for the away-from-work Policies.

The world stage of docs/prd-regional-furlough-and-homeworking.md: the only step
that opens the world file. It writes one committed table that
scripts/build_regional_adherence_evidence.py build reads, so the evidence build
never needs the world. Run it rarely, when the world changes.

Per XLGU it counts:

  workers                   N: people with a non-empty work_mode
  home_workers              H: work_mode From_Home or Hybrid
  normal_office             M: work_mode Normal, primary_activity at an office
                               - what the Policies can move home
  normal_elsewhere          Normal workers whose primary_activity is at any
                            other venue type, or none; out of the Policies' reach
  normal_workers            all Normal workers

A Policy with compliance rate r on Normal office workers leaves a share
(H + r * M) / N of workers at home, which is what the rate derivation inverts.
The office venue type is MOVABLE_VENUE_TYPE in scripts/away_from_work_reach.py,
shared with the Policies' selector check.

Also fails if any primary-activity-venue selector in the 2020 policies file
names a venue type that is nobody's primary venue in this world: such a Policy
loads cleanly and silently reaches no one (docs/adr/0004).

Writes data/regional_adherence_evidence/sources/world_workforce_by_xlgu.csv.

Usage:  python3 scripts/build_world_workforce_by_xlgu.py [world.h5]
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import world_readout
from away_from_work_reach import MOVABLE_VENUE_TYPE, PRIMARY_VENUE_SELECTOR

REPO = Path(__file__).resolve().parent.parent
DEFAULT_WORLD = "/home3/klcn31/Work/MAY/my_2020/my_2020/output/gb_2020/world_state_gb_2020.h5"
OUT_PATH = (REPO / "data" / "regional_adherence_evidence" / "sources"
            / "world_workforce_by_xlgu.csv")

HOME_WORK_MODES = ("From_Home", "Hybrid")
NORMAL_WORK_MODE = "Normal"
POLICIES_PATH = REPO / "configs" / "config_2020_covid" / "policies.yaml"


def selected_primary_venue_types():
    """Venue types named by primary-activity-venue selectors in any Policy."""
    policies = yaml.safe_load(POLICIES_PATH.read_text())["policies"]
    return sorted({criterion["value"]
                   for kind in ("symptom_policies", "temporal_policies")
                   for policy in policies.get(kind) or []
                   for criterion in policy.get("applies_to", [])
                   if criterion["property"] == PRIMARY_VENUE_SELECTOR})


def count_per_xlgu(positions, mask, xlgu_count):
    return np.bincount(positions[mask], minlength=xlgu_count)


def main():
    world_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_WORLD
    world = world_readout.open_world(world_path)

    xlgu_ids, xlgu_name_of = world_readout.load_xlgu_ancestors(world)
    work_mode_codes, work_mode_names = world_readout.load_work_modes(world)
    print("work_mode values:", work_mode_names)
    for name in (NORMAL_WORK_MODE, *HOME_WORK_MODES):
        if name not in work_mode_names:
            raise SystemExit(f"work_mode {name!r} absent from the world")

    primary_types, venue_type_names, primary_rows = (
        world_readout.load_activity_venue_types(world, "primary_activity"))

    has_work_mode = np.isin(
        work_mode_codes,
        [code for code, name in enumerate(work_mode_names) if name])
    is_home = np.isin(work_mode_codes,
                      [work_mode_names.index(name) for name in HOME_WORK_MODES])
    is_normal = work_mode_codes == work_mode_names.index(NORMAL_WORK_MODE)
    has_primary = primary_types != world_readout.NO_RESIDENCE
    primary_counts = np.bincount(primary_types[has_primary],
                                 minlength=len(venue_type_names))
    unreached = [name for name in selected_primary_venue_types()
                 if name not in venue_type_names
                 or primary_counts[venue_type_names.index(name)] == 0]
    if unreached:
        raise SystemExit(f"selectors in {POLICIES_PATH.relative_to(REPO)} name "
                         f"venue types nobody has as primary venue: {unreached}")
    at_policy_venue = primary_types == venue_type_names.index(MOVABLE_VENUE_TYPE)

    multiple = int((is_normal & (primary_rows > 1)).sum())
    if multiple:
        print(f"warning: {multiple:,} Normal workers have more than one "
              "primary_activity row; the last one is used")

    unit_ids = sorted({int(unit) for unit in np.unique(xlgu_ids) if unit >= 0})
    position_of = np.full(int(max(unit_ids)) + 1, -1, dtype=np.int32)
    for position, unit_id in enumerate(unit_ids):
        position_of[unit_id] = position
    if (xlgu_ids < 0).any():
        raise SystemExit(f"{int((xlgu_ids < 0).sum()):,} people have no XLGU")
    positions = position_of[xlgu_ids]
    xlgu_count = len(unit_ids)

    table = pd.DataFrame({
        "xlgu": [xlgu_name_of[unit_id] for unit_id in unit_ids],
        "workers": count_per_xlgu(positions, has_work_mode, xlgu_count),
        "home_workers": count_per_xlgu(positions, is_home, xlgu_count),
        "normal_workers": count_per_xlgu(positions, is_normal, xlgu_count),
        "normal_office": count_per_xlgu(
            positions, is_normal & at_policy_venue, xlgu_count),
        "normal_elsewhere": count_per_xlgu(
            positions, is_normal & ~at_policy_venue, xlgu_count),
    })

    # Breakdown of where the out-of-reach Normal workers go, for the record.
    elsewhere_types = primary_types[is_normal & ~at_policy_venue]
    labels = venue_type_names + ["(none)"]
    elsewhere_types = np.where(elsewhere_types == world_readout.NO_RESIDENCE,
                               len(venue_type_names), elsewhere_types)
    breakdown = np.bincount(elsewhere_types, minlength=len(labels))
    print(f"Normal workers outside {MOVABLE_VENUE_TYPE}, by primary venue type:")
    for label, count in zip(labels, breakdown):
        if count:
            print(f"  {label:20s} {count:>12,}")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(OUT_PATH, index=False)
    print(table.to_string(index=False))
    totals = table.drop(columns="xlgu").sum()
    print(f"Normal elsewhere share, GB: "
          f"{totals.normal_elsewhere / totals.normal_workers:.4%}")
    print(f"wrote {OUT_PATH.relative_to(REPO)}")


if __name__ == "__main__":
    main()
