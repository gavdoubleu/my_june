# Shielding criterion: does arbitrary selection matter?

Answers `docs/missions/` mission on `shielding_cancer`. Settled; do not reopen
without new evidence. Measured against `world_state_gb_2021.h5` and JUNE2 at
`47e8193`.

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
| cancer ∪ immunosuppression | 1.03% | 55.67% | 43.30% | 54.33% |

Within 0.11pp on the 70+ share and 1.5pp on sex. The arbitrariness has nothing
to distort.

## Consequence: widening the criterion would be wrong

The real list included severe respiratory disease, a category the config omits
entirely while the world carries a `crd` token. That looks like an error and is
not. `crd` is 13.85% of the population — all chronic respiratory disease, where
the list took only severe asthma, severe COPD and cystic fibrosis. Thinned
uniformly it selects mild asthmatics as readily as severe COPD patients:

| criterion | share of pop | 0–18 | 19–69 | 70+ |
| --- | --- | --- | --- | --- |
| cancer ∪ immunosuppression | 6.00% | 1.03% | 55.67% | **43.30%** |
| + crd | 18.66% | 8.28% | 67.38% | 24.34% |
| + crd + ckd | 20.95% | 7.43% | 64.06% | 28.51% |
| + ckd | 8.87% | 0.84% | 49.65% | 49.51% |
| any comorbidity | 29.50% | 6.45% | 66.26% | 27.28% |
| *whole population* | 100% | 21.93% | 64.80% | 13.26% |

Naming more real categories halves the 70+ share. Criterion tokens are chosen
for demographic fidelity, not clinical naming, because the world's tokens are
coarser than the real clinical criteria and uniform thinning cannot recover the
severity gradient inside a token.

The world's full comorbidity vocabulary, previously recorded nowhere — 10m
people, 200 random 50k chunks:

| token | share | mean age | %≥70 |
| --- | --- | --- | --- |
| crd | 13.85% | 46.5 | 17.4 |
| cancer | 5.50% | 65.4 | 44.8 |
| neuro | 5.28% | 58.3 | 38.3 |
| cvd | 3.74% | 68.7 | 51.1 |
| ckd | 3.49% | 72.3 | 65.6 |
| severe_obesity | 3.20% | 48.8 | 12.5 |
| cld | 2.67% | 56.0 | 21.6 |
| immunosuppression | 0.55% | 56.7 | 28.8 |
| *whole population* | — | 40.4 | 13.3 |

## What was wrong instead: the size

The composition question surfaced a sizing error. The rate set in `a2c5389`
divided 1.5m **England** patients by a **GB** denominator, and used the
announcement-date figure for a list that grew throughout the window.

Sourced: 2,233,288 in England at 18 June 2020, against an ONS mid-2020 England
population of 56.55m = 3.949%, assumed to hold GB-wide. Target effective
shielders 3.357% of population. The config delivered 1.77%.

`a2c5389` corrected a 2.8× over-shield and overshot into a 1.9× under-shield.
`compliance_rate` on `shielding_cancer`: **0.25 → 0.533**. Derivation in the
policy's comment block.

## Left open

- **Children.** The criterion gives 1.03% under-18s against the list's 4.21%,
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
