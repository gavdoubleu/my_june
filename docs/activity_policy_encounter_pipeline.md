# JUNE2 activity/policy/encounter pipeline

## 0. The big picture

Everything for one simulated timestep happens inside `Simulator::simulateTimeSlot` (`src/simulation/simulator_timeslot.cpp:237`). The coordinated-encounter *negotiation* (who's invited, who accepted) happens once per **day**, earlier, in `negotiateAndLogDailyEncounters` (`src/simulation/simulator_encounters.cpp:319`), called from `runOneDay` before the per-slot loop starts.

```
runOneDay(day)
 ├─ calendar_event_manager_.triggerEventsForDay(...)      // hop trigger #3 (fairs)
 ├─ negotiateAndLogDailyEncounters(day, rank)              // ONE-OFF per day:
 │    Phase 1 generateProposals   → who invites whom, which venue
 │    Phase 2 MPI exchange
 │    Phase 3 processProposals    → accept/reject (no sickness check here!)
 │    Phase 4 finalizeEncounters  → daily_encounters_ list, each tagged with a target `slot`
 └─ simulateDay(day)
      for each TimeSlot:
        simulateTimeSlot(slot, ...)
         ├─ Step 1: activity_manager_.assignActivitiesFromSchedule(...)   // "normal" pipeline
         │            (schedule lookup → hop resolution → POLICY OVERRIDE)
         ├─ runtime_bin_allocator_->allocateForSlot(...)
         └─ Step 1b: injectCoordinatedEncountersIntoSlot(time_slot_index)  // OVERWRITES locations_
```

**Key fact**: coordinated-encounter injection runs *after* `assignActivitiesFromSchedule`, i.e. after schedule-hop resolution and the policy override have already written `locations_[i]`. Encounter injection then overwrites those entries for its own participants — but only for participants who pass its own, separate policy re-check.

```
per-person, per-slot, priority order (highest wins = last one to touch locations_[i]):

 1. Normal schedule OR hopped-schedule resolution   (activity_manager.cpp)
      └─ remain_at_previous_venue resolved here, inside selectVenue
 2. maybeTriggerScheduleHop                          (may start a NEW hop this slot)
 3. PolicyManager::getOverride                       (symptom policies → temporal policies)
      └─ "last word" inside ActivityManager
 4. injectCoordinatedEncountersIntoSlot               (Simulator, AFTER 1-3)
      └─ re-checks getOverride per participant against the encounter's
         trigger activity; policy-blocked people are dropped from the
         encounter, survivors get their locations_[i] overwritten
```

So to directly answer "are stay-home policies overturning coordinated encounters": **partially, and only because encounter injection explicitly re-checks policy eligibility for each participant before stamping them in.** A sick/quarantining person who was negotiated into an encounter earlier in the day gets silently dropped from `eligible_indices` at injection time (`computeLocalEligibility`, `simulator_encounters.cpp:120-134`) — they never get the encounter's venue. But this is not automatic composition — it's a deliberate second policy check baked into the injection code. If that check were removed, injection would blindly overwrite the policy's placement.

## 1. Coordinated encounters — negotiation (once/day) vs injection (per slot)

Config: `include/core/config.h:719` `CoordinatedEncounterDef` (fields: `priority`, `network`, `trigger_slots`, `allowed_venues`, `hop_schedule`, `frequency_group`, `acceptance_probability`, `min_attendees`...). Manager: `src/activity/coordinated_encounter_manager.cpp`.

Negotiation, `negotiateAndLogDailyEncounters` (`simulator_encounters.cpp:319`):

1. **`generateProposals`** (`coordinated_encounter_manager.cpp:469`) — per person, per enabled def (in `priority` order): roll deterministic RNG seeded by `(seed, person.id, day, enc_type)`, check `frequency_group` daily budget, pick a valid slot, pick a venue the host already has a link to, gather eligible partners from the `network`, emit proposals.
2. MPI exchange of proposals.
3. **`processProposals` → `replyForOneProposal`** (`:563`) — rejects if invitee dead, invitee's slot already `committed_slots_`, or schedule-incompatible; random decline via `acceptance_probability`. **No disease/quarantine check at all here.**
4. MPI exchange of replies, **`finalizeEncounters`** (`:617`) groups accepted attendees into `daily_encounters_`, each tagged with a target slot.

So negotiation is entirely disease-blind — sickness is only consulted later, at injection time.

Injection, `injectCoordinatedEncountersIntoSlot` (`simulator_timeslot.cpp:284`, body in `simulator_encounters.cpp:409`):
- **Pass 1** `computeLocalEligibility` (`:120`) — for each finalized encounter targeting *this* slot, for each local participant: skip if dead; skip if `PolicyManager::getOverride(person, trigger_activity_index, ...)` returns a value (i.e. a symptom/temporal policy would override this person's placement for the encounter's trigger activity) → `policy_blocked = true` → excluded from `eligible_indices`.
- Encounter shrinks/drops entirely if total eligible (summed across MPI ranks) < `min_attendees` (default 2).
- **Pass 2** `applyEncounterInjection` overwrites `locations_[array_idx]` for surviving `eligible_indices` only.

## 2. Sick-person policies — `PolicyManager`

`src/epidemiology/policy.cpp`, `PolicyManager::getOverride` (`:56`). Two ordered checks:

1. **Symptom policies** first (`policy.cpp:62-183`) — iterate `symptom_policies_` in declared order, first one that's `triggeredBy(current_symptom_id)`, passes compliance roll, and isn't exempt, **wins and returns immediately** (`return` at line 180). Two are configured in `policies.yaml`:
   - `freeze_traveller_when_sick` — only for people with `num_travel_days > 0` (travellers/sailors), only fires if `person.schedule_hop.isActive()`. Pins the person's current venue and calls `person.schedule_hop.swapTarget(freeze_in_place_idx)` (`policy.cpp:169`) — this retargets the *existing* hop rather than starting a fresh one, so `return_schedule_id`/`temp_slot_progress` survive for resumption after recovery.
   - `isolate_when_severe` — everyone else, `getReplacementLocation(person, "residence", ...)` (`policy.cpp:25`) sends them straight home.
2. **Temporal policies** second — only reached if no symptom policy fired.

`getOverride` is called from inside `ActivityManager` as the **last step** of every resolution path (`activity_manager.cpp:442, 696, 746`) — so it's the final word for the "normal pipeline" (step 3 in the ordering above), but it runs *before* encounter injection, which is why injection needs its own re-check.

## `remain_at_previous_venue` is not a policy

It's a genuine pseudo-activity, resolved via `world_.getActivityIndex("remain_at_previous_venue")` (`activity_manager.cpp:132`) and placed inside the `allowed_activities` list of `day_trip`/`long_trip`/`freeze_in_place` schedules (`schedules.yaml`). It participates in ordinary `selectActivity` scoring, but `selectVenue` (`activity_manager_selection.cpp:195`) special-cases it: if the chosen activity equals this index, it returns the caller's **previous timestep's location** verbatim (falling back to residence). So it's stickiness *baked into a schedule's slot content*, not an override competing against coordinated encounters for priority — it only ever fires within a hop's own flat-slot sequence.

## 3. Schedule hopping — travellers/sailors

`ScheduleHop` struct lives directly on `Person` (`include/core/types.h:143,267`): `hopped_schedule_id`, `return_schedule_id`, `temp_slot_progress`, `repeats_remaining`.

Four independent triggers:

| Trigger | Where | Notes |
|---|---|---|
| Ordinary `hop_on_activity` | `ActivityManager::maybeTriggerScheduleHop` (`activity_manager.cpp:527`), called mid-`resolveAndWriteValidScheduleSlot`, **before** the policy check | starts new hop when chosen activity has a configured hop target |
| Coordinated-encounter hop | `applyEncounterInjection` (`simulator_encounters.cpp:243`), **after** normal per-slot assignment | non-host participants of `social_contacts_med`/`_far` get `ScheduleHop::begin(hop_schedule_idx, ...)`, pre-consumed for the current slot since injection already stamped it |
| Calendar-event hop | `CalendarEventManager::triggerEventsForDay`, once/day, before negotiation | never overrides someone already mid-hop |
| Policy freeze-hop | `PolicyManager::swapTarget` | only retargets an *already-active* hop, never starts one |

Once `schedule_hop.isActive()`, resolution takes the hopped branch: `assignHoppedScheduleSlot` (`activity_manager.cpp:713`) → for temporary schedules (`day_trip`, `long_trip`), `advanceHoppedSchedule` resolves `flat_slots[temp_slot_progress % n]` via the same `selectActivity`/`selectVenue` machinery (so `remain_at_previous_venue` inside a trip's flat_slots resolves normally), then auto-returns to `return_schedule_id` on cycle completion. For non-temporary (`freeze_in_place`), it just executes that schedule's slots directly with no auto-return. **Policy override (`getOverride`) still runs after hop resolution in both branches** (`activity_manager.cpp:696-707, 746-758`) — so policy can redirect a hop's output, which is exactly the mechanism the freeze-traveller policy uses.

## Worked example: a sailor invited to `social_contacts_med`, who then falls sick

1. **Day start, negotiation**: Sailor A is healthy, gets proposed a `social_contacts_med` encounter by host B, accepts (schedule-compatible, no disease check). `daily_encounters_` now includes `{host: B, participants: [A,...], slot: 14, hop_schedule: day_trip}`.
2. **Slot 10 (earlier that day)**: A's symptoms worsen past the `isolate_when_severe`/`freeze_traveller_when_sick` threshold. Since A is a sailor (`num_travel_days > 0`) but not currently mid-hop, the freeze policy's `schedule_hop.isActive()` guard fails — so `isolate_when_severe` fires instead via `getOverride`, sending A to `residence`. `locations_[A]` = residence for slot 10-13.
3. **Slot 14, Step 1** (`assignActivitiesFromSchedule`): A's normal schedule lookup would say `social_contacts_med`-adjacent activity, but `getOverride` still fires `isolate_when_severe` → A's `locations_` entry is residence again.
4. **Slot 14, Step 1b** (`injectCoordinatedEncountersIntoSlot`): the med encounter targets slot 14. `computeLocalEligibility` re-runs `getOverride(A, trigger_activity=social_contacts_med, ...)` — since A is still symptomatic, `isolate_when_severe` fires again → `policy_blocked = true` → A excluded from `eligible_indices`. **A's `locations_` entry is left untouched at residence.** No `ScheduleHop` is started for A (host/participant loop only touches survivors of eligibility).
5. Host B and other healthy participants: not policy-blocked, so `applyEncounterInjection` overwrites their `locations_` to the encounter venue and starts a `day_trip` `ScheduleHop` for non-host participants — whose subsequent flat-slots use `remain_at_previous_venue` to stay put at the venue until the trip schedule completes and they auto-return.

Net effect: the stay-home policy wins for the sick sailor because injection defers to policy per-participant; healthy invitees still get the coordinated encounter and its associated hop.
