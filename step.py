"""Measure startup and a 10-to-3.3 ohm load step at fixed duty."""

import argparse
import json
from pathlib import Path
from simulator import run_measurements

ROOT = Path(__file__).resolve().parent
KEYS = ("startup_max", "pre_avg", "step_min", "step_max", "post_avg")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "results/load_step.json")
    args = parser.parse_args()
    values = run_measurements((ROOT / "circuit/load_step.cir").read_text(), KEYS, "open-loop load step")
    # Diagnostic transient envelope for this open-loop model. Deliberately
    # keep startup overvoltage visible rather than claiming regulated startup.
    if not 4.65 <= values["pre_avg"] <= 5.25 or not 4.65 <= values["post_avg"] <= 5.25:
        raise AssertionError(f"Pre/post-step steady-state voltage failed: {values}")
    if not 3.5 <= values["step_min"] <= values["step_max"] <= 6.5:
        raise AssertionError(f"Load-step excursion outside study envelope: {values}")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(values, indent=2) + "\n")
    print(json.dumps(values, indent=2))
    print("PASS: pre/post-load steady state and load-step study envelope")


if __name__ == "__main__":
    main()
