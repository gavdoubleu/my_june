"""Derive the eleven February-2020 Ignitions from the committed death evidence.

One Ignition per XLGU: a February date and a case count, seeded exact — the
count drawn uniformly at random from everyone in the XLGU, unclustered. It was
clustered into households until the clustered path was found to place every case
in a student dormitory; see docs/missions/mission_clustered_seed_assignment.md.
Specified by docs/prd-february-2020-seeding-schedule.md; the
evidence it consumes is committed by
docs/missions/mission_early_2020_regional_data.md.

Network-free, and reads no world file. Inputs are two committed CSVs:

  data/infection_seeds_evidence/deaths_by_xlgu.csv   primary series only:
      source_id = ukhsa_archive_nso_daily, by date of occurrence, deaths
      *involving* COVID-19, place_of_death = all. The involving/due-to ratio
      is deliberately not applied: see that file's README.
  data/infection_fatality_by_xlgu.csv                infections_per_death,
      the inverse of each XLGU's realised effective IFR.

Arithmetic
----------
Each XLGU's March-2020 daily deaths are fitted log-linearly,

    deaths(t) = exp(intercept + growth_rate * t)

on the days of March carrying at least one death. March only, because the
16-day infection-to-death lag makes March deaths the last ones driven wholly
by pre-lockdown infection. Deaths are converted to infections by that XLGU's
own infections_per_death, and shifted back by the lag, so the daily implied
infections are

    infections(t) = deaths(t + 16) * infections_per_death

and, the curve being exponential, the infections *present* at time T — the
cumulative total to that point — are infections(T) / growth_rate. That is the
ignition size: everything the region had acquired by its ignition date.

The estimator
-------------
Ignition date and ignition size are one degree of freedom on an exponential,
not two: fixing either fixes the other. Three candidate estimators were
computed for all eleven XLGUs (`compare`), and two fail the PRD outright:

  E1  first death by occurrence, minus the lag
      Puts the South East on 14 January and the East of England on 17 January,
      both outside the Wave window. Those are the isolated imported deaths
      arrival_evidence.md warns against reading as established transmission.
  E2  first date the seven-day death total reaches seven, minus the lag
      Puts four XLGUs in March, breaching "seeding stops at the end of
      February". Its Scotland date, 29 February, is 13 days later than the
      Scottish Government's estimate.
  E3  back-extrapolation of the fitted infection curve to a common threshold
      All eleven in February, England-led, and the only one that survives.

E3 is used. Its one threshold, INITIAL_INFECTIONS_THRESHOLD, is **tuned, not
derived**: it is set so Scotland ignites on 16 February, the Scottish
Government's back-calculated date for the first Scottish infections, which is
the only independent per-XLGU arrival estimate that exists. Everything else in
the schedule follows from the fits.

The fit is corroborated where the threshold is not. Scotland's fitted curve
puts 1,100 infections present on 1 March; the Scottish Government, from the
same data by a different method, puts 890 (range 400-1,650). That agreement is
independent of the threshold above, which moves dates and not the curve.

Consequence, stated plainly: because the threshold is common, the eleven case
counts come out close to one another (58-65). The regional differentiation the
PRD asks for is carried by the *dates* — London and the South East ignite
around ten days before Yorkshire and the North East, which at a doubling time
of about three days is a factor of ten by mid-March. It is not carried by the
counts, and no reading of the schedule should expect it to be.

No fallback path
----------------
The plan allowed a shared England-wide date for any XLGU whose death series is
too sparse to fit. None is: every XLGU carries a death on most days of March
and the eleven fits run R2 0.82-0.97. Rather than ship an untestable branch,
DeathCurveFit raises on a degenerate fit — under seven non-zero days, or a
non-positive slope — and `basis` in the schedule table reads `derived` for all
eleven. If re-sourced evidence ever trips that error, the fallback is a
decision to take then, with the sparse series in hand.

Usage:  python3 scripts/build_ignition_schedule.py compare
        python3 scripts/build_ignition_schedule.py schedule
        python3 scripts/build_ignition_schedule.py build
        python3 scripts/build_ignition_schedule.py check
"""

import argparse
import csv
import datetime as dt
import difflib
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DEATHS_CSV = REPO / "data" / "infection_seeds_evidence" / "deaths_by_xlgu.csv"
FATALITY_CSV = REPO / "data" / "infection_fatality_by_xlgu.csv"
SCHEDULE_CSV = REPO / "data" / "ignition_schedule.csv"
SEEDS_YAML = REPO / "configs" / "config_2020_covid" / "infection_seeds.yaml"

# `build` rewrites everything between these two markers in SEEDS_YAML and
# nothing else, so the file's prose header stays hand-maintained.
GENERATED_BEGIN = "# >>> generated by scripts/build_ignition_schedule.py"
GENERATED_END = "# <<< end generated"

# The primary series, and only it. Rows from another source_id are a different
# series of sometimes the same deaths; summing across them double counts.
PRIMARY_SOURCE_ID = "ukhsa_archive_nso_daily"

# Fatal trajectory stage means from configs/config_2020_covid/disease.yaml:
# 15.8 days home, 15.5 hospital, 23.5 ICU. One lag, not a route-weighted
# mixture: the long ICU route carries the smallest share.
INFECTION_TO_DEATH_LAG_DAYS = 16

# March 2020, the anchor month. Pre-lockdown infection, so the seeds answer for
# the whole of it; April deaths do not separate seeding from policy.
ANCHOR_FIRST_DAY = dt.date(2020, 3, 1)
ANCHOR_LAST_DAY = dt.date(2020, 3, 31)

# The seeding window the PRD fixes. No Ignition may fall outside it.
SEEDING_FIRST_DAY = dt.date(2020, 2, 1)
SEEDING_LAST_DAY = dt.date(2020, 2, 29)

# TUNED, not derived. Set so that Scotland ignites on the date the Scottish
# Government's modelling gives for the first Scottish infections; see the
# module docstring. Recomputed by `compare`, which prints it.
INITIAL_INFECTIONS_THRESHOLD = 63.7
SCOTLAND_MODELLED_ARRIVAL = dt.date(2020, 2, 16)
# Same source: infections already present at Scotland's first confirmed case.
SCOTLAND_MODELLED_INFECTIONS_BY_1_MARCH = (890, 400, 1650)

EXPECTED_IGNITIONS = 11

ENGLISH_REGIONS = {
    "London", "North West", "North East", "Yorkshire and The Humber",
    "West Midlands", "East Midlands", "South West", "South East",
    "East of England",
}


def load_daily_deaths():
    """Daily deaths by XLGU from the primary series: {xlgu: {date: deaths}}."""
    daily_deaths = defaultdict(dict)
    with open(DEATHS_CSV, newline="") as handle:
        for row in csv.DictReader(handle):
            if row["source_id"] != PRIMARY_SOURCE_ID:
                continue
            if row["place_of_death"] != "all":
                continue
            if row["period_start"] != row["period_end"]:
                raise ValueError("primary series row is not a single day: " + str(row))
            daily_deaths[row["xlgu"]][dt.date.fromisoformat(row["period_start"])] = int(
                row["deaths"])
    return dict(daily_deaths)


def load_infections_per_death():
    with open(FATALITY_CSV, newline="") as handle:
        return {row["xlgu"]: float(row["infections_per_death"])
                for row in csv.DictReader(handle)}


class DeathCurveFit:
    """Log-linear fit of one XLGU's March daily deaths, and what it implies."""

    def __init__(self, xlgu, deaths_by_date, infections_per_death):
        self.xlgu = xlgu
        self.infections_per_death = infections_per_death

        days = [(ANCHOR_FIRST_DAY + dt.timedelta(offset))
                for offset in range((ANCHOR_LAST_DAY - ANCHOR_FIRST_DAY).days + 1)]
        observed = [(day, deaths_by_date.get(day, 0)) for day in days]
        self.fitted_days = [(day, deaths) for day, deaths in observed if deaths > 0]
        self.march_deaths = sum(deaths for _, deaths in observed)
        if len(self.fitted_days) < 7:
            raise ValueError(
                f"{xlgu}: only {len(self.fitted_days)} March days carry a death; "
                "too sparse to fit")

        self.origin_day = self.fitted_days[0][0]
        offsets = [(day - self.origin_day).days for day, _ in self.fitted_days]
        log_deaths = [math.log(deaths) for _, deaths in self.fitted_days]
        mean_offset = sum(offsets) / len(offsets)
        mean_log = sum(log_deaths) / len(log_deaths)
        covariance = sum((offset - mean_offset) * (value - mean_log)
                         for offset, value in zip(offsets, log_deaths))
        variance = sum((offset - mean_offset) ** 2 for offset in offsets)
        self.growth_rate = covariance / variance
        self.intercept = mean_log - self.growth_rate * mean_offset
        if self.growth_rate <= 0:
            raise ValueError(f"{xlgu}: fitted growth rate is not positive")

        residual = sum((value - (self.intercept + self.growth_rate * offset)) ** 2
                       for offset, value in zip(offsets, log_deaths))
        total = sum((value - mean_log) ** 2 for value in log_deaths)
        self.r_squared = 1.0 - residual / total

    @property
    def doubling_time_days(self):
        return math.log(2) / self.growth_rate

    def fitted_deaths(self, day):
        return math.exp(self.intercept + self.growth_rate * (day - self.origin_day).days)

    def infections_present(self, day):
        """Cumulative implied infections acquired by `day`."""
        death_day = day + dt.timedelta(INFECTION_TO_DEATH_LAG_DAYS)
        return (self.fitted_deaths(death_day) * self.infections_per_death
                / self.growth_rate)

    def day_reaching(self, infections):
        """The day the implied infection curve first carries `infections`."""
        days_back = math.log(self.infections_present(ANCHOR_FIRST_DAY) / infections)
        return ANCHOR_FIRST_DAY - dt.timedelta(round(days_back / self.growth_rate))


def first_death_by_occurrence(deaths_by_date):
    return min(day for day, deaths in deaths_by_date.items() if deaths > 0)


def first_sustained_deaths(deaths_by_date, weekly_total=7):
    """First day the trailing seven-day death total reaches `weekly_total`."""
    for day in sorted(deaths_by_date):
        window = sum(deaths_by_date.get(day - dt.timedelta(offset), 0)
                     for offset in range(7))
        if window >= weekly_total:
            return day
    return None


def build_fits():
    daily_deaths = load_daily_deaths()
    infections_per_death = load_infections_per_death()
    missing = set(infections_per_death) - set(daily_deaths)
    if missing:
        raise ValueError("no death series for: " + ", ".join(sorted(missing)))
    return daily_deaths, {
        xlgu: DeathCurveFit(xlgu, daily_deaths[xlgu], infections_per_death[xlgu])
        for xlgu in infections_per_death}


def ignition(fit, threshold=INITIAL_INFECTIONS_THRESHOLD):
    """(date, cases) for one XLGU under estimator E3."""
    day = fit.day_reaching(threshold)
    return day, round(fit.infections_present(day))


SCHEDULE_COLUMNS = (
    "xlgu", "march_deaths", "infections_per_death", "implied_infections",
    "anchor_date", "lag_days", "growth_rate_per_day", "doubling_time_days",
    "fit_r_squared", "fit_non_zero_days", "ignition_date", "ignition_cases",
    "basis")

SCHEDULE_PREAMBLE = f"""\
# The eleven February-2020 Ignitions, one per XLGU, earliest first.
# Generated by scripts/build_ignition_schedule.py build — do not hand-edit.
#
# march_deaths        deaths involving COVID-19 by date of occurrence, March
#                     2020, source_id = {PRIMARY_SOURCE_ID}.
# implied_infections  march_deaths * infections_per_death: the infections
#                     March's deaths imply, not the ignition size.
# anchor_date         first day of the anchor month the curve is fitted on.
# growth_rate_per_day log-linear slope of that XLGU's own March daily deaths,
#                     fitted on its fit_non_zero_days days carrying a death.
# ignition_cases      infections present on ignition_date, i.e.
#                     fitted_deaths(ignition_date + {INFECTION_TO_DEATH_LAG_DAYS}d)
#                     * infections_per_death / growth_rate_per_day.
# basis               derived, or what was assumed instead. All eleven series
#                     fit, so all eleven are derived; there is no fallback
#                     path — see the script docstring.
#
# ignition_date is where each XLGU's curve reaches a common threshold of
# {INITIAL_INFECTIONS_THRESHOLD} infections, rounded to the nearest whole day, which is why the
# counts sit near but not on it. The threshold is TUNED on Scotland's
# {SCOTLAND_MODELLED_ARRIVAL} arrival; everything else follows from the fits.
# The counts are therefore near-identical by construction: the regional
# weighting is carried by the dates and by implied_infections, never by
# ignition_cases.
"""


def schedule_rows():
    """One dict per XLGU, ordered by ignition date then name."""
    _, fits = build_fits()
    rows = []
    for xlgu, fit in sorted(fits.items()):
        day, cases = ignition(fit)
        rows.append({
            "xlgu": xlgu,
            "march_deaths": fit.march_deaths,
            "infections_per_death": f"{fit.infections_per_death:.2f}",
            "implied_infections": round(fit.march_deaths * fit.infections_per_death),
            "anchor_date": ANCHOR_FIRST_DAY.isoformat(),
            "lag_days": INFECTION_TO_DEATH_LAG_DAYS,
            "growth_rate_per_day": f"{fit.growth_rate:.4f}",
            "doubling_time_days": f"{fit.doubling_time_days:.2f}",
            "fit_r_squared": f"{fit.r_squared:.2f}",
            "fit_non_zero_days": len(fit.fitted_days),
            "ignition_date": day.isoformat(),
            "ignition_cases": cases,
            "basis": "derived",
        })
    rows.sort(key=lambda row: (row["ignition_date"], row["xlgu"]))
    return rows


def render_schedule_csv(rows):
    lines = [SCHEDULE_PREAMBLE, ",".join(SCHEDULE_COLUMNS)]
    for row in rows:
        lines.append(",".join(str(row[column]) for column in SCHEDULE_COLUMNS))
    return "\n".join(lines) + "\n"


def seed_name(xlgu):
    return "ignition_" + "".join(
        character if character.isalnum() else "_" for character in xlgu.lower())


def render_seeds_block(rows):
    """The `infection_seeds:` block, comments included, as YAML text."""
    _, fits = build_fits()
    lines = [GENERATED_BEGIN, "# Rerun `build` rather than editing a date or a count.",
             "infection_seeds:"]
    for index, row in enumerate(rows):
        fit = fits[row["xlgu"]]
        ignition_day = dt.date.fromisoformat(row["ignition_date"])
        death_day = ignition_day + dt.timedelta(INFECTION_TO_DEATH_LAG_DAYS)
        fitted = fit.fitted_deaths(death_day)
        if index:
            lines.append("")
        lines += [
            f"  # {row['xlgu']}. March deaths {row['march_deaths']:,} by occurrence, "
            f"involving COVID-19;",
            f"  # infections_per_death {row['infections_per_death']}; implied March "
            f"infections {row['implied_infections']:,}. Fitted",
            f"  # growth {row['growth_rate_per_day']}/day (doubling "
            f"{row['doubling_time_days']} d, R2 {row['fit_r_squared']}, "
            f"{row['fit_non_zero_days']} days fitted).",
            f"  # Lag {INFECTION_TO_DEATH_LAG_DAYS} d: fitted deaths on {death_day} "
            f"are {fitted:.4f}/day, so infections",
            f"  # present on {ignition_day} = {fitted:.4f} * "
            f"{row['infections_per_death']} / {row['growth_rate_per_day']} = "
            f"{row['ignition_cases']}.",
            f"  # Count {row['basis']}; date set by the TUNED "
            f"{INITIAL_INFECTIONS_THRESHOLD} threshold. Exact: cases land on",
            "  # people drawn uniformly at random across the XLGU.",
            f'  - name: "{seed_name(row["xlgu"])}"',
            '    type: "exact"',
            f'    date: "{ignition_day} 08:00"',
            '    geo_level: "XLGU"',
            "    parameters:",
            "      units:",
            f'        "{row["xlgu"]}": {row["ignition_cases"]}',
        ]
    lines.append(GENERATED_END)
    return "\n".join(lines) + "\n"


def splice_seeds_block(existing, block):
    before, marker, rest = existing.partition(GENERATED_BEGIN)
    if not marker:
        raise ValueError(f"{SEEDS_YAML}: no {GENERATED_BEGIN!r} marker")
    _, marker, after = rest.partition(GENERATED_END)
    if not marker:
        raise ValueError(f"{SEEDS_YAML}: no {GENERATED_END!r} marker")
    return before + block.rstrip("\n") + after


def command_build(_args):
    """Write the schedule table and regenerate the config's seeds block."""
    rows = schedule_rows()
    SCHEDULE_CSV.write_text(render_schedule_csv(rows))
    SEEDS_YAML.write_text(
        splice_seeds_block(SEEDS_YAML.read_text(), render_seeds_block(rows)))
    print(f"{len(rows)} Ignitions, {sum(row['ignition_cases'] for row in rows)} "
          f"cases total, {rows[0]['ignition_date']} to {rows[-1]['ignition_date']}")
    print(f"wrote {SCHEDULE_CSV.relative_to(REPO)} and "
          f"{SEEDS_YAML.relative_to(REPO)}")
    return 0


def command_compare(_args):
    """Print the estimator comparison and the Scotland cross-checks."""
    daily_deaths, fits = build_fits()

    threshold = fits["Scotland"].infections_present(SCOTLAND_MODELLED_ARRIVAL)
    print(f"Threshold calibrated on Scotland's {SCOTLAND_MODELLED_ARRIVAL} arrival: "
          f"{threshold:.1f} infections "
          f"(committed as {INITIAL_INFECTIONS_THRESHOLD})\n")

    print(f"{'XLGU':26s} {'E1':>11s} {'E2':>11s} {'E3':>11s} {'cases':>6s} "
          f"{'r':>6s} {'double':>7s} {'R2':>5s}")
    rows = []
    for xlgu, fit in fits.items():
        e1 = first_death_by_occurrence(daily_deaths[xlgu]) - dt.timedelta(
            INFECTION_TO_DEATH_LAG_DAYS)
        e2 = first_sustained_deaths(daily_deaths[xlgu]) - dt.timedelta(
            INFECTION_TO_DEATH_LAG_DAYS)
        e3, cases = ignition(fit, threshold)
        rows.append((e3, xlgu, e1, e2, cases, fit))
    for e3, xlgu, e1, e2, cases, fit in sorted(rows):
        print(f"{xlgu:26s} {str(e1):>11s} {str(e2):>11s} {str(e3):>11s} {cases:6d} "
              f"{fit.growth_rate:6.3f} {fit.doubling_time_days:6.1f}d "
              f"{fit.r_squared:5.2f}")

    print("\nOutside the February seeding window:")
    for label, index in (("E1", 2), ("E2", 3)):
        breaches = [(row[1], row[index]) for row in rows
                    if not SEEDING_FIRST_DAY <= row[index] <= SEEDING_LAST_DAY]
        print(f"  {label}: " + (", ".join(f"{name} {day}" for name, day in breaches)
                                or "none"))
    breaches = [(row[1], row[0]) for row in rows
                if not SEEDING_FIRST_DAY <= row[0] <= SEEDING_LAST_DAY]
    print("  E3: " + (", ".join(f"{name} {day}" for name, day in breaches) or "none"))

    scotland = fits["Scotland"]
    modelled, low, high = SCOTLAND_MODELLED_INFECTIONS_BY_1_MARCH
    fitted = scotland.infections_present(ANCHOR_FIRST_DAY)
    print(f"\nScotland, infections present on 1 March: fitted {fitted:.0f}, "
          f"Scottish Government {modelled} ({low}-{high}) — "
          f"{'inside' if low <= fitted <= high else 'OUTSIDE'} the published range. "
          "Independent of the threshold above.")

    earliest_english = min(row[0] for row in rows if row[1] in ENGLISH_REGIONS)
    for nation in ("Wales", "Scotland"):
        day = next(row[0] for row in rows if row[1] == nation)
        print(f"England-led vs {nation}: {earliest_english} < {day} — "
              f"{'yes' if earliest_english < day else 'NO'}")
    return 0


def command_schedule(_args):
    """Print the derived schedule, one line per XLGU, earliest first."""
    _, fits = build_fits()
    rows = []
    for xlgu, fit in fits.items():
        day, cases = ignition(fit)
        rows.append((day, xlgu, cases, fit))
    print(f"{'XLGU':26s} {'ignition':>11s} {'cases':>6s} {'Mar deaths':>11s} "
          f"{'inf/death':>10s} {'r':>6s}")
    for day, xlgu, cases, fit in sorted(rows):
        print(f"{xlgu:26s} {str(day):>11s} {cases:6d} {fit.march_deaths:11d} "
              f"{fit.infections_per_death:10.2f} {fit.growth_rate:6.3f}")
    print(f"{'total':26s} {'':>11s} {sum(row[2] for row in rows):6d}")
    return 0


SEED_ENTRY_PATTERN = re.compile(
    r'^  - name: "(?P<name>[^"]+)"\n'
    r'    type: "(?P<type>[^"]+)"\n'
    r'    date: "(?P<date>[^"]+)"\n'
    r'    geo_level: "(?P<geo_level>[^"]+)"\n'
    r"    parameters:\n"
    r"      units:\n"
    r'        "(?P<unit>[^"]+)": (?P<cases>\d+)$',
    re.MULTILINE)


def extract_seeds_block(text):
    """The generated region of SEEDS_YAML, markers included."""
    _, marker, rest = text.partition(GENERATED_BEGIN)
    if not marker:
        raise ValueError(f"{SEEDS_YAML}: no {GENERATED_BEGIN!r} marker")
    body, marker, _ = rest.partition(GENERATED_END)
    if not marker:
        raise ValueError(f"{SEEDS_YAML}: no {GENERATED_END!r} marker")
    return GENERATED_BEGIN + body + GENERATED_END + "\n"


def parse_seeds_block(block):
    """Read the committed block back as dicts, without a YAML dependency.

    Deliberately strict: it matches the shape `build` writes and nothing else,
    so a structural hand-edit shows up as a missing entry rather than being
    quietly tolerated.
    """
    entries = [match.groupdict() for match in SEED_ENTRY_PATTERN.finditer(block)]
    declared = block.count("  - name:")
    if len(entries) != declared:
        raise ValueError(
            f"{SEEDS_YAML}: {declared} seed entries declared but only "
            f"{len(entries)} match the generated shape")
    for entry in entries:
        entry["cases"] = int(entry["cases"])
        entry["day"] = dt.date.fromisoformat(entry["date"].split()[0])
    return entries


MAX_DIFF_LINES = 14


def diff_lines(committed, derived):
    """A short unified diff; long ones are truncated rather than dumped."""
    lines = list(difflib.unified_diff(
        committed.splitlines(), derived.splitlines(), "committed", "derived",
        lineterm="", n=0))
    shown = lines[:MAX_DIFF_LINES]
    if len(lines) > MAX_DIFF_LINES:
        shown.append(f"... {len(lines) - MAX_DIFF_LINES} further diff lines")
    return ["    " + line for line in shown]


def report(failures, condition, message):
    if not condition:
        failures.append(message)
    return condition


def command_check(_args):
    """Re-derive, diff against what is committed, and assert the invariants."""
    failures = []
    rows = schedule_rows()

    committed_csv = SCHEDULE_CSV.read_text() if SCHEDULE_CSV.exists() else ""
    if not report(failures, committed_csv == render_schedule_csv(rows),
                  f"{SCHEDULE_CSV.relative_to(REPO)} differs from the derivation; "
                  "rerun `build`"):
        failures.extend(diff_lines(committed_csv, render_schedule_csv(rows)))

    config = SEEDS_YAML.read_text()
    committed_block = extract_seeds_block(config)
    if not report(failures, committed_block == render_seeds_block(rows),
                  f"{SEEDS_YAML.relative_to(REPO)} differs from the derivation; "
                  "rerun `build` rather than hand-editing"):
        failures.extend(diff_lines(committed_block, render_seeds_block(rows)))

    # The invariants, read off the committed config rather than the derivation,
    # so they hold for whatever is actually loaded.
    known_units = set(load_infections_per_death())
    try:
        entries = parse_seeds_block(committed_block)
    except ValueError as error:
        # An entry the strict reader cannot parse is itself the breach; report
        # it and run only the checks that do not need the parse.
        failures.append(str(error))
        entries = []
    report(failures, len(entries) == len(known_units) == EXPECTED_IGNITIONS,
           f"expected {EXPECTED_IGNITIONS} Ignitions, parsed {len(entries)}")
    units = [entry["unit"] for entry in entries] if entries else sorted(known_units)
    report(failures, len(set(units)) == len(units),
           "duplicate XLGU: " + ", ".join(sorted(
               unit for unit in set(units) if units.count(unit) > 1)))
    report(failures, not set(units) - known_units,
           "XLGU not in infection_fatality_by_xlgu.csv: "
           + ", ".join(sorted(set(units) - known_units)))
    report(failures, not known_units - set(units),
           "XLGU with no Ignition: " + ", ".join(sorted(known_units - set(units))))
    report(failures, len(set(entry["name"] for entry in entries)) == len(entries),
           "duplicate seed name")

    outside = [f"{entry['unit']} {entry['day']}" for entry in entries
               if not SEEDING_FIRST_DAY <= entry["day"] <= SEEDING_LAST_DAY]
    report(failures, not outside,
           f"Ignition outside {SEEDING_FIRST_DAY}..{SEEDING_LAST_DAY}: "
           + ", ".join(outside))
    report(failures, "age_groups" not in committed_block,
           "an Ignition carries age_groups; see the plan's shortfall decision")
    wrong_type = [entry["unit"] for entry in entries
                  if entry["type"] != "exact" or entry["geo_level"] != "XLGU"]
    report(failures, not wrong_type,
           "not exact at XLGU: " + ", ".join(wrong_type))
    report(failures, 'type: "clustered"' not in committed_block,
           "a clustered seed survives in the generated block; the clustered "
           "path places every case in a student dormitory")
    report(failures, 'type: "uniform"' not in committed_block,
           "a uniform seed survives in the generated block")

    if entries:
        english = [entry["day"] for entry in entries
                   if entry["unit"] in ENGLISH_REGIONS]
        earliest_english = min(english, default=None)
        for nation in ("Wales", "Scotland"):
            day = next((entry["day"] for entry in entries
                        if entry["unit"] == nation), None)
            report(failures, earliest_english is not None and day is not None
                   and earliest_english < day,
                   f"England does not lead {nation}: {earliest_english} vs {day}")

    if failures:
        print("FAIL")
        for failure in failures:
            print("  " + failure)
        return 1
    print(f"OK: {len(entries)} Ignitions, "
          f"{sum(entry['cases'] for entry in entries)} cases, "
          f"{min(entry['day'] for entry in entries)} to "
          f"{max(entry['day'] for entry in entries)}; table and config match the "
          "derivation; England leads both Wales and Scotland.")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser(
        "compare", help="estimator comparison and Scotland cross-checks")
    subparsers.add_parser("schedule", help="the derived eleven Ignitions")
    subparsers.add_parser(
        "build", help="write data/ignition_schedule.csv and the config's seeds block")
    subparsers.add_parser(
        "check", help="re-derive and diff against the committed table and config")
    # The plan names this `--check`; accept the flag spelling as the subcommand.
    argv = ["check" if argument == "--check" else argument
            for argument in (sys.argv[1:] if argv is None else argv)]
    args = parser.parse_args(argv)
    return {"compare": command_compare, "schedule": command_schedule,
            "build": command_build, "check": command_check}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
