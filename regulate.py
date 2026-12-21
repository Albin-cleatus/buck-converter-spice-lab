"""Verify the behavioral soft-start and PI regulator under line/load stress."""

import argparse
import csv
import itertools
from pathlib import Path
from simulator import run_measurements

ROOT = Path(__file__).resolve().parent
INDUCTANCE = 68e-6
CAPACITANCE = 820e-6
ESR = 0.06
PEAK_CURRENT_LIMIT_A = 2.2
KEYS = (
    "startup_max", "pre_avg", "step_min", "step_max", "post_avg", "unload_min",
    "unload_max", "unloaded_avg", "peak_current", "duty_min", "duty_max"
)


def simulate(vin: float, inductance: float = INDUCTANCE,
             capacitance: float = CAPACITANCE, esr: float = ESR,
             max_step_ns: int = 100) -> dict[str, float]:
    circuit = (ROOT / "circuit/regulated.cir.in").read_text().format(
        vin=vin, inductance=inductance, capacitance=capacitance, esr=esr, max_step_ns=max_step_ns
    )
    case = f"regulated Vin={vin}, L={inductance}, C={capacitance}, ESR={esr}, dt≤{max_step_ns}ns"
    values = {"vin_V": vin, "L_H": inductance, "C_F": capacitance, "ESR_ohm": esr,
              **run_measurements(circuit, KEYS, case, timeout=180)}
    validate_regulated_measurements(values)
    return values


def validate_regulated_measurements(values):
    """Enforce the same acceptance criteria on simulated and persisted measurements."""
    if not all(4.95 <= values[key] <= 5.05 for key in ("pre_avg", "post_avg", "unloaded_avg")):
        raise AssertionError(f"DC regulation failed: {values}")
    if not values["pre_avg"] <= values["startup_max"] <= 5.25:
        raise AssertionError(f"Soft-start excursion failed: {values}")
    for event, average in (("step", "post_avg"), ("unload", "unloaded_avg")):
        if not 4.65 <= values[f"{event}_min"] <= values[average] <= values[f"{event}_max"] <= 5.35:
            raise AssertionError(f"{event} excursion failed: {values}")
    if not 0 < values["peak_current"] <= PEAK_CURRENT_LIMIT_A:
        raise AssertionError(f"Inductor peak current failed: {values}")
    if not 0 <= values["duty_min"] <= values["duty_max"] <= 0.850001:
        raise AssertionError(f"Duty clamp failed: {values}")


def regulated_cases():
    """Return nominal cases followed by every line/L/C/ESR tolerance corner."""
    for vin in (10, 12, 14):
        yield vin, INDUCTANCE, CAPACITANCE, ESR
    for vin, l_scale, c_scale, esr in itertools.product(
            (10, 12, 14), (0.8, 1.2), (0.8, 1.2), (0.03, 0.09)):
        yield vin, INDUCTANCE * l_scale, CAPACITANCE * c_scale, esr


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-step-ns", type=int, choices=(50, 100), default=100,
                        help="Maximum ngspice transient time step, in ns")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = args.output or ROOT / ("results/regulated.csv" if args.max_step_ns == 100 else
                                    "results/regulated_50ns.csv")
    rows = [simulate(*case, max_step_ns=args.max_step_ns) for case in regulated_cases()]
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows({key: f"{value:.9g}" for key, value in row.items()} for row in rows)
    print(f"PASS: behavioral regulator at {len(rows)} line/component corners (max step {args.max_step_ns} ns)")
    print(f"Startup peak: {max(r['startup_max'] for r in rows):.4f} V")
    print(f"Load/unload envelope: {min(min(r['step_min'], r['unload_min']) for r in rows):.4f} to "
          f"{max(max(r['step_max'], r['unload_max']) for r in rows):.4f} V")
    print(f"Peak inductor current: {max(r['peak_current'] for r in rows):.4f} A")


if __name__ == "__main__":
    main()
