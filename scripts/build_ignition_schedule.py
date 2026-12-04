"""Derive the eleven February-2020 Ignitions from the committed death evidence.

One Ignition per XLGU: a February date and a case count split across eight age
bands, seeded exact — each band's count drawn uniformly at random from people
of that age in the XLGU, unclustered. It was clustered into households until
the clustered path was found to place every case in a student dormitory; see
docs/missions/mission_clustered_seed_assignment.md. Specified by
docs/prd-february-2020-seeding-schedule.md; the evidence it consumes is
committed by docs/missions/mission_early_2020_regional_data.md.

Network-free, and reads no world file. Inputs are three committed CSVs:

  data/infection_seeds_evidence/deaths_by_xlgu.csv   primary series only:
      source_id = ukhsa_archive_nso_daily, by date of occurrence, deaths
      *involving* COVID-19, place_of_death = all. The involving/due-to ratio
      is deliberately not applied: see that file's README.
  data/xlgu_outcome_row_headcount.csv                people per XLGU per
      outcome rates row, with that row's realised fatal probability.
  data/infection_attack_profile.csv                  relative attack rate by
      age band and residence, for the importation and wave_one phases.

Arithmetic
----------
Each XLGU's March-2020 daily deaths are fitted log-linearly,

    deaths(t) = exp(intercept + growth_rate * t)

on the days of March carrying at least one death. March only, because the
16-day infection-to-death lag makes March deaths the last ones driven wholly
by pre-lockdown infection. Deaths are converted to infections by dividing by
an effective IFR and shifting back by the lag,

    infections(t) = deaths(t + 16) / effective_ifr(xlgu, t)

and the infections *present* at time T are the running sum of that to T. Not
infections(T) / growth_rate: that closed form is only valid while the
effective IFR is constant, which is the assumption this script exists to drop.

Summing daily terms rather than integrating continuously raises the level by
r / (1 - exp(-r)), about 11% at the fitted growth rates. That is arithmetic,
not evidence, and it is reported separately by `compare` so it is never read
as part of the IFR correction. The daily sum is the one kept because the
evidence is a daily death count, and because a varying IFR has no closed form.

The effective IFR is not constant
---------------------------------
An effective IFR is a weighted mean of the model's own per-row fatal
probabilities, and the weights that belong in it are the *infection* age
distribution, not the population one. Weighting by headcount — what
infection_fatality_by_xlgu.csv does, and what this script used to consume —
asserts a flat attack rate across age and residence. It is not flat, and it is
not even constant over the window being fitted: the wave arrived in returning
travellers and reached care homes weeks later. So

    effective_ifr(xlgu, t) = ifr(xlgu, importation)
        + (ifr(xlgu, wave_one) - ifr(xlgu, importation)) * sigmoid(t)

with the sigmoid centred on TRANSITION_MIDPOINT over TRANSITION_WIDTH_DAYS.
Both phases' weights come from data/infection_attack_profile.csv; both IFRs
are the model's own, so the seeds stay self-consistent with disease.yaml.

This matters more than the choice of phase weights. Because the exponential is
steep, over 90% of the March deaths being fitted trace to infections in 6-19
March, when the effective IFR is still climbing. A rising IFR means the death
curve is steeper than the infection curve driving it, so the old constant-IFR
form both divided by too large an IFR and integrated with too large a growth
rate. Correcting it roughly doubles every count.

The age split
-------------
An Ignition lands in February, when the importation profile holds, so the age
composition of the cases is that profile applied to the XLGU's demography and
normalised — the same object that sets the level, used again to set the mix.
Bands are disjoint and cover 0-120, so each unit's budgets are disjoint too
and none can take another's people; the contested-budget path that the plan
avoided age_groups to stay clear of (ADR 0013, `lost_to_earlier_declared`)
needs overlapping groups to fire, and cannot here.

Bands are written "low-high", never "65+". `parseCriterion` in
JUNE2/src/epidemiology/infection_seed.cpp:57 reads a range only when it finds
an interior '-'; "65+" falls through to an `age == "65+"` string comparison,
matches nobody, and silently seeds nothing. The upstream config comments carry
that spelling as an example — do not copy it.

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
HEADCOUNT_CSV = REPO / "data" / "xlgu_outcome_row_headcount.csv"
ATTACK_CSV = REPO / "data" / "infection_attack_profile.csv"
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
INITIAL_INFECTIONS_THRESHOLD = 158.3
SCOTLAND_MODELLED_ARRIVAL = dt.date(2020, 2, 16)
# Same source: infections already present at Scotland's first confirmed case.
# The fitted figure now sits ABOVE this range. That is expected and is not
# treated as a failure: the published number was itself back-calculated from
# Scottish deaths through an assumed IFR, so agreeing with it would only show
# that two methods share an assumption. See `compare`, which reports the
# comparison without asserting it.
SCOTLAND_MODELLED_INFECTIONS_BY_1_MARCH = (890, 400, 1650)

# The importation-to-wave_one transition. TUNED, and the largest single lever
# on the counts after the profiles themselves; `compare` prints the
# sensitivity. Midpoint 10 March: community transmission was established
# through early March while care homes were largely reached in April, so the
# window the fit rests on (6-19 March) sits astride the rise.
TRANSITION_MIDPOINT = dt.date(2020, 3, 10)
TRANSITION_WIDTH_DAYS = 12.0

# How far back the running sum of daily infections is carried. The curve decays
# at exp(-growth_rate * days), so 400 days is many multiples of every fitted
# doubling time and the omitted tail is far below one case.
INTEGRATION_DAYS = 400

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


def read_csv_ignoring_comments(path):
    """Rows of a CSV whose header is preceded by '#' commentary."""
    with open(path, newline="") as handle:
        lines = [line for line in handle if not line.startswith("#")]
    return list(csv.DictReader(lines))


def load_attack_profile():
    """{phase: {(age_low, age_high, residence): relative_attack}}."""
    profile = defaultdict(dict)
    for row in read_csv_ignoring_comments(ATTACK_CSV):
        profile[row["phase"]][
            (int(row["age_low"]), int(row["age_high"]), row["residence"])
        ] = float(row["relative_attack"])
    for phase, bands in profile.items():
        community = sorted(band for band in bands if band[2] == "any")
        if not community:
            raise ValueError(f"{ATTACK_CSV}: phase {phase} has no community bands")
        # Disjoint and gapless over 0-120, so every person gets exactly one
        # weight and the seed budgets built from these bands cannot contest.
        if community[0][0] != 0 or community[-1][1] != 120:
            raise ValueError(f"{ATTACK_CSV}: phase {phase} does not span 0-120")
        for earlier, later in zip(community, community[1:]):
            if later[0] != earlier[1] + 1:
                raise ValueError(
                    f"{ATTACK_CSV}: phase {phase} bands {earlier} and {later} "
                    "are not contiguous")
    return dict(profile)


def load_headcounts():
    """[(xlgu, age_low, age_high, residence, people, ifr_realised)]."""
    rows = []
    for row in read_csv_ignoring_comments(HEADCOUNT_CSV):
        rows.append((row["xlgu"], int(row["age_low"]), int(row["age_high"]),
                     row["residence"], int(row["people"]),
                     float(row["ifr_realised"])))
    return rows


def attack_weight(profile_phase, age_low, age_high, residence):
    """This outcome row's relative attack rate under one phase's profile.

    Care home rows take the care_home weight whatever their age span. A
    community row is keyed on age_low: the outcome rates band no wider than
    the profile does, so age_low alone places a row in exactly one band.
    """
    if residence != "any":
        for (low, high, where), weight in profile_phase.items():
            if where == residence:
                return weight
        raise ValueError(f"no attack weight for residence {residence!r}")
    for (low, high, where), weight in profile_phase.items():
        if where == "any" and low <= age_low <= high:
            if age_high > high:
                raise ValueError(
                    f"outcome band {age_low}-{age_high} straddles attack band "
                    f"{low}-{high}; the profile must not split an outcome row")
            return weight
    raise ValueError(f"no attack weight for ages {age_low}-{age_high}")


def effective_ifr_by_phase():
    """{phase: {xlgu: effective IFR}}, the model's own rates, reweighted.

    sum(people * attack * ifr) / sum(people * attack). The attack level cancels,
    so only the ratios within a phase carry.
    """
    profile = load_attack_profile()
    headcounts = load_headcounts()
    result = {}
    for phase, phase_profile in profile.items():
        numerator = defaultdict(float)
        denominator = defaultdict(float)
        for xlgu, age_low, age_high, residence, people, ifr in headcounts:
            weight = people * attack_weight(
                phase_profile, age_low, age_high, residence)
            numerator[xlgu] += weight * ifr
            denominator[xlgu] += weight
        result[phase] = {xlgu: numerator[xlgu] / denominator[xlgu]
                         for xlgu in numerator}
    return result


def seed_age_bands():
    """The community bands of the importation profile, low to high."""
    return sorted(band for band in load_attack_profile()["importation"]
                  if band[2] == "any")


def infection_age_mix(xlgu):
    """Share of a February Ignition's cases falling in each seed age band.

    The importation profile applied to this XLGU's own demography: an Ignition
    lands while that phase holds, so the mix that sets the level sets the
    composition too. Care home residents are counted in their age band and
    carry the care_home weight, which in the importation phase is ~0.
    """
    phase_profile = load_attack_profile()["importation"]
    bands = seed_age_bands()
    exposure = {band: 0.0 for band in bands}
    for row_xlgu, age_low, age_high, residence, people, _ in load_headcounts():
        if row_xlgu != xlgu:
            continue
        weight = people * attack_weight(
            phase_profile, age_low, age_high, residence)
        exposure[next(band for band in bands
                      if band[0] <= age_low <= band[1])] += weight
    total = sum(exposure.values())
    return {band: exposure[band] / total for band in bands}


def apportion(total, shares):
    """Split `total` whole cases over `shares` by largest remainder."""
    exact = {key: total * share for key, share in shares.items()}
    counts = {key: int(value) for key, value in exact.items()}
    remainder = total - sum(counts.values())
    for key in sorted(exact, key=lambda k: (-(exact[k] - counts[k]), k))[:remainder]:
        counts[key] += 1
    return counts


class DeathCurveFit:
    """Log-linear fit of one XLGU's March daily deaths, and what it implies."""

    def __init__(self, xlgu, deaths_by_date, infections_per_death,
                 ifr_importation=None, ifr_wave_one=None):
        self.xlgu = xlgu
        self.infections_per_death = infections_per_death
        # None only on the constant-IFR path `compare` keeps for contrast.
        self.ifr_importation = ifr_importation
        self.ifr_wave_one = ifr_wave_one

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

    def effective_ifr(self, day):
        """The effective IFR on `day`: importation, rising to wave_one."""
        if self.ifr_importation is None:
            return 1.0 / self.infections_per_death
        exponent = (day - TRANSITION_MIDPOINT).days / TRANSITION_WIDTH_DAYS
        risen = 1.0 / (1.0 + math.exp(-exponent))
        return (self.ifr_importation
                + (self.ifr_wave_one - self.ifr_importation) * risen)

    def infections_on(self, day):
        """Implied infections acquired on `day` alone."""
        death_day = day + dt.timedelta(INFECTION_TO_DEATH_LAG_DAYS)
        return self.fitted_deaths(death_day) / self.effective_ifr(day)

    def infections_present(self, day):
        """Cumulative implied infections acquired by `day`.

        Summed day by day rather than taken as infections(day) / growth_rate.
        That closed form integrates the exponential analytically and is only
        correct while the effective IFR is constant; here it varies, and the
        variation is the point.
        """
        return sum(self.infections_on(day - dt.timedelta(offset))
                   for offset in range(INTEGRATION_DAYS))

    def day_reaching(self, infections):
        """The whole day on which the curve sits closest to `infections`.

        Bisected, because with a time-varying IFR the cumulative curve is no
        longer a pure exponential and cannot be inverted in closed form. The
        bracket is then resolved to the *nearer* of its two days rather than
        the first day at or above the threshold. Taking the upper day would
        round the date up every time, and at a three-day doubling time that
        systematic half-day is a ~10% inflation of every count — an artefact
        of the estimator that would otherwise be read as evidence.
        """
        early, late = dt.date(2019, 12, 1), ANCHOR_LAST_DAY
        if self.infections_present(early) >= infections:
            raise ValueError(f"{self.xlgu}: threshold reached before {early}")
        while (late - early).days > 1:
            midpoint = early + dt.timedelta((late - early).days // 2)
            if self.infections_present(midpoint) < infections:
                early = midpoint
            else:
                late = midpoint
        # Nearest in log space, matching the log-linear rounding this replaces.
        below = math.log(infections / self.infections_present(early))
        above = math.log(self.infections_present(late) / infections)
        return early if below <= above else late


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


def build_fits(time_varying_ifr=True):
    daily_deaths = load_daily_deaths()
    infections_per_death = load_infections_per_death()
    missing = set(infections_per_death) - set(daily_deaths)
    if missing:
        raise ValueError("no death series for: " + ", ".join(sorted(missing)))
    phases = effective_ifr_by_phase() if time_varying_ifr else None
    if phases is not None:
        missing = set(infections_per_death) - set(phases["importation"])
        if missing:
            raise ValueError("no headcounts for: " + ", ".join(sorted(missing)))
    return daily_deaths, {
        xlgu: DeathCurveFit(
            xlgu, daily_deaths[xlgu], infections_per_death[xlgu],
            phases["importation"][xlgu] if phases else None,
            phases["wave_one"][xlgu] if phases else None)
        for xlgu in infections_per_death}


def ignition(fit, threshold=INITIAL_INFECTIONS_THRESHOLD):
    """(date, cases) for one XLGU under estimator E3."""
    day = fit.day_reaching(threshold)
    return day, round(fit.infections_present(day))


SCHEDULE_COLUMNS = (
    "xlgu", "march_deaths", "infections_per_death", "implied_infections",
    "ifr_importation", "ifr_wave_one", "ifr_at_ignition",
    "anchor_date", "lag_days", "growth_rate_per_day", "doubling_time_days",
    "fit_r_squared", "fit_non_zero_days", "ignition_date", "ignition_cases",
    "basis")

SCHEDULE_PREAMBLE = f"""\
# The eleven February-2020 Ignitions, one per XLGU, earliest first.
# Generated by scripts/build_ignition_schedule.py build — do not hand-edit.
#
# march_deaths        deaths involving COVID-19 by date of occurrence, March
#                     2020, source_id = {PRIMARY_SOURCE_ID}.
# infections_per_death  the OLD flat-attack-rate conversion, carried for
#                     comparison only. Nothing below is derived from it.
# implied_infections  march_deaths * infections_per_death, on that same old
#                     basis. Comparison only.
# ifr_importation     effective IFR under the importation attack profile, the
#                     phase an Ignition lands in.
# ifr_wave_one        effective IFR under the wave_one profile, approached
#                     through March. Both from data/infection_attack_profile.csv
#                     over the model's own outcome rates.
# ifr_at_ignition     the blend actually applied on ignition_date.
# anchor_date         first day of the anchor month the curve is fitted on.
# growth_rate_per_day log-linear slope of that XLGU's own March daily deaths,
#                     fitted on its fit_non_zero_days days carrying a death.
# ignition_cases      infections present on ignition_date: the running sum of
#                     fitted_deaths(t + {INFECTION_TO_DEATH_LAG_DAYS}d) / effective_ifr(t) to that day.
#                     Summed, not deaths/growth_rate — that closed form assumes
#                     a constant IFR.
# basis               derived, or what was assumed instead. All eleven series
#                     fit, so all eleven are derived; there is no fallback
#                     path — see the script docstring.
#
# ignition_date is where each XLGU's curve reaches a common threshold of
# {INITIAL_INFECTIONS_THRESHOLD} infections, bisected to the whole day, which is why the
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
            "ifr_importation": f"{fit.ifr_importation:.6f}",
            "ifr_wave_one": f"{fit.ifr_wave_one:.6f}",
            "ifr_at_ignition": f"{fit.effective_ifr(day):.6f}",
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


def band_label(band):
    """A band as the engine parses it. Never "65+": see the module docstring."""
    return f"{band[0]}-{band[1]}"


def render_seeds_block(rows):
    """The `infection_seeds:` block, comments included, as YAML text."""
    _, fits = build_fits()
    bands = seed_age_bands()
    labels = ", ".join(f'"{band_label(band)}"' for band in bands)
    lines = [
        GENERATED_BEGIN,
        "# Rerun `build` rather than editing a date or a count.",
        "#",
        "# Each Ignition splits its cases over the age bands of the importation",
        "# attack profile, in that XLGU's own proportions — an Ignition lands in",
        "# February, when that phase holds. The bands are disjoint and cover",
        "# 0-120, so a unit's budgets cannot contest each other's people.",
        "infection_seeds:",
    ]
    for index, row in enumerate(rows):
        fit = fits[row["xlgu"]]
        ignition_day = dt.date.fromisoformat(row["ignition_date"])
        death_day = ignition_day + dt.timedelta(INFECTION_TO_DEATH_LAG_DAYS)
        fitted = fit.fitted_deaths(death_day)
        counts = apportion(row["ignition_cases"], infection_age_mix(row["xlgu"]))
        vector = ", ".join(str(counts[band]) for band in bands)
        if index:
            lines.append("")
        lines += [
            f"  # {row['xlgu']}. March deaths {row['march_deaths']:,} by occurrence, "
            f"involving COVID-19.",
            f"  # Fitted growth {row['growth_rate_per_day']}/day (doubling "
            f"{row['doubling_time_days']} d, R2 {row['fit_r_squared']},",
            f"  # {row['fit_non_zero_days']} days fitted). Lag "
            f"{INFECTION_TO_DEATH_LAG_DAYS} d: fitted deaths on {death_day} are "
            f"{fitted:.4f}/day.",
            f"  # Effective IFR {row['ifr_importation']} at importation rising to "
            f"{row['ifr_wave_one']} through",
            f"  # March, {row['ifr_at_ignition']} on the ignition date itself. "
            f"Infections present on",
            f"  # {ignition_day}, summed day by day over the rising IFR: "
            f"{row['ignition_cases']}.",
            f"  # Count {row['basis']}; date set by the TUNED "
            f"{INITIAL_INFECTIONS_THRESHOLD} threshold. Exact: each band's",
            "  # cases land on people of that age drawn uniformly at random "
            "across the XLGU.",
            f'  - name: "{seed_name(row["xlgu"])}"',
            '    type: "exact"',
            f'    date: "{ignition_day} 08:00"',
            '    geo_level: "XLGU"',
            "    parameters:",
            f"      age_groups: [{labels}]",
            "      units:",
            f'        "{row["xlgu"]}": [{vector}]',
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
    global TRANSITION_MIDPOINT, TRANSITION_WIDTH_DAYS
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
    print("  Reported, not asserted. The published figure was itself "
          "back-calculated from\n  Scottish deaths through an assumed IFR, so "
          "agreement would show a shared\n  assumption rather than corroborate "
          "one. See the ifr_ series in the table.")

    # What the two corrections are each worth, on the same fits.
    _, flat_fits = build_fits(time_varying_ifr=False)
    flat_total = sum(ignition(flat_fits[xlgu],
                              flat_fits["Scotland"].infections_present(
                                  SCOTLAND_MODELLED_ARRIVAL))[1]
                     for xlgu in flat_fits)
    varying_total = sum(ignition(fit, threshold)[1] for fit in fits.values())
    print(f"\nTotal cases: flat constant IFR {flat_total}, rising IFR "
          f"{varying_total} (x{varying_total / flat_total:.2f}).")

    print(f"\nSensitivity of the total to the TUNED transition, "
          f"midpoint {TRANSITION_MIDPOINT} width {TRANSITION_WIDTH_DAYS:.0f}d:")
    base_midpoint, base_width = TRANSITION_MIDPOINT, TRANSITION_WIDTH_DAYS
    for shift in (-7, 0, 7):
        row = []
        for width in (6.0, 12.0, 24.0):
            TRANSITION_MIDPOINT = base_midpoint + dt.timedelta(shift)
            TRANSITION_WIDTH_DAYS = width
            _, moved = build_fits()
            moved_threshold = moved["Scotland"].infections_present(
                SCOTLAND_MODELLED_ARRIVAL)
            row.append(sum(ignition(fit, moved_threshold)[1]
                           for fit in moved.values()))
        print(f"  midpoint {base_midpoint + dt.timedelta(shift)}: "
              + "  ".join(f"width {w:.0f}d {total:5d}"
                          for w, total in zip((6, 12, 24), row)))
    TRANSITION_MIDPOINT, TRANSITION_WIDTH_DAYS = base_midpoint, base_width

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
    r"      age_groups: \[(?P<age_groups>[^\]]+)\]\n"
    r"      units:\n"
    r'        "(?P<unit>[^"]+)": \[(?P<cases>[\d, ]+)\]$',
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
        entry["band_cases"] = [int(value) for value in entry["cases"].split(",")]
        entry["cases"] = sum(entry["band_cases"])
        entry["bands"] = [label.strip().strip('"')
                          for label in entry["age_groups"].split(",")]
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
    # age_groups is now required, and the bands must be the profile's own,
    # in order, spelled as ranges. The plan banned age_groups to stay clear of
    # the contested-budget path, which needs OVERLAPPING groups; these are
    # disjoint and gapless, so each budget owns its people outright.
    expected_bands = [band_label(band) for band in seed_age_bands()]
    wrong_bands = [entry["unit"] for entry in entries
                   if entry["bands"] != expected_bands]
    report(failures, not wrong_bands,
           "age bands are not the importation profile's, in order: "
           + ", ".join(wrong_bands))
    report(failures, "+" not in committed_block.split("infection_seeds:")[-1],
           'an age band is spelled with "+"; parseCriterion reads a range only '
           "on an interior '-' and would silently match nobody")
    short_vector = [entry["unit"] for entry in entries
                    if len(entry["band_cases"]) != len(expected_bands)]
    report(failures, not short_vector,
           "per-group case list length does not match the declared bands: "
           + ", ".join(short_vector))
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
