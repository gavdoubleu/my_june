"""Build data/data/infection_outcome_rates_covid19.csv from the evidence databank.

Replaces the hand-patched table diagnosed in
docs/negative_severe_outcome_rates.md. Everything here is a pure function of
data/infection_outcome_rates_evidence/sources/ plus the constants declared
below: the world file is never read, so the table cannot drift when the world
is rebuilt. See plans/rebuild-covid-outcome-rates.md for the argument behind
every choice, and CONTEXT.md for the terms.

Two sources carry the table. knock_stm_2021 supplies IHR, IFR and the
in-hospital pathway ratios; ons_weekly_deaths_place_of_occurrence_2020 Table 10
splits IFR into its three fatal columns by place of death. sah_pnas_2021
supplies the whole asymptomatic column and ons_care_home_weekly_deaths_2020 the
resident in-place/transferred split.

Usage:  python3 scripts/build_outcome_rates.py
"""

import csv
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SOURCES = REPO / "data" / "infection_outcome_rates_evidence" / "sources"
OUT_CSV = REPO / "data" / "data" / "infection_outcome_rates_covid19.csv"

# ---------------------------------------------------------------------------
# Constants not read from an extract. Each is a ratio taken from a source's
# own prose rather than from one of its tables.
# ---------------------------------------------------------------------------

# knock_stm_2021 main text: IFR scaled 1.00 at the start of the first wave
# against 0.79 at the end of the second, which is the vintage table S9 reports.
# Applied to IFR only, uniformly across all three fatal columns; IHR is left
# alone because UKHSA independently gives 2.6% for 2020 against Knock's 2.55%.
VINTAGE_IFR_SCALE = 1.0 / 0.79

# react2_ward_2021: male IFR 1.07% against female 0.71%. Applied to IFR only -
# no source measures IHR by sex - and normalised per band so the population
# mean returns Knock's published figure exactly.
MALE_IFR_RATIO = 1.5

# [GUESS] severe is sized at IHR. Nothing in thirty catalogued sources measures
# symptomatic-at-home-not-hospitalised. Not an identity: the two groups are
# disjoint. Never fitted - see the plan's "Settled by grill" section.
SEVERE_MULTIPLIER = 1.0

# nrs_scotland_covid_deaths_2020 45.5% hospital against ONS Table 10's 64.0%
# for England and Wales, used as a ratio on the resident transfer rate and
# never as a level: NRS counts deaths occurring in a care home, ONS counts
# deaths of residents wherever they occurred.
SCOTLAND_TRANSFER_RATIO = 45.5 / 64.0

# sah_pnas_2021 Table 1, never-symptomatic by age class (0-18 / 19-59 / 60+).
# Read from the extract; the band -> class mapping is the judgement.
ASYMPTOMATIC_CLASS_OF_BAND = {
    (0, 4): "children", (5, 9): "children", (10, 14): "children",
    (15, 19): "children",
    (20, 24): "adults", (25, 29): "adults", (30, 34): "adults",
    (35, 39): "adults", (40, 44): "adults", (45, 49): "adults",
    (50, 54): "adults", (55, 59): "adults",
    (60, 64): "elderly", (65, 69): "elderly", (70, 74): "elderly",
    (75, 79): "elderly", (80, 84): "elderly", (85, 89): "elderly",
    (90, 120): "elderly",
}

BANDS = list(ASYMPTOMATIC_CLASS_OF_BAND)
CARE_HOME_BAND = (65, 120)
SEXES = ("male", "female")

# ONS Table 10 covers the Wave window as March-June 2020 by occurrence; the
# care-home release covers it as registration weeks 12-31.
TABLE10_MONTHS = ("March", "April", "May", "June")
TABLE10_NATION = "England and Wales"
CARE_HOME_WEEKS = range(12, 32)

# Place of death -> outcome column. Hospice folds into hospital_ifr because
# home_ifr is defined by residence and a hospice is not one. Care home is
# dropped from the general-population rows because nobody in them lives in
# one; Other and Elsewhere are dropped for the same reason - they are neither
# a residence nor a hospital, and at 0.8% of deaths there is nothing to gain
# by inventing a home for them. Dropping renormalises, it does not discard.
PLACE_HOME = ("Home",)
PLACE_HOSPITAL = ("Hospital (acute or community, not psychiatric)", "Hospice")

OUTCOME_COLUMNS = ("asymptomatic", "mild", "severe", "hospital", "icu",
                   "home_ifr", "hospital_ifr", "icu_ifr")
DECIMALS = 10


# ---------------------------------------------------------------------------
# Readers
# ---------------------------------------------------------------------------

def read_csv(name):
    with open(SOURCES / name, newline="") as handle:
        return list(csv.DictReader(handle))


def knock_severity_by_band():
    """IHR and IFR per infection, from table S9. Returns dicts keyed on band.

    S9's top row is 80+ as a single risk group, so 80-84, 85-89 and 90-120 all
    draw the same IHR and the same IFR. That is deliberate: no source bands a
    rate above 80, and inventing a gradient there is what drove the old file's
    hospital to 0.75 and its severe to -0.41.
    """
    rows = read_csv("knock_stm_2021_table_s9_severity_by_age.csv")
    by_low = {}
    for row in rows:
        group = row["age_group"]
        if group == "Care home residents":
            care_home = (float(row["ihr_percent"]) / 100.0,
                         float(row["ifr_percent"]) / 100.0)
        elif group == "80+":
            by_low[80] = (float(row["ihr_percent"]) / 100.0,
                          float(row["ifr_percent"]) / 100.0)
        else:
            low = int(group.strip("[)").split(",")[0])
            by_low[low] = (float(row["ihr_percent"]) / 100.0,
                           float(row["ifr_percent"]) / 100.0)

    ihr, ifr = {}, {}
    for band in BANDS:
        source_low = min(band[0], 80)
        ihr[band], ifr[band] = by_low[source_low]
    return ihr, ifr, care_home


def knock_icu_share_of_hospital_deaths():
    """ICU share of in-hospital deaths, from data file S4, as a ratio only.

    icu_share = p_ICU(p_ICU_D + (1-p_ICU_D) p_W_D)
                / [ same + (1-p_ICU) p_H_D ]

    p_H_D is general-ward death and p_W_D is stepdown death: S4's names are
    ambiguous on their own, but the ratio p_H_D(55-59)/p_H_D(80+) = 0.239
    matches table S8's death_general_inpatients column and p_W_D matches
    death_in_stepdown, which pins the identification. Deaths after stepdown
    from ICU count as icu_ifr - the engine has no stepdown state and the
    person's path went through ICU.

    The level always comes from the sourced IFR; only the split is Knock's.
    """
    rows = {row["Name"]: row
            for row in read_csv("knock_stm_2021_data_file_s4_support_severity.csv")}

    def column_for(band):
        low = min(band[0], 80)
        return "80 to 100" if low == 80 else f"{low} to {low + 4}"

    p_icu, icu_share = {}, {}
    for band in BANDS + [CARE_HOME_BAND]:
        # Care home residents inherit the 80+ in-hospital pathway by
        # construction in table S8, so this is not independent evidence.
        column = "80 to 100" if band == CARE_HOME_BAND else column_for(band)
        prob_icu = float(rows["p_ICU"][column])
        prob_icu_death = float(rows["p_ICU_D"][column])
        prob_stepdown_death = float(rows["p_W_D"][column])
        prob_ward_death = float(rows["p_H_D"][column])

        via_icu = prob_icu * (prob_icu_death
                              + (1.0 - prob_icu_death) * prob_stepdown_death)
        via_ward = (1.0 - prob_icu) * prob_ward_death
        p_icu[band] = prob_icu
        icu_share[band] = via_icu / (via_icu + via_ward)
    return p_icu, icu_share


def ons_home_share_of_non_care_home_deaths():
    """h, the share of a general-population death that happens at home.

    ONS Table 10, deaths due to COVID-19 by occurrence, England and Wales,
    March-June 2020. Table 10 bands age as Under 65 / 65-69 / ... / 85-89 /
    90+, so h is flat below 65 and varies at Table 10's own resolution above
    it - including above 80, where the rates do not.
    """
    rows = [row for row in read_csv(
        "ons_weekly_deaths_place_of_occurrence_2020"
        "_table10_deaths_by_place_age_sex_month.csv")
        if row["cause"] == "due to COVID-19"
        and row["nation"] == TABLE10_NATION
        and row["sex"] == "persons"
        and row["month_of_occurrence"] in TABLE10_MONTHS]

    home, hospital = Counter(), Counter()
    for row in rows:
        deaths = int(row["deaths"])
        if row["place_of_death"] in PLACE_HOME:
            home[row["age_group"]] += deaths
        elif row["place_of_death"] in PLACE_HOSPITAL:
            hospital[row["age_group"]] += deaths

    def group_for(band):
        if band[0] < 65:
            return "Under 65"
        return "90+" if band[0] >= 90 else f"{band[0]}-{band[0] + 4}"

    return {band: home[group_for(band)]
            / (home[group_for(band)] + hospital[group_for(band)])
            for band in BANDS}


def ons_male_population_share():
    """Male share of the ONS mid-2020 England population, per 5-year band.

    Deliberately not read off the world file: the table is meant to be a
    function of published evidence, and at 80+ the male share is near 0.35, so
    the same 1.5x ratio yields materially different rates depending on which
    shares feed it. scripts/check_outcome_rates_against_world.py asserts the
    world agrees with this.
    """
    counts = Counter()
    for row in read_csv("ons_mid2020_population_estimates"
                        "_england_by_single_year_of_age_and_sex.csv"):
        age = int(row["age_low"])
        band = next(b for b in BANDS if b[0] <= age <= b[1])
        counts[(band, row["sex"])] += int(row["people"])
    return {band: counts[(band, "males")]
            / (counts[(band, "males")] + counts[(band, "females")])
            for band in BANDS}


def ons_male_resident_share():
    """Male share of the 65+ care home resident population, ONS ad-hoc.

    The care home rows are normalised on residents rather than on England,
    because it is the resident band mean that has to return Knock's published
    23.1%. Residents are 29.1% male yet take 42.9% of Table 10's
    care-home-occurring deaths, so the male excess is if anything larger among
    residents than the 1.5x borrowed from react2_ward_2021.
    """
    counts = Counter()
    for row in read_csv("ons_care_home_weekly_deaths_2020"
                        "_care_home_population_by_age_sex.csv"):
        if (row["population"] == "Care home population"
                and row["age_group"] in ("65 to 74", "75 to 84", "85 and over")
                and row["sex"] in ("males", "females")):
            counts[row["sex"]] += int(row["people"])
    return counts["males"] / (counts["males"] + counts["females"])


def ons_resident_transferred_share():
    """Share of resident COVID deaths that happened after transfer to hospital.

    ONS care-sector release Table 4, England and Wales, registration weeks
    12-31: 75.13% in the care home, 24.54% in hospital, 0.32% elsewhere.
    Renormalised over in-place and transferred, which is the only split the
    three fatal columns can carry. Table 10 cannot give this - it counts
    deaths occurring in a care home, not deaths of residents.
    """
    counts = Counter()
    for row in read_csv("ons_care_home_weekly_deaths_2020"
                        "_table4_covid_deaths_by_place_of_death.csv"):
        if (row["nation"] == TABLE10_NATION
                and int(row["week_number"]) in CARE_HOME_WEEKS):
            counts[row["place_of_death"]] += int(
                row["covid_deaths_of_care_home_residents"])
    in_place, transferred = counts["care home"], counts["hospital"]
    return transferred / (in_place + transferred)


def sah_asymptomatic_by_class():
    """Never-symptomatic fraction by age class, sah_pnas_2021 Table 1.

    Used whole and not sex-split: the same paper tests sex and finds nothing
    (p = 0.27). A step function is deliberate - interpolating between class
    midpoints would claim a curve shape only a spline of mostly hospitalised
    cohorts supports.
    """
    wanted = {"children": "children", "adults": "adults", "elderly": "elderly"}
    return {wanted[row["stratum"]]: float(row["asymptomatic_percent"]) / 100.0
            for row in read_csv("sah_pnas_2021"
                                "_table1_asymptomatic_by_age_and_setting.csv")
            if row["stratum_class"] == "age"}


# ---------------------------------------------------------------------------
# Construction
# ---------------------------------------------------------------------------

def sex_scaled(rate, male_share, sex):
    """Split a band rate by sex at MALE_IFR_RATIO, preserving the band mean."""
    normaliser = male_share * MALE_IFR_RATIO + (1.0 - male_share)
    return rate * (MALE_IFR_RATIO if sex == "male" else 1.0) / normaliser


def outcome_row(asymptomatic, ihr, ifr, home_share, icu_share, prob_icu):
    """The eight columns, in the order the plan builds them.

    hospital and icu fall out by subtraction, so an inflated IFR shows up as a
    shrunken ward population rather than as a negative severe.
    """
    home_ifr = ifr * home_share
    hospital_ifr = ifr * (1.0 - home_share) * (1.0 - icu_share)
    icu_ifr = ifr * (1.0 - home_share) * icu_share
    icu = ihr * prob_icu - icu_ifr
    hospital = ihr - icu - icu_ifr - hospital_ifr
    severe = ihr * SEVERE_MULTIPLIER
    row = {"asymptomatic": asymptomatic, "severe": severe, "hospital": hospital,
           "icu": icu, "home_ifr": home_ifr, "hospital_ifr": hospital_ifr,
           "icu_ifr": icu_ifr}
    # mild absorbs the residual, computed off the rounded values so the row
    # sums to exactly 1.0 in the decimal the engine parses.
    row = {key: round(value, DECIMALS) for key, value in row.items()}
    row["mild"] = round(1.0 - sum(row.values()), DECIMALS)
    return row


def build_rows():
    ihr, ifr, (care_home_ihr, care_home_ifr) = knock_severity_by_band()
    prob_icu, icu_share = knock_icu_share_of_hospital_deaths()
    home_share = ons_home_share_of_non_care_home_deaths()
    male_share = ons_male_population_share()
    asymptomatic = sah_asymptomatic_by_class()
    resident_male_share = ons_male_resident_share()
    transferred = ons_resident_transferred_share()

    rows = []

    # Care home rows first: the engine matches first to last, first match
    # wins, so these have to precede the general-population rows they overlap.
    # Residents take Knock's figures unscaled - he measured them at both
    # vintages and the figure did not move (23.1% against 23.3%), so the row
    # is vintage-free by measurement, not because of where the deaths happen.
    for xlgu, transferred_share in (("Scotland",
                                     transferred * SCOTLAND_TRANSFER_RATIO),
                                    ("", transferred)):
        for sex in SEXES:
            rows.append({
                "filter.age": "65-120",
                "filter.sex": sex,
                "filter.geo_unit.XLGU": xlgu,
                "filter.activities.residence.venue_type": "care_home",
                **outcome_row(
                    asymptomatic=asymptomatic["elderly"],
                    ihr=care_home_ihr,
                    ifr=sex_scaled(care_home_ifr, resident_male_share, sex),
                    home_share=1.0 - transferred_share,
                    icu_share=icu_share[CARE_HOME_BAND],
                    prob_icu=prob_icu[CARE_HOME_BAND]),
            })

    for band in BANDS:
        for sex in SEXES:
            rows.append({
                "filter.age": f"{band[0]}-{band[1]}",
                "filter.sex": sex,
                "filter.geo_unit.XLGU": "",
                "filter.activities.residence.venue_type": "",
                **outcome_row(
                    asymptomatic=asymptomatic[ASYMPTOMATIC_CLASS_OF_BAND[band]],
                    ihr=ihr[band],
                    ifr=sex_scaled(ifr[band] * VINTAGE_IFR_SCALE,
                                   male_share[band], sex),
                    home_share=home_share[band],
                    icu_share=icu_share[band],
                    prob_icu=prob_icu[band]),
            })
    return rows


def validate(rows):
    for row in rows:
        label = (f"{row['filter.age']} {row['filter.sex']} "
                 f"{row['filter.geo_unit.XLGU'] or 'all'} "
                 f"{row['filter.activities.residence.venue_type'] or 'gp'}")
        total = sum(row[column] for column in OUTCOME_COLUMNS)
        if abs(total - 1.0) > 1e-9:
            raise SystemExit(f"row {label} sums to {total!r}, not 1.0")
        for column in OUTCOME_COLUMNS:
            if row[column] < 0.0:
                raise SystemExit(f"row {label} has {column} = {row[column]!r}")


HEADER = """\
# COVID-19 infection outcome rates, England-sourced, Wave window 2020.
# GENERATED by scripts/build_outcome_rates.py - edit that, not this file.
# Argument: plans/rebuild-covid-outcome-rates.md. Terms: CONTEXT.md.
# Evidence: data/infection_outcome_rates_evidence/.
#
# Rows are matched first to last, first match wins, so the four care home rows
# must stay above the general-population rows they overlap.
#
# Per column:
#   asymptomatic  sah_pnas_2021 Table 1, never symptomatic, 0.467 / 0.321 /
#                 0.197 over 0-18 / 19-59 / 60+, used whole. Not sex-split -
#                 the same paper tests sex and finds nothing (p = 0.27).
#   mild          residual. Absorbs everything the sourced columns do not take.
#   severe        [GUESS] sized at IHR. Nothing in the databank measures
#                 symptomatic-at-home-not-hospitalised. Disjoint from
#                 hospital, so this is a size estimate, not an identity, and
#                 it is never fitted.
#   hospital      IHR minus icu, icu_ifr and hospital_ifr. knock_stm_2021 S9
#                 supplies IHR; the subtraction is why an inflated IFR shrinks
#                 the ward population instead of driving severe negative.
#   icu           IHR x p_ICU (knock_stm_2021 S4) minus icu_ifr.
#   home_ifr      IFR x h, h = ONS Table 10 home share with the care home,
#                 other and elsewhere columns dropped and renormalised.
#   hospital_ifr  IFR x (1-h) x (1 - icu_share). Hospice folds in here:
#                 home_ifr is defined by residence and a hospice is not one.
#   icu_ifr       IFR x (1-h) x icu_share, icu_share from S4's pathway
#                 probabilities as a ratio only. Deaths after stepdown from
#                 ICU land here - the engine has no stepdown state.
#
# IFR is scaled by 1/0.79 (knock_stm_2021's own main text) because S9 is
# evaluated at the end of the second wave. Applied uniformly to all three
# fatal columns with no mechanism claimed, which leaves the place-of-death mix
# untouched and keeps ONS Table 10 available as an out-of-sample check. IHR is
# not scaled.
#
# Sex: IFR only, male 1.5x female (react2_ward_2021), normalised on ONS
# mid-2020 England shares so each band mean returns Knock's published figure.
# IHR is sex-neutral - no source measures it by sex - so hospital comes out
# sex-dependent by subtraction, males lower. That is derived, not asserted.
#
# 80-84, 85-89 and 90-120 CARRY THE SAME IHR AND THE SAME IFR BY CONSTRUCTION.
# This is not a copy-paste error and must not be interpolated: S9 stops at 80+
# and no source bands a rate above it. The three rows differ only in how that
# one IFR splits across the fatal columns, because Table 10 does band place of
# death to 80-84 / 85-89 / 90+.
#
# Care home rows: knock_stm_2021's resident risk group, IHR 19%, IFR 23.1%,
# unscaled - he measured residents at both vintages and the figure did not
# move. Place of death from ons_care_home_weekly_deaths_2020 (75.1% in place /
# 24.5% transferred); Scotland's transfer rate is multiplied by 45.5/64.0,
# NRS against ONS, as a ratio and never as a level. Sex is normalised on the
# resident population, not on England, since it is the resident mean that has
# to return 23.1%.
#
# Known gaps, deliberate: severe is unsourced; the asymptomatic gradient is
# international at both ends; the Scottish general population draws England's
# place-of-death split; care home rows have no age structure.
"""


def main():
    rows = build_rows()
    validate(rows)
    columns = ["filter.age", "filter.sex", "filter.geo_unit.XLGU",
               "filter.activities.residence.venue_type", *OUTCOME_COLUMNS]
    with open(OUT_CSV, "w", newline="") as handle:
        handle.write(HEADER)
        writer = csv.writer(handle)
        writer.writerow(columns)
        for row in rows:
            writer.writerow([row[column] if column.startswith("filter.")
                             else f"{row[column]:.{DECIMALS}f}"
                             for column in columns])
    print(f"wrote {len(rows)} rows to {OUT_CSV}")


if __name__ == "__main__":
    main()
