"""Are the student venues that carry early R saturating?

Reports, per day: the age profile of new infections, and for the two venue
types that dominate early R (student_dor, uni_groups_*) the number of distinct
venues involved and the cumulative attack rate inside them.
"""

import argparse
from collections import defaultdict
from pathlib import Path

import h5py
import numpy as np

STUDENT_TYPES = ("student_dormitory", "student_dor", "uni_groups",
                 "uni_groups_", "university_group")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--last-day", type=int, default=45)
    arguments = parser.parse_args()

    path = arguments.run_dir / "simulation_events.h5"
    with h5py.File(path, "r") as handle:
        infections = handle["events/infections"][:]
        summary = handle["lookups/population_summary"][:]

    time = infections["time"]
    in_window = time < arguments.last_day + 1
    window = infections[in_window]

    age_group_of = np.full(summary["person_id"].max() + 1, 255, dtype=np.uint8)
    age_group_of[summary["person_id"]] = summary["age_group"]
    population_by_age = np.bincount(summary["age_group"], minlength=256)

    print("age_group population share")
    for group in np.flatnonzero(population_by_age):
        print(f"{group:9d} {population_by_age[group]:10d} "
              f"{population_by_age[group] / len(summary):6.3f}")

    infected_age = age_group_of[window["person_id"]]
    print("\n day  n   " + "".join(f"{g:>7d}"
                                   for g in np.flatnonzero(population_by_age)))
    for day in range(arguments.last_day + 1):
        on_day = infected_age[window["time"].astype(int) == day]
        if not len(on_day):
            continue
        shares = [
            (on_day == group).sum() / len(on_day)
            for group in np.flatnonzero(population_by_age)
        ]
        print(f"{day:4d} {len(on_day):6d} "
              + "".join(f"{share:7.3f}" for share in shares))

    # venue saturation for the venue ids carrying the most early infections
    counts_by_venue = defaultdict(int)
    for venue_id in window["venue_id"]:
        counts_by_venue[int(venue_id)] += 1
    busiest = sorted(counts_by_venue.items(), key=lambda item: -item[1])[:15]
    print("\nbusiest venues in window (venue_id, infections):", busiest)


if __name__ == "__main__":
    main()
