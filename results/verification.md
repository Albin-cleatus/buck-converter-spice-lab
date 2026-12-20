# Simulation verification

Executed with ngspice 42 on Ubuntu 24.04. Generated records in this directory are from the included scripts.

| Check | Observed result |
| --- | --- |
| 17 open-loop nominal/component stress corners | All pass |
| Mean output | 4.839–4.994 V |
| Worst simulated ripple | 54.06 mV peak-to-peak |
| Maximum simulated inductor current | 1.922 A |
| Simplified model efficiency | 91.0–94.9% |
| Open-loop startup peak (12 V input) | 8.012 V |
| Regulated line/component cases | 27/27 pass at each of 100 ns and 50 ns maximum time step |
| 100 ns regulated startup peak | 5.1711 V |
| 100 ns regulated load/unload envelope | 4.6901–5.3195 V |
| 100 ns peak inductor current | 2.1650 A |
| 50 ns regulated startup peak | 5.1638 V |
| 50 ns regulated load/unload envelope | 4.6950–5.3139 V |
| 50 ns peak inductor current | 2.1822 A |
| 50 ns pre/load/unloaded steady-state mean | 4.9801–5.0085 V |

The open-loop startup peak demonstrates a design gap. A first feedback design also exceeded the 2.2 A inductor peak criterion during independent load/unload testing. The revised soft-start PI, inductance and capacitance satisfy all 54 simulated line/component/timestep cases. The independent 50 ns rerun uses the same netlist and full-interval criteria with a halved maximum integration step. The maximum case-by-case peak-current difference between 100 and 50 ns was 0.114 A, and the maximum differences in load/unload voltage extrema were 38.2 mV or less. This demonstrates sensitivity to numerical integration. The limited 17.8 mA worst-case modeled current margin requires further refinement before sizing actual hardware or claiming a current rating.

Reproduce:

```sh
python3 verify.py
python3 step.py
python3 regulate.py
python3 regulate.py --max-step-ns 50
```

The input source, generic switch and diode, and lumped passives are modeled. No hardware measurements are represented.
