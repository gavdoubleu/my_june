# Vaccine rollout evidence

Sourced statistics for the vaccine-rollout category of
[mission_second_wave_sources.md](../../docs/missions/mission_second_wave_sources.md)
(category 5): efficacy by vaccine type and dose number, and uptake by JCVI
priority group and date, for the 8 December 2020 - 30 April 2021 window that
`configs/*/vaccines.yaml`'s `enabled: false` placeholder rollout currently has
no sourced basis for.

**This is a source catalogue, not a rebuilt config.** No arithmetic has been
done here to turn these figures into `vaccines.yaml`'s `days_to_effective` /
`infection_efficacy` / `campaigns` shape - that is a later session's job,
mirroring how `data/infection_outcome_rates_evidence/` relates to
`scripts/build_outcome_rates.py`.

## Layout

| File | What it is |
| --- | --- |
| `sources.csv` | one row per release/study: producer, title, URL, period, geography, extraction status, notes |
| `sources/` | extracted tables and the one full-text PDF pulled in full |

## What's here

- **Uptake**: `nhs_england_weekly_vaccinations_2021-04-25` - the fullest single
  snapshot, giving cumulative doses by age band, by the nine JCVI priority
  groups (verbatim group definitions), care home resident/staff, clinically
  extremely vulnerable, and 16-64 at-risk/carer, all as of 25 April 2021 (five
  days before the window's end). `nhs_england_vaccinations_archive_index`
  points at every weekly edition back to 31 December 2020, for a later session
  that needs uptake *over time* rather than one end-of-window cut.
- **Efficacy**: `polack_nejm_2020` (Pfizer-BioNTech, two-dose RCT), `voysey_lancet_2021`
  (Oxford-AstraZeneca, RCT, including the dose-interval finding), and
  `lopez_bernal_bmj_2021` (both vaccines, real-world single-dose effectiveness
  in the over-70 cohort actually vaccinated first, in the Alpha-dominant
  window). `ons_vaccine_effectiveness_2021-04-23` corroborates on a
  household-survey basis rather than a test-negative one.
- **Policy**: `jcvi_priority_groups_2020-12-02` is the nine-group ordering
  itself, and the "99% of preventable mortality" / no-occupational-priority
  finding behind it.

## What's not here

- **England only.** No Scotland/Wales/NI vaccination-statistics equivalent
  gathered - the same gap category 2 (case/death numbers) flagged for the
  UKHSA dashboard replacement. NHS Scotland, StatsWales and the equivalent
  Northern Ireland releases would need separate rows.
- **No dose-2 uptake-over-time series pulled**, only the 25 April snapshot -
  see `nhs_england_vaccinations_archive_index`.
- **No Moderna.** The UK's first Moderna dose was administered 7 April 2021
  (Wales), inside the window, but at negligible volume next to Pfizer/AZ; not
  sourced here.
- **No variant-specific efficacy split.** `lopez_bernal_bmj_2021`'s window
  (8 Dec 2020 - 19 Feb 2021) is Alpha-dominant throughout, so its figures are
  already on the Alpha basis the second wave needs, but this was not verified
  against a variant-typed subgroup analysis - the paper is not that granular
  in the search extract pulled.
- **No `vaccines.yaml`-shaped `days_to_effective`/`days_to_waning` timing
  evidence.** The RCTs above give efficacy by day-since-dose in their primary
  endpoints (e.g. Voysey's "from 22 days"), but no source here has been read
  for the finer onset/waning curve the config's three-stage-per-dose shape
  wants.
