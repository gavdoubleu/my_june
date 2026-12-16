# Regional adherence evidence

Sourced survey evidence on how adherence to two COVID-19 measures differed
across Great Britain: **working from home** across the eleven XLGUs (nine English
regions, Wales, Scotland), and **mask wearing** across England's nine regions,
April 2020 - April 2021 (the first wave plus the second-wave window of
[mission_second_wave_sources.md](../../docs/missions/mission_second_wave_sources.md)).

**This is a source catalogue and report, not a config input.** The report
([evidence.md](evidence.md)) names the sources and the method. Its
working-from-home findings are written, and the first-wave part feeds
[docs/prd-regional-furlough-and-homeworking.md](../../docs/prd-regional-furlough-and-homeworking.md).
The mask findings are still placeholders.

## Layout

| File | What it is |
| --- | --- |
| `evidence.md` | the report: sources, method, findings placeholders, caveats |
| `sources.csv` | one row per release/dataset: producer, title, URL, period, geography, extraction status, notes |
| `sources/` | derived tables and figures written by the build script |

## Rebuilding

```
python3 scripts/build_regional_adherence_evidence.py fetch
python3 scripts/build_regional_adherence_evidence.py build
```

`fetch` downloads the ONS subnational workbook, the ONS Labour Market Survey
homeworking tables, the ONS weekly homeworking chart data, the ONS APS 2020
regional homeworking chart data, the YouGov file and
seven HMRC regional furlough releases and the HMRC final release
(UK daily series) into `tmp/regional_adherence_evidence/`, which is
git-ignored.
The YouGov respondent-level file stays there: it is YouGov copyright,
released for academic use only, so only regional aggregates are committed.

`sources/world_workforce_by_xlgu.csv` is the one table built from the world
file, not the cache. Rebuild it only when the world changes:

```
python3 scripts/build_world_workforce_by_xlgu.py [world.h5]
```

## What's in `sources/`

| File | Source | Content |
| --- | --- | --- |
| `working_from_home_by_xlgu_first_wave.csv` | all below | one row per XLGU (plus England, GB) and 2020 phase: ONS share and interval, ability split, % of GB, LMS, APS, YouGov, HMRC furlough, and the share away from work under each furlough-base reading ("in base" is the confirmed one) |
| `ons_opn_working_from_home_by_xlgu.csv` | `ons_opn_subnational_2021-04-27` | % of workers who worked from home / were unable to / did not, GB, three nations and eleven XLGUs, three survey periods, with 95% CIs |
| `ons_opn_working_from_home_great_britain_weekly.csv` | `ons_opn_weekly_homeworking_2020-2022` | weekly % working from home, GB, 28 Apr 2020 - Apr 2021 |
| `ons_lms_homeworking_by_xlgu_2020-04.csv` | `ons_lms_homeworking_2020-04` | % of people in employment doing any work from home, and % of those citing COVID-19, UK and eleven XLGUs, Apr 2020 |
| `ons_aps_homeworking_by_xlgu_2020.csv` | `ons_aps_homeworking_2020` | % of workers who did any work from home in calendar 2020, as published and standardised to the UK industry mix, and split into mainly / recently (reference week) / occasionally, eleven XLGUs plus Northern Ireland |
| `hmrc_furlough_take_up_by_xlgu.csv` | `hmrc_cjrs_statistics_regional_releases` | % of eligible employments on furlough, GB (summed), three nations and eleven XLGUs: cumulative to 30 Jun 2020, then month ends 31 Jul 2020 - 30 Apr 2021 |
| `hmrc_furlough_uk_daily_2020.csv` | `hmrc_cjrs_statistics_2021-12-16` | UK daily employments on furlough (Table 2), 23 Mar - 31 Jul 2020; the build derives the summer furlough factor (1.209) from it |
| `away_from_work_derivation_first_wave.csv` | all above plus `world_workforce_by_xlgu.csv` | one row per band × phase (12): member XLGUs, W (ONS, N-weighted), F (HMRC; summer × factor), N, H, M, unclamped and chosen compliance rate of each `away_from_work_<band>_<phase>` Policy, clamp flag; the build fails its self-checks otherwise |
| `world_workforce_by_xlgu.csv` | GB world file (`scripts/build_world_workforce_by_xlgu.py`) | per XLGU: workers with a `work_mode` (N), `From_Home` + `Hybrid` (H), all `Normal`, `Normal` whose `primary_activity` venue is an office (M, `normal_office`), `Normal` elsewhere. GB: 23.8% of `Normal` workers are out of the Policies' reach (2.7% care home, classroom, hospital; 21.1% no `primary_activity`) |
| `yougov_mask_by_region_monthly.csv` | `imperial_yougov_tracker` | monthly weighted % "always" and "always or frequently" wearing a mask outside the home, in supermarkets, and on public transport, England and nine regions |
| `yougov_working_from_home_by_xlgu_monthly.csv` | `imperial_yougov_tracker` | "avoided working outside your home", employed respondents only, eleven XLGUs plus England and GB |
| `yougov_working_from_home_by_ons_period.csv` | `imperial_yougov_tracker` | the working-from-home item pooled over the three ONS survey periods, eleven XLGUs plus England and GB, for comparison with ONS |
| `yougov_<item>_by_region.png` | `imperial_yougov_tracker` | figure per item: masks nine English regions against England; working from home eleven XLGUs against GB |
