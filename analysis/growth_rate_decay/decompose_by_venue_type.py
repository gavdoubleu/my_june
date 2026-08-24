"""Decompose the falling cohort R by the venue type each infection happened in.

If the decay is one setting saturating (households around the seeds), the fall
is confined to that venue type. If every setting decays together, the cause is
global to the engine, not local depletion.
"""

import argparse
from collections import defaultdict
from pathlib import Path

import h5py
import numpy as np


def venue_types_for(run_dir: Path, wanted: np.ndarray) -> dict[int, str]:
    """Map venue_id -> type, reading the 33M-row venue table in chunks."""
    wanted_set = set(int(identifier) for identifier in wanted)
    mapping: dict[int, str] = {}
    with h5py.File(run_dir / "simulation_events.h5", "r") as handle:
        venues = handle["lookups/venues"]
        chunk = 2_000_000
        for start in range(0, len(venues), chunk):
            block = venues[start : start + chunk]
            for venue_id, venue_type in zip(block["venue_id"], block["type"]):
                identifier = int(venue_id)
                if identifier in wanted_set:
                    mapping[identifier] = venue_type.decode()
            if len(mapping) == len(wanted_set):
                break
    return mapping


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--last-day", type=int, default=45)
    arguments = parser.parse_args()

    with h5py.File(arguments.run_dir / "simulation_events.h5", "r") as handle:
        infections = handle["events/infections"][:]

    time = infections["time"]
    in_window = time < arguments.last_day + 1
    window = infections[in_window]

    unique_venues = np.unique(window["venue_id"])
    print(f"{len(window):,} infections in window across "
          f"{len(unique_venues):,} venues")
    type_of_venue = venue_types_for(arguments.run_dir, unique_venues)

    infection_time_of = {}
    for identifier, infection_time in zip(
        infections["person_id"], infections["time"]
    ):
        infection_time_of.setdefault(int(identifier), float(infection_time))

    # offspring counts split by venue type, bucketed by infector's own day
    offspring = defaultdict(lambda: defaultdict(int))
    horizon = arguments.last_day + 31
    for infector, infection_time, venue_id in zip(
        infections["infector_id"], time, infections["venue_id"]
    ):
        if infector < 0 or infection_time >= horizon:
            continue
        parent_time = infection_time_of.get(int(infector))
        if parent_time is None or parent_time >= arguments.last_day + 1:
            continue
        venue_type = type_of_venue.get(int(venue_id), "unknown")
        offspring[int(parent_time)][venue_type] += 1

    parents_on_day = np.bincount(
        time[in_window].astype(int), minlength=arguments.last_day + 1
    )

    venue_types = sorted({t for day in offspring.values() for t in day})
    header = "".join(f"{name[:11]:>12}" for name in venue_types)
    print(f"\n day  n_parents{header}   total_R")
    for day in range(arguments.last_day + 1):
        if not parents_on_day[day]:
            continue
        counts = offspring[day]
        rates = [counts.get(name, 0) / parents_on_day[day]
                 for name in venue_types]
        row = "".join(f"{rate:12.3f}" for rate in rates)
        print(f"{day:4d} {parents_on_day[day]:10d}{row} {sum(rates):9.3f}")


if __name__ == "__main__":
    main()
