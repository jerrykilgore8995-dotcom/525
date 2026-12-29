# 2520 checkpoint 3 — BC414C differential pair

## Source provenance

- ITT, 1972 Transistors, printed pp. 64–65: [vintage BC413/BC414 data](https://bitsavers.trailing-edge.com/components/itt/_dataBooks/1972_ITT_Transistors.pdf). C-grade DC/AC gain, voltage, capacitance, transition-frequency and noise specifications. Both ITT mirrors exposed the tables, but the graph screenshot retrieval failed. No digitized graph points are asserted.
- [KiCad SPICE library BJT.lib](https://github.com/kicad-spice-library/KiCad-Spice-Library/blob/master/Models/Transistor/BJT/BJT.lib): Philips-labelled BC550C parameter set. Model is a third-party archive of a manufacturer-labelled card, not verified direct manufacturer distribution. Removed LTspice NK and package metadata; retained other parameters as the source starting point, subject to GP simulator interpretation. RB=10 ohm is explicitly assumed instead of silently defaulting to zero. Initial RE=0.05 ohm, then fitted.
- [CAPI original-revision evidence](https://capi-gear.com/catalog/product_info.php?products_id=638): BC414C used in original unpotted sample research. The original ten-transistor variant and our current nine-transistor resistive-tail circuit are distinct. This checkpoint tests **the input device substitution**, not authenticates the whole revision.

## Reproduce

Requires Python, numpy, scipy and ngspice or libngspice shared library.
Run from this directory's parent:
```
python fit_bc414c.py
python independent_bc414c.py
python audit_bc414c_circuit.py
python checkpoint3_gate.py
```

The fit uses actual DC and AC SPICE solutions, no THD matching target. First
fit pass is retained separately to show the effect of strengthening the fit
to the AC gain and saturation-base voltage. The final pass reports the fit
parameter vector, predictions, targets and weighting. Ccb and transition
frequency are calibrated with independent AC fixture runs. Output files
retain the individual K2 through K20 levels and input/output noise metrics.
`build_model.render(..., input_pair="bc414c-itt-fit")` opts into the candidate;
default rendering remains unchanged.

## Results (25°C), typical table values

| Parameter | ITT target | BC550C proxy | Fitted |
|---|---:|---:|---:|
| DC beta at 10uA | 270 | 377.97 | 267.33 |
| DC beta at 2mA | 500 | 544.13 | 517.90 |
| Vbe at 10uA | 0.52 | 0.54494 | 0.50107 |
| Vbe at 100uA (hold out) | 0.55 | 0.60417 | 0.56036 |
| Vbe at 2mA | 0.62 | 0.68161 | 0.63927 |
| Vcesat at 10mA | 0.075 | 0.08060 | 0.07491 |
| Vcesat at 100mA | 0.25 | 0.19802 | 0.25008 |
| Vbesat at 100mA | 0.9 | 0.85881 | 0.89869 |
| AC hfe at 2mA | 600 | 549.13 | 581.71 |
| AC hie (ohm, hold out) | 8700 | 7175.62 | 8053.8 |
| AC hoe (uS) | 60 | 70.93 | 60.06 |
| AC hre (hold out) | 0.0003 | 0.0001199 | 0.0001690 |
| Ccb at VCB 10V (pF) | 2.5 | 2.109 | 2.5 |
| f times AC current-gain magnitude at 100MHz (MHz) | 250 | 294.30 | 250 |

The model meets typical stated input-gain ranges and output-admittance limit.
The DC typical Vbe points cannot all be simultaneously exact with the
nominal GP ideality factor. The AC reverse voltage transfer is about 44%
below typical; this is an explicit remaining discrepancy. BF (intrinsic
ideal gain, not measured terminal hFE) reached its fit bound of 1500:
this demonstrates parameter correlation/nonidentifiability, particularly
with ISE, NE and IKF, and is **not** evidence of that intrinsic value in
a real part. Additional measured current/bias/CV curves are required to
identify these parameters. The raw BC550C model is retained for comparison.

The SPICE noise fixture includes 2k source thermal noise, BJT shot noise and
assumed RB thermal noise. Predicted NF is 0.252 dB (specified limit 2.5 dB);
10–50Hz input noise is 0.03736uV total, 0.00888uV intrinsic when subtracting
source noise in power. The latter is not a measured device value. KF=0
means unknown flicker, not zero hardware flicker. KF and RB sensitivity
runs are included; neither is fitted to a typical measurement. Independent
leakage runs at 25/150°C satisfy ITT maxima, but are far below their limits
and do not establish true leakage. Avalanche and actual package thermal
impedance/coupling remain unverified. Temperature sweeps are model predictions.
At 25°C, the modeled ~48uA per-input actual operating region has beta ~330
and Vbe ~541mV; this is interpolation, not a measured curve. Do not apply
a 400-beta screen at this bias unless the original matching current is known.

## Complete unchanged nine-transistor circuit

84 simulations completed: 28 AC/noise/operating points (0, 25, 50°C, ±15
and ±16V, 75/600/10k loads, gain 1/2), 36 tones (100Hz to 20kHz,
+4/+17/+20dBu, including half-step cross-checks), 20 step tests.
All 20 step checks settle; independent Gear and trapezoidal solves
agree about unity-gain overshoot of roughly 35.4% into 600ohm||1nF at
±15V for fitted pair (old model 27%). This is a real sensitivity in this
reference circuit, not a claim of hardware overshoot. Capacitive load
values are diagnostic and not a manufacturer qualification specification.
No feedback/compensation changes were made.

At ±15V, gain 2, 600ohm, +17dBu output:

| Frequency | Original input pair THD (%) | Fitted input pair THD (%) |
|---|---:|---:|
| 100Hz | 0.0002526 | 0.0002371 |
| 1kHz | 0.0006204 | 0.0006224 |
| 10kHz | 0.0056354 | 0.0057268 |
| 20kHz | 0.0109557 | 0.0111386 |

At 1kHz K2=-104.16dBc, K3=-125.02dBc. The 1kHz THD changes less than 0.001%
relative between 300ns and 150ns maximum integration steps. The matched
pair carries about 96.41uA total tail current. A diagnostic 1% total beta
and 0.2mV Vbe mismatch changes output offset from -5.18 to -4.78mV and barely
changes THD; it is not a claim about original matching. Native input-referred
20Hz–20kHz noise at 150ohm source is 0.639uVrms (does not include resistor
excess noise or uncharacterized flicker). Phase at 20kHz is -0.0695 deg.

## Decision

A much better documented BC414C input-pair candidate than the raw BC550C.
Promote only as opt-in research candidate, retain topology and prior
reference. Cannot report percentage hardware equivalence: fitted table
agreement is not a hardware waveform or distortion validation. Remaining
gates include revision-specific trace of the amplifier (including C5 and
Q9), actual vintage part measurements, temperature and thermal tracking,
full dynamic/noise data, and an actual loaded 2520 measurement. No 550A
DSP or plug-in release is implied.
