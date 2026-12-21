# Switch-level buck converter design study

[![Buck model verification](https://github.com/Albin-cleatus/buck-converter-spice-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/Albin-cleatus/buck-converter-spice-lab/actions/workflows/ci.yml)

A reproducible design and verification study of an asynchronous 100 kHz buck converter targeting 5 V from a 10–14 V DC input across 3.3–10 Ω resistive loads. A switch-level ngspice model checks the chosen inductance, capacitance and continuous-conduction operating region against first-order calculations. A behavioral feedback controller then addresses the open-loop design's startup overvoltage and DC load regulation.

![Regulated load envelopes and current peaks across voltage and component stresses](results/verification.png)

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

The baseline circuit starts without soft-start and overshoots to approximately 8 V. Its fixed duty also allows the mean output to drop by around 150 mV when the load changes from 10 to 3.3 Ω. An early feedback design reduced startup overshoot, but independent load/unload testing found peak inductor current above 2.2 A. The revised regulated design increases L to 68 µH and C to 820 µF with nominal ESR 60 mΩ, increases the proportional gain to 0.025 duty/V, and ramps its reference from 0 to 5 V over 6 ms.

```text
e = Vref − Vout
d_raw = d_feedforward + 0.025 e + xi
d = clamp(d_raw, 0, 0.85)
dxi/dt = 20 e + 1000 (d − d_raw)
```

The feed-forward duty tracks the commanded reference and measured ideal line voltage. Kp has units of duty/V and Ki of duty/(V·s). Back-calculation limits integrator windup when the commanded duty saturates. A 100 kHz ramp converts the bounded duty to a switch command. The low-gain PI targets DC error and the reference ramp controls startup. This is a behavioral voltage-mode controller with no physical compensation network or sampled digital delay.

The regulated model is swept at 10, 12 and 14 V with the 10 Ω load changed to 3.3 Ω at 30 ms and removed at 45 ms. It checks mean output within ±1% before, during and after the load step, maximum startup voltage ≤5.25 V, a 4.65–5.35 V envelope over the entire loaded and unloaded intervals, a duty range from 0% to 85%, and maximum inductor current ≤2.2 A over the complete 75 ms run. All 24 combinations of the three line voltages, ±20% L, ±20% C and 30 or 90 mΩ ESR are tested in addition to three nominal-component cases. Both 100 ns and 50 ns maximum transient steps are run (54 simulations). The finer sweep's worst peak is 2.182 A, with only 17.8 mA remaining to the model's current gate. Across the two timesteps the largest case-specific current difference was 0.114 A, so the transient results have measurable numerical sensitivity.

The 2.2 A limit is an acceptance criterion for the simulated scenarios. The circuit does not implement cycle-by-cycle current protection or an actual part rating.

```sh
sudo apt-get install ngspice
python3 verify.py
python3 step.py
python3 regulate.py
python3 regulate.py --max-step-ns 50
python3 compare_timesteps.py
python3 -m unittest discover -s tests -v
```

See the [simulated corner sweep](results/corners.csv), [open-loop transient](results/load_step.json), [100 ns regulated sweep](results/regulated.csv), [50 ns regulated sweep](results/regulated_50ns.csv), [timestep comparison](results/timestep_sensitivity.json) and [verification record](results/verification.md). The timestep comparison matches all 27 cases by their line voltage, L, C and ESR rather than CSV row order and identifies the largest absolute change for each measured quantity. GitHub Actions reruns the four simulation checks, generates the sensitivity report and uploads all resulting files. Passing the existing transient gates at both timesteps establishes the stated acceptance envelope; the differences in the report quantify the remaining model numerical sensitivity.

Optional plot regeneration requires matplotlib 3.8 or later:

```sh
python -m pip install "matplotlib>=3.8,<4"
python plot.py
```

## Design scope

The switch model omits cycle-by-cycle current limit, switching losses from gate drive and MOSFET charge, layout parasitics and temperature dependence. The component sweeps use stated illustrative ranges for this model. Simulated power efficiency is a model output. A hardware implementation would require a loop stability analysis including delay and component spread, current and voltage protections, rated component selection and thermal calculations, PCB layout review, and measured startup, transient and fault tests.

Released under the [MIT License](LICENSE).
