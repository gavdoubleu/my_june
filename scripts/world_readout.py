"""Read the person attributes the outcome rates table filters on, off a world.

Shared by scripts/build_seeding_reference.py,
scripts/build_world_workforce_by_xlgu.py and
scripts/check_outcome_rates_against_world.py. Kept apart from
scripts/build_outcome_rates.py on purpose: the outcome rates table must stay a
pure function of the evidence databank, so nothing that reads a world file may
feed it.

The four attributes are exactly the four the CSV keys on - age, sex, XLGU and
residence venue type - so a world readout and an engine match can be compared
cell by cell.

Usage as a module:

    world = open_world(path)
    people = load_people(world)
"""

from dataclasses import dataclass

import h5py
import numpy as np

SEX_CODES = {0: "male", 1: "female"}
NO_RESIDENCE = 255


@dataclass
class People:
    """One entry per person, in population order."""
    ages: np.ndarray               # float32 years
    sexes: np.ndarray              # uint8, see SEX_CODES
    xlgu_ids: np.ndarray           # int32 geo unit id of the XLGU ancestor
    residence_types: np.ndarray    # uint8 index into venue_type_names
    xlgu_name_of: dict             # geo unit id -> name
    venue_type_names: list         # index -> name


def decode(values):
    return [value.decode() if isinstance(value, bytes) else value
            for value in values]


def open_world(path):
    return h5py.File(path, "r")


def load_xlgu_ancestors(world):
    """Map every person to the geo unit id of their XLGU ancestor.

    XLGU is the top tier (see CONTEXT.md#xlgu), so this is the level the
    outcome rates CSV's filter.geo_unit.XLGU column names.
    """
    level_names = decode(world["metadata/registries/geo_levels"][:])
    xlgu_level = level_names.index("XLGU")

    unit_ids = world["geography/ids"][:]
    unit_levels = world["geography/levels"][:]
    unit_parents = world["geography/parent_ids"][:]
    unit_names = decode(world["metadata/names/geography"][:])

    highest_id = int(unit_ids.max())
    parent_of = np.full(highest_id + 1, -1, dtype=np.int32)
    level_of = np.full(highest_id + 1, 255, dtype=np.uint8)
    name_of = {}
    for position, unit_id in enumerate(unit_ids):
        parent_of[unit_id] = unit_parents[position]
        level_of[unit_id] = unit_levels[position]
        name_of[int(unit_id)] = unit_names[position]

    # The GB hierarchy is four deep, so this converges immediately; the loop
    # bound only guards malformed input.
    ancestor = np.where(level_of == xlgu_level,
                        np.arange(highest_id + 1), -1).astype(np.int32)
    unresolved = (ancestor == -1) & (level_of != 255)
    for _ in range(10):
        if not unresolved.any():
            break
        parents = parent_of[np.arange(highest_id + 1)]
        newly = (unresolved & (parents >= 0)
                 & (ancestor[np.clip(parents, 0, highest_id)] >= 0))
        ancestor[newly] = ancestor[parents[newly]]
        unresolved = unresolved & ~newly
    if unresolved.any():
        raise RuntimeError(
            f"{int(unresolved.sum())} geo units have no XLGU ancestor")

    return ancestor[world["population/geo_unit_ids"][:]], name_of


def load_activity_venue_types(world, activity, chunk_rows=8_000_000):
    """Venue type of each person's venue for one activity, e.g. residence.

    The engine reads activities.<activity>.venue_type off this, so this reads
    the same thing: the activity map's rows for that activity, resolved through
    venues/types. People with no such venue come back as NO_RESIDENCE.

    The activity map is ~950M rows and is not held in memory; it is streamed.
    Rows are grouped per person in population order, so a row's owner is
    recovered from activity_offsets and chunk boundaries need no special case.
    Returns (venue types, venue type names, rows per person for the activity).
    """
    activity_names = decode(
        world["activity_mappings/activity_map/activity_names"][:])
    activity_index = activity_names.index(activity)

    offsets = world["activity_mappings/activity_map/activity_offsets"][:]
    activity_data = world["activity_mappings/activity_map/activity_data"]
    venue_types = world["venues/types"][:]

    person_venue_types = np.full(len(offsets), NO_RESIDENCE, dtype=np.uint8)
    rows_per_person = np.zeros(len(offsets), dtype=np.uint8)
    total_rows = activity_data.shape[0]
    for start in range(0, total_rows, chunk_rows):
        stop = min(start + chunk_rows, total_rows)
        chunk = activity_data[start:stop, 1:3]
        is_activity = chunk[:, 0] == activity_index
        if not is_activity.any():
            continue
        rows = np.nonzero(is_activity)[0] + start
        owners = np.searchsorted(offsets, rows, side="right") - 1
        person_venue_types[owners] = venue_types[chunk[is_activity, 1]]
        np.add.at(rows_per_person, owners, 1)
    return (person_venue_types,
            decode(world["metadata/registries/venue_types"][:]),
            rows_per_person)


def load_residence_venue_types(world, chunk_rows=8_000_000):
    """Venue type of each person's residence, i.e. activities.residence.venue_type."""
    residence_types, venue_type_names, _ = load_activity_venue_types(
        world, "residence", chunk_rows)
    return residence_types, venue_type_names


def load_work_modes(world, chunk_rows=8_000_000):
    """Each person's properties.work_mode as a code, plus the code -> name list.

    Read in chunks and coded, because the raw column is 65M Python strings.
    People without a work_mode get the empty string's code.
    """
    column = world["population/properties/work_mode"]
    names = []
    code_of = {}
    codes = np.empty(column.shape[0], dtype=np.uint8)
    for start in range(0, column.shape[0], chunk_rows):
        chunk = column[start:start + chunk_rows]
        uniques, inverse = np.unique(chunk, return_inverse=True)
        mapping = np.empty(len(uniques), dtype=np.uint8)
        for position, value in enumerate(decode(uniques)):
            if value not in code_of:
                code_of[value] = len(names)
                names.append(value)
            mapping[position] = code_of[value]
        codes[start:start + len(chunk)] = mapping[inverse]
    return codes, names


def load_people(world):
    xlgu_ids, xlgu_name_of = load_xlgu_ancestors(world)
    residence_types, venue_type_names = load_residence_venue_types(world)
    return People(ages=world["population/ages"][:],
                  sexes=world["population/sexes"][:],
                  xlgu_ids=xlgu_ids,
                  residence_types=residence_types,
                  xlgu_name_of=xlgu_name_of,
                  venue_type_names=venue_type_names)
