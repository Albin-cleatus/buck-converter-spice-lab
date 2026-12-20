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
| 3 regulated input-voltage cases | All pass |
| Regulated startup peak across lines | 5.140 V maximum |
| Regulated pre/post-step mean | 4.9946–5.0000 V |
| Regulated load-step minimum/maximum | 4.4184–5.1546 V |

The open-loop startup peak demonstrates a design gap. The soft-start PI model reduces that peak and meets its stated DC regulation and transient-envelope requirements in the three simulated cases. The wide load-step envelope remains an engineering limit if a tighter rail specification is needed.

Reproduce:

```sh
python3 verify.py
python3 step.py
python3 regulate.py
```

The input source, generic switch and diode, and lumped passives are modeled. No hardware measurements are represented.
