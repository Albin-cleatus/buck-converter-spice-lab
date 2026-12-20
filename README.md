# Switch-level buck converter design study

[![Buck model verification](https://github.com/Albin-cleatus/trial-2/actions/workflows/ci.yml/badge.svg)](https://github.com/Albin-cleatus/trial-2/actions/workflows/ci.yml)

A reproducible design and verification study of an asynchronous 100 kHz buck converter targeting 5 V from a 10–14 V DC input across 3.3–10 Ω resistive loads. A switch-level ngspice model checks the chosen inductance, capacitance and continuous-conduction operating region against first-order calculations. A behavioral feedback controller then addresses the open-loop design's startup overvoltage and DC load regulation.

## Circuit and sizing

```text
 VIN ── SMAIN ── SW ── L (47 µH) ── DCR ── OUT ── load ── GND
                 │                           │
            diode cathode                   ESR
                 │                           │
                GND                        100 µF
                                             │
                                            GND
```

The diode anode is connected to ground and cathode to SW. The model includes 40 mΩ switch resistance, 70 mΩ inductor winding resistance, 30 mΩ capacitor ESR and a generic diode model with series resistance. Pulse drive is 100 kHz with 10 ns edges. The feed-forward duty command accounts for an assumed 0.5 V diode drop using

```text
D ≈ (Vout + Vf) / (Vin + Vf)
ΔIL ≈ (Vin − Vout) × D / (L × fs)
ΔVout ≈ ΔIL / (8 × fs × C) + ΔIL × ESR
```

At 12 V the commanded duty is 0.44, and first-order inductor ripple is approximately 0.66 A peak-to-peak. The light-load corner is still intended to be in CCM. The simulation measures actual inductor current and ripple rather than assuming this.

## Requirements and verification

| Metric | Acceptance criterion |
| --- | --- |
| Mean output, after 5 ms | 4.65–5.25 V |
| Output ripple | ≤80 mV peak-to-peak |
| Inductor current | Positive minimum, ≤2.2 A peak |
| Inductor ripple vs first-order sizing | Within ±15% |
| Output ripple vs conservative sizing | ≤115% of calculated upper estimate |
| Model input/output power | 75–100% conversion efficiency |

All nine input/load combinations and eight selected high-line L/C/ESR stress cases are simulated for 6 ms and measured over the final 1 ms (100 periods). The stresses correlate L and C at ±20% with ESR at 15 and 60 mΩ, at both load extremes. The driver fails if a measurement is missing, nonfinite or out of bounds.

## Feedback design

The baseline circuit starts without soft-start and overshoots to approximately 8 V. Its fixed duty also allows the mean output to drop by around 150 mV when the load changes from 10 to 3.3 Ω. The behavioral variant ramps its reference from 0 to 5 V in 4 ms and uses a voltage PI controller:

```text
e = Vref − Vout
d_raw = d_feedforward + 0.01 e + xi
d = clamp(d_raw, 0, 0.85)
dxi/dt = 20 e + 1000 (d − d_raw)
```

The feed-forward duty tracks the commanded reference and measured ideal line voltage. Kp has units of duty/V and Ki of duty/(V·s). Back-calculation limits integrator windup when the commanded duty saturates. A 100 kHz ramp converts the bounded duty to a switch command. The low-gain PI targets DC error and the reference ramp controls startup. This is a behavioral voltage-mode controller with no physical compensation network or sampled digital delay.

The regulated model is swept at 10, 12 and 14 V with a 30 ms load step, and checks mean output within ±1% before and after the step, maximum startup voltage ≤5.25 V, a 4.25–5.75 V load-step envelope, and a 0–85% duty range.

```sh
sudo apt-get install ngspice
python3 verify.py
python3 step.py
python3 regulate.py
```

See the [simulated corner sweep](results/corners.csv), [open-loop transient](results/load_step.json), [regulated sweep](results/regulated.csv) and [verification record](results/verification.md). GitHub Actions reruns all three checks and uploads the resulting files.

## Design scope

The switch model omits cycle-by-cycle current limit, switching losses from gate drive and MOSFET charge, layout parasitics and temperature dependence. The tolerance stress cases are selected engineering corners. Simulated power efficiency is a model output. A hardware implementation would require a loop stability analysis including delay and component spread, current and voltage protections, part-selection and thermal calculations, PCB layout review, and measured startup, transient and fault tests.

Released under the [MIT License](LICENSE).
