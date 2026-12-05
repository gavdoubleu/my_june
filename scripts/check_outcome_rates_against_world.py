"""Check the built outcome rates table against the world it will be run on.

Read-only, and deliberately outside scripts/build_outcome_rates.py: the table
is a pure function of the evidence databank, and reading the world into the
build would make a table of published evidence partly a readout of the world.

Four checks, in the order plans/rebuild-covid-outcome-rates.md sets them out:

  1. The care home rows match somebody. This is the reason the script exists.
     resolveOrThrow validates the geo path and throws on a bad XLGU name, but
     it does not validate venue types, so a mistyped `care_home` keeps
     target_code = -1, matches nobody, and raises nothing - every resident
     then falls through to the general-population rows with the rows still
     summing to 1.0, so the loader's sum check stays quiet too. Referred to
     the engine as mission-05.
  2. Every other row matches somebody, and nobody matches no row.
  3. World sex shares against the ONS mid-2020 England shares the table's 1.5x
     male IFR ratio is normalised on, and - the quantity that actually matters
     - how far that moves each band's mean IFR off Knock's published figure.
  4. Effective IFR, flat and population-weighted, which is what sizes the
     Ignitions.

Usage:  python3 scripts/check_outcome_rates_against_world.py [world.h5]
"""

import csv
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import outcome_rates_table
import world_readout

REPO = Path(__file__).resolve().parent.parent
DEFAULT_WORLD = "/home3/klcn31/Work/MAY/my_2020/my_2020/output/gb_2020/world_state_gb_2020.h5"
RATES_CSV = REPO / "data" / "data" / "infection_outcome_rates_covid19.csv"
ONS_CSV = (REPO / "data" / "infection_outcome_rates_evidence" / "sources"
           / "ons_mid2020_population_estimates"
             "_england_by_single_year_of_age_and_sex.csv")

# Whole-world resident count, and the part of it the 65-120 care home rows can
# reach. The remainder is the under-65 residents the plan records as a known
# gap: they draw general-population rates, and at 3% of residents against ONS's
# 17% this world under-represents working-age homes.
#
# Counted the way the engine counts, off each person's residence activity.
# Walking care home venues' subset-0 membership instead gives 328,048, eight
# more; the engine reads activities.residence.venue_type, so the smaller number
# is the one that decides which rows fire. Measured on gb_2020 (2026-12-05);
# gb_2021 held 328,054 and 10,316.
EXPECTED_CARE_HOME_RESIDENTS = 328_040
EXPECTED_RESIDENTS_UNDER_65 = 10_302

# The sex shares are a means to an end. What must hold is that the simulated
# band mean still returns Knock's published IFR, so the tolerance is set on
# that and not on the share itself.
BAND_IFR_TOLERANCE = 0.02
MALE_IFR_RATIO = 1.5
FATAL_COLUMNS = ("home_ifr", "hospital_ifr", "icu_ifr")
ENGLAND_EXCLUDES = ("Scotland", "Wales")


def ons_male_share_by_band(bands):
    counts = Counter()
    with open(ONS_CSV, newline="") as handle:
        for row in csv.DictReader(handle):
            age = int(row["age_low"])
            band = next((b for b in bands if b[0] <= age <= b[1]), None)
            if band is not None:
                counts[(band, row["sex"])] += int(row["people"])
    return {band: counts[(band, "males")]
                  / (counts[(band, "males")] + counts[(band, "females")])
            for band in bands
            if counts[(band, "males")] + counts[(band, "females")]}


def band_mean_scale(world_share, ons_share):
    """How far a band's mean IFR moves when world sex shares replace ONS ones.

    The rates are normalised on the ONS share, so the mean the engine realises
    is (world male share x 1.5 + world female share) / the same on ONS shares.
    """
    realised = world_share * MALE_IFR_RATIO + (1.0 - world_share)
    intended = ons_share * MALE_IFR_RATIO + (1.0 - ons_share)
    return realised / intended


def main():
    world_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_WORLD
    rows = outcome_rates_table.load_rows(RATES_CSV)
    print(f"{len(rows)} rows in {RATES_CSV.name}")

    world = world_readout.open_world(world_path)
    people = world_readout.load_people(world)
    print(f"{len(people.ages):,} people in {world_path}")

    assigned = outcome_rates_table.assign_rows(
        rows, people, people.venue_type_names, people.xlgu_name_of)
    per_row = np.bincount(assigned[assigned >= 0], minlength=len(rows))
    failures = []

    print("\n-- every row matches somebody --")
    for index, row in enumerate(rows):
        flag = "" if per_row[index] else "   <- MATCHES NOBODY"
        print(f"  {row.label():44s} {per_row[index]:>10,}{flag}")
        if not per_row[index]:
            failures.append(f"row '{row.label()}' matches nobody")
    unmatched = int((assigned < 0).sum())
    print(f"  {'people matching no row':44s} {unmatched:>10,}")
    if unmatched:
        failures.append(f"{unmatched:,} people match no row at all")

    print("\n-- care home rows reach the residents --")
    is_resident = (people.residence_types
                   == people.venue_type_names.index("care_home"))
    residents = int(is_resident.sum())
    matched = int(per_row[[i for i, row in enumerate(rows)
                           if row.venue_type == "care_home"]].sum())
    under_65 = residents - matched
    print(f"  residents in the world          {residents:>10,} "
          f"(expected {EXPECTED_CARE_HOME_RESIDENTS:,})")
    print(f"  reached by the 65-120 ch rows   {matched:>10,}")
    print(f"  under 65, on gp rows by design  {under_65:>10,} "
          f"(expected {EXPECTED_RESIDENTS_UNDER_65:,})")
    if residents != EXPECTED_CARE_HOME_RESIDENTS:
        failures.append(f"world holds {residents:,} care home residents, "
                        f"expected {EXPECTED_CARE_HOME_RESIDENTS:,}")
    if under_65 != EXPECTED_RESIDENTS_UNDER_65:
        failures.append(f"{under_65:,} residents are under 65, "
                        f"expected {EXPECTED_RESIDENTS_UNDER_65:,}")

    print("\n-- male share, world against ONS mid-2020 England --")
    bands = sorted({(row.age_low, row.age_high) for row in rows
                    if row.venue_type is None})
    ons_share = ons_male_share_by_band(bands)
    excluded_ids = [unit_id for unit_id in np.unique(people.xlgu_ids)
                    if people.xlgu_name_of[int(unit_id)] in ENGLAND_EXCLUDES]
    in_england = ~np.isin(people.xlgu_ids, excluded_ids)
    print(f"  {'band':>10s} {'GB':>8s} {'England':>8s} {'ONS':>8s} "
          f"{'band IFR':>9s}")
    for band in bands:
        in_band = (people.ages >= band[0]) & (people.ages <= band[1])
        gb_share = float((in_band & (people.sexes == 0)).sum()
                         / in_band.sum())
        england = in_band & in_england
        england_share = float((england & (people.sexes == 0)).sum()
                              / england.sum())
        scale = band_mean_scale(gb_share, ons_share[band])
        flag = "" if abs(scale - 1.0) <= BAND_IFR_TOLERANCE else "  <- DIVERGES"
        print(f"  {band[0]:3d}-{band[1]:<6d} {gb_share:8.4f} "
              f"{england_share:8.4f} {ons_share[band]:8.4f} "
              f"{scale - 1.0:+9.2%}{flag}")
        if abs(scale - 1.0) > BAND_IFR_TOLERANCE:
            failures.append(
                f"band {band[0]}-{band[1]} mean IFR lands {scale - 1.0:+.2%} "
                f"off Knock's published figure (world male share {gb_share:.4f} "
                f"against ONS {ons_share[band]:.4f})")

    print("\n-- effective infection fatality rate --")
    fatal = np.array([sum(row.rates[column] for column in FATAL_COLUMNS)
                      for row in rows])
    flat = fatal.mean()
    weighted = float((fatal * per_row).sum() / per_row.sum())
    print(f"  flat over rows          {flat:.5f}  "
          f"({1.0 / flat:.1f} infections per death)")
    print(f"  weighted by population  {weighted:.5f}  "
          f"({1.0 / weighted:.1f} infections per death)")

    if failures:
        print("\nFAILED:")
        for failure in failures:
            print(f"  - {failure}")
        raise SystemExit(1)
    print("\nall checks passed")


if __name__ == "__main__":
    main()
