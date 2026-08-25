# Mission: sourced databank for the covid19 infection outcome rates

## Status

**Databank delivered, search finished (fourth pass).** Raised 2026-08-25, scope
settled by grill session same day. Delivered in
[data/infection_outcome_rates_evidence/](../../data/infection_outcome_rates_evidence/).

Fourth pass took the five official-statistics dataset downloads and the two
remaining papers. **30 sources, ten with tables in `sources/`, and no row now
waiting on a download that exists.** What remains unextracted is behind
paywalls or does not exist.

The pass's result: **the hospital/care-home place-of-death split is strongly
age-dependent** — 84.1% hospital under 65 falling to 44.8% at 90+, care home
3.1% rising to 50.8% — so the all-age 64/30 figure the databank had been
quoting is an average over a quantity that moves by a factor of two, across
exactly the brackets where the CSV goes negative. Wales turns out to match
England; Scotland genuinely diverges (45.5% hospital), and that was checked
against the four-definitions trap and survives it. The care-home resident
population denominator now exists (418,710 in England by age and sex).

Third pass extracted rather than searched: `knock_stm_2021`, `react2_ward_2021`
(both IFR panels), `se_england_asymptomatic_2020` (previously blocked), and
`icnarc_ongoing_report` (the CHESS-independent ICU series). The `asymptomatic`
definitional gap is now measured — 63.1% asymptomatic-at-swab against 19%
never-symptomatic, both UK, both 2020 — so that column's blocker is a decision,
not a search. Four negative results now recorded: no UK source publishes the
asymptomatic fraction by age; none publishes ICU outcomes by 5-year age band in
extractable form; the UKHSA dashboard archive's age-stratified metrics are all
empty columns; and no age-structured care-home fatality rate exists anywhere.

First pass: 14 sources, none fully extracted. Second pass, same day, swept UK
official statistics (ONS, NHS England, PHE/UKHSA, NRS Scotland, SAGE/SPI-M-O)
and the England-fitted modelling literature those bodies' data feeds — **28
sources now catalogued**, and `sources.csv`'s quoting fixed (half its rows had
unquoted commas in titles and did not parse).

Two sources now lead: **`knock_stm_2021`**, which fits England 2020 in 5-year
age bands with care home residents as a separate risk group and reports
essentially this table's whole severity pathway, and **`react2_ward_2021`**
(REACT-2), which supplies the infection denominator and an age- and
sex-specific IFR from 109,076 English adults at the end of the Wave window.
The README's "Status of the search" section carries the current state; its
"Two traps" section carries what the second pass found out the hard way.

**`knock_stm_2021`'s table S9 is extracted** into
`data/infection_outcome_rates_evidence/sources/`, with tables S8 and data files
S3-S4 alongside. It gives IHR and IFR per infection in 5-year bands plus a
care-home-resident row, and it identifies the cause of the presenting defect:
the malformed CSV's `hospital` runs to 0.70-0.75 in the oldest brackets where
the best UK estimate is 0.30 and flat above 75, so `severe` is driven negative
by an inflated `hospital`, not by a broken residual.

Rebuilding `data/data/infection_outcome_rates_covid19.csv` itself remains the
*next* session's job — these passes only gather and catalogue sources.

## The problem

`data/data/infection_outcome_rates_covid19.csv` is malformed — rows sum to as
much as 1.33, `severe` goes negative for every 80+ bracket. Full diagnosis:
[docs/negative_severe_outcome_rates.md](../negative_severe_outcome_rates.md).
Root cause is defect 2 there: the asymptomatic/mild fractions and the
hospitalisation rate were pulled from mutually inconsistent sources and never
reconciled. Rebuilding needs inputs sourced together, not patched.

## Scope, settled by grill

- **Columns**: all eight — `asymptomatic`, `mild`, `severe`, `hospital`,
  `icu`, `home_ifr`, `hospital_ifr`, `icu_ifr` — plus a search for direct
  severe-at-home prevalence estimates to check against the residual, since
  `severe` is a calculated remainder rather than a directly sourced column
  (see [Outcome rate](../../CONTEXT.md#outcome-rate)).
- **`hospital` = total IHR**, superset including later ICU escalation and
  in-hospital death, not a ward-only exclusive path. Matches how published
  IHR studies report it and the nesting fix already written up in
  `negative_severe_outcome_rates.md`.
- **Care home**: in scope. `disease.yaml` already declares a `ch` population
  keyed on care-home residence but the CSV has no `ch_`-prefixed columns, so
  every resident currently draws general-population rates regardless of
  setting. Source `ch`-specific rates alongside `gp`.
- **Strain/period**: wild-type, pre-vaccine evidence preferred (before Alpha
  became dominant, ~Dec 2020), matching the [Wave
  window](../../CONTEXT.md#wave-window). Later/variant estimates are logged
  too where wild-type data is too sparse (e.g. paediatric ICU), tagged as
  fallback, not silently mixed in.
- **Geography**: UK-first. International studies (Verity et al., Salje et
  al., meta-analyses) are gap-fillers for outcomes or brackets UK sources
  don't cover well, not equal-weight alternatives. Start with ONS.

## Deliverable, this session

`data/infection_outcome_rates_evidence/`, mirroring
[`infection_seeds_evidence/`](../../data/infection_seeds_evidence/README.md)'s
layout:

- `README.md` — index, what's covered, known gaps.
- `sources.csv` — one row per release/study: producer, title, table, URL,
  vintage, basis, age bins used, sex split y/n, gp/ch.
- an evidence narrative doc — extracted statistics per outcome, with caveats
  (definitional mismatches, age-bin mismatches between sources, wild-type vs
  variant).

No raw extracts fetched or committed this session — citation + URL +
hand-extracted statistics only. No `sources/` directory yet; that, and the
build script, are the next session's job once the source list is judged
sufficient.

## Out of scope, this session

- Rebuilding the CSV itself, or deciding the final age-bin scheme.
- Fetching/committing raw source files.
- Deciding whether `severe` stays a calculated residual or becomes a sourced
  column — the databank gathers evidence for both, the decision is next
  session's.
