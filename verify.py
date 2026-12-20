"""Run a voltage/load sweep in ngspice and enforce model requirements."""

import argparse
import csv
import itertools
import math
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
VIN_VALUES = (10.0, 12.0, 14.0)
LOAD_VALUES = (3.3, 5.0, 10.0)
TARGET = 5.0
FREQUENCY = 100_000
INDUCTANCE = 47e-6
CAPACITANCE = 100e-6
ESR = 0.03
DIODE_ESTIMATE = 0.5
KEYS = ("vavg", "vmin", "vmax", "imin", "imax", "pin", "pout")


def simulate(vin: float, load: float, inductance: float = INDUCTANCE,
             capacitance: float = CAPACITANCE, esr: float = ESR) -> dict[str, float]:
    duty = (TARGET + DIODE_ESTIMATE) / (vin + DIODE_ESTIMATE)
    # Pulse width excludes the 10 ns half-rise + half-fall contribution.
    on_time = duty / FREQUENCY - 10e-9
    template = (ROOT / "circuit/buck.cir.in").read_text()
    circuit = template.format(
        vin=vin, load=load, on_time=f"{on_time:.12g}",
        inductance=inductance, capacitance=capacitance, esr=esr,
    )
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "buck.cir"
        path.write_text(circuit)
        completed = subprocess.run(
            ["ngspice", "-b", str(path)], capture_output=True, text=True,
            check=True, timeout=60,
        )
    measured = {}
    for key in KEYS:
        match = re.search(rf"^\s*{key}\s*=\s*([-+0-9.eE]+)", completed.stdout, re.M)
        if match is None:
            raise RuntimeError(f"Missing {key} for Vin={vin}, R={load}:\n{completed.stdout}\n{completed.stderr}")
        value = float(match[1])
        if not math.isfinite(value):
            raise RuntimeError(f"Nonfinite {key} for Vin={vin}, R={load}")
        measured[key] = value
    ripple = measured["vmax"] - measured["vmin"]
    current_ripple = measured["imax"] - measured["imin"]
    expected_current_ripple = (vin - TARGET) * duty / (inductance * FREQUENCY)
    ripple_bound = current_ripple / (8 * FREQUENCY * capacitance) + current_ripple * esr
    if measured["pin"] <= 0:
        raise AssertionError("Input power must be positive")
    efficiency = measured["pout"] / measured["pin"]
    if not 4.65 <= measured["vavg"] <= 5.25:
        raise AssertionError(f"Output voltage outside model requirement: {measured}")
    if not 0 <= ripple <= 0.08:
        raise AssertionError(f"Capacitor-terminal ripple exceeds 80 mV: {measured}")
    if ripple > 1.15 * ripple_bound:
        raise AssertionError(f"Output ripple exceeds conservative first-order estimate: {measured}")
    if not 0 < measured["imin"] < measured["imax"] <= 2.2:
        raise AssertionError(f"Inductor outside CCM/current requirement: {measured}")
    if not 0.85 <= current_ripple / expected_current_ripple <= 1.15:
        raise AssertionError(f"Inductor ripple disagrees with first-order sizing: {measured}")
    if not 0.75 <= efficiency <= 1.0:
        raise AssertionError(f"Model power accounting outside bounds: {measured}")
    return {
        "vin_V": vin, "load_ohm": load, "duty": duty,
        "L_H": inductance, "C_F": capacitance, "ESR_ohm": esr,
        "vout_avg_V": measured["vavg"], "vout_ripple_V": ripple,
        "ripple_estimate_V": ripple_bound,
        "inductor_min_A": measured["imin"], "inductor_max_A": measured["imax"],
        "inductor_ripple_A": current_ripple, "sizing_ripple_A": expected_current_ripple,
        "input_W": measured["pin"], "output_W": measured["pout"],
        "model_efficiency": efficiency,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "results/corners.csv")
    args = parser.parse_args()
    rows = [simulate(vin, load) for vin, load in itertools.product(VIN_VALUES, LOAD_VALUES)]
    # Stress the high-line corners with correlated low/high component values.
    # These are selected engineering corners, not an exhaustive Monte Carlo.
    for load, scale, esr in itertools.product((3.3, 10.0), (0.8, 1.2), (0.015, 0.06)):
        rows.append(simulate(14.0, load, INDUCTANCE * scale, CAPACITANCE * scale, esr))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows({name: f"{value:.7g}" for name, value in row.items()} for row in rows)
    print(f"PASS: {len(rows)} voltage/load/component corners (9 nominal, 8 tolerance stress)")
    print(f"Vout mean: {min(r['vout_avg_V'] for r in rows):.3f} to {max(r['vout_avg_V'] for r in rows):.3f} V")
    print(f"Maximum Vout ripple: {max(r['vout_ripple_V'] for r in rows)*1000:.2f} mV")
    print(f"Maximum inductor current: {max(r['inductor_max_A'] for r in rows):.3f} A")
    print(f"Model efficiency: {min(r['model_efficiency'] for r in rows)*100:.1f} to {max(r['model_efficiency'] for r in rows)*100:.1f}%")


if __name__ == "__main__":
    main()
