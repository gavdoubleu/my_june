"""Generate the transmissibility sweep over the 2020 COVID configuration.

Nine arms, one per value of the mode transmissibility multiplier. Each arm is
`configs/config_2020_covid` with a single change: both transmission modes'
`mode_transmissibility_multiplier` set to that arm's value, respiratory and
physical_contact together.

Why both modes, equally
-----------------------
`contact_matrices.yaml` folds the physical-contact infectiousness multiplier
(historically alpha) into `physical_contact.beta`, and its header says the
disease-config multipliers must be [1.0, 1.0] so alpha is not applied twice.
That constraint is really that the two must be *equal to each other*: raising
physical_contact alone would reintroduce alpha. Scaling both by a common
factor leaves the physical/respiratory ratio exactly where the contact
matrices put it, and moves only the overall level. That common factor is what
this sweep varies.

`CONTEXT.md`'s Ignition entry states that what closes the gap between the
eleven February Ignitions and the observed epidemic is transmissibility, not
case counts. This sweep is that free parameter, made explicit.

What an arm contains
--------------------
Only the two files that differ from the base:

  disease.yaml      full copy of the base, two numbers changed
  simulation.yaml   `disease_file` repointed at the arm's own disease.yaml;
                    every other config path still points at the base folder,
                    so policies, seeds, contact matrices and schedules are
                    shared and cannot drift between arms

The arms also pin `save_coordinated_encounters` off - the base is off too now,
but the arms set it rather than inherit it - and switch off checkpointing.

`random_seed` is left at the base's value in every arm. Common random numbers:
each arm draws the same stochastic stream, so a difference between arms is the
multiplier and not noise.

m1.0 is generated like any other arm, even though its disease.yaml equals the
base's. It gives the sweep nine identically-shaped arms with no special case,
and serves as a control.

Both files are written by text substitution rather than a YAML round-trip,
because the base configs carry substantial explanatory comments that a
round-trip would discard.

Commands
--------
  build   write the sweep folders
  check   confirm each arm carries its own multiplier and points at its own
          disease file. Deliberately does not diff the arms against the base:
          a base edit does not fail this check.

Reading the runs
----------------
The comparison these arms exist for is deaths by occurrence per XLGU against
`data/infection_seeds_evidence/deaths_by_xlgu.csv` — the same series the
Ignitions were sized from. That comparison is not built here.
"""

import argparse
import re
import sys
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
BASE_CONFIG_DIRECTORY = REPOSITORY_ROOT / "configs" / "config_2020_covid"
SWEEP_DIRECTORY = REPOSITORY_ROOT / "configs" / "sweep_transmissibility_2020"

MULTIPLIERS = [0.05, 0.1, 0.2, 0.5, 0.9, 1.0, 1.1, 1.5, 2.0]

# Trailing whitespace is matched as `[^\S\n]*$` rather than `\s*$`: `\s`
# spans newlines, so a plain `\s*$` would swallow the blank line following the
# key and quietly reflow the base config's spacing.
MULTIPLIER_PATTERN = re.compile(
    r"^([ \t]*mode_transmissibility_multiplier:[ \t]*)(\S+)[^\S\n]*$", re.MULTILINE)
DISEASE_FILE_PATTERN = re.compile(
    r'^([ \t]*disease_file:[ \t]*)".*"[^\S\n]*$', re.MULTILINE)
COORDINATED_ENCOUNTERS_PATTERN = re.compile(
    r"^([ \t]*save_coordinated_encounters:[ \t]*)\S+[^\S\n]*$", re.MULTILINE)
CHECKPOINT_ENABLED_PATTERN = re.compile(
    r"^(checkpoint:\n(?:.*\n)*?[ \t]*enabled:[ \t]*)\S+[^\S\n]*$", re.MULTILINE)


def format_multiplier(multiplier):
    """The multiplier as written, in both folder names and YAML: 0.05, 1.0, 2.0.

    `repr` of a float is its shortest round-tripping decimal form, which keeps
    the trailing zero on whole values so they stay YAML floats rather than
    turning into `1` and `2`.
    """
    return repr(float(multiplier))


def arm_name(multiplier):
    """Folder name for one arm: m0.05, m1.0, m2.0."""
    return f"m{format_multiplier(multiplier)}"


def arm_directory(multiplier):
    return SWEEP_DIRECTORY / arm_name(multiplier)


def substitute_once(pattern, replacement, text, expected_count, description):
    """Apply a substitution, insisting it matched exactly as many times as expected.

    The base configs are hand-maintained. If one is restructured such that a
    pattern stops matching, the sweep must fail loudly rather than silently
    emit an arm that is a copy of the base.
    """
    substituted, count = pattern.subn(replacement, text)
    if count != expected_count:
        raise SystemExit(
            f"error: expected {expected_count} occurrence(s) of {description} "
            f"in the base config, found {count}. The base config has been "
            "restructured; update this script before rebuilding the sweep.")
    return substituted


def build_disease_config(base_disease_text, multiplier):
    """The base disease config with both mode multipliers set to `multiplier`."""
    return substitute_once(
        MULTIPLIER_PATTERN, rf"\g<1>{format_multiplier(multiplier)}", base_disease_text,
        expected_count=2, description="mode_transmissibility_multiplier")


def build_simulation_config(base_simulation_text, multiplier):
    """The base simulation config repointed at this arm, with heavy output off."""
    arm_disease_path = (
        f"configs/sweep_transmissibility_2020/{arm_name(multiplier)}/disease.yaml")
    text = substitute_once(
        DISEASE_FILE_PATTERN, rf'\g<1>"{arm_disease_path}"', base_simulation_text,
        expected_count=1, description="disease_file")
    text = substitute_once(
        COORDINATED_ENCOUNTERS_PATTERN, r"\g<1>false", text,
        expected_count=1, description="save_coordinated_encounters")
    text = substitute_once(
        CHECKPOINT_ENABLED_PATTERN, r"\g<1>false", text,
        expected_count=1, description="checkpoint.enabled")
    return text


def read_base_configs():
    disease_path = BASE_CONFIG_DIRECTORY / "disease.yaml"
    simulation_path = BASE_CONFIG_DIRECTORY / "simulation.yaml"
    for path in (disease_path, simulation_path):
        if not path.is_file():
            raise SystemExit(f"error: base config not found: {path}")
    return disease_path.read_text(), simulation_path.read_text()


README_TEXT = """\
# Transmissibility sweep, 2020 COVID configuration

Nine arms over the overall infectiousness of the 2020 COVID model. Each arm is
`configs/config_2020_covid` with one change: both transmission modes'
`mode_transmissibility_multiplier` set to that arm's value.

| Arm | Multiplier |
|-----|-----------|
{table}

## What differs between arms

Only `disease.yaml`, and only the two `mode_transmissibility_multiplier`
lines. Everything else — policies, infection seeds, contact matrices,
schedules, activity preferences, vaccines, performance, parallelism,
coordinated encounters — is read straight out of `configs/config_2020_covid`
by each arm's `simulation.yaml`, so it is shared and cannot drift between
arms.

Each arm's `simulation.yaml` also differs from the base in two places:
`disease_file` points at the arm's own disease config, and `checkpoint.enabled`
is `false`. `save_coordinated_encounters` is `false` in the arms and in the
base alike — it is by far the largest dataset a run writes, nothing downstream
reads it, and only `test_mpi_full_reproducibility.sh` needs it on. The arms
pin it rather than inherit it, so an arm cannot pick the base's value up by
accident.

`random_seed` is the base's in every arm. Common random numbers: each arm
draws the same stochastic stream, so a difference between arms is the
multiplier and not noise. One run per arm; replicates, if wanted, belong on
whichever arms survive this pass.

`m1.0` is generated like the rest, so all nine arms have the same shape and
the run harness needs no special case. Its `disease.yaml` equals the base's,
which makes it a control.

## Why both modes move together

`configs/config_2020_covid/contact_matrices.yaml` says the disease config's
mode multipliers "must be [1.0, 1.0]". That comment has not been amended and
is now narrower than the truth. What it is protecting is the *ratio*: the
physical-contact infectiousness multiplier (historically alpha) is folded into
`physical_contact.beta` at that file's values, so raising physical_contact
alone in `disease.yaml` would apply alpha twice. Scaling both modes by a
common factor leaves the physical/respiratory ratio exactly where the contact
matrices put it and moves only the overall level. That is what these arms do,
and it does not double-count alpha.

The multiplier is assumed to enter the force of infection linearly, so the
sweep is intended as a 40-fold bracket from `m0.05` to `m2.0`. That assumption
is not verified against the engine here.

## Provenance

Generated by `scripts/build_transmissibility_sweep.py`:

    python scripts/build_transmissibility_sweep.py build
    python scripts/build_transmissibility_sweep.py check

`check` confirms each arm carries its own multiplier in both modes and points
at its own disease file. It does not diff the arms against the base, so
editing `configs/config_2020_covid` does not fail it — rerun `build` when you
want the arms to pick an edit up.

## Reading the runs

These arms exist to answer the question `CONTEXT.md` leaves open in its
Ignition entry: what closes the gap between the eleven February Ignitions and
the observed epidemic is transmissibility, not case counts. The comparison is
deaths by occurrence per XLGU against
`data/infection_seeds_evidence/deaths_by_xlgu.csv`, the same series the
Ignitions were sized from. It is not built here.
"""


def command_build(args):
    base_disease_text, base_simulation_text = read_base_configs()
    SWEEP_DIRECTORY.mkdir(parents=True, exist_ok=True)

    for multiplier in MULTIPLIERS:
        directory = arm_directory(multiplier)
        directory.mkdir(exist_ok=True)
        (directory / "disease.yaml").write_text(
            build_disease_config(base_disease_text, multiplier))
        (directory / "simulation.yaml").write_text(
            build_simulation_config(base_simulation_text, multiplier))
        print(f"wrote {directory.relative_to(REPOSITORY_ROOT)}")

    table = "\n".join(
        f"| `{arm_name(multiplier)}` | {format_multiplier(multiplier)} |" for multiplier in MULTIPLIERS)
    (SWEEP_DIRECTORY / "README.md").write_text(README_TEXT.format(table=table))
    print(f"wrote {(SWEEP_DIRECTORY / 'README.md').relative_to(REPOSITORY_ROOT)}")
    print(f"{len(MULTIPLIERS)} arms in "
          f"{SWEEP_DIRECTORY.relative_to(REPOSITORY_ROOT)}")
    return 0


def command_check(args):
    failures = []

    for multiplier in MULTIPLIERS:
        directory = arm_directory(multiplier)
        disease_path = directory / "disease.yaml"
        simulation_path = directory / "simulation.yaml"

        if not disease_path.is_file() or not simulation_path.is_file():
            failures.append(f"{arm_name(multiplier)}: missing disease.yaml or "
                            "simulation.yaml; run `build`")
            continue

        found = MULTIPLIER_PATTERN.findall(disease_path.read_text())
        expected = format_multiplier(multiplier)
        if len(found) != 2:
            failures.append(f"{arm_name(multiplier)}: expected 2 mode "
                            f"multipliers in disease.yaml, found {len(found)}")
        elif any(value != expected for _, value in found):
            values = ", ".join(value for _, value in found)
            failures.append(f"{arm_name(multiplier)}: disease.yaml multipliers "
                            f"are ({values}), expected ({expected}, {expected})")

        simulation_text = simulation_path.read_text()
        expected_disease_path = (
            f"configs/sweep_transmissibility_2020/{arm_name(multiplier)}/disease.yaml")
        if f'"{expected_disease_path}"' not in simulation_text:
            failures.append(f"{arm_name(multiplier)}: simulation.yaml does not "
                            f"point at {expected_disease_path}")

    if failures:
        for failure in failures:
            print(f"error: {failure}", file=sys.stderr)
        return 1

    print(f"{len(MULTIPLIERS)} arms present; each carries its own multiplier in "
          "both modes and points at its own disease config.")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("build", help="write the sweep folders")
    subparsers.add_parser(
        "check", help="confirm each arm carries its own multiplier and disease file")
    args = parser.parse_args(argv)
    return {"build": command_build, "check": command_check}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
