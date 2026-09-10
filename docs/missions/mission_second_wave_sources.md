# Mission: sources for the UK second wave, August 2020 – April 2021

## Status

**Open.** Raised 2026-09-10, scope settled by grill session same day. This
document is the source-gathering plan only — no `CONTEXT.md`, `policies.yaml`
or `infection_seeds.yaml` edits made yet.

**Progress by category (2026-09-10):**

1. **Policy timeline — table rows built.** `docs/covid_uk_policy_timeline.txt`
   now has 14 dated rows in the main table (Sep 2020 – 2 Apr 2021), same
   date/intervention/what-people-were-asked-to-do format as the first-wave
   rows, citing legislation.gov.uk directly: England 3-tier system (SI
   2020/1374), 2nd lockdown (SI 2020/1200), Tier 4 introduction (SI
   2020/1611), 3rd lockdown (SI 2021/8), Welsh firebreak (WSI 2020/1149) and
   its post-firebreak/alert-level follow-ons (WSI 2020/1219, WSI 2020/1609),
   Scotland's local-levels base regulation (SSI 2020/344), the roadmap
   Step 1/2/3 instruments (SI 2021/247, SI 2021/364), Wales's move to Alert
   Level 3 (WSI 2021/413), and Scotland's Level 4 stepdown (SSI 2021/180).
   Still open per the file's own uncertainties note: Scotland's stepdown is
   anchored on one amendment, not a verified full Feb–Apr sequence; Northern
   Ireland out of scope throughout.
2. **Case/death numbers timeline — milestones re-verified against the live
   archive API.** `docs/covid_uk_case_numbers_timeline.txt`'s "Autumn 2020 –
   April 2021 extension" section now has a follow-on subsection checking the
   three press-sourced milestones against `api.ukhsa-dashboard.data.gov.uk`
   directly. Two findings change scope for category 6: the replacement API
   is **England-only** (no UK total; Scotland/Wales/NI dropped out of it in
   Dec 2023, so those three still need their own national sources), and it
   exposes cases **by specimen date** and deaths **by ONS occurrence date**,
   not the "by publish date"/"within 28 days" basis the press milestones
   quote — corroborating in shape, not matching in number. The full daily
   by-nation/XLGU series for this window is still not extracted — that's
   category 6's job — but it now has the exact metric names
   (`COVID-19_cases_casesByDay`, `COVID-19_deaths_ONSByDay`) to pull for
   England, matching ADR 0002's basis.
3. **Inexpressible measures — done.** `docs/inexpressible_measures.md` extended:
   tier/alert-level area assignment is expressible (`geo_unit.<LEVEL>`
   criterion, static and precomputed), but the bundled mixing-ban and
   hospitality-curfew components are not (same dynamic-criteria gap as
   household isolation/bubbles, plus a new partial-day venue-closure gap);
   Christmas bubbles added to the bubbles table; face-covering and
   gathering-limit rows extended into the second wave. Flags, without
   resolving, that per-area tiering will stress ADR 0001's 32-policy cap
   harder than first-wave nation filters did.
4. **Outcome-rate / variant-severity — three sources added.** Extends
   `data/infection_outcome_rates_evidence/` with a new "B.1.1.7 (Alpha)
   severity multiplier" section in `evidence.md` and three rows in
   `sources.csv`: the NERVTAG 11 Feb 2021 update note (`nervtag_b117_severity_update_2021`,
   extracted in full — the government's own SAGE synthesis of eleven UK
   analyses, the source to start from), Davies et al. *Nature* 2021
   (`davies_nature_2021`, the peer-reviewed mortality HR), and Nyberg et al.
   *BMJ* 2021 (`nyberg_bmj_2021`, the companion hospitalisation HR). These are
   relative multipliers on the existing wild-type levels, not fresh IFR
   levels. Findings: a real care-home/general-population split in the
   mortality multiplier (2.43 vs 1.53), a roughly flat adult age gradient for
   mortality but a materially age-varying one for hospitalisation (0.93–1.65
   across bands) — so one flat second-wave multiplier would misapply to at
   least one of the two columns. Still open: no absolute Alpha-specific
   IFR/IHR level found, and whether ADR 0003's `effective_ifr` wants a third
   sigmoid phase or a multiplicative factor on the existing two is left as a
   modelling decision.
5. **Vaccine rollout — seven sources added.** New
   `data/vaccine_rollout_evidence/` directory (`README.md` + `sources.csv` +
   `sources/` + `evidence.md`), mirroring
   `infection_seeds_evidence`'s shape per the scope. Covers: the nine-group
   JCVI priority order (`jcvi_priority_groups_2020-12-02`); a full cohort-level
   uptake snapshot at 25 April 2021, five days before the window ends
   (`nhs_england_weekly_vaccinations_2021-04-25`, England only, NIMS-based,
   plus an index of every other weekly edition back to 31 Dec 2020); and
   efficacy by vaccine/dose from three studies (`polack_nejm_2020` for Pfizer
   two-dose RCT efficacy, `voysey_lancet_2021` for AstraZeneca RCT efficacy
   including the dose-interval finding behind the UK's 30 Dec 2020 move to a
   12-week gap, `lopez_bernal_bmj_2021` for real-world single-dose
   effectiveness in the actual over-70 cohort during the Alpha-dominant
   window), corroborated by an ONS community-survey estimate. Findings: no
   source separates infection efficacy from symptomatic-disease efficacy the
   way `vaccines.yaml`'s schema wants, and the placeholder config's dose-1
   figures (0.52 Pfizer, 0.32 AstraZeneca) don't sit cleanly inside any
   gathered range. Still open: no Scotland/Wales/NI uptake source, no
   dose-timing (onset/waning curve) evidence, no Moderna (started 7 Apr 2021,
   in-window but low-volume).
6. **Validation series — done.** Extended `data/infection_seeds_evidence/`
   in place (no sibling directory): `deaths_by_xlgu.csv`'s primary series
   (`ukhsa_archive_nso_daily`) and `cases_by_xlgu.csv` widened from 2020-only
   to 2020-01-01–2021-04-30, same `source_id`s and ADR 0002 conventions, all
   eleven XLGUs. Also closed a first-wave gap: a national cut of the cases
   archive (`ukhsa_archive_cases_specimen_nation`) gives Wales and Scotland
   daily specimen-date cases, which the first-wave build had assumed did not
   exist. `scripts/build_infection_seeds_evidence.py` updated and rerun
   (`fetch` then `build`); the March-2020 reconciliation check still passes.
   Not extended: the first-wave-vintage corroborating series (LAHB, ONS
   monthly, NOMIS age, NRS age/location) have no second-wave edition gathered
   here. Still open: no equivalent daily by-nation validation series has been
   cross-checked against category 2's live-API milestone figures.

## The problem

The [Wave window](../../CONTEXT.md#wave-window) currently ends 31 July 2020,
deliberately stopping before the autumn measures the engine had no vocabulary
for. To run a second wave through to the end of April 2021, the documentation
needs the same kind of sourced, cited groundwork the first wave got:
`docs/covid_uk_policy_timeline.txt` and `docs/covid_uk_case_numbers_timeline.txt`
extended with citations, `docs/inexpressible_measures.md` extended, and an
evidence trail for anything that feeds numbers into a config (outcome rates,
vaccines, validation series).

`docs/covid_uk_policy_timeline.txt` already spills informally past July into
21–30 September 2020 (Rule of 6, local Welsh restrictions), but nothing beyond
that is documented, and nothing from August onward is encoded into
`policies.yaml`.

## Scope, settled by grill

- **Window: 2020-08-01 to 2021-04-30.** One continuous second window, picking
  up where the first wave's window ends, through the autumn tiers, the
  5 Nov–2 Dec lockdown, the Dec/Jan Alpha-variant surge, the 6 Jan 2021
  lockdown, and the roadmap reopening steps to end April 2021.
- **Policy and case-numbers timelines extend the existing files in place**,
  same footnote-citation format — not new sibling documents.
- **Inexpressible measures get their own extension**, not a new document:
  tier systems (3-tier, then 4-tier, nation-specific from autumn on), mask/
  face-covering mandates, the 2m/"1m+" rule, support bubbles, Christmas
  bubble rules — same mechanism/consequence format as the existing entries.
- **Alpha-variant (B.1.1.7) severity folds into the existing outcome-rate
  evidence stream** (`data/infection_outcome_rates_evidence/`), not a new
  category. It is an update to the time-varying effective IFR
  ([ADR 0003](../adr/0003-seed-infections-are-converted-through-a-time-varying-attack-weighted-ifr.md)),
  not a new mechanism.
- **Vaccine rollout is in scope**, as a new category. The rollout starts
  8 December 2020, inside the window, and materially changes the trajectory
  from January 2021 — a run to April 2021 without it would misrepresent the
  decline.
- **Validation series are in scope**: extending observed deaths/cases by
  XLGU through April 2021, on the same basis
  ([ADR 0002](../adr/0002-death-series-definition-for-seed-derivation.md))
  as the first wave, so the second-wave run can be validated the way
  `analysis/plot_deaths_vs_observed.ipynb` validates the first.
- **No new Ignitions.** Ignitions only seed February 2020
  ([Ignition](../../CONTEXT.md#ignition)); the second wave is expected to
  emerge organically from the continued simulation, not from a re-seed.
- **The engine's 32-policy cap is not addressed here.** ADR 0001 records
  29/32 slots already used by the first wave alone; whoever encodes
  second-wave policies will need to revisit it, but this plan only gathers
  sources.

## What is needed, by category

1. **Policy timeline.** Extends `docs/covid_uk_policy_timeline.txt`.
   Candidate sources: gov.uk's coronavirus timeline pages, the Institute for
   Government's "Timeline of UK government coronavirus lockdowns", and
   legislation.gov.uk statutory instruments per nation — nations diverge more
   from autumn on, so English, Welsh and Scottish SIs need tracking
   separately once tiers start.

2. **Case/death numbers timeline.** Extends
   `docs/covid_uk_case_numbers_timeline.txt`. Candidate sources: the UKHSA/PHE
   archive dashboards (the same retired-coronavirus-dashboard archive ADR
   0002 draws the primary death series from), and ONS weekly death
   registrations for corroboration.

3. **Inexpressible measures.** Extends `docs/inexpressible_measures.md`.
   No new sources beyond the policy timeline itself — this is a re-read of
   category 1's material against what the engine's policy vocabulary can
   express, not a separate evidence-gathering exercise.

4. **Outcome-rate / variant-severity update.** Extends
   `data/infection_outcome_rates_evidence/`. Candidate sources: Davies et al.
   (CMMID/NERVTAG) transmissibility and mortality estimates for B.1.1.7,
   UKHSA technical briefings on variants of concern.

5. **Vaccine rollout.** New evidence directory, mirroring
   `data/infection_seeds_evidence/`'s structure (`sources.csv` + `sources/` +
   a narrative `evidence.md`). Needed: efficacy by vaccine type (Pfizer-
   BioNTech, Oxford-AstraZeneca) and dose number, uptake by JCVI priority
   group and date. Candidate sources: UKHSA vaccine surveillance reports, NHS
   England weekly vaccination statistics, JCVI advice documents, the ONS
   Coronavirus Infection Survey's vaccine-effectiveness estimates.

6. **Validation series.** Extends `data/infection_seeds_evidence/` (or a
   sibling directory if the second-wave cut needs different columns) with
   observed deaths/cases by XLGU through April 2021, same date-basis,
   cause-basis and area-of-residence conventions as ADR 0002, for continuity
   with the first-wave validation notebook.

## Why it matters

The first wave's config carries provenance a reader can trace from every
number back to a cited source — that is what makes the eleven Ignitions and
the policy timeline trustworthy rather than invented. Extending the run to
April 2021 without the same sourcing discipline would produce a second wave
whose policy dates, severity and vaccine effect are guesses dressed as a
timeline.

## Deliverable

This document. The categories above become, in a later session, the same
delivered shape the first wave got: cited timeline text, an
`inexpressible_measures.md` extension, and one evidence directory per
data-bearing category (outcome rates, vaccines, validation series), each with
`sources.csv`, raw `sources/` extracts and a narrative `evidence.md`.

## Out of scope

- Editing `CONTEXT.md`'s Wave window, `policies.yaml` or
  `infection_seeds.yaml`.
- Fetching or cataloguing any source — this mission fixes *what* to consult,
  not the sources themselves.
- Resolving the 32-policy cap.
- Choosing an arrival-date-style estimator for anything second-wave-specific;
  none is needed since no new Ignitions are seeded.

## Definition of done

A category-by-category source list a later session can work through without
re-deciding scope — which this document is.
