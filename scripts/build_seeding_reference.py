"""Derive the reference tables behind the February-2020 seeding schedule.

Reads the GB world file and the COVID-19 infection outcome rates, and writes
three CSVs under data/:

  gb_world_demography_by_xlgu.csv        age x sex headcount per XLGU
  infection_fatality_by_age_sex.csv      nominal vs realised fatal probability
  infection_fatality_by_xlgu.csv         per-XLGU effective IFR and its inverse

"Nominal" is the sum of the three fatal columns in the outcome rates CSV.
"Realised" is what the engine actually samples: Infection::computeTrajectoryRates
renormalises the eight trajectory weights only when they sum above 1.0001 and
does not clamp negatives, then sampleTrajectoryIndex walks the cumulative sum in
disease.yaml trajectory order, falling back to index 0. The two diverge by up to
25% in the oldest bands. See docs/missions/mission_outcome_rates_interpretation.md.

Usage:  python3 scripts/build_seeding_reference.py [world.h5]
"""

import csv
import sys
from pathlib import Path

import h5py
import numpy as np

REPO = Path(__file__).resolve().parent.parent
DEFAULT_WORLD = "/home/gavin/Documents/MAY2/MAY/output/2021/world_state_gb_2021.h5"
RATES_CSV = REPO / "data" / "data" / "infection_outcome_rates_covid19.csv"
OUT_DIR = REPO / "data"

# Trajectory order in configs/config_2020_covid/disease.yaml. Selection walks
# this order, so it decides which outcomes lose mass when the weights overflow.
TRAJECTORY_ORDER = ["asymptomatic", "mild", "severe", "hospital", "icu",
                    "home_ifr", "hospital_ifr", "icu_ifr"]
FATAL_INDICES = {5, 6, 7}
FATAL_COLUMNS = ("home_ifr", "hospital_ifr", "icu_ifr")
SEX_CODES = {0: "male", 1: "female"}


def realised_fatal_probability(row):
    """Probability the engine assigns to a fatal trajectory for this row."""
    rates = [float(row[key]) for key in TRAJECTORY_ORDER]
    total = sum(rates)
    if total > 1.0001:
        rates = [rate / total for rate in rates]

    probability = [0.0] * len(rates)
    cumulative = 0.0
    previous = 0.0
    for index, rate in enumerate(rates):
        cumulative += rate
        low = min(max(previous, 0.0), 1.0)
        high = min(max(cumulative, 0.0), 1.0)
        probability[index] += max(0.0, high - low)
        previous = cumulative
    # sampleTrajectoryIndex returns 0 when nothing on the walk triggers
    probability[0] += max(0.0, 1.0 - sum(probability))
    return sum(probability[i] for i in FATAL_INDICES)


def load_outcome_rates():
    bands, nominal, realised = [], {}, {}
    for row in csv.DictReader(open(RATES_CSV)):
        low, high = (int(part) for part in row["filter.age"].split("-"))
        sex = row["filter.sex"]
        if (low, high) not in bands:
            bands.append((low, high))
        nominal[(low, high, sex)] = sum(float(row[col]) for col in FATAL_COLUMNS)
        realised[(low, high, sex)] = realised_fatal_probability(row)
    return bands, nominal, realised


def load_world_population(world_path):
    """Return (ages, sexes, xlgu_name_per_person) for every person in the world."""
    world = h5py.File(world_path, "r")

    level_names = [name.decode() if isinstance(name, bytes) else name
                   for name in world["metadata/registries/geo_levels"][:]]
    xlgu_level = level_names.index("XLGU")

    unit_ids = world["geography/ids"][:]
    unit_levels = world["geography/levels"][:]
    unit_parents = world["geography/parent_ids"][:]
    unit_names = [name.decode() if isinstance(name, bytes) else name
                  for name in world["metadata/names/geography"][:]]

    highest_id = int(unit_ids.max())
    parent_of = np.full(highest_id + 1, -1, dtype=np.int32)
    level_of = np.full(highest_id + 1, 255, dtype=np.uint8)
    name_of = {}
    for position, unit_id in enumerate(unit_ids):
        parent_of[unit_id] = unit_parents[position]
        level_of[unit_id] = unit_levels[position]
        name_of[int(unit_id)] = unit_names[position]

    # Walk every unit up to its XLGU ancestor. The GB hierarchy is four deep,
    # so this converges immediately; the loop bound only guards malformed input.
    ancestor = np.where(level_of == xlgu_level,
                        np.arange(highest_id + 1), -1).astype(np.int32)
    unresolved = (ancestor == -1) & (level_of != 255)
    for _ in range(10):
        if not unresolved.any():
            break
        parents = parent_of[np.arange(highest_id + 1)]
        newly = unresolved & (parents >= 0) & (ancestor[np.clip(parents, 0, highest_id)] >= 0)
        ancestor[newly] = ancestor[parents[newly]]
        unresolved = unresolved & ~newly
    if unresolved.any():
        raise RuntimeError(f"{int(unresolved.sum())} geo units have no XLGU ancestor")

    ages = world["population/ages"][:]
    sexes = world["population/sexes"][:]
    person_xlgu = ancestor[world["population/geo_unit_ids"][:]]
    return ages, sexes, person_xlgu, name_of


def main():
    world_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_WORLD
    bands, nominal, realised = load_outcome_rates()
    ages, sexes, person_xlgu, name_of = load_world_population(world_path)

    oldest_band_start = bands[-1][0]
    xlgu_ids = sorted({int(x) for x in np.unique(person_xlgu) if x >= 0})
    print(f"{len(ages):,} people across {len(xlgu_ids)} XLGUs")

    counts = {}
    for xlgu_id in xlgu_ids:
        in_xlgu = person_xlgu == xlgu_id
        for (low, high) in bands:
            # The oldest band absorbs anyone above it, so nobody is dropped.
            in_band = (ages >= low) if low == oldest_band_start else ((ages >= low) & (ages <= high))
            for code, sex in SEX_CODES.items():
                counts[(xlgu_id, low, high, sex)] = int((in_xlgu & in_band & (sexes == code)).sum())

    OUT_DIR.mkdir(exist_ok=True)

    with open(OUT_DIR / "gb_world_demography_by_xlgu.csv", "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["xlgu", "age_low", "age_high", "sex", "people"])
        for xlgu_id in xlgu_ids:
            for (low, high) in bands:
                for sex in SEX_CODES.values():
                    writer.writerow([name_of[xlgu_id], low, high, sex,
                                     counts[(xlgu_id, low, high, sex)]])

    with open(OUT_DIR / "infection_fatality_by_age_sex.csv", "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["age_low", "age_high", "sex", "ifr_nominal",
                         "ifr_realised", "realised_over_nominal"])
        for (low, high) in bands:
            for sex in SEX_CODES.values():
                nom = nominal[(low, high, sex)]
                rea = realised[(low, high, sex)]
                writer.writerow([low, high, sex, f"{nom:.8f}", f"{rea:.8f}",
                                 f"{(rea / nom if nom else 0):.4f}"])

    with open(OUT_DIR / "infection_fatality_by_xlgu.csv", "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["xlgu", "population", "share_70_plus", "ifr_nominal",
                         "ifr_realised", "infections_per_death"])
        for xlgu_id in xlgu_ids:
            keys = [(low, high, sex) for (low, high) in bands for sex in SEX_CODES.values()]
            population = sum(counts[(xlgu_id,) + key] for key in keys)
            over_70 = sum(counts[(xlgu_id,) + key] for key in keys if key[0] >= 70)
            nom = sum(counts[(xlgu_id,) + key] * nominal[key] for key in keys) / population
            rea = sum(counts[(xlgu_id,) + key] * realised[key] for key in keys) / population
            writer.writerow([name_of[xlgu_id], population, f"{over_70 / population:.5f}",
                             f"{nom:.6f}", f"{rea:.6f}", f"{1.0 / rea:.2f}"])

    print(f"wrote 3 CSVs to {OUT_DIR}")


if __name__ == "__main__":
    main()
