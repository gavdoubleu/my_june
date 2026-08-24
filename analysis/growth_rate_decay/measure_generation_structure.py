"""Test the synchronised-cohort hypothesis for the pre-policy growth-rate decay.

Reads events/infections from one sweep arm and separates the two mechanisms
that can make the log-slope r fall while nothing acts on transmission:

  (a) the per-infector reproduction number R falls over calendar time
      -> something IS suppressing transmission; the hypothesis fails.
  (b) R holds flat while the age-of-infection distribution relaxes out of a
      synchronised seed cohort -> the early r is a transient; hypothesis holds.

Outputs, per day from the arm's start_date:
  - daily incidence and 7-day-smoothed log-slope r
  - cohort R: mean offspring of infectors infected on that day
  - generation interval mean/SD by infector cohort day
  - share of incidence attributable to seeded (Ignition) infectors
"""

import argparse
from pathlib import Path

import h5py
import numpy as np


def load_infections(run_dir: Path) -> np.ndarray:
    with h5py.File(run_dir / "simulation_events.h5", "r") as handle:
        return handle["events/infections"][:]


def daily_counts(times: np.ndarray, num_days: int) -> np.ndarray:
    return np.bincount(times.astype(int), minlength=num_days)[:num_days]


def smoothed_log_slope(daily: np.ndarray, window: int = 7) -> np.ndarray:
    """r on each day from a log-linear fit over the centred `window` days."""
    half = window // 2
    slopes = np.full(len(daily), np.nan)
    day_offsets = np.arange(-half, half + 1)
    for day in range(half, len(daily) - half):
        counts = daily[day - half : day + half + 1]
        if np.any(counts <= 0):
            continue
        slopes[day] = np.polyfit(day_offsets, np.log(counts), 1)[0]
    return slopes


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--last-day", type=int, default=45)
    arguments = parser.parse_args()

    infections = load_infections(arguments.run_dir)
    person_id = infections["person_id"]
    infector_id = infections["infector_id"]
    time = infections["time"]
    source = infections["source"]

    num_days = arguments.last_day + 1
    in_window = time < num_days
    print(f"total infections {len(time):,}; in first {num_days} days "
          f"{in_window.sum():,}")
    print("source codes in window:",
          dict(zip(*np.unique(source[in_window], return_counts=True))))
    print("infector_id < 0 in window:", int((infector_id[in_window] < 0).sum()))

    # infection time of every person, to look up an infector's own infection
    infection_time_of = {}
    for identifier, infection_time in zip(person_id, time):
        infection_time_of.setdefault(int(identifier), float(infection_time))

    daily = daily_counts(time[in_window], num_days)
    slope = smoothed_log_slope(daily.astype(float))

    # offspring of each infector, bucketed by the infector's own infection day
    is_transmitted = infector_id >= 0
    parent_day = np.full(len(time), -1)
    generation_interval = np.full(len(time), np.nan)
    for index in np.flatnonzero(is_transmitted & (time < num_days + 30)):
        parent_time = infection_time_of.get(int(infector_id[index]))
        if parent_time is None:
            continue
        parent_day[index] = int(parent_time)
        generation_interval[index] = time[index] - parent_time

    # denominator: everyone infected on day d (seeded or transmitted)
    infected_on_day = daily_counts(time[time < num_days], num_days)

    print("\n day  incidence      r   cohort_R  gen_mean  gen_sd  n_parents")
    for day in range(num_days):
        offspring = parent_day == day
        num_offspring = int(offspring.sum())
        num_parents = infected_on_day[day]
        cohort_r = num_offspring / num_parents if num_parents else np.nan
        intervals = generation_interval[offspring]
        print(f"{day:4d} {daily[day]:10d} {slope[day]:7.3f} {cohort_r:9.3f} "
              f"{np.nanmean(intervals) if num_offspring else np.nan:9.2f} "
              f"{np.nanstd(intervals) if num_offspring else np.nan:7.2f} "
              f"{num_parents:10d}")


if __name__ == "__main__":
    main()
