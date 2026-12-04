# Evidence for the vaccine rollout

## Priority order and rollout dates

The NHS began vaccinating in England on **8 December 2020** (Pfizer-BioNTech
BNT162b2 only). The Oxford-AstraZeneca ChAdOx1 vaccine followed on
**4 January 2021**. JCVI's 2 December 2020 advice
(`jcvi_priority_groups_2020-12-02`) set the order used throughout Phase 1,
unchanged in substance by the 30 December revision:

1. Care home residents (older adults) and their carers
2. Age 80+ and frontline health/social care workers
3. Age 75+
4. Age 70+ and clinically extremely vulnerable (CEV)
5. Age 65+
6. Age 16-64 with an underlying health condition, unpaid carers, younger-adult
   care home residents
7. Age 60+
8. Age 55+
9. Age 50+

JCVI's own justification: "taken together, these groups represent around 99%
of preventable mortality from COVID-19," and age captures occupational risk
well enough that no separate occupational tier was added in Phase 1.

Phase 1 (groups 1-9) was declared complete on **12 April 2021**, ahead of its
15 April target. Phase 2 (groups 10-12: age 40-49, 30-39, 18-29) started
**13 April 2021**, so by the window's end (30 April) the programme had moved
one cohort past the age-50 floor of the second-wave window's own timeline.

On **30 December 2020** the gap between first and second doses was extended
from the trials' 3-4 weeks to **12 weeks**, to get first doses into more of
the high-priority cohorts faster. This is a policy decision with a trial
basis: `voysey_lancet_2021`'s dose-interval arm found 81.3% two-dose efficacy
at a >=12-week interval against 55.1% at <6 weeks - a longer gap being *more*
protective, not a compromise. Any `vaccines.yaml` campaign built from this
window should use `days_to_next_dose` around 12 weeks (84 days) for the bulk
of the rollout, not the trials' original 21-28 day schedule.

## Uptake by cohort, snapshot at 25 April 2021

From `nhs_england_weekly_vaccinations_2021-04-25`
(`sources/nhs_england_weekly_vaccinations_2021-04-25_cumulative_uptake.csv`),
England, NIMS-based:

| Cohort | At least one dose | Both doses |
| --- | ---: | ---: |
| Age 16+ | 28,153,756 (61.9%) | 11,001,440 (24.2%) |
| Age 45+ | 22,644,679 (91.5%) | - |
| Age 70+ | - | 6,220,534 (82.3%) |
| Older-adult care home residents | 284,115 (94.8% of eligible) | - |
| Older-adult care home staff | 382,641 (81.0% of eligible) | - |
| Clinically extremely vulnerable | 2,084,836 (92.6%) | 1,456,535 (69.9%) |
| Age 16-64 at-risk / unpaid carer | 6,118,970 (80.3%) | 1,176,259 (19.2%) |

Second-dose coverage *among those vaccinated* falls off steeply by age even
this late in the window - 91.6% for 80+, 89.8% for 75-79, but only 72.8% for
70-74 - a direct trace of the 12-week interval cascading down the priority
list: the oldest groups had their first doses earliest and so hit the
12-week mark soonest.

A higher proportion of women than men had received at least one dose
throughout (65.3% vs 58.2% at 16+), consistent with the priority list's
weighting toward care and health/social-care roles.

## Efficacy, by vaccine and dose

| Vaccine | Dose | Endpoint | Effectiveness | Basis | Source |
| --- | --- | --- | ---: | --- | --- |
| Pfizer-BioNTech | 2 (RCT) | symptomatic | 95.0% (90.3-97.6) | trial | `polack_nejm_2020` |
| Oxford-AstraZeneca | 2 (RCT, pooled) | symptomatic | 70.4% (54.8-80.6) | trial | `voysey_lancet_2021` |
| Oxford-AstraZeneca | 2 (RCT, >=12wk interval) | symptomatic | 81.3% | trial | `voysey_lancet_2021` |
| Oxford-AstraZeneca | 1 (RCT, from day 22) | symptomatic | 76.0% | trial | `voysey_lancet_2021` |
| Either | 1 (real-world) | symptomatic, age 70+ | 60-70% | England, Alpha-dominant, test-negative | `lopez_bernal_bmj_2021` |
| Either | 1 (real-world) | hospitalisation, age 70+ | ~80% | England, Alpha-dominant, test-negative | `lopez_bernal_bmj_2021` |
| Either | 1 (real-world) | infection (any) | ~65% | UK, community survey | `ons_vaccine_effectiveness_2021-04-23` |

Two things worth flagging for whoever turns this into `vaccines.yaml`
figures:

- **The trial and real-world dose-1 numbers diverge because they measure
  different things.** Polack/Voysey report trial efficacy against symptomatic
  disease in a younger, healthier RCT population; Lopez Bernal reports
  effectiveness in the actual over-70 cohort vaccinated first, against a mix
  of endpoints. The current `configs/config_2021/vaccines.yaml` placeholder
  (dose-1 infection/symptom efficacy 0.52 Pfizer, 0.32 AstraZeneca) sits
  inside the real-world 60-70% symptomatic-disease range for neither vaccine
  cleanly - it reads as a *lower*, infection-specific figure, which none of
  the sources above give directly; that gap is unresolved here.
- **No source here separates infection efficacy from symptomatic-disease
  efficacy.** `vaccines.yaml` wants both (`infection_efficacy` and
  `symptom_efficacy` as separate blocks); every figure gathered is against
  symptomatic disease, hospitalisation, or any infection (the ONS survey),
  not the infection/symptom split the config schema draws.

## Open questions for the modelling session

- Whether to build one second-wave `vaccines.yaml` campaign set keyed to the
  nine JCVI age/risk groups directly (closest to how the rollout actually
  ran) or collapse to a simpler age-banded schedule.
- Where the trial efficacy (Polack, Voysey) should be preferred over the
  real-world effectiveness (Lopez Bernal, ONS) - trial figures are cleaner by
  dose and vaccine but not England-specific or Alpha-era; real-world figures
  are exactly the right population and era but pool both vaccines together
  and don't cleanly separate infection from symptomatic protection.
- Whether `days_to_effective`/`days_to_waning` (currently 5-9 days,
  placeholder) should be revisited against the RCTs' day-since-dose curves -
  not attempted here.
