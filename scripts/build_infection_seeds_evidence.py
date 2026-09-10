"""Build the early-2020 regional case and death evidence for the seeding schedule.

Two stages, because the originals are large, retired or spread across sheets:

  fetch   download the publishers' releases and write the trimmed raw extracts
          into data/infection_seeds_evidence/sources/
  build   read those extracts and write the three derived tables

`build` is the reproducible half and needs no network; `fetch` exists so the
extracts can be re-made if a source is revised. Run `fetch` then `build`.

Definitions are fixed by docs/adr/0002-death-series-definition-for-seed-derivation.md.
Scope, and what each table is for, is in docs/missions/mission_early_2020_regional_data.md.

Usage:  python3 scripts/build_infection_seeds_evidence.py fetch [--cache DIR]
        python3 scripts/build_infection_seeds_evidence.py build
"""

import argparse
import json
import sys
import zipfile
from pathlib import Path

import pandas as pd
import requests

REPO = Path(__file__).resolve().parent.parent
EVIDENCE_DIR = REPO / "data" / "infection_seeds_evidence"
SOURCES_DIR = EVIDENCE_DIR / "sources"
XLGU_REFERENCE_CSV = REPO / "data" / "infection_fatality_by_xlgu.csv"

# The publisher's names for the eleven XLGUs, where they differ from the world's.
# Everything not listed here already matches; raw extracts keep the publisher's
# spelling and only the derived tables are renamed.
XLGU_RENAMES = {"East": "East of England"}

# Northern Ireland is in several of the releases and in none of the derived
# tables: the GB world has no NI. See the mission's "must be removable".
EXCLUDED_AREAS = {"Northern Ireland"}

# ONS reports England and Wales combined alongside the regions. Neither is an
# XLGU, and summing them with the regions would double count.
AGGREGATE_AREAS = {"England", "England and Wales", "ENGLAND, WALES AND ELSEWHERE",
                   "England, Wales and Elsewhere", "United Kingdom"}

USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) june-plus-plus seeding evidence"

UKHSA_CASES_ZIP = "https://archive.ukhsa-dashboard.data.gov.uk/coronavirus-dashboard/cases.zip"
UKHSA_DEATHS_ZIP = "https://archive.ukhsa-dashboard.data.gov.uk/coronavirus-dashboard/deaths.zip"
ONS_DEPRIVATION_XLSX = (
    "https://www.ons.gov.uk/file?uri=/peoplepopulationandcommunity/birthsdeathsandmarriages/"
    "deaths/datasets/deathsinvolvingcovid19bylocalareaanddeprivation/"
    "1marchand31july2020/referencetables1.xlsx"
)
ONS_JUNE2020_XLSX = (
    "https://www.ons.gov.uk/file?uri=/peoplepopulationandcommunity/birthsdeathsandmarriages/"
    "deaths/datasets/deathsinvolvingcovid19englandandwales/"
    "june2020/referencetables.xlsx"
)
ONS_LAHB_XLSX = (
    "https://www.ons.gov.uk/file?uri=/peoplepopulationandcommunity/healthandsocialcare/"
    "causesofdeath/datasets/deathregistrationsandoccurrencesbylocalauthorityandhealthboard/"
    "2020/lahbtablesweek01to532020datawk232021.xlsx"
)
NRS_WEEKLY_XLSX = "https://www.nrscotland.gov.uk/media/sycfmalz/weekly-deaths-2020-2024.xlsx"
LAD20_RGN20_LOOKUP = (
    "https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/"
    "LAD20_RGN20_EN_LU_ac320f89513b454ca1ccdb00300ffd38/FeatureServer/0/query"
    "?where=1%3D1&outFields=LAD20CD,LAD20NM,RGN20CD,RGN20NM&returnGeometry=false"
    "&f=json&resultRecordCount=1000"
)
NOMIS_AGE_CSV = (
    "https://www.nomisweb.co.uk/api/v01/dataset/NM_161_1.data.csv"
    "?geography=2092957699TYPE480,2092957700"
    "&cause_of_death=127001,127002&gender=0,1,2"
    "&age=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20"
    "&measure=1&measures=20100&time=2020"
    "&select=date,geography_name,geography_code,cause_of_death_name,gender_name,"
    "age_name,measure_name,obs_value"
)

# ONS week 1 of 2020 ended Friday 3 January, so week n ends 3 Jan + 7(n-1) days.
# Both the local-authority release and NRS number their weeks this way, but NRS
# weeks run Monday to Sunday. Each series carries its own period_start.
ONS_WEEK_1_END = pd.Timestamp("2020-01-03")

# The month blocks Table 1 of the local area and deprivation release carries.
MONTHS = ("March", "April", "May", "June", "July")


# --------------------------------------------------------------------------
# fetch
# --------------------------------------------------------------------------

def download(url, cache_path):
    """Fetch url once, keeping the body in cache_path for re-runs."""
    if cache_path.exists() and cache_path.stat().st_size > 0:
        return cache_path
    print(f"  downloading {url}")
    response = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=1800)
    response.raise_for_status()
    cache_path.write_bytes(response.content)
    return cache_path


def sheet_to_frame(workbook_path, sheet_name, header_row):
    return pd.read_excel(workbook_path, sheet_name=sheet_name,
                         header=header_row, engine="openpyxl")


def fetch_ukhsa_series(cache_dir):
    """The UKHSA archive of the retired coronavirus dashboard.

    Four metrics matter here, all trimmed to the two waves' combined window,
    2020-01-01 to 2021-04-30 ([[mission_second_wave_sources]] category 6):

      newDailyNsoDeathsByDeathDate  death-certificate deaths by date of death,
                                    published for the four nations and for the
                                    nine English regions. This is the ONS and
                                    NRS involving-COVID series redistributed by
                                    UKHSA, at daily resolution and regional
                                    geography at once.
      region_newCasesBySpecimenDate English regional cases by specimen date.
      nation_newCasesBySpecimenDate Cases by specimen date for all four
                                    nations — the second-wave extension found
                                    this exists (the retired dashboard's
                                    replacement API does not carry it), which
                                    closes the "no Welsh or Scottish case
                                    series" gap the first-wave build left open.

    newDeaths28DaysByDeathDateAgeDemographics is *not* extracted: every value in
    the archived file is blank, for regions and nations alike.
    """
    for label, url, members in [
        ("cases", UKHSA_CASES_ZIP, {
            "Cases/region_newCasesBySpecimenDate.csv":
                "ukhsa_archive_region_newCasesBySpecimenDate.csv",
            "Cases/nation_newCasesBySpecimenDate.csv":
                "ukhsa_archive_nation_newCasesBySpecimenDate.csv"}),
        ("deaths", UKHSA_DEATHS_ZIP, {
            "Deaths/region_newDailyNsoDeathsByDeathDate.csv":
                "ukhsa_archive_region_newDailyNsoDeathsByDeathDate.csv",
            "Deaths/nation_newDailyNsoDeathsByDeathDate.csv":
                "ukhsa_archive_nation_newDailyNsoDeathsByDeathDate.csv"}),
    ]:
        archive = download(url, cache_dir / f"ukhsa_{label}.zip")
        with zipfile.ZipFile(archive) as bundle:
            for member, out_name in members.items():
                with bundle.open(member) as handle:
                    frame = pd.read_csv(handle)
                frame = frame[(frame["date"] >= "2020-01-01") & (frame["date"] <= "2021-04-30")]
                frame.to_csv(SOURCES_DIR / out_name, index=False)
                print(f"  wrote {out_name} ({len(frame)} rows)")


def fetch_ons_deprivation(cache_dir):
    """Regions by month and sex, deaths involving COVID-19, registered to 15 Aug 2020.

    Table 1's header is two rows deep with blank spacer columns between the
    month blocks, so it is read positionally and re-emitted long.
    """
    workbook = download(ONS_DEPRIVATION_XLSX, cache_dir / "ons_dep_mar_jul2020.xlsx")
    raw = pd.read_excel(workbook, sheet_name="Table 1", header=None, engine="openpyxl")

    month_columns = {}
    for column in range(raw.shape[1]):
        month = raw.iat[3, column]
        if isinstance(month, str) and month.strip() in MONTHS:
            month_columns[month.strip()] = column

    records = []
    for row in range(5, raw.shape[0]):
        cause = raw.iat[row, 0]
        if not isinstance(cause, str) or cause not in ("All causes", "COVID-19", "Non COVID-19"):
            continue
        for month, column in month_columns.items():
            records.append({
                "Cause of death": cause,
                "Sex": raw.iat[row, 1],
                "Area of usual residence code": raw.iat[row, 2],
                "Area of usual residence name": raw.iat[row, 3],
                "Month": month,
                "Deaths": raw.iat[row, column],
            })
    frame = pd.DataFrame.from_records(records)
    frame.to_csv(SOURCES_DIR / "ons_local_area_deprivation_table1_reg_2020-08-15.csv",
                 index=False)
    print(f"  wrote ons_local_area_deprivation_table1_reg_2020-08-15.csv ({len(frame)} rows)")


def fetch_ons_june_bulletin(cache_dir):
    """England and Wales daily, deaths *due to* COVID-19, registered to 4 Jul 2020.

    National only, so it contributes no XLGU rows. It is committed because it
    is the one release carrying the underlying-cause basis at daily resolution,
    and ADR 0002 records the involving/due-to ratio it establishes.
    """
    workbook = download(ONS_JUNE2020_XLSX, cache_dir / "ons_june2020_referencetables.xlsx")
    frame = sheet_to_frame(workbook, "Table 4", header_row=9)
    frame = frame.dropna(subset=["Date"]).drop(columns=[
        column for column in frame.columns if column.startswith("Unnamed")])
    frame["Date"] = pd.to_datetime(frame["Date"]).dt.date
    frame.to_csv(SOURCES_DIR / "ons_june2020_table4_daily_reg_2020-07-04.csv", index=False)
    print(f"  wrote ons_june2020_table4_daily_reg_2020-07-04.csv ({len(frame)} rows)")


def fetch_lad_to_region_lookup(cache_dir):
    """ONS Open Geography LAD (April 2020) to Region lookup, England."""
    payload = download(LAD20_RGN20_LOOKUP, cache_dir / "lad20_rgn20.json")
    features = json.loads(payload.read_text())["features"]
    frame = pd.DataFrame([feature["attributes"] for feature in features])
    frame = frame[["LAD20CD", "LAD20NM", "RGN20CD", "RGN20NM"]].sort_values("LAD20CD")
    frame.to_csv(SOURCES_DIR / "ons_lad20_to_rgn20_lookup.csv", index=False)
    print(f"  wrote ons_lad20_to_rgn20_lookup.csv ({len(frame)} rows)")


def fetch_ons_lahb(cache_dir):
    """Local authority by week by place of death, occurrences to 19 Jun 2021.

    Two things have to happen before this is committable. Lower-tier local
    authority data is out of scope, and the sheet is 218k rows, so English
    authorities are summed to region using the committed lookup. And Wales
    appears twice, once as W06 local authorities and once as health boards, so
    the health board rows are dropped rather than summed.
    """
    workbook = download(ONS_LAHB_XLSX, cache_dir / "lahb2020.xlsx")
    raw = sheet_to_frame(workbook, "Occurrences - All data", header_row=3)

    lookup = pd.read_csv(SOURCES_DIR / "ons_lad20_to_rgn20_lookup.csv")
    to_region = dict(zip(lookup["LAD20CD"], lookup["RGN20NM"]))

    local_authorities = raw[raw["Geography type"] == "Local Authority"].copy()
    unmapped = sorted({code for code in local_authorities["Area code"]
                       if code.startswith("E") and code not in to_region})
    if unmapped:
        raise SystemExit(f"English local authorities missing from the lookup: {unmapped}")

    local_authorities["Area name"] = [
        to_region[code] if code.startswith("E") else "Wales"
        for code in local_authorities["Area code"]]

    grouped = (local_authorities
               .groupby(["Area name", "Cause of death", "Week number", "Place of death"],
                        as_index=False)["Number of deaths"].sum())
    grouped.to_csv(SOURCES_DIR / "ons_lahb_occurrences_by_region_reg_2021-06-19.csv",
                   index=False)
    print("  wrote ons_lahb_occurrences_by_region_reg_2021-06-19.csv "
          f"({len(grouped)} rows, summed from {len(local_authorities)})")


def fetch_nrs_weekly(cache_dir):
    """National Records of Scotland weekly deaths, 2020 to 2024 consolidated file.

    Table 11 is the find: Scotland daily by date of *occurrence* as well as by
    registration. ADR 0002 assumed no Scottish occurrence series existed. Tables
    9 and 4 are registration-only and carry the age/sex and location cuts.
    """
    workbook = download(NRS_WEEKLY_XLSX, cache_dir / "nrs_weekly_deaths_2020_2024.xlsx")
    for sheet, header_row, out_name in [
        ("Table11", 5, "nrs_table11_daily_covid_occurrence_and_registration.csv"),
        ("Table9", 4, "nrs_table9_weekly_covid_registrations_by_age_sex.csv"),
        ("Table4", 5, "nrs_table4_weekly_registrations_by_location.csv"),
    ]:
        frame = sheet_to_frame(workbook, sheet, header_row)
        frame = frame.dropna(how="all")
        frame.to_csv(SOURCES_DIR / out_name, index=False)
        print(f"  wrote {out_name} ({len(frame)} rows)")


def fetch_nomis_age(cache_dir):
    """NOMIS NM_161: deaths by underlying cause, sex and age, regions and Wales, 2020.

    The only machine-readable source found that crosses English region with age
    band for COVID deaths. Annual, by registration, underlying cause — three
    steps away from the primary series, and labelled as such per row.
    """
    payload = download(NOMIS_AGE_CSV, cache_dir / "nomis_nm161_2020.csv")
    frame = pd.read_csv(payload)
    frame.to_csv(SOURCES_DIR / "nomis_nm161_covid_deaths_by_region_age_sex_2020.csv",
                 index=False)
    print(f"  wrote nomis_nm161_covid_deaths_by_region_age_sex_2020.csv ({len(frame)} rows)")


def fetch(cache_dir):
    cache_dir.mkdir(parents=True, exist_ok=True)
    SOURCES_DIR.mkdir(parents=True, exist_ok=True)
    print("UKHSA archive")
    fetch_ukhsa_series(cache_dir)
    print("ONS local area and deprivation")
    fetch_ons_deprivation(cache_dir)
    print("ONS June 2020 bulletin")
    fetch_ons_june_bulletin(cache_dir)
    print("ONS Open Geography")
    fetch_lad_to_region_lookup(cache_dir)
    print("ONS local authority and health board")
    fetch_ons_lahb(cache_dir)
    print("National Records of Scotland")
    fetch_nrs_weekly(cache_dir)
    print("NOMIS")
    fetch_nomis_age(cache_dir)


# --------------------------------------------------------------------------
# build
# --------------------------------------------------------------------------

def expected_xlgus():
    return list(pd.read_csv(XLGU_REFERENCE_CSV)["xlgu"])


def to_xlgu(name):
    """Publisher's area name to the world's XLGU name, or None if not an XLGU."""
    if not isinstance(name, str):
        return None
    name = name.strip()
    name = XLGU_RENAMES.get(name, name)
    if name in EXCLUDED_AREAS or name in AGGREGATE_AREAS:
        return None
    return name


def ons_week_bounds(week_number):
    """Period covered by ONS week n of 2020, Saturday to Friday."""
    end = ONS_WEEK_1_END + pd.Timedelta(days=7 * (int(week_number) - 1))
    return end - pd.Timedelta(days=6), end


def nrs_week_bounds(week_beginning):
    start = pd.Timestamp(week_beginning)
    return start, start + pd.Timedelta(days=6)


def normalise_sex(series):
    """Publishers disagree on plural: ONS says Males, NOMIS says Male."""
    return (series.str.strip().str.lower()
            .replace({"total": "persons", "male": "males", "female": "females"}))


def normalise_age_band(series):
    """Bands differ genuinely between sources; only the notation is normalised."""
    return (series.str.strip()
            .str.replace("Aged ", "", regex=False)
            .str.replace(" to ", "-", regex=False)
            .replace({"<1": "under 1", "90 and over": "90+", "85 or more": "85+"}))


def numeric(series):
    """ONS and NRS both use text placeholders such as [z], : and u for absent values."""
    return pd.to_numeric(series, errors="coerce")


def build_daily_deaths():
    """The primary series: eleven XLGUs, daily, by occurrence, involving COVID-19,
    2020-01-01 to 2021-04-30."""
    regions = pd.read_csv(
        SOURCES_DIR / "ukhsa_archive_region_newDailyNsoDeathsByDeathDate.csv")
    nations = pd.read_csv(
        SOURCES_DIR / "ukhsa_archive_nation_newDailyNsoDeathsByDeathDate.csv")
    # England is the sum of the nine regions already present; Wales and Scotland
    # are XLGUs in their own right, and Northern Ireland is not in the GB world.
    nations = nations[nations["area_name"].isin(["Wales", "Scotland"])]

    frame = pd.concat([regions, nations], ignore_index=True)
    frame["xlgu"] = frame["area_name"].map(to_xlgu)
    frame = frame.dropna(subset=["xlgu"])
    frame["deaths"] = numeric(frame["value"])

    return pd.DataFrame({
        "xlgu": frame["xlgu"],
        "period_start": frame["date"],
        "period_end": frame["date"],
        "deaths": frame["deaths"],
        "cause_basis": "involving",
        "date_basis": "occurrence",
        "place_of_death": "all",
        "source_id": "ukhsa_archive_nso_daily",
    })


def build_weekly_place_of_death():
    """Ten XLGUs by week and place of death, from the local authority release."""
    frame = pd.read_csv(SOURCES_DIR / "ons_lahb_occurrences_by_region_reg_2021-06-19.csv")
    frame = frame[frame["Cause of death"] == "COVID 19"].copy()
    frame["xlgu"] = frame["Area name"].map(to_xlgu)
    frame = frame.dropna(subset=["xlgu"])

    bounds = frame["Week number"].map(ons_week_bounds)
    return pd.DataFrame({
        "xlgu": frame["xlgu"],
        "period_start": [start.date() for start, _ in bounds],
        "period_end": [end.date() for _, end in bounds],
        "deaths": numeric(frame["Number of deaths"]),
        "cause_basis": "involving",
        "date_basis": "occurrence",
        "place_of_death": frame["Place of death"],
        "source_id": "ons_lahb_occurrences",
    })


def build_scotland_place_of_death():
    """Scotland by week and location of death. Registration basis: NRS publishes
    the location cut only against registration date, unlike its daily Table 11."""
    frame = pd.read_csv(SOURCES_DIR / "nrs_table4_weekly_registrations_by_location.csv")
    frame = frame[numeric(frame["Registration year"]) == 2020].copy()
    frame["deaths"] = numeric(frame["COVID-19 mentions"])
    frame = frame.dropna(subset=["deaths"])

    bounds = frame["Week beginning"].map(nrs_week_bounds)
    return pd.DataFrame({
        "xlgu": "Scotland",
        "period_start": [start.date() for start, _ in bounds],
        "period_end": [end.date() for _, end in bounds],
        "deaths": frame["deaths"],
        "cause_basis": "involving",
        "date_basis": "registration",
        "place_of_death": frame["Location"],
        "source_id": "nrs_table4_location",
    })


def build_monthly_regions():
    """Ten XLGUs by month, the August 2020 vintage of the same involving series.

    Superseded as a source of counts by the daily UKHSA extract, and carried
    because it is the vintage the timeline document and ADR 0002 quote, so the
    revision between them stays visible rather than being asserted.
    """
    frame = pd.read_csv(
        SOURCES_DIR / "ons_local_area_deprivation_table1_reg_2020-08-15.csv")
    frame = frame[(frame["Cause of death"] == "COVID-19") & (frame["Sex"] == "Persons")].copy()
    frame["xlgu"] = frame["Area of usual residence name"].map(to_xlgu)
    frame = frame.dropna(subset=["xlgu"])

    starts = pd.to_datetime(frame["Month"] + " 2020", format="%B %Y")
    return pd.DataFrame({
        "xlgu": frame["xlgu"],
        "period_start": [start.date() for start in starts],
        "period_end": [(start + pd.offsets.MonthEnd(1)).date() for start in starts],
        "deaths": numeric(frame["Deaths"]),
        "cause_basis": "involving",
        "date_basis": "occurrence",
        "place_of_death": "all",
        "source_id": "ons_local_area_deprivation_2020-08-15",
    })


def build_deaths_by_xlgu():
    frame = pd.concat([build_daily_deaths(),
                       build_weekly_place_of_death(),
                       build_scotland_place_of_death(),
                       build_monthly_regions()], ignore_index=True)
    frame = frame.dropna(subset=["deaths"])
    frame["deaths"] = frame["deaths"].astype(int)
    return frame.sort_values(["source_id", "xlgu", "period_start", "place_of_death"])


def build_nomis_age():
    """Nine English regions and Wales by age band and sex, calendar 2020.

    U07.1 and U07.2 are summed: they are virus-identified and virus-not-identified
    COVID-19, one cause split by whether a test confirmed it.
    """
    frame = pd.read_csv(
        SOURCES_DIR / "nomis_nm161_covid_deaths_by_region_age_sex_2020.csv")
    frame = frame[frame["AGE_NAME"] != "total (all ages)"].copy()
    frame["xlgu"] = frame["GEOGRAPHY_NAME"].map(to_xlgu)
    frame = frame.dropna(subset=["xlgu"])

    grouped = (frame
               .groupby(["xlgu", "AGE_NAME", "GENDER_NAME"], as_index=False)["OBS_VALUE"]
               .sum())
    return pd.DataFrame({
        "xlgu": grouped["xlgu"],
        "period_start": "2020-01-01",
        "period_end": "2020-12-31",
        "age_band": normalise_age_band(grouped["AGE_NAME"]),
        "sex": normalise_sex(grouped["GENDER_NAME"]),
        "deaths": grouped["OBS_VALUE"].astype(int),
        "cause_basis": "underlying",
        "date_basis": "registration",
        "source_id": "nomis_nm161_2020",
    })


def build_scotland_age():
    """Scotland by week, age band and sex. Registration basis, involving cause."""
    frame = pd.read_csv(
        SOURCES_DIR / "nrs_table9_weekly_covid_registrations_by_age_sex.csv")
    frame = frame[numeric(frame["Registration year"]) == 2020].copy()

    age_columns = [column for column in frame.columns
                   if column not in ("Registration year", "Week number",
                                     "Week beginning", "Sex", "All ages")]
    long = frame.melt(id_vars=["Week beginning", "Sex"], value_vars=age_columns,
                      var_name="age_band", value_name="deaths")
    long["deaths"] = numeric(long["deaths"])
    long = long.dropna(subset=["deaths"])

    bounds = long["Week beginning"].map(nrs_week_bounds)
    return pd.DataFrame({
        "xlgu": "Scotland",
        "period_start": [start.date() for start, _ in bounds],
        "period_end": [end.date() for _, end in bounds],
        "age_band": normalise_age_band(long["age_band"]),
        "sex": normalise_sex(long["Sex"]),
        "deaths": long["deaths"].astype(int),
        "cause_basis": "involving",
        "date_basis": "registration",
        "source_id": "nrs_table9_age_sex",
    })


def build_monthly_sex():
    """Ten XLGUs by month and sex, no age split.

    Carried in the age table rather than the death table because sex is the
    dimension that separates it, and dropping it would lose the only monthly
    sex cut the mission has.
    """
    frame = pd.read_csv(
        SOURCES_DIR / "ons_local_area_deprivation_table1_reg_2020-08-15.csv")
    frame = frame[frame["Cause of death"] == "COVID-19"].copy()
    frame["xlgu"] = frame["Area of usual residence name"].map(to_xlgu)
    frame = frame.dropna(subset=["xlgu"])
    frame["deaths"] = numeric(frame["Deaths"])
    frame = frame.dropna(subset=["deaths"])

    starts = pd.to_datetime(frame["Month"] + " 2020", format="%B %Y")
    return pd.DataFrame({
        "xlgu": frame["xlgu"],
        "period_start": [start.date() for start in starts],
        "period_end": [(start + pd.offsets.MonthEnd(1)).date() for start in starts],
        "age_band": "all ages",
        "sex": normalise_sex(frame["Sex"]),
        "deaths": frame["deaths"].astype(int),
        "cause_basis": "involving",
        "date_basis": "occurrence",
        "source_id": "ons_local_area_deprivation_2020-08-15",
    })


def build_deaths_by_xlgu_age():
    frame = pd.concat([build_nomis_age(), build_scotland_age(), build_monthly_sex()],
                      ignore_index=True)
    return frame.sort_values(["source_id", "xlgu", "period_start", "sex", "age_band"])


def build_regional_cases():
    """Nine English regions by specimen date."""
    frame = pd.read_csv(SOURCES_DIR / "ukhsa_archive_region_newCasesBySpecimenDate.csv")
    frame["xlgu"] = frame["area_name"].map(to_xlgu)
    frame = frame.dropna(subset=["xlgu"])
    frame["cases"] = numeric(frame["value"])
    frame = frame.dropna(subset=["cases"])

    return pd.DataFrame({
        "xlgu": frame["xlgu"],
        "specimen_date": frame["date"],
        "cases": frame["cases"].astype(int),
        "date_basis": "specimen",
        "source_id": "ukhsa_archive_cases_specimen",
    })


def build_nation_cases():
    """Wales and Scotland by specimen date, from the national cut of the same
    metric. Closes the "no Welsh or Scottish case series" gap the first-wave
    build left open; England is dropped here since the regional file already
    sums to it and double-summing would double count."""
    frame = pd.read_csv(SOURCES_DIR / "ukhsa_archive_nation_newCasesBySpecimenDate.csv")
    frame = frame[frame["area_name"].isin(["Wales", "Scotland"])].copy()
    frame["xlgu"] = frame["area_name"].map(to_xlgu)
    frame["cases"] = numeric(frame["value"])
    frame = frame.dropna(subset=["cases"])

    return pd.DataFrame({
        "xlgu": frame["xlgu"],
        "specimen_date": frame["date"],
        "cases": frame["cases"].astype(int),
        "date_basis": "specimen",
        "source_id": "ukhsa_archive_cases_specimen_nation",
    })


def build_cases_by_xlgu():
    frame = pd.concat([build_regional_cases(), build_nation_cases()], ignore_index=True)
    return frame.sort_values(["xlgu", "specimen_date"])


def check(deaths, ages, cases):
    """Reconciliations worth failing the build over."""
    reference = set(expected_xlgus())

    for name, frame in [("deaths", deaths), ("deaths by age", ages), ("cases", cases)]:
        unknown = set(frame["xlgu"]) - reference
        if unknown:
            raise SystemExit(f"{name}: area names not in {XLGU_REFERENCE_CSV.name}: {unknown}")

    primary = deaths[deaths["source_id"] == "ukhsa_archive_nso_daily"]
    missing = reference - set(primary["xlgu"])
    if missing:
        raise SystemExit(f"primary death series is missing XLGUs: {sorted(missing)}")

    # The daily series and the August 2020 monthly vintage are the same ONS
    # series at different vintages, so March should agree to within the revision.
    march = primary[(primary["period_start"] >= "2020-03-01")
                    & (primary["period_start"] <= "2020-03-31")]
    daily_march = march.groupby("xlgu")["deaths"].sum()
    monthly = deaths[(deaths["source_id"] == "ons_local_area_deprivation_2020-08-15")
                     & (deaths["period_start"].astype(str) == "2020-03-01")]
    monthly_march = monthly.set_index("xlgu")["deaths"]

    print("\nMarch 2020 deaths involving COVID-19, by XLGU")
    print(f"{'xlgu':<26}{'daily (2023)':>14}{'monthly (Aug 2020)':>20}{'revision':>10}")
    for xlgu in expected_xlgus():
        later = int(daily_march.get(xlgu, 0))
        earlier = monthly_march.get(xlgu)
        if pd.isna(earlier):
            print(f"{xlgu:<26}{later:>14}{'-':>20}{'-':>10}")
            continue
        earlier = int(earlier)
        drift = (later - earlier) / earlier if earlier else float("nan")
        if abs(drift) > 0.05:
            raise SystemExit(
                f"{xlgu}: daily and monthly vintages differ by {drift:.1%}, "
                "which is beyond the expected revision. Check the extraction.")
        print(f"{xlgu:<26}{later:>14}{earlier:>20}{drift:>9.1%}")
    print(f"{'total':<26}{int(daily_march.sum()):>14}{int(monthly_march.sum()):>20}")


def build():
    deaths = build_deaths_by_xlgu()
    ages = build_deaths_by_xlgu_age()
    cases = build_cases_by_xlgu()
    check(deaths, ages, cases)

    for frame, name in [(deaths, "deaths_by_xlgu.csv"),
                        (ages, "deaths_by_xlgu_age.csv"),
                        (cases, "cases_by_xlgu.csv")]:
        frame.to_csv(EVIDENCE_DIR / name, index=False)
        print(f"wrote {name} ({len(frame)} rows)")


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["fetch", "build"])
    parser.add_argument("--cache", type=Path,
                        default=Path("/tmp/infection_seeds_evidence_cache"),
                        help="where fetch keeps the downloaded originals")
    arguments = parser.parse_args(argv)
    if arguments.stage == "fetch":
        fetch(arguments.cache)
    else:
        build()


if __name__ == "__main__":
    main(sys.argv[1:])
