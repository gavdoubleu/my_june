# The declining pre-policy growth rate: cause found

Answers `mission_declining_growth_rate.md`. Measured on `full_gb_m1.0` and
`full_gb_m0.4`, `events/infections`, day 0 = 2020-02-01. Scripts in this
directory.

## Verdict

The synchronised-cohort hypothesis is **falsified**. Transmission really is
being suppressed: the per-infector reproduction number itself falls, and it
falls because the eleven Ignitions all land in student dormitories, whose
closed networks saturate over exactly the three-week window in question.

## Evidence

**Cohort R falls; it is not an age-of-infection transient.** Mean offspring per
infector, bucketed by the infector's own infection day (`m1.0`):

| day | date | cohort R |
|----:|------|---------:|
| 7 | 08 Feb | 3.94 |
| 20 | 21 Feb | 3.46 |
| 30 | 02 Mar | 2.54 |
| 34 | 06 Mar | 1.87 |
| 38 | 10 Mar | 1.60 |
| 39 | 11 Mar | 1.55 |

A relaxing seed cohort leaves R flat and moves only the generation-interval
distribution. R more than halves before the first policy on day 40. Mean
generation interval moves far less, 7.9 to 6.0 days.

**All 547 seeded people are exactly 18 years old.** Every Ignition case, across
all eleven XLGUs. Not a skew — a single age.

**The seeds are not in households.** Their 1,704 direct offspring are infected
in `student_dorms` (862), `uni_groups_by_year` (689), pub, cinema, gym, grocery.
**Zero household infections.** The config header says "cases land in
households"; none did.

**The decay is confined to the student settings.** R decomposed by venue type,
`m1.0`, day 7 to day 39:

| venue type | R at day 7 | R at day 39 |
|------------|-----------:|------------:|
| student_dorms | 1.90 | 0.13 |
| uni_groups_by_year | 1.64 | 0.33 |
| household | 0.00 | 0.55 |
| pub | 0.30 | 0.06 |
| all | 3.94 | 1.55 |

The student pair carries 3.54 of the initial R of 3.94 and 90% of the total
fall. Household R *rises* over the same window — the general epidemic is only
starting while the one that was seeded is burning out.

**Saturation is direct.** 32,856 infections in the first 46 days occur inside
just **332** dormitory venues, ~100 per dorm. Dormitory incidence peaks on day
41 and declines while national incidence is still growing.

**`m0.4` behaves exactly as the mechanism predicts.** Its R starts at 1.70, not
3.94, and holds ~1.3–1.5 flat through day 40 with no decay. At that
transmissibility the dorms never saturate — 7,945 infections in the window
against 202,485 in `m1.0`. This is the arm the mission noted "does not obviously
fit" the cohort hypothesis; it fits this one.

## Root cause

`JUNE2/src/epidemiology/infection_seed.cpp`, `applyClusteredSeed`. Households
are ordered by

```cpp
const uint64_t left  = a->matched * a->matched * b->members.size();
const uint64_t right = b->matched * b->matched * a->members.size();
```

i.e. by `matched² / members`, intended as "densest first". The Ignitions declare
no target groups, so `SeedBudget::accepts` returns true for everyone
(`include/epidemiology/infection_seed.h:72`) and `matched == members.size()` for
every household. The comparator then reduces to `a.members > b.members`:
**strictly largest-residence-first**.

The largest residence venues in the GB world are student dormitories. So every
Ignition case lands in a dorm, on an 18-year-old, and the epidemic spends its
first three weeks inside `uni_groups_by_year` — which groups students by year,
hence the single age.

## Consequences

- **This is the growth-rate decay.** Not policy, not global depletion, not seed
  synchronisation — local network saturation in a population the seeder should
  never have selected.
- **It is very likely also the IFR gap.** The mission attributes ~3.3x of the
  death shortfall to a realised IFR of 0.52% against 1.6%, because the model
  infects the 70+ at 4.8% of infections. An epidemic held inside 15–24-year-olds
  for a month does exactly that. Age groups 3 and 4 (15–24) hold 70–90% of
  infections through late February and still >50% on 10 March, against 12% of
  the population.
- **The transmissibility sweep answered a question about a broken initial
  condition.** Every arm shares it.

## What is now blocked on a decision, not on evidence

The mission lists two committed statements to correct once this is understood —
the **Ignition** entry in `CONTEXT.md` / the `infection_seeds.yaml` header, and
`configs/sweep_transmissibility_2020/README.md`. I have not touched them.
Correcting them now would bake in conclusions drawn from runs whose initial
condition is wrong; the honest fix is the seeder, then a rerun, then the doc
edits. Flagging rather than doing.

The seeder fix itself is a design choice I have not made:

1. degenerate-case guard — when no budgets are declared, order households
   randomly (by `key`) rather than by size; or
2. normalise the comparator so "densest" cannot mean "largest"; or
3. give the Ignitions an explicit age/residence-type target group so they land
   in ordinary households as the header claims.

(3) alone leaves the comparator bug live for every other clustered seed.

## Scripts

- `measure_generation_structure.py` — daily incidence, smoothed r, cohort R,
  generation intervals.
- `decompose_by_venue_type.py` — cohort R split by venue type.
- `student_saturation.py` — age profile of incidence per day, busiest venues.

Each takes a run directory: `python <script> ../june_analysis/data/runs/full_gb_m1.0`.
