"""Build the regional mask-wearing and working-from-home evidence for Great Britain, 2020-21.

Working from home covers the eleven XLGUs (nine English regions, Wales, Scotland);
mask wearing covers the nine English regions only.

Two stages, because the YouGov respondent-level file is large and is not ours to
redistribute (YouGov copyright, academic use only):

  fetch   download the ONS subnational workbook, the ONS Labour Market Survey
          homeworking tables, the ONS weekly OPN homeworking series, the ONS
          APS 2020 regional homeworking chart data, the Imperial-YouGov UK respondent file, the HMRC regional furlough
          releases and the HMRC final release (UK daily furlough series)
          into the cache directory
  build   read those and write the derived tables and figures into
          data/regional_adherence_evidence/sources/

Only aggregates are written into the repository; the YouGov respondent file
stays in the cache. Run `fetch` then `build`.

Scope, and what each table is for, is in data/regional_adherence_evidence/README.md.

Usage:  python3 scripts/build_regional_adherence_evidence.py fetch [--cache DIR]
        python3 scripts/build_regional_adherence_evidence.py build [--cache DIR]
"""

import argparse
import re
import zipfile
from pathlib import Path

import matplotlib
import numpy as np
import openpyxl
import pandas as pd
import requests

matplotlib.use("Agg")
import matplotlib.pyplot as plt

REPO = Path(__file__).resolve().parent.parent
EVIDENCE_DIR = REPO / "data" / "regional_adherence_evidence"
SOURCES_DIR = EVIDENCE_DIR / "sources"
DEFAULT_CACHE = REPO / "tmp" / "regional_adherence_evidence"

ONS_SUBNATIONAL_URL = (
    "https://www.ons.gov.uk/file?uri=/peoplepopulationandcommunity/healthandsocialcare/"
    "healthandwellbeing/datasets/coronavirusandthesocialimpactsonhouseholdsinsubnational"
    "areasingreatbritain/current/subnationalhouseholdsfinal.xlsx"
)
# Labour Market Survey, April 2020: any homeworking in the reference week, UK countries and
# regions. Experimental; total sample 4,118.
ONS_LMS_HOMEWORKING_URL = (
    "https://www.ons.gov.uk/file?uri=/employmentandlabourmarket/peopleinwork/"
    "employmentandemployeetypes/datasets/homeworking/april2020/finaltables.xlsx"
)
# Weekly OPN share of adults working from home, Great Britain, Apr 2020 - Jan 2022: chart data
# for Figure 5 of "Homeworking and spending during the coronavirus (COVID-19) pandemic".
ONS_OPN_WEEKLY_HOMEWORKING_URL = (
    "https://www.ons.gov.uk/visualisations/dvc1801/small-multiple-line-homework-osi/"
    "datadownload.xlsx"
)
# Annual Population Survey 2020: share of workers who did any work from home, UK NUTS1 regions.
# Chart data for Figures 11 (by type of homeworking) and 12 (standardised for industry mix) of
# "Homeworking hours, rewards and opportunities in the UK: 2011 to 2020". Legacy .xls.
ONS_APS_HOMEWORKING_ARTICLE = (
    "https://www.ons.gov.uk/generator?uri=/employmentandlabourmarket/peopleinwork/"
    "labourproductivity/articles/homeworkinghoursrewardsandopportunitiesintheuk2011to2020/"
    "2021-04-19/"
)
ONS_APS_HOMEWORKING_BY_TYPE_URL = ONS_APS_HOMEWORKING_ARTICLE + "6a675601&format=xls"
ONS_APS_HOMEWORKING_STANDARDISED_URL = ONS_APS_HOMEWORKING_ARTICLE + "409e578e&format=xls"
YOUGOV_UK_URL = (
    "https://raw.githubusercontent.com/YouGov-Data/covid-19-tracker/master/data/united-kingdom.zip"
)

HMRC_ASSETS = "https://assets.publishing.service.gov.uk/media/"
# HMRC Coronavirus Job Retention Scheme releases with regional furlough take-up:
# release -> (url, sheet). The July 2020 release is cumulative (ever furloughed, claims to
# 30 Jun 2020); later ones give month-end counts, the last date in each provisional.
HMRC_CJRS_RELEASES = {
    "2020-07-15": (HMRC_ASSETS + "5f0dcc9ad3bf7f03a773b690/CJRS_Statistics_July_2020_tables.xlsx",
                   "3. Region"),
    "2020-12-17": (HMRC_ASSETS + "6101183f8fa8f504411ef46b/"
                   "CJRS_Statistics_December_2020_-_data_tables.xlsx", "10. Region and gender"),
    "2021-01-28": (HMRC_ASSETS + "602e5ac58fa8f5432ede7873/"
                   "CJRS_Statistics_January_2021_-_data_tables.xlsx", "10. Region and gender"),
    "2021-02-25": (HMRC_ASSETS + "6036240c8fa8f54813784202/"
                   "CJRS_Statistics_February_2021_-_data_tables.xlsx", "11. Region and gender"),
    "2021-03-25": (HMRC_ASSETS + "605b11bcd3bf7f2f123772c1/"
                   "CJRS_Statistics_March_2021_-_data_tables.xlsx", "11. Region and gender"),
    "2021-05-06": (HMRC_ASSETS + "60e70e798fa8f50c7977922c/"
                   "CJRS_Statistics_06May_2021_-_data_tables.xlsx", "11. Region and gender"),
    "2021-06-03": (HMRC_ASSETS + "60e70d04e90e0764d1be26c8/"
                   "CJRS_Statistics_June_2021_-_data_tables.xlsx", "11. Region and gender"),
}
HMRC_CUMULATIVE_RELEASE = "2020-07-15"
HMRC_CUMULATIVE_TO = "2020-06-30"
# Final CJRS release (16 Dec 2021): Table 2 is the UK daily count of employments on
# furlough, 1 Mar 2020 - 30 Sep 2021. No regional split; it gives the summer furlough
# factor, the time-average over the summer phase relative to the 31 Jul regional snapshot.
HMRC_FINAL_RELEASE = "2021-12-16"
HMRC_FINAL_URL = (HMRC_ASSETS + "61b877fbe90e07044b1ef614/"
                  "CJRS_Statistics_16_December_2021_-_Extension_2_reference_tables.xlsx")
HMRC_DAILY_SHEET = "2. Time series"
# First-wave phases of the away-from-work Policies, [start, end): the same for every band.
FIRST_WAVE_PHASES = {"spring": ("2020-03-23", "2020-06-04"),
                     "summer": ("2020-06-04", "2020-07-31")}
# Bands of the away-from-work Policies: XLGUs grouped where the evidence does not separate
# them. Every XLGU is in exactly one band.
AWAY_FROM_WORK_BANDS = {
    "london": ["London"],
    "south_east": ["South East"],
    "north_east": ["North East"],
    "wales": ["Wales"],
    "scotland": ["Scotland"],
    "rest_of_england": ["North West", "Yorkshire and The Humber", "East Midlands",
                        "West Midlands", "East of England", "South West"],
}
# World workforce per XLGU (N, H, M), written by scripts/build_world_workforce_by_xlgu.py.
WORLD_WORKFORCE_TABLE = "world_workforce_by_xlgu.csv"
# The summer phase's regional F is HMRC's 31 Jul take-up; the daily series is averaged
# from the summer start to that snapshot inclusive.
HMRC_SUMMER_SNAPSHOT = "2020-07-31"
# Derived tables use the world's XLGU names, which ONS already uses; the other producers
# are renamed onto them.
HMRC_REGION_RENAMES = {"East": "East of England",
                       "Yorkshire And The Humber": "Yorkshire and The Humber"}
LMS_REGION_RENAMES = {"East": "East of England", "All Persons": "United Kingdom"}
APS_REGION_RENAMES = {"Yorkshire and the Humber": "Yorkshire and The Humber",
                      "Yorkshire and Humber": "Yorkshire and The Humber"}
YOUGOV_REGION_RENAMES = {"Yorkshire and the Humber": "Yorkshire and The Humber"}

ENGLISH_REGIONS = [
    "North East", "North West", "Yorkshire and The Humber",
    "East Midlands", "West Midlands", "East of England",
    "London", "South East", "South West",
]
XLGUS = ENGLISH_REGIONS + ["Wales", "Scotland"]
NATIONS = ["England", "Wales", "Scotland"]

ONS_PERIODS = {
    "20/03/2020 to 31/05/2020": ("2020-03-20", "2020-05-31"),
    "04/06/2020 to 02/08/2020": ("2020-06-04", "2020-08-02"),
    "07/01/2021 to 28/03/2021": ("2021-01-07", "2021-03-28"),
}
ONS_PERIODS_BY_START = {start: end for start, end in ONS_PERIODS.values()}
ONS_WORKING_FROM_HOME_ANSWERS = [
    "Yes, worked from home", "Not able to work from home", "No, did not work from home",
]

YOUGOV_WINDOW_END = "2021-05-01"
YOUGOV_RESPONSES = ["Always", "Frequently", "Sometimes", "Rarely", "Not at all"]
EMPLOYED = ["Full time employment", "Part time employment"]
# item -> (topic, setting, restrict to employed respondents)
YOUGOV_ITEMS = {
    "i12_health_1": ("mask", "worn a face mask outside home", False),
    "i12_health_22": ("mask", "worn a face mask inside a supermarket", False),
    "i12_health_25": ("mask", "worn a face mask on public transport", False),
    "i12_health_9": ("working_from_home", "avoided working outside home", True),
}
YOUGOV_MEASURES = {"always": ["Always"], "always_or_frequently": ["Always", "Frequently"]}

# ONS period -> phase of the 2020 wave window; early 2021 is outside it.
ONS_PERIOD_PHASES = {"2020-03-20": "spring", "2020-06-04": "summer"}

# England mask mandates (public transport, shops) and lockdown starts, marked on figures.
FIGURE_MARKERS = {
    "mask": ["2020-06-15", "2020-07-24"],
    "working_from_home": ["2020-03-23", "2020-11-05", "2021-01-06"],
}


def download(url, cache_path):
    """Fetch url once, keeping the body in cache_path for re-runs."""
    if cache_path.exists() and cache_path.stat().st_size > 0:
        return cache_path
    response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=300)
    response.raise_for_status()
    cache_path.write_bytes(response.content)
    return cache_path


def fetch(cache_dir):
    cache_dir.mkdir(parents=True, exist_ok=True)
    download(ONS_SUBNATIONAL_URL, cache_dir / "ons_subnationalhouseholdsfinal.xlsx")
    download(ONS_LMS_HOMEWORKING_URL, cache_dir / "ons_lms_homeworking_2020-04.xlsx")
    download(ONS_OPN_WEEKLY_HOMEWORKING_URL, cache_dir / "ons_opn_weekly_homeworking.xlsx")
    download(ONS_APS_HOMEWORKING_BY_TYPE_URL, cache_dir / "ons_aps_homeworking_2020_by_type.xls")
    download(ONS_APS_HOMEWORKING_STANDARDISED_URL,
             cache_dir / "ons_aps_homeworking_2020_standardised.xls")
    archive = download(YOUGOV_UK_URL, cache_dir / "yougov_united-kingdom.zip")
    with zipfile.ZipFile(archive) as zipped:
        zipped.extract("united-kingdom.csv", cache_dir)
    for release, (url, _) in HMRC_CJRS_RELEASES.items():
        download(url, cache_dir / f"hmrc_cjrs_{release}.xlsx")
    download(HMRC_FINAL_URL, cache_dir / f"hmrc_cjrs_{HMRC_FINAL_RELEASE}.xlsx")


def build_ons_working_from_home(cache_dir):
    """ONS OPN Table 3, 'All workers' column, for Great Britain, its nations and the XLGUs."""
    workbook = openpyxl.load_workbook(
        cache_dir / "ons_subnationalhouseholdsfinal.xlsx", read_only=True, data_only=True)
    rows = []
    for row in workbook["Table 3"].iter_rows(values_only=True):
        area, answer, period = row[0], row[1], row[2]
        if answer not in ONS_WORKING_FROM_HOME_ANSWERS or period not in ONS_PERIODS:
            continue
        if area not in XLGUS + NATIONS + ["Great Britain"]:
            continue
        period_start, period_end = ONS_PERIODS[period]
        rows.append({
            "xlgu": area, "period_start": period_start, "period_end": period_end,
            "answer": answer, "percent": row[3], "ci_low": row[4], "ci_high": row[5],
        })
    table = pd.DataFrame(rows)
    table.to_csv(SOURCES_DIR / "ons_opn_working_from_home_by_xlgu.csv", index=False)
    return table


def read_lms_region_column(workbook, sheet):
    """Area -> percentage from one LMS table's 'Region' block, plus the UK total."""
    values, in_region_block = {}, False
    for row in workbook[sheet].iter_rows(values_only=True):
        labels = [cell.strip() for cell in row if isinstance(cell, str)]
        numbers = [cell for cell in row if isinstance(cell, (int, float))]
        label = labels[0] if labels else None
        if label == "All Persons":
            values["United Kingdom"] = numbers[0]
        elif label == "Region":
            in_region_block = True
        elif label == "Ethnicity":
            break
        elif in_region_block and label and numbers:
            values[LMS_REGION_RENAMES.get(label, label)] = numbers[0]
    return values


def build_ons_lms_homeworking(cache_dir):
    """ONS Labour Market Survey, April 2020: any homeworking in the reference week, and the
    share of homeworkers giving COVID-19 as the main reason. No intervals published."""
    workbook = openpyxl.load_workbook(
        cache_dir / "ons_lms_homeworking_2020-04.xlsx", read_only=True, data_only=True)
    any_homeworking = read_lms_region_column(workbook, "2")
    covid_main_reason = read_lms_region_column(workbook, "3")
    table = pd.DataFrame([
        {"xlgu": area, "month": "2020-04", "any_homeworking_percent": any_homeworking[area],
         "covid_main_reason_percent_of_homeworkers": covid_main_reason[area]}
        for area in XLGUS + ["United Kingdom"]])
    table.to_csv(SOURCES_DIR / "ons_lms_homeworking_by_xlgu_2020-04.csv",
                 index=False, float_format="%.1f")
    return table


def build_ons_opn_weekly_homeworking(cache_dir):
    """Weekly OPN share of adults working from home, Great Britain, to the end of the
    YouGov window. Rows the chart marks 'NA' are days between survey waves."""
    workbook = openpyxl.load_workbook(
        cache_dir / "ons_opn_weekly_homeworking.xlsx", read_only=True, data_only=True)
    rows = [{"date": row[0].date(), "percent": row[1]}
            for row in workbook.active.iter_rows(values_only=True)
            if hasattr(row[0], "date") and isinstance(row[1], float)
            and row[0] < pd.Timestamp(YOUGOV_WINDOW_END)]
    pd.DataFrame(rows).to_csv(SOURCES_DIR / "ons_opn_working_from_home_great_britain_weekly.csv",
                              index=False, float_format="%.1f")


def read_aps_region_rows(path, columns):
    """Region -> {column: percentage} from one APS chart-data sheet; the data rows follow
    the header row whose cells after the first are exactly `columns`."""
    sheet = pd.read_excel(path, header=None)
    header_row = next(index for index, row in sheet.iterrows()
                      if [str(cell) for cell in row.iloc[1:1 + len(columns)]] == columns)
    values = {}
    for _, row in sheet.iloc[header_row + 1:].iterrows():
        if isinstance(row.iloc[0], str):
            region = APS_REGION_RENAMES.get(row.iloc[0], row.iloc[0])
            values[region] = dict(zip(columns, row.iloc[1:1 + len(columns)]))
    return values


def build_ons_aps_homeworking(cache_dir):
    """ONS Annual Population Survey, 2020 (calendar year): % of workers who did any work from
    home, by type (mainly; recently, i.e. in the reference week; occasionally), and the any-
    homeworking share as published and standardised to the UK industry mix. UK regions only:
    no Great Britain row. No intervals published."""
    by_type = read_aps_region_rows(cache_dir / "ons_aps_homeworking_2020_by_type.xls",
                                   ["Mainly", "Occasionally", "Recently"])
    standardised = read_aps_region_rows(cache_dir / "ons_aps_homeworking_2020_standardised.xls",
                                        ["Standardised", "Non Standardised"])
    table = pd.DataFrame([
        {"xlgu": area, "year": 2020,
         "any_homeworking_percent": standardised[area]["Non Standardised"],
         "any_homeworking_industry_standardised_percent": standardised[area]["Standardised"],
         "mainly_percent": by_type[area]["Mainly"],
         "recently_percent": by_type[area]["Recently"],
         "occasionally_percent": by_type[area]["Occasionally"]}
        for area in XLGUS + ["Northern Ireland"]])
    table.to_csv(SOURCES_DIR / "ons_aps_homeworking_by_xlgu_2020.csv",
                 index=False, float_format="%.1f")
    return table


def normalise_header(cell):
    return " ".join(str(cell).split()) if cell is not None else ""


def read_hmrc_region_rows(cache_dir, release):
    """Header and XLGU and nation rows of one HMRC regional sheet, headers whitespace-normalised."""
    _, sheet = HMRC_CJRS_RELEASES[release]
    workbook = openpyxl.load_workbook(
        cache_dir / f"hmrc_cjrs_{release}.xlsx", read_only=True, data_only=True)
    rows = [[normalise_header(cell) for cell in row]
            for row in workbook[sheet].iter_rows(values_only=True)]
    header_index = next(index for index, row in enumerate(rows)
                        if any(cell.startswith("Country / Region") for cell in row))
    header = rows[header_index]
    name_column = (header.index("Country / Region name") if "Country / Region name" in header
                   else header.index("Country / Region"))
    regional = {}
    for row in rows[header_index + 1:]:
        if len(row) <= name_column:
            continue
        area = HMRC_REGION_RENAMES.get(row[name_column], row[name_column])
        if area in XLGUS + NATIONS:
            regional[area] = row
    return header, regional


def month_end_date(day_and_month):
    """'31 July' -> 2020-07-31; months Jul-Dec are 2020, Jan-Jun 2021 (the HMRC window here)."""
    month_end = pd.to_datetime(f"{day_and_month} 2020", format="%d %B %Y")
    return month_end if month_end.month >= 7 else month_end.replace(year=2021)


def build_hmrc_furlough_take_up(cache_dir):
    """Regional furlough take-up: employments on furlough / employments eligible.

    One row per region and month end, from the latest release giving a final figure, or
    the provisional one where no later release exists; plus the cumulative spring 2020
    figure (ever furloughed by 30 Jun 2020), which HMRC published only in that form.
    HMRC publishes no Great Britain row; it is summed here from the three nations.
    """
    rows = []
    header, regional = read_hmrc_region_rows(cache_dir, HMRC_CUMULATIVE_RELEASE)
    furloughed_column = header.index("Employments furloughed")
    eligible_column = header.index("Eligible employments")
    for area, row in regional.items():
        rows.append({
            "xlgu": area, "date": HMRC_CUMULATIVE_TO, "measure": "cumulative",
            "furloughed": float(row[furloughed_column]), "eligible": float(row[eligible_column]),
            "provisional": False, "release": HMRC_CUMULATIVE_RELEASE,
        })
    for release in HMRC_CJRS_RELEASES:
        if release == HMRC_CUMULATIVE_RELEASE:
            continue
        header, regional = read_hmrc_region_rows(cache_dir, release)
        eligible_column = next(index for index, cell in enumerate(header) if cell in (
            "Total eligible employments", "Total employments eligible for furlough"))
        for column, cell in enumerate(header):
            match = re.fullmatch(
                r"Total employments (?:on furlough|furloughed) at (\d+ \w+)( \(provisional\))?",
                cell)
            if not match:
                continue
            for area, row in regional.items():
                rows.append({
                    "xlgu": area, "date": month_end_date(match.group(1)).date().isoformat(),
                    "measure": "month_end", "furloughed": float(row[column]),
                    "eligible": float(row[eligible_column]),
                    "provisional": match.group(2) is not None, "release": release,
                })
    table = pd.DataFrame(rows)
    # final before provisional, then latest release
    table = (table.sort_values(["provisional", "release"], ascending=[True, False])
             .drop_duplicates(["xlgu", "date", "measure"]))
    great_britain = (table[table.xlgu.isin(NATIONS)]
                     .groupby(["date", "measure", "provisional", "release"], as_index=False)
                     [["furloughed", "eligible"]].sum()
                     .assign(xlgu="Great Britain"))
    table = pd.concat([table, great_britain])
    table["take_up_rate"] = table.furloughed / table.eligible
    table = table.sort_values(["measure", "date", "xlgu"])
    table.to_csv(SOURCES_DIR / "hmrc_furlough_take_up_by_xlgu.csv",
                 index=False, float_format="%.4f")
    return table


def build_hmrc_furlough_uk_daily(cache_dir):
    """UK daily employments on furlough, first-wave window, from the final release's Table 2.

    Window is the spring start to the summer snapshot inclusive. Fails on a missing day.
    """
    table = pd.read_excel(cache_dir / f"hmrc_cjrs_{HMRC_FINAL_RELEASE}.xlsx",
                          sheet_name=HMRC_DAILY_SHEET, header=None)
    header_row = table.index[table[0] == "Date"][0]
    table = table.iloc[header_row + 1:, :3]
    table.columns = ["date", "employments_furloughed", "status"]
    table["date"] = pd.to_datetime(table.date, errors="coerce")
    first_day = pd.Timestamp(FIRST_WAVE_PHASES["spring"][0])
    last_day = pd.Timestamp(HMRC_SUMMER_SNAPSHOT)
    table = table[(table.date >= first_day) & (table.date <= last_day)].copy()
    expected_days = pd.date_range(first_day, last_day, freq="D")
    if not table.date.reset_index(drop=True).equals(pd.Series(expected_days, name="date")):
        raise RuntimeError("HMRC daily series has missing or extra days in the first wave")
    table["employments_furloughed"] = table.employments_furloughed.astype(int)
    table["date"] = table.date.dt.date.astype(str)
    table.to_csv(SOURCES_DIR / "hmrc_furlough_uk_daily_2020.csv", index=False)
    return table


def summer_furlough_factor(daily):
    """Mean UK furloughed over the summer phase (to the 31 Jul snapshot inclusive), divided
    by the 31 Jul count: scales HMRC's 31 Jul regional take-up to a summer time-average.

    Self-checks the published first-wave figures: factor 1.209, spring mean 8.37m,
    peak 8.86m on 8 May 2020.
    """
    furloughed = daily.set_index("date").employments_furloughed
    summer = furloughed[FIRST_WAVE_PHASES["summer"][0]:HMRC_SUMMER_SNAPSHOT]
    factor = summer.mean() / furloughed[HMRC_SUMMER_SNAPSHOT]
    spring_start, spring_end = FIRST_WAVE_PHASES["spring"]
    spring = furloughed[(furloughed.index >= spring_start) & (furloughed.index < spring_end)]
    checks = {
        "summer factor 1.209": round(factor, 3) == 1.209,
        "spring mean 8.37m": round(spring.mean() / 1e6, 2) == 8.37,
        "peak 8.86m on 2020-05-08": (furloughed.idxmax() == "2020-05-08"
                                     and round(furloughed.max() / 1e6, 2) == 8.86),
    }
    failed = [name for name, passed in checks.items() if not passed]
    if failed:
        raise RuntimeError(f"HMRC daily series self-checks failed: {failed}")
    return factor


def weighted_share(group, item, accepted):
    """Weighted share giving an accepted answer, with a Kish effective-n interval."""
    answered = group[group[item].isin(YOUGOV_RESPONSES)]
    weights = answered.weight.to_numpy()
    if len(weights) == 0:
        return None
    share = np.average(answered[item].isin(accepted).to_numpy(), weights=weights)
    effective_n = weights.sum() ** 2 / (weights ** 2).sum()
    standard_error = np.sqrt(share * (1 - share) / effective_n)
    return {
        "n": len(weights), "effective_n": effective_n, "share": share,
        "ci_low": share - 1.96 * standard_error, "ci_high": share + 1.96 * standard_error,
    }


def read_yougov_great_britain(cache_dir):
    """YouGov respondents in the eleven XLGUs, regions renamed to the XLGU spelling."""
    survey = pd.read_csv(cache_dir / "united-kingdom.csv", low_memory=False, encoding="cp1252")
    survey["date"] = pd.to_datetime(survey.endtime, format="%d/%m/%Y %H:%M")
    survey["region"] = survey.region.replace(YOUGOV_REGION_RENAMES)
    return survey[survey.region.isin(XLGUS)]


def yougov_groupings(respondents, keys):
    """Groups by keys + region, plus pooled England and Great Britain rows.

    Pooling uses the national weights as supplied, so the GB and England rows are
    weighted estimates for those areas, not sums of the regional ones."""
    by_key = (lambda frame: frame.groupby(keys)) if keys else (lambda frame: [((), frame)])
    groupings = []
    for key, group in by_key(respondents):
        key = key if isinstance(key, tuple) else (key,)
        groupings += [((*key, region), regional) for region, regional in group.groupby("region")]
        groupings.append(((*key, "England"), group[group.region.isin(ENGLISH_REGIONS)]))
        groupings.append(((*key, "Great Britain"), group))
    return groupings


def build_yougov_monthly(cache_dir):
    """Monthly weighted shares by XLGU, pooled across survey waves.

    Working from home covers all eleven XLGUs plus England and Great Britain; mask items
    the nine English regions plus England."""
    survey = read_yougov_great_britain(cache_dir)
    survey = survey[survey.date < YOUGOV_WINDOW_END]
    survey["month"] = survey.date.dt.to_period("M").dt.to_timestamp()

    rows = []
    for item, (topic, setting, employed_only) in YOUGOV_ITEMS.items():
        respondents = survey[survey.employment_status.isin(EMPLOYED)] if employed_only else survey
        groupings = yougov_groupings(respondents, ["month"])
        if topic == "mask":
            groupings = [((month, region), group) for (month, region), group in groupings
                         if region in ENGLISH_REGIONS + ["England"]]
        for measure, accepted in YOUGOV_MEASURES.items():
            for (month, region), group in groupings:
                estimate = weighted_share(group, item, accepted)
                if estimate is None:
                    continue
                rows.append({
                    "month": month.date(), "region": region, "topic": topic, "item": item,
                    "setting": setting, "employed_only": employed_only, "measure": measure,
                    **estimate,
                })
    table = pd.DataFrame(rows)
    table[table.topic == "mask"].drop(columns="topic").to_csv(
        SOURCES_DIR / "yougov_mask_by_region_monthly.csv", index=False, float_format="%.4f")
    (table[table.topic == "working_from_home"].drop(columns="topic")
     .rename(columns={"region": "xlgu"})
     .to_csv(SOURCES_DIR / "yougov_working_from_home_by_xlgu_monthly.csv",
             index=False, float_format="%.4f"))
    return table


def build_yougov_on_ons_periods(cache_dir):
    """YouGov working-from-home shares pooled over the three ONS survey periods, for comparison.

    YouGov starts on 1 Apr 2020, so its spring period is shorter than ONS's.
    """
    survey = read_yougov_great_britain(cache_dir)
    survey = survey[survey.employment_status.isin(EMPLOYED)]
    rows = []
    for period_start, period_end in ONS_PERIODS.values():
        in_period = survey[(survey.date >= period_start)
                           & (survey.date < pd.Timestamp(period_end) + pd.Timedelta(days=1))]
        for measure, accepted in YOUGOV_MEASURES.items():
            for (region,), group in yougov_groupings(in_period, []):
                rows.append({
                    "xlgu": region, "ons_period_start": period_start,
                    "ons_period_end": period_end, "first_interview": group.date.min().date(),
                    "measure": measure, **weighted_share(group, "i12_health_9", accepted),
                })
    table = pd.DataFrame(rows)
    table.to_csv(SOURCES_DIR / "yougov_working_from_home_by_ons_period.csv",
                 index=False, float_format="%.4f")
    return table


def build_first_wave_summary(ons, lms, aps, furlough, yougov):
    """One row per XLGU (plus England and Great Britain) and phase of the 2020 window.

    Furlough base: ONS counted furloughed workers as working (they could only answer
    'not able' or 'did not'; see evidence.md, "Furlough and the ONS base"), so the share of
    workers away from their workplace is W + F. The rejected reading, that they were
    excluded and W applies to the rest, giving F + (1 - F) W, is kept for comparison.
    F is HMRC's ever-furloughed-by-30-Jun take-up in both phases."""
    rows = []
    furlough_ever = (furlough[furlough.measure == "cumulative"]
                     .set_index("xlgu").take_up_rate)
    furlough_july = (furlough[(furlough.measure == "month_end") & (furlough.date == "2020-07-31")]
                     .set_index("xlgu").take_up_rate)
    yougov_always = (yougov[yougov.measure == "always"]
                     .set_index(["xlgu", "ons_period_start"]))
    lms_any = lms.set_index("xlgu").any_homeworking_percent
    aps_any = aps.set_index("xlgu").any_homeworking_percent
    for period_start, phase in ONS_PERIOD_PHASES.items():
        in_period = ons[ons.period_start == period_start]
        shares = in_period.pivot(index="xlgu", columns="answer", values="percent")
        bounds = in_period[in_period.answer == "Yes, worked from home"].set_index("xlgu")
        for area in XLGUS + ["England", "Great Britain"]:
            worked, not_able, did_not = (shares.loc[area, answer]
                                         for answer in ONS_WORKING_FROM_HOME_ANSWERS)
            homeworking = worked / 100
            ever_furloughed = furlough_ever[area]
            rows.append({
                "xlgu": area, "phase": phase, "ons_period_start": period_start,
                "ons_period_end": ONS_PERIODS_BY_START[period_start],
                "worked_from_home": worked,
                "worked_from_home_ci_low": bounds.loc[area, "ci_low"],
                "worked_from_home_ci_high": bounds.loc[area, "ci_high"],
                "not_able": not_able, "did_not": did_not,
                "worked_from_home_if_able": 100 * worked / (worked + did_not),
                "percent_of_great_britain": 100 * worked / shares.loc["Great Britain",
                                                                      "Yes, worked from home"],
                "lms_any_homeworking_april": lms_any.get(area) if phase == "spring" else None,
                "aps_any_homeworking_2020": aps_any.get(area),
                "yougov_always": 100 * yougov_always.loc[(area, period_start), "share"],
                "furlough_ever_to_30_jun": 100 * ever_furloughed,
                "furlough_at_31_jul": 100 * furlough_july[area],
                "away_if_furlough_in_base": 100 * (homeworking + ever_furloughed),
                "away_if_furlough_excluded": 100 * (ever_furloughed
                                                    + (1 - ever_furloughed) * homeworking),
            })
    pd.DataFrame(rows).to_csv(SOURCES_DIR / "working_from_home_by_xlgu_first_wave.csv",
                              index=False, float_format="%.1f")


def build_away_from_work_derivation(ons, furlough, summer_factor):
    """Compliance rate of each away_from_work_<band>_<phase> Policy, one row per band x phase.

    W_band: ONS OPN Table 3 "All workers" worked-from-home share, member XLGUs weighted by
    world workers N. F_band: HMRC furloughed / eligible, summed over members; spring is
    ever furloughed by 30 Jun, summer is 31 Jul take-up x the UK summer factor. The Policy
    draws on Normal workers and moves those at an office or company, so
    r = ((W + F) N - H) / M, clamped to [0, 1]. Self-checks fail the build.
    """
    workforce = pd.read_csv(SOURCES_DIR / WORLD_WORKFORCE_TABLE).set_index("xlgu")
    members = [area for band in AWAY_FROM_WORK_BANDS.values() for area in band]
    if sorted(members) != sorted(XLGUS) or sorted(workforce.index) != sorted(XLGUS):
        raise RuntimeError("away-from-work bands, XLGUs and world workforce table disagree")

    furlough_by_phase = {
        "spring": (furlough[furlough.measure == "cumulative"].set_index("xlgu"), 1.0),
        "summer": (furlough[(furlough.measure == "month_end")
                            & (furlough.date == HMRC_SUMMER_SNAPSHOT)].set_index("xlgu"),
                   summer_factor),
    }
    homeworking = ons[ons.answer == "Yes, worked from home"]
    rows = []
    for period_start, phase in ONS_PERIOD_PHASES.items():
        worked = homeworking[homeworking.period_start == period_start].set_index("xlgu").percent
        take_up, factor = furlough_by_phase[phase]
        for band, areas in AWAY_FROM_WORK_BANDS.items():
            workers = workforce.loc[areas, "workers"]
            homeworking_share = float((worked[areas] / 100 * workers).sum() / workers.sum())
            furlough_share = factor * float(take_up.loc[areas, "furloughed"].sum()
                                            / take_up.loc[areas, "eligible"].sum())
            home_workers = int(workforce.loc[areas, "home_workers"].sum())
            movable = int(workforce.loc[areas, "normal_office_or_company"].sum())
            unclamped = (((homeworking_share + furlough_share) * workers.sum() - home_workers)
                         / movable)
            rate = min(max(unclamped, 0.0), 1.0)
            start_date, end_date = FIRST_WAVE_PHASES[phase]
            rows.append({
                "band": band, "phase": phase, "start_date": start_date, "end_date": end_date,
                "member_xlgus": ";".join(areas),
                "homeworking_share": homeworking_share, "furlough_share": furlough_share,
                "summer_furlough_factor": factor if phase == "summer" else None,
                "away_from_work_share": homeworking_share + furlough_share,
                "workers": int(workers.sum()), "home_workers": home_workers,
                "normal_office_or_company": movable,
                "rate_unclamped": unclamped, "rate": rate, "clamped": rate != unclamped,
            })
    table = pd.DataFrame(rows)

    away = table.set_index(["phase", "band"]).away_from_work_share
    great_britain_summer = (furlough_by_phase["summer"][0].loc["Great Britain", "take_up_rate"]
                            * summer_factor)
    checks = {"12 rows": len(table) == 12,
              "rates in [0, 1]": table.rate.between(0, 1).all(),
              "London spring W + F 0.91": abs(away["spring", "london"] - 0.91) < 0.005,
              "GB summer F 0.208": abs(great_britain_summer - 0.208) < 0.001}
    for phase in FIRST_WAVE_PHASES:
        ranked = away[phase].sort_values(ascending=False).index.tolist()
        checks[f"{phase} W + F ranks London, South East first, North East last"] = (
            ranked[:2] == ["london", "south_east"] and ranked[-1] == "north_east")
    failed = [name for name, passed in checks.items() if not passed]
    if failed:
        raise RuntimeError(f"away-from-work derivation self-checks failed: {failed}")

    table.to_csv(SOURCES_DIR / "away_from_work_derivation_first_wave.csv",
                 index=False, float_format="%.4f")
    return table


def plot_regional_panels(table, item):
    """Small multiples, one per region, against the pooled series: the nine English regions
    against England for masks, the eleven XLGUs against Great Britain for working from home."""
    topic, setting, _ = YOUGOV_ITEMS[item]
    plot_data = table[(table["item"] == item) & (table.measure == "always")]
    if topic == "mask":
        areas, baseline_name, grid, area_word = ENGLISH_REGIONS, "England", (3, 3), "English region"
    else:
        areas, baseline_name, grid, area_word = XLGUS, "Great Britain", (4, 3), "XLGU"
    baseline = plot_data[plot_data.region == baseline_name].sort_values("month")
    figure, axes = plt.subplots(*grid, figsize=(12, 3 * grid[0]), sharex=True, sharey=True)
    for axis in axes.flat[len(areas):]:
        axis.set_visible(False)
    for axis, region in zip(axes.flat, areas):
        regional = plot_data[plot_data.region == region].sort_values("month")
        axis.plot(baseline.month, baseline.share * 100, color="#a3a29d", linewidth=2)
        axis.fill_between(regional.month, regional.ci_low * 100, regional.ci_high * 100,
                          color="#2a78d6", alpha=0.15, linewidth=0)
        axis.plot(regional.month, regional.share * 100, color="#2a78d6", linewidth=2,
                  marker="o", markersize=4)
        for marker_date in FIGURE_MARKERS[topic]:
            axis.axvline(pd.Timestamp(marker_date), color="#52514e", linewidth=0.8, linestyle=":")
        axis.set_title(region, fontsize=10, color="#0b0b0b")
        axis.grid(axis="y", color="#e5e4e0", linewidth=0.6)
        axis.set_ylim(0, 100)
        for spine in ["top", "right"]:
            axis.spines[spine].set_visible(False)
        axis.tick_params(colors="#52514e", labelsize=8)
    for axis in axes[:, 0]:
        axis.set_ylabel('% "always"', fontsize=8, color="#52514e")
    for axis in axes.flat[len(areas) - grid[1]:len(areas)]:
        axis.xaxis.set_tick_params(labelbottom=True)
    figure.autofmt_xdate()
    figure.legend([plt.Line2D([], [], color="#a3a29d", linewidth=2),
                   plt.Line2D([], [], color="#2a78d6", linewidth=2, marker="o")],
                  [f"{baseline_name} (pooled)", f"{area_word[0].upper() + area_word[1:]} (95% CI shaded)"],
                  loc="lower center", ncol=2, frameon=False, fontsize=9)
    marker_note = ("dotted: mandates on public transport 15 Jun, shops 24 Jul 2020"
                   if topic == "mask" else "dotted: national lockdown starts")
    figure.suptitle(f"{setting.capitalize()}, by {area_word}\n"
                    f"Imperial-YouGov tracker, monthly weighted; {marker_note}", fontsize=11)
    figure.tight_layout(rect=[0, 0.04, 1, 0.95])
    figure.savefig(SOURCES_DIR / f"yougov_{item}_by_region.png", dpi=130, facecolor="#fcfcfb")
    plt.close(figure)


def build(cache_dir):
    SOURCES_DIR.mkdir(parents=True, exist_ok=True)
    ons = build_ons_working_from_home(cache_dir)
    lms = build_ons_lms_homeworking(cache_dir)
    build_ons_opn_weekly_homeworking(cache_dir)
    aps = build_ons_aps_homeworking(cache_dir)
    furlough = build_hmrc_furlough_take_up(cache_dir)
    furlough_daily = build_hmrc_furlough_uk_daily(cache_dir)
    summer_factor = summer_furlough_factor(furlough_daily)
    print(f"summer furlough factor: {summer_factor:.4f}")
    table = build_yougov_monthly(cache_dir)
    yougov = build_yougov_on_ons_periods(cache_dir)
    build_first_wave_summary(ons, lms, aps, furlough, yougov)
    derivation = build_away_from_work_derivation(ons, furlough, summer_factor)
    print(derivation[["band", "phase", "away_from_work_share", "rate_unclamped", "rate",
                      "clamped"]].to_string(index=False))
    for item in YOUGOV_ITEMS:
        plot_regional_panels(table, item)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("stage", choices=["fetch", "build"])
    parser.add_argument("--cache", type=Path, default=DEFAULT_CACHE)
    arguments = parser.parse_args()
    {"fetch": fetch, "build": build}[arguments.stage](arguments.cache)


if __name__ == "__main__":
    main()
