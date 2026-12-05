# Shielding criterion: does arbitrary selection matter?

Answers `docs/missions/` mission on `shielding_cancer`. Settled; do not reopen
without new evidence. Engine behaviour checked against JUNE2 at `47e8193`.
World figures re-measured on `world_state_gb_2020.h5` over the whole population
(65,038,316 people, 2026-12-05); they were first taken on the deprecated
gb_2021 world from a 10m-person sample, and moved by at most 0.5pp. The
conclusions did not change; the `shielding_cancer` rate did, from 0.533 to
0.516.

## The question

`shielding_cancer` selects everyone with cancer and relies on `compliance_rate`
to cut that group to the size of the real Shielded Patient List. The headcount
was right; the membership looked arbitrary, with no clinical correlation. Did
that arbitrariness distort the modelled epidemic?

## Answer: no

Two facts close it.

**The thin is uniform.** `PolicyManager::checkCompliance`
(`JUNE2/src/epidemiology/policy.cpp:18`) draws from `SplitMix64` seeded on
`(base_seed, person_id, policy_index)`. Independent of every person attribute.
A uniform random subsample preserves the parent group's distribution over age,
sex, household, geography and venue membership exactly. "Arbitrary" here means
randomly thinned, not skewed.

**Only demography reaches the results.** `configs/config_2020_covid/disease.yaml`
draws outcome rates from `infection_outcome_rates_covid19.csv`, keyed on age,
sex and care-home residence. No comorbidity term. So the criterion's clinical
content is invisible to the engine; the shielded group's demography is the
whole channel.

The union's demography is close to the real list's:

| | 0–18 | 19–69 | 70+ | female |
| --- | --- | --- | --- | --- |
| Shielded Patient List, England, 18 Jun 2020 | 4.21% | 52.60% | 43.19% | 52.85% |
| cancer ∪ immunosuppression | 1.01% | 55.21% | 43.78% | 54.39% |

Within 0.6pp on the 70+ share and 1.5pp on sex. The arbitrariness has nothing
to distort.

## Consequence: widening the criterion would be wrong

The real list included severe respiratory disease, a category the config omits
entirely while the world carries a `crd` token. That looks like an error and is
not. `crd` is 14.00% of the population — all chronic respiratory disease, where
the list took only severe asthma, severe COPD and cystic fibrosis. Thinned
uniformly it selects mild asthmatics as readily as severe COPD patients:

| criterion | share of pop | 0–18 | 19–69 | 70+ |
| --- | --- | --- | --- | --- |
| cancer ∪ immunosuppression | 6.18% | 1.01% | 55.21% | **43.78%** |
| + crd | 18.96% | 8.14% | 67.05% | 24.81% |
| + crd + ckd | 21.29% | 7.30% | 63.73% | 28.97% |
| + ckd | 9.10% | 0.83% | 49.33% | 49.83% |
| any comorbidity | 29.96% | 6.34% | 65.91% | 27.75% |
| *whole population* | 100% | 21.72% | 64.60% | 13.67% |

Naming more real categories halves the 70+ share. Criterion tokens are chosen
for demographic fidelity, not clinical naming, because the world's tokens are
coarser than the real clinical criteria and uniform thinning cannot recover the
severity gradient inside a token.

The world's full comorbidity vocabulary, previously recorded nowhere — whole
gb_2020 population:

| token | share | mean age | %≥70 |
| --- | --- | --- | --- |
| crd | 14.00% | 46.8 | 17.7 |
| cancer | 5.67% | 65.7 | 45.3 |
| neuro | 5.39% | 58.7 | 38.9 |
| cvd | 3.84% | 68.8 | 51.5 |
| ckd | 3.57% | 72.4 | 65.8 |
| severe_obesity | 3.24% | 49.1 | 12.8 |
| cld | 2.71% | 56.3 | 21.9 |
| immunosuppression | 0.56% | 57.0 | 29.3 |
| *whole population* | — | 40.8 | 13.7 |

## What was wrong instead: the size

The composition question surfaced a sizing error. The rate set in `a2c5389`
divided 1.5m **England** patients by a **GB** denominator, and used the
announcement-date figure for a list that grew throughout the window.

Sourced: 2,233,288 in England at 18 June 2020, against an ONS mid-2020 England
population of 56.55m = 3.949%, assumed to hold GB-wide. Target effective
shielders 3.357% of population. The config delivered 1.77%.

`a2c5389` corrected a 2.8× over-shield and overshot into a 1.9× under-shield.
`compliance_rate` on `shielding_cancer`: **0.25 → 0.533**, then **0.516** when
the prevalences were re-measured on gb_2020. Derivation in the
policy's comment block.

## Left open

- **Children.** The criterion gives 1.01% under-18s against the list's 4.21%,
  under-shielding ~82,000 children GB-wide. Schools close 20 March and stay
  closed through the window, so the residual channel is leisure the lockdown
  policies already suppress. Small, not zero.
- **GB extrapolation.** England's rate is assumed to hold in Wales and
  Scotland. Marked `[ASSUMED]`. Sourcing the devolved lists would settle it.
- **One rate for a growing list.** The policy carries a single rate across
  22 Mar – 31 Jul while the real list grew by ~50%. Sized on the 18 June
  figure, so the early weeks — which span the peak — are over-shielded.

## Sources

- [SPL summary totals, England, 18 June 2020](https://digital.nhs.uk/data-and-information/publications/statistical/mi-english-coronavirus-covid-19-shielded-patient-list-summary-totals/18-june-2020),
  extract committed at `data/shielded_patient_list_england_2020-06-18.csv`
- [ONS mid-2020 population estimates](https://www.ons.gov.uk/peoplepopulationandcommunity/populationandmigration/populationestimates/bulletins/annualmidyearpopulationestimates/mid2020)
