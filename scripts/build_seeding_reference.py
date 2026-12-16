"""Derive the reference tables behind the February-2020 seeding schedule.

Reads the GB world file and the COVID-19 infection outcome rates, and writes
four CSVs under data/:

  gb_world_demography_by_xlgu.csv        age x sex headcount per XLGU
  infection_fatality_by_age_sex.csv      nominal vs realised fatal probability
  infection_fatality_by_xlgu.csv         per-XLGU effective IFR and its inverse
  xlgu_outcome_row_headcount.csv         people per XLGU x outcome rates row

The fourth table is the joint distribution the other three summarise away, and
it exists so that reweighting the IFR by an attack-rate profile needs no world
file. `infection_fatality_by_xlgu.csv` weights each XLGU's rows by headcount
alone, which asserts a flat attack rate across age and residence; carrying
counts[xlgu, row] lets a consumer apply any profile over the same key. See
data/infection_attack_profile.csv.

"Nominal" is the sum of the three fatal columns in the outcome rates CSV.
"Realised" is what the engine actually samples: Infection::computeTrajectoryRates
renormalises the eight trajectory weights only when they sum above 1.0001 and
does not clamp negatives, then sampleTrajectoryIndex walks the cumulative sum in
disease.yaml trajectory order, falling back to index 0. On the rebuilt table the
two agree, because every row sums to 1 and nothing is negative; they diverged by
up to 25% in the oldest bands on the table it replaces. See
docs/missions/mission_outcome_rates_interpretation.md.

People are matched to outcome rows the way the engine matches them - first to
last, first match wins - rather than by age and sex alone. The table now keys on
residence venue type and XLGU as well, and reading only filter.age would collide
the two care home rows per sex, enter 65-120 as a band overlapping 65-69 upward,
and give residents general-population rates.

Usage:  python3 scripts/build_seeding_reference.py [world.h5]
"""

import csv
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import outcome_rates_table
import world_readout

REPO = Path(__file__).resolve().parent.parent
DEFAULT_WORLD = "/home3/klcn31/Work/MAY/my_2020/my_2020/output/gb_2020/world_state_gb_2020.h5"
RATES_CSV = REPO / "data" / "data" / "infection_outcome_rates_covid19.csv"
OUT_DIR = REPO / "data"

# Trajectory order in configs/config_2020_covid/disease.yaml. Selection walks
# this order, so it decides which outcomes lose mass when the weights overflow.
TRAJECTORY_ORDER = ["asymptomatic", "mild", "severe", "hospital", "icu",
                    "home_ifr", "hospital_ifr", "icu_ifr"]
FATAL_INDICES = {5, 6, 7}
FATAL_COLUMNS = ("home_ifr", "hospital_ifr", "icu_ifr")
SEX_CODES = world_readout.SEX_CODES


def realised_fatal_probability(rates):
    """Probability the engine assigns to a fatal trajectory for this row."""
    weights = [rates[key] for key in TRAJECTORY_ORDER]
    total = sum(weights)
    if total > 1.0001:
        weights = [weight / total for weight in weights]

    probability = [0.0] * len(weights)
    cumulative = 0.0
    previous = 0.0
    for index, weight in enumerate(weights):
        cumulative += weight
        low = min(max(previous, 0.0), 1.0)
        high = min(max(cumulative, 0.0), 1.0)
        probability[index] += max(0.0, high - low)
        previous = cumulative
    # sampleTrajectoryIndex returns 0 when nothing on the walk triggers
    probability[0] += max(0.0, 1.0 - sum(probability))
    return sum(probability[i] for i in FATAL_INDICES)


def main():
    world_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_WORLD
    rows = outcome_rates_table.load_rows(RATES_CSV)
    nominal = np.array([sum(row.rates[column] for column in FATAL_COLUMNS)
                        for row in rows])
    realised = np.array([realised_fatal_probability(row.rates) for row in rows])

    world = world_readout.open_world(world_path)
    people = world_readout.load_people(world)
    assigned = outcome_rates_table.assign_rows(
        rows, people, people.venue_type_names, people.xlgu_name_of)
    if (assigned < 0).any():
        raise SystemExit(f"{int((assigned < 0).sum()):,} people match no "
                         "outcome rates row")

    xlgu_ids = sorted({int(unit) for unit in np.unique(people.xlgu_ids)
                       if unit >= 0})
    xlgu_position = {unit_id: position
                     for position, unit_id in enumerate(xlgu_ids)}
    print(f"{len(people.ages):,} people across {len(xlgu_ids)} XLGUs")

    # people[xlgu, row], the only headcount any of the three tables needs.
    positions = np.array([xlgu_position[int(unit)] for unit in people.xlgu_ids],
                         dtype=np.int32)
    counts = np.bincount(positions * len(rows) + assigned,
                         minlength=len(xlgu_ids) * len(rows)
                         ).reshape(len(xlgu_ids), len(rows))

    # The demography table is residence-agnostic, so it bands on the
    # general-population rows only; residents are counted in their age band
    # like anyone else.
    bands = sorted({(row.age_low, row.age_high) for row in rows
                    if row.venue_type is None})
    OUT_DIR.mkdir(exist_ok=True)

    with open(OUT_DIR / "gb_world_demography_by_xlgu.csv", "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["xlgu", "age_low", "age_high", "sex", "people"])
        for unit_id in xlgu_ids:
            in_xlgu = people.xlgu_ids == unit_id
            for low, high in bands:
                in_band = (people.ages >= low) & (people.ages <= high)
                for code, sex in SEX_CODES.items():
                    writer.writerow([
                        people.xlgu_name_of[unit_id], low, high, sex,
                        int((in_xlgu & in_band & (people.sexes == code)).sum())])

    # One row per outcome rates row, not per age band: residence and geography
    # are part of the key now, and burying them would reintroduce the collision
    # this script was rewritten to remove.
    with open(OUT_DIR / "infection_fatality_by_age_sex.csv", "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["age_low", "age_high", "sex", "residence", "xlgu",
                         "people", "ifr_nominal", "ifr_realised",
                         "realised_over_nominal"])
        for index, row in enumerate(rows):
            people_here = int(counts[:, index].sum())
            writer.writerow([
                row.age_low, row.age_high, row.sex,
                row.venue_type or "any", row.xlgu or "any", people_here,
                f"{nominal[index]:.8f}", f"{realised[index]:.8f}",
                f"{(realised[index] / nominal[index] if nominal[index] else 0):.4f}"])

    # Read off ages, not off row.age_low: the care home rows span 65-120, so
    # deriving this from the key would drop every resident over 70.
    over_70_by_xlgu = np.bincount(positions[people.ages >= 70],
                                  minlength=len(xlgu_ids))
    with open(OUT_DIR / "infection_fatality_by_xlgu.csv", "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["xlgu", "population", "share_70_plus", "ifr_nominal",
                         "ifr_realised", "infections_per_death"])
        for position, unit_id in enumerate(xlgu_ids):
            here = counts[position]
            population = int(here.sum())
            nom = float((here * nominal).sum() / population)
            rea = float((here * realised).sum() / population)
            writer.writerow([people.xlgu_name_of[unit_id], population,
                             f"{over_70_by_xlgu[position] / population:.5f}",
                             f"{nom:.6f}", f"{rea:.6f}", f"{1.0 / rea:.2f}"])

    # counts[xlgu, row], long. The outcome rows are identified by their whole
    # key, residence and XLGU included, because age and sex alone do not
    # separate them — that collision is what the rewrite removed.
    with open(OUT_DIR / "xlgu_outcome_row_headcount.csv", "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["xlgu", "age_low", "age_high", "sex", "residence",
                         "rates_row_xlgu", "people", "ifr_realised"])
        for position, unit_id in enumerate(xlgu_ids):
            for index, row in enumerate(rows):
                people_here = int(counts[position, index])
                if not people_here:
                    continue
                writer.writerow([
                    people.xlgu_name_of[unit_id], row.age_low, row.age_high,
                    row.sex, row.venue_type or "any", row.xlgu or "any",
                    people_here, f"{realised[index]:.8f}"])

    print(f"wrote 4 CSVs to {OUT_DIR}")


if __name__ == "__main__":
    main()
