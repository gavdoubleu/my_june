"""Check the away-from-work Policies in policies.yaml against their derivation.

The static checks of phase 4 in plans/regional-furlough-and-homeworking.md.
Reads only committed files; never opens the world. Fails on the first
mismatch, naming it.

Checks:

  - every away_from_work_<band>_<phase> compliance rate, date and XLGU list
    equals its row in away_from_work_derivation_first_wave.csv;
  - each band's phases tile 23 Mar - 31 Jul with no gap or overlap, and every
    world XLGU is in exactly one band;
  - no wfh_lockdown_* or wfh_relaxed_* Policy remains, and wfh_advisory_uk and
    wfh_hybrid_uk are present;
  - every geo_unit.XLGU name in any temporal Policy is in the world;
  - no temporal Policy overriding primary_activity or commute has a venue
    gate, and each selects by primary-activity venue instead (docs/adr/0004);
  - the away_from_work_* and wfh_* selectors name the venue type M counts
    (scripts/away_from_work_reach.py);
  - the header's temporal Policy counts match the file.

Also prints an upper bound on the temporal Policies one person can match,
by XLGU, ignoring non-geographic criteria. The engine allows 32.

Usage:  python3 scripts/check_away_from_work_policies.py
"""

import csv
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from away_from_work_reach import MOVABLE_VENUE_TYPE, PRIMARY_VENUE_SELECTOR

REPOSITORY = Path(__file__).resolve().parent.parent
POLICIES_PATH = REPOSITORY / "configs/config_2020_covid/policies.yaml"
SOURCES = REPOSITORY / "data/regional_adherence_evidence/sources"
DERIVATION_PATH = SOURCES / "away_from_work_derivation_first_wave.csv"
WORKFORCE_PATH = SOURCES / "world_workforce_by_xlgu.csv"

WINDOW_START = "2020-03-23"
WINDOW_END = "2020-07-31"
MAX_APPLICABLE_PER_PERSON = 32


def xlgu_values(criterion):
    value = criterion["value"]
    return value if isinstance(value, list) else [value]


def geographic_criterion(policy):
    return next((criterion for criterion in policy.get("applies_to", [])
                 if criterion["property"] == "geo_unit.XLGU"), None)


def primary_venue_selectors(policy):
    return [criterion for criterion in policy.get("applies_to", [])
            if criterion["property"] == PRIMARY_VENUE_SELECTOR]


def check_stay_away_shape(policy):
    """A Policy keeping people from their workplace or school (docs/adr/0004).

    A venue gate tests the venue occupied in the slot, and a commute occupies a
    transit venue, so a gated commute override never fires. Such Policies must
    select by primary-activity venue instead. Overrides of everything
    (shielding, "*") are exempt: they are ungated and select by other means.
    """
    activities = policy.get("override_activities", [])
    if activities == "*" or not {"primary_activity", "commute"} & set(activities):
        return
    name = policy["name"]
    for gate in ("override_venue_types", "exempt_venue_types"):
        assert gate not in policy, (
            f"{name}: overrides {activities} behind {gate}; a venue gate never "
            "reaches a commute - select by primary-activity venue "
            "(docs/adr/0004)")
    selectors = primary_venue_selectors(policy)
    assert len(selectors) == 1 and selectors[0]["operator"] == "==", (
        f"{name}: needs exactly one {PRIMARY_VENUE_SELECTOR} == <type> "
        "criterion (docs/adr/0004)")


def may_apply_in(policy, xlgu):
    criterion = geographic_criterion(policy)
    if criterion is None:
        return True
    inside = xlgu in xlgu_values(criterion)
    return inside if criterion["operator"] in ("in", "==") else not inside


def main():
    policies_text = POLICIES_PATH.read_text()
    temporal = yaml.safe_load(policies_text)["policies"]["temporal_policies"]
    by_name = {policy["name"]: policy for policy in temporal}
    with open(WORKFORCE_PATH) as handle:
        world_xlgus = {row["xlgu"] for row in csv.DictReader(handle)}

    stale = [name for name in by_name
             if name.startswith(("wfh_lockdown", "wfh_relaxed"))]
    assert not stale, f"stale Policies remain: {stale}"
    for kept in ("wfh_advisory_uk", "wfh_hybrid_uk"):
        assert kept in by_name, f"{kept} missing"

    phases_by_band = {}
    with open(DERIVATION_PATH) as handle:
        for row in csv.DictReader(handle):
            name = f"away_from_work_{row['band']}_{row['phase']}"
            assert name in by_name, f"{name} missing"
            policy = by_name[name]
            assert abs(policy["compliance_rate"] - float(row["rate"])) < 1e-12, (
                f"{name}: rate {policy['compliance_rate']} != table {row['rate']}")
            assert (policy["start_date"], policy["end_date"]) == (
                row["start_date"], row["end_date"]), f"{name}: dates"
            members = sorted(xlgu_values(geographic_criterion(policy)))
            assert members == sorted(row["member_xlgus"].split(";")), (
                f"{name}: XLGUs {members}")
            phases_by_band.setdefault(row["band"], []).append(
                (policy["start_date"], policy["end_date"], tuple(members)))

    covered = set()
    for band, phases in phases_by_band.items():
        phases.sort()
        assert phases[0][0] == WINDOW_START and phases[-1][1] == WINDOW_END, (
            f"{band}: does not span {WINDOW_START} - {WINDOW_END}")
        for earlier, later in zip(phases, phases[1:]):
            assert earlier[1] == later[0], f"{band}: gap or overlap at {earlier[1]}"
        members = set(phases[0][2])
        assert all(set(phase[2]) == members for phase in phases), (
            f"{band}: members differ between phases")
        assert not covered & members, f"{band}: XLGU in two bands"
        covered |= members
    assert covered == world_xlgus, f"XLGUs in no band: {world_xlgus - covered}"

    for policy in temporal:
        check_stay_away_shape(policy)
        if policy["name"].startswith(("away_from_work_", "wfh_")):
            value = primary_venue_selectors(policy)[0]["value"]
            assert value == MOVABLE_VENUE_TYPE, (
                f"{policy['name']}: selects {value!r}, but M counts "
                f"{MOVABLE_VENUE_TYPE!r} workers")

    for policy in temporal:
        criterion = geographic_criterion(policy)
        if criterion is not None:
            unknown = set(xlgu_values(criterion)) - world_xlgus
            assert not unknown, f"{policy['name']}: unknown XLGUs {unknown}"

    stated_counts = re.findall(
        r"symptom policies and (\d+)\s*(?:#\s*)?temporal policies", policies_text)
    stated_counts += re.findall(r"Temporal policies:\s*(\d+)", policies_text)
    assert len(stated_counts) == 2, f"header counts not found: {stated_counts}"
    for count in map(int, stated_counts):
        assert count == len(temporal), (
            f"header states {count} temporal Policies; file has {len(temporal)}")

    most_applicable = max(sum(may_apply_in(policy, xlgu) for policy in temporal)
                          for xlgu in world_xlgus)
    assert most_applicable <= MAX_APPLICABLE_PER_PERSON
    print(f"ok: {len(temporal)} temporal Policies; at most {most_applicable} "
          f"can apply to one person")
    return 0


if __name__ == "__main__":
    sys.exit(main())
