"""Plot the checked-in switching-model measurements and acceptance limits."""

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent


def read_rows(path):
    with path.open(newline="") as stream:
        return [{key: float(value) for key, value in row.items()} for row in csv.DictReader(stream)]


def main():
    regulated = read_rows(ROOT / "results/regulated_50ns.csv")
    open_loop = read_rows(ROOT / "results/corners.csv")
    fig, axes = plt.subplots(2, 1, figsize=(12, 7), layout="constrained")
    colors = {10: "#13678a", 12: "#a06416", 14: "#674ea7"}
    for index, row in enumerate(regulated):
        color = colors[row["vin_V"]]
        lower = min(row["step_min"], row["unload_min"])
        upper = max(row["step_max"], row["unload_max"])
        axes[0].vlines(index, lower, upper, color=color, linewidth=2)
        axes[0].plot(index, row["startup_max"], marker="o", color=color, markersize=4)
        axes[1].plot(index, row["peak_current"], marker="o", color=color, markersize=5)
    axes[0].axhspan(4.65, 5.35, color="#ddeee9", alpha=0.65, zorder=0, label="Load/unload envelope")
    axes[0].axhline(5.25, color="#b04139", linestyle="--", label="Startup maximum 5.25 V")
    axes[0].axhline(5.0, color="#555555", linestyle=":", label="5 V target")
    axes[0].set_ylabel("Output voltage (V)")
    axes[0].set_title("50 ns model: load/unload envelopes (lines), startup peaks (dots)")
    axes[0].legend(loc="center left", bbox_to_anchor=(1.005, 0.5), frameon=False)
    axes[1].axhline(2.2, color="#b04139", linestyle="--", label="2.2 A design peak")
    open_peak = max(row["inductor_max_A"] for row in open_loop)
    axes[1].axhline(open_peak, color="#555555", linestyle=":", label=f"Open-loop stress max {open_peak:.2f} A")
    axes[1].set_title("Regulated peak inductor current, including startup and both load steps")
    axes[1].set_ylabel("Inductor current (A)")
    axes[1].set_xlabel("Simulation case (first 3 nominal, remaining tolerance corners)")
    axes[1].legend(loc="center left", bbox_to_anchor=(1.005, 0.5), frameon=False)
    for axis in axes:
        axis.grid(alpha=0.22)
        axis.set_xlim(-1, len(regulated))
    handles = []
    for vin, color in colors.items():
        handle, = axes[1].plot([], [], marker="o", color=color, linestyle="none", label=f"{vin} V input")
        handles.append(handle)
    fig.legend(handles=handles, loc="outside upper center", ncols=3, frameon=False)
    fig.savefig(ROOT / "results/verification.png", dpi=150)


if __name__ == "__main__":
    main()
