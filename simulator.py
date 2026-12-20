"""Execute isolated ngspice netlists and extract finite transient measurements."""

import math
from pathlib import Path
import re
import subprocess
import tempfile


def extract_measurements(log: str, keys: tuple[str, ...]) -> dict[str, float]:
    values = {}
    for key in keys:
        match = re.search(rf"^\s*{re.escape(key)}\s*=\s*([^\s]+)", log, re.M)
        if match is None:
            raise ValueError(f"Missing ngspice measurement {key}")
        try:
            value = float(match[1])
        except ValueError as error:
            raise ValueError(f"Invalid ngspice measurement {key}: {match[1]}") from error
        if not math.isfinite(value):
            raise ValueError(f"Nonfinite ngspice measurement {key}: {value}")
        values[key] = value
    return values


def run_measurements(
    netlist: str, keys: tuple[str, ...], case: str, timeout: int = 60
) -> dict[str, float]:
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "study.cir"
        path.write_text(netlist)
        result = subprocess.run(
            ["ngspice", "-b", str(path)], capture_output=True, text=True, timeout=timeout
        )
    log = result.stdout + "\n" + result.stderr
    if result.returncode:
        raise RuntimeError(f"ngspice failed for {case} (exit {result.returncode}):\n{log}")
    try:
        return extract_measurements(log, keys)
    except ValueError as error:
        raise RuntimeError(f"ngspice measurement failed for {case}: {error}\n{log}") from error
