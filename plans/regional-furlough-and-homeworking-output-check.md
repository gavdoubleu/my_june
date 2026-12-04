# Handoff: output check for the regional away-from-work Policies

For whoever runs `configs/config_2020_covid/`. No run can happen on the
machine that wrote these Policies, so this check was left for you.

## What to check

The `away_from_work_<band>_<phase>` Policies in
`configs/config_2020_covid/policies.yaml` should send each band's workers home
in the share the evidence measured.

- **Targets**: `away_from_work_share` (W + F) per band and phase, in
  `data/regional_adherence_evidence/sources/away_from_work_derivation_first_wave.csv`.
  Band members are in `member_xlgus`; N and H are `workers` and `home_workers`.
- **Measure from the run**: on a weekday inside each phase, the share of the
  band's workers (people with a `work_mode`) whose `primary_activity`
  resolved to `residence`. Weekdays only; weekends have no
  `primary_activity`.
- **Tolerance**: within 1 percentage point. Compliance draws give a sampling
  error well under that.
- **Exception, London spring**: the rate is clamped at 1.0, so expect the
  ceiling (H + M) / N = 0.814, not the 0.908 target. See the CLAMP note in
  `policies.yaml`.
- **Ranking**: in both phases London first, the South East second, the North
  East last.

## What a failure points to

- **Every band high or low by the same amount**: ordering. An earlier
  Policy claims `company`/`office` for `Normal` workers, or a later one is
  shadowed. Check file order.
- **Band is at its baseline H / N, or is wrong for one phase only**:
  gating. `start_date`/`end_date`, or the `work_mode == Normal` criterion.
- **One band is at baseline in both phases**: names. Its `geo_unit.XLGU`
  values do not match the world. The engine should abort on a bad name, so
  this means the world itself changed. Rebuild the tables (see
  `data/regional_adherence_evidence/README.md`).
- **Totals right but contacts look wrong**: expected. The venue mix is off;
  see CAVEATS in `policies.yaml`.
