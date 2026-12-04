"""Read the infection outcome rates CSV and match people to rows as the engine does.

The engine walks the rows first to last and takes the first whose every
criterion matches (OutcomeRates::getRate, JUNE2/src/epidemiology/disease.cpp).
An empty filter cell produces no criterion and so matches everybody
(filtering::parseCriteriaFromRow). Both are reproduced here rather than
approximated as "most specific wins", which would agree with the engine on
today's file and diverge on the next one.

Any filter column this module does not know how to evaluate is an error, not
something to ignore: silently dropping a criterion is how a care home row ends
up applied to the general population.
"""

import csv

import numpy as np

KNOWN_FILTERS = ("age", "sex", "geo_unit.XLGU",
                 "activities.residence.venue_type")


class OutcomeRow:
    def __init__(self, values):
        self.age_low = self.age_high = None
        self.sex = self.xlgu = self.venue_type = None
        self.rates = {}
        for column, cell in values.items():
            if column is None:
                continue
            column, cell = column.strip(), (cell or "").strip()
            if not column.startswith("filter."):
                if cell:
                    self.rates[column] = float(cell)
                continue
            criterion = column[len("filter."):]
            if criterion not in KNOWN_FILTERS:
                raise SystemExit(
                    f"outcome rates CSV filters on '{criterion}', which this "
                    "script cannot evaluate. Teach it, or the criterion will "
                    "be silently ignored and the wrong rows will match.")
            if not cell:
                continue
            if criterion == "age":
                low, high = (int(part) for part in cell.split("-"))
                self.age_low, self.age_high = low, high
            elif criterion == "sex":
                self.sex = cell
            elif criterion == "geo_unit.XLGU":
                self.xlgu = cell
            else:
                self.venue_type = cell

    @property
    def key(self):
        return (self.age_low, self.age_high, self.sex, self.venue_type,
                self.xlgu)

    def label(self):
        return (f"{self.age_low}-{self.age_high} {self.sex}"
                f" {self.xlgu or 'any XLGU'}"
                f" {self.venue_type or 'any residence'}")


def load_rows(path):
    with open(path, newline="") as handle:
        lines = [line for line in handle if not line.lstrip().startswith("#")]
    rows = [OutcomeRow(values) for values in csv.DictReader(lines)]
    keys = [row.key for row in rows]
    if len(set(keys)) != len(keys):
        raise SystemExit("outcome rates CSV has duplicate filter keys")
    return rows


def assign_rows(rows, people, venue_type_names, xlgu_name_of):
    """Index of the row that wins for each person; -1 where nothing matches.

    Vectorised restatement of the engine's walk: rows are applied in file
    order and only people still unassigned can be claimed.
    """
    sex_names = np.array(["male", "female"])
    assigned = np.full(len(people.ages), -1, dtype=np.int16)
    # Restricted to the units people actually sit in, so a lower-tier unit
    # that happens to share a name with an XLGU cannot be matched by mistake.
    xlgu_names = {xlgu_name_of[int(unit_id)]: int(unit_id)
                  for unit_id in np.unique(people.xlgu_ids) if unit_id >= 0}

    for index, row in enumerate(rows):
        matches = assigned < 0
        if row.age_low is not None:
            matches &= (people.ages >= row.age_low) & (people.ages <= row.age_high)
        if row.sex is not None:
            matches &= people.sexes == int(np.nonzero(sex_names == row.sex)[0][0])
        if row.venue_type is not None:
            if row.venue_type not in venue_type_names:
                raise SystemExit(
                    f"outcome rates row '{row.label()}' names venue type "
                    f"'{row.venue_type}', which this world does not have. The "
                    "engine does not validate venue types, so this would match "
                    "nobody and raise nothing - see mission-05.")
            matches &= people.residence_types == venue_type_names.index(row.venue_type)
        if row.xlgu is not None:
            if row.xlgu not in xlgu_names:
                raise SystemExit(
                    f"outcome rates row '{row.label()}' names XLGU "
                    f"'{row.xlgu}', which this world does not have.")
            matches &= people.xlgu_ids == xlgu_names[row.xlgu]
        assigned[matches] = index
    return assigned
