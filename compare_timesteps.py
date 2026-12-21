"""Compare matched regulator sweeps at 100 ns and 50 ns maximum timesteps."""

import argparse
import csv
import json
import math
from pathlib import Path

from regulate import KEYS, PEAK_CURRENT_LIMIT_A, regulated_cases, validate_regulated_measurements

ROOT = Path(__file__).resolve().parent
CASE_FIELDS = ("vin_V", "L_H", "C_F", "ESR_ohm")


def read_sweep(path):
    """Load every required case, refusing missing, repeated or invalid evidence."""
    expected = {tuple(float(f"{value:.9g}") for value in case) for case in regulated_cases()}
    cases = {}
    columns = (*CASE_FIELDS, *KEYS)
    with path.open(encoding="utf-8", newline="") as source:
        rows = csv.DictReader(source)
        if tuple(rows.fieldnames or ()) != columns:
            raise ValueError(f"Unexpected regulator columns in {path}")
        for row in rows:
            if None in row or any(row[field] is None for field in columns):
                raise ValueError(f"Malformed regulator row in {path}")
            values = {field: float(row[field]) for field in columns}
            if not all(math.isfinite(value) for value in values.values()):
                raise ValueError(f"Non-finite regulator result in {path}")
            key = tuple(values[field] for field in CASE_FIELDS)
            if key in cases or key not in expected:
                raise ValueError(f"Unexpected or repeated case {key} in {path}")
            try:
                validate_regulated_measurements(values)
            except AssertionError as error:
                raise ValueError(f"Regulator case {key} failed acceptance in {path}: {error}") from error
            cases[key] = {field: values[field] for field in KEYS}
    if cases.keys() != expected:
        raise ValueError(f"Missing regulator cases in {path}: {sorted(expected - cases.keys())}")
    return cases


def describe_peak(sweep):
    case = max(sorted(sweep), key=lambda key: sweep[key]["peak_current"])
    peak = sweep[case]["peak_current"]
    return {"case": dict(zip(CASE_FIELDS, case)), "peak_current_A": peak,
            "margin_to_model_limit_A": PEAK_CURRENT_LIMIT_A - peak}


def same_file(first, second):
    return (first.resolve() == second.resolve() or
            (first.exists() and second.exists() and first.samefile(second)))


def check_paths(coarse_path, fine_path, output_path=None):
    if same_file(coarse_path, fine_path):
        raise ValueError("Coarse and fine sweeps must be separate files.")
    if output_path is not None and any(same_file(path, output_path) for path in (coarse_path, fine_path)):
        raise ValueError("Output path must not overwrite either sweep.")


def compare_sweeps(coarse_path, fine_path):
    check_paths(coarse_path, fine_path)
    coarse, fine = read_sweep(coarse_path), read_sweep(fine_path)
    differences = {}
    for metric in KEYS:
        case = max(sorted(coarse), key=lambda key: abs(fine[key][metric] - coarse[key][metric]))
        coarse_value, fine_value = coarse[case][metric], fine[case][metric]
        differences[metric] = {"case": dict(zip(CASE_FIELDS, case)), "coarse": coarse_value,
                               "fine": fine_value, "absolute_difference": abs(fine_value - coarse_value)}
    return {"matched_cases": len(coarse), "coarse_max_step_ns": 100, "fine_max_step_ns": 50,
            "model_peak_current_limit_A": PEAK_CURRENT_LIMIT_A,
            "coarse_peak": describe_peak(coarse), "fine_peak": describe_peak(fine),
            "largest_case_specific_differences": differences}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coarse", type=Path, default=ROOT / "results/regulated.csv")
    parser.add_argument("--fine", type=Path, default=ROOT / "results/regulated_50ns.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "results/timestep_sensitivity.json")
    args = parser.parse_args()
    check_paths(args.coarse, args.fine, args.output)
    result = compare_sweeps(args.coarse, args.fine)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n",
                           encoding="utf-8", newline="\n")
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
