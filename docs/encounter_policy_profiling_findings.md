# Profiling: does policy-check ordering matter for coordinated-encounter cost?

Follow-up to [activity_policy_encounter_pipeline.md](activity_policy_encounter_pipeline.md). Original question: would checking sick-policy overrides *before* coordinated-encounter negotiation/injection be more efficient, since a blocked host's proposal/resolution work is wasted? Answered with a real 15-day profiled run rather than speculation.

## Method

- Added temporary `ScopedTimer` instrumentation to isolate two previously-untimed regions: `00_EncounterNegotiation` (`negotiateAndLogDailyEncounters`, once/day, wrapped in `runOneDay`, `simulator.cpp`) and `01b_EncounterInjection` (`injectCoordinatedEncountersIntoSlot`, per slot, `simulator_timeslot.cpp`) — previously both ran inside/around `01_ActivityAssignment` untimed.
- Added counters in `computeLocalEligibility` (`simulator_encounters.cpp`) tracking participants/hosts seen vs. policy-blocked at injection time, printed via a new `Simulator::printEncounterInjectionProfilingStats()` at end of run.
- Ran 15 simulated days, 4 MPI ranks, same world/config as the full plague run (`--world .../world_state_medieval_with_fairs.h5 --config configs/config_plague/simulation.yaml --days 15`). Log: `log_test.txt`. gperftools CPU profile: `runs/20260703-182808/cpu_profile_rank0.prof`.
- No `pprof`/`google-pprof` binary was available locally (gperftools conda package ships libraries only). Wrote a small Python parser for the gperftools raw profile format (header + sample records + trailing `/proc/self/maps`-style dump) and resolved addresses per-library via `addr2line`, matching each sampled PC to its containing mapped region and file offset.

**Caveat**: this run covers day 0-14 of the plague outbreak, seeded from ~150 initial cases out of 4.75M people. Symptom onset takes days, so this window has very low symptomatic prevalence. Anything about policy-blocking frequency below is only representative of *this* phase — not the epidemic peak.

## Finding 1 — wall-clock timer breakdown

| Section | Total | Calls | Per-call | % of profiled time |
|---|---|---|---|---|
| `00_EncounterNegotiation` | 263.22s | 30 | 8.77s/day | 54.5% |
| `01b_EncounterInjection` | 148.39s | 120 | 1.24s/slot | 30.7% |
| `03_TransmissionProcessing` | 34.39s | 120 | 287ms | 7.1% |
| `02_MPI_VisitorExchange` | 16.40s | 120 | 137ms | 3.4% |
| `01_ActivityAssignment` (resolution only, injection now split out) | 11.00s | 120 | 92ms | 2.3% |
| `05_HDF5_Flushing` | 9.90s | 6 | 1.65s | 2.0% |

Total profiled ≈ 483s. **Encounter negotiation + injection = 85% of measured runtime**, dwarfing per-slot activity resolution (2.3%, the thing the original "reorder policy first" question targeted).

## Finding 2 — policy blocking is currently negligible

```
participants_seen:            14,249,923
participants_policy_blocked:  2        (0.00%)
getoverride_calls (injection):14,249,921
hosts_seen:                   7,124,996
hosts_policy_blocked:         1        (0.00%)
```

Over 15 days and 14.25M injection-time eligibility checks, policy overrides fired **twice**. The "wasted host proposal" mechanism the original question targeted is not currently happening at meaningful scale — there's nothing to prune in this window. `getOverride` itself doesn't even register in the CPU profile's top 60 samples.

## Finding 3 — CPU profile: where the time in negotiation/injection actually goes

Aggregated from ~60 top on-CPU samples (10ms sampling interval, 63,512 ticks ≈ 635s captured):

| Category | Share | Detail |
|---|---|---|
| **MPI busy-wait / progress engine** | **~50%** | `mca_part_persist_progress` (~28% alone), `mca_btl_sm_component_progress`, `opal_progress`, `opal_timer_linux_get_cycles_sys_timer`, `ompi_request_default_wait_all` — Open MPI spinning on shared-memory transport while waiting on other ranks |
| malloc/free churn | ~7.5% | `_int_malloc`, `_int_free_chunk`, `unlink_chunk`, `__libc_malloc2` |
| Encounter application code | ~7-8% | `injectCoordinatedEncountersIntoSlot` (~3.2%), `finalizeEncounters` (~1.3%), `selectVenue` (~0.4%), `std::set`/`std::map` red-black-tree ops (~1.5%), frequency-group budget cache lookups (~1.7%) |
| Everything else | remainder | transmission binning, rat-plague ODE stepper, etc. — individually small |

Two concrete, source-identified inefficiencies inside the encounter code (independent of the policy-ordering question):
- **Frequency-group budget cache** (`coordinated_encounter_manager.h:94,100`): `std::unordered_map<PersonId, std::unordered_map<std::string, bool>>`, rebuilt daily for 4.75M people. Every lookup hashes a `PersonId` *and* a `std::string` group name. A flat array indexed by a pre-resolved integer group-id would avoid string hashing on what is currently the dominant per-person-per-day cost.
- **`std::set<PersonId> participants`** on `CoordinatedEncounter`, plus the dedup `std::map` in `dedupAndSortDailyEncounters` (`simulator_encounters.cpp`): each insert is a separate heap-allocated tree node — shows up both as red-black-tree CPU time and as part of the malloc/free churn. A sorted `std::vector<PersonId>` would remove both costs.

## Conclusion

Reordering policy checks ahead of encounter negotiation/injection would not move any of the real hotspots measured here: `getOverride` is not on the profile, and policy-blocking is ~0% in this window. The measured cost structure is dominated by **MPI synchronization stalls (~50%)**, then **allocation churn (~7.5%)**, then a couple of identifiable data-structure inefficiencies in the encounter bookkeeping itself (~3-4% combined) — none of which relate to policy-check ordering.

## Open follow-ups (not yet done)

- Confirm whether the ~50% MPI spin is caused by rank load imbalance (one rank doing disproportionate host-side proposal work while others wait) — would need a per-rank sample comparison, only rank 0 was profiled.
- Re-run with a checkpoint/seed nearer the epidemic peak to get a real (non-zero) policy-blocking rate, if the original hypothesis is still of interest.
- Replace the frequency-group nested-string-map and `participants`/dedup `std::set`/`std::map` with flatter structures, if these are worth pursuing given they're a smaller, well-isolated share of cost next to the MPI spin.

## Status of temporary instrumentation

Still in the tree, not reverted (as of this report): `ScopedTimer` additions in `src/simulation/simulator.cpp` and `src/simulation/simulator_timeslot.cpp`, counters + `printEncounterInjectionProfilingStats()` in `src/simulation/simulator_encounters.cpp` and its declaration in `include/simulation/simulator.h`. Decide whether to keep or revert.
