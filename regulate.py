"""Verify the behavioral soft-start and PI regulator under line/load stress."""

import argparse
import csv
from pathlib import Path
import math
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
KEYS = ("startup_max", "pre_avg", "step_min", "step_max", "post_avg", "duty_min", "duty_max")


def simulate(vin: float) -> dict[str, float]:
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "regulated.cir"
        path.write_text((ROOT / "circuit/regulated.cir.in").read_text().format(vin=vin))
        result = subprocess.run(
            ["ngspice", "-b", str(path)], capture_output=True, text=True,
            check=True, timeout=180,
        )
    values = {"vin_V": vin}
    for key in KEYS:
        match = re.search(rf"^\s*{key}\s*=\s*([-+0-9.eE]+)", result.stdout, re.M)
        if not match or not math.isfinite(float(match[1])):
            raise RuntimeError(f"Measurement failed: {key}\n{result.stdout}\n{result.stderr}")
        values[key] = float(match[1])
    if not 4.95 <= values["pre_avg"] <= 5.05 or not 4.95 <= values["post_avg"] <= 5.05:
        raise AssertionError(f"DC regulation failed: {values}")
    if not values["startup_max"] <= 5.25:
        raise AssertionError(f"Soft-start excursion failed: {values}")
    if not 4.25 <= values["step_min"] <= values["step_max"] <= 5.75:
        raise AssertionError(f"Load-step excursion failed: {values}")
    if not 0 <= values["duty_min"] <= values["duty_max"] <= 0.850001:
        raise AssertionError(f"Duty clamp failed: {values}")
    return values


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "results/regulated.csv")
    args = parser.parse_args()
    rows = [simulate(vin) for vin in (10, 12, 14)]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print(row)
    print("PASS: behavioral regulator at 3 input voltages")


if __name__ == "__main__":
    main()
