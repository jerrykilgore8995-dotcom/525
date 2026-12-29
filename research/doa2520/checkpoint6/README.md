# Checkpoint 6 — electrical loading, SL0, and compensation discrepancy

**Research checkpoint; not hardware-qualified.** Preserve prior default and all
semiconductors. No DSP changes, harmonic injection in the production circuit,
or target-spectrum coefficient fitting.

## SL0 capacitor evidence

Vishay BCcomponents D-series, document 28549, revision 2026-01-08,
https://www.vishay.com/docs/28549/dseries.pdf, pp. 1 and 3: 39pF
D390#20SL0L6###R and 47pF D470#20SL0L6###R (500V rated, 5mm max diameter).
Class 1 DF max 0.1% at 1MHz/1V for >=30pF; below 30pF formula
DF[%]=100/(400+20*C[pF]). Insulation resistance at rated voltage >=10GΩ.
The current SL0 ordering table does not list 10pF or 4pF; applying the class-1
formula there is a family-limit diagnostic, not a confirmed SL0 part.
The 4pF point also falls below the 6.8pF minimum of this document.

New opt-in profiles `cf-y5p-r700-sl0-limit` and
`cf-y5p-r1400-sl0-limit` apply the manufacturer loss limit to **every**
hypothesized SL capacitor C2–C5. Original class-1 frequency-dependent
relaxation/electrode loss shape is a proxy; voltage coefficients are not
invented. Scale positive branch weights and electrode resistance to the
published 1MHz DF before parallel insulation conductance; simultaneous
worst-case 10G leakage raises total DF very slightly (e.g. 0.100034% for
47pF). Independent SPICE component fixtures verify nominal capacitance and DF.
Vishay Draloric doc 22019, p.56 states no class-1 DC voltage dependence:
https://www.vishay.com/docs/22019/cergenin.pdf. This is not proof actual SL0
has zero harmonic distortion; no independent, part-specific voltage and
bias-dependent harmonic measurement located. No arbitrary SL K2/K3 added.
The previous material curves for C1 Y5P are unchanged.

## Native full circuit comparisons

Reference: Owel, April 28 2011 post #12,
https://groupdiy.com/threads/not-yet-another-1731-discrete-op-amp.43966/
real 2520 at +17dBm, ±18V, 1kHz, 30kHz BW: 0.0032% loaded 600Ω,
0.0017% unloaded THD+N. His figures are relative to his test setup, not
absolute certified calibration. Earlier post describes unity gain for his
DOA-17 fixture; actual gain, source impedance, hardware 2520 revision and
analyzer noise floor for post #12 not specified explicitly.

Our tests use +17dBu into known load (approximately +17dBm at 600Ω),
1kHz, ±18V, gain 2 noninverting unless stated, 150Ω source and 1kΩ/1kΩ
feedback. Signal measured at the native output. THD K2–K30 and native SPICE
20Hz–30kHz noise combined in quadrature (not including separately computed
carbon excess noise, analyzer electronics, or unknown BJT flicker noise).
The time domain captures BJT current, base currents, Early effect, gain
rolloff, junction capacitances and saturation in the actual loaded network.

| Profile | 600Ω THD+N % | Open (1GΩ) THD+N % |
|---|---:|---:|
| 10p R700+SL0 | 0.00045585 | 0.00047476 |
| 10p BC414C candidate R700+SL0 | 0.00045633 | 0.00047350 |
| q9 R700+SL0 | 0.00326467 | 0.00325152 |
| q9 BC414C candidate R700+SL0 | 0.00322985 | 0.00321670 |
| actual hardware | 0.0032 | 0.0017 |

A previously present topology candidate q9 uses the vintage drawing's
47pF C5 connected from Q2 collector to lower driver/collector node, instead
of the DIY 10pF input connection; Q9 itself is still an engineering
interpretation of the redraw, not a traced original. Source:
https://audioschematics.dk/wp-content/uploads/media/schematics/outboard/API_2520_schematic.pdf
Drawing notes other historical variants with a discrete tail current source,
different resistors and diode types. Do not treat these as interchangeable
with this candidate. The contemporary 1971/72 API catalog explicitly calls
one encapsulated model nine-transistor, while CAPI's manufacturer site
documents the separate ten-BJT early 1970s revision, so both exist:
https://steampoweredradio.com/pdf/api/manuals/api%201972%20schematics.pdf
and https://capi-gear.com/catalog/product_info.php?products_id=629.

At loaded +17dBu the 47pF candidate is only +0.081dB (0.93% relative)
above that hardware THD+N point. It does **not** match the unloaded point:
+5.54dB relative error. Its load trend is about +0.035dB, versus the measured
+5.49dB. No overall match percentage claimed. Independent time steps
250ns, 125ns and 62.5ns reproduce the gain-2 q9 result. Replacing only the
SL0 loss corner with the earlier class-1 proxy changes the 10p loaded THD
by ~0.013dB; the missing ~17dB is chiefly the compensation connection.

## Exact electrical port loading and harmonic attribution

Diagnostic only: zero-volt current sensors in series with every collector
and base and every stabistor anode; no assumed transistor loads. For every
device, evaluate isolated small-signal port admittance Y(k) at its actual DC
bias. The nonlinear residual is I(k)-Y(k)V(k), including nonlinear current
and stored charge. Separate 1A AC injection determines complex transfer H(k)
from each port to output. Summing H(k)*residual(k) vectorially reproduces the
measured harmonic phasor in the *linear-passive control* circuit. This
decomposition is not a smaller DSP model. K2 and K3 closure errors all
below 0.002% of harmonic phasor magnitude. Individual contributions may
cancel; do not sum dB magnitudes or infer same distribution in hardware.

For q9 BC414C + cf-c0g-limit at +17dBu, gain 2, ±18V:
| Output transistor | Open peak | 600Ω peak | Open mean power | 600Ω mean power | K2 contribution open / loaded |
|---|---:|---:|---:|---:|---:|
| Q7 2N3053 | 4.75mA | 16.75mA | 43.64mW | 70.95mW | -140.73 / -116.69dBc |
| Q8 2N4036 | 5.10mA | 16.65mA | 41.55mW | 70.26mW | -135.41 / -115.31dBc |

Q1 and Q2 K2 individual levels around -84dBc, partially canceling to the
dominant net K2 near -90dBc in q9. The much smaller 10p net K2 near
-107dBc is likewise strongly dependent on vector cancellation at input
stage. Loaded output transistor contributions increase substantially but
remain far below the input-stage result at gain 2. Gain/mode matters:
inverting gain 1, with the noninverting input referenced near ground,
dramatically reduces common-mode distortion: modeled THD 0.00003247%
loaded, 0.00000103% unloaded (latter near numerical floor), and THD+N
0.00004493% / 0.00003107%. Thus common-mode swing and fixture feedback
impedance must be established before using one hardware THD+N datum to
select circuit variants.

Full per-port current, voltage, instantaneous electrical terminal power
averages, small-signal admittance matrices and harmonic phasors are saved
in *-attribution.json. Native observed collector/base current incorporates
real downstream base loading, not fixed resistor approximation.

## Stability gate

Uninstrumented native SPICE with original tolerances, both trap and
Gear: unity gain, 100mV step, 600Ω, with and without 1nF capacitance,
±15V and ±18V, both input-pair cards. All 32 native transients completed.
10p settled in all 16 cases; q9 settled unloaded capacitive-wise (600Ω
without parallel C), but failed all eight 1nF step cases: 97–287mV
peak-to-peak sustained ripple; ±15V BC414C ~120mV, ±18V ~287mV.
10p also has large small-signal peaking at ±18V+1nF (14–17dB) and requires
investigation despite settling in this test. The earlier highly strict,
instrumented unity tests in followup-results.json encountered numerical
timestep failures; native repetition distinguishes these from actual
persistent ringing. q9 is **not** promoted based on the one THD reading.

## Temperature and power

Per-device optional `junction_dtemp_C` in build_model.render passes temperature
offset directly to the BJT SPICE device; no default offset. Separate
checkpoint6_thermal.py iterates average terminal power from the fully
connected transient solution to the steady-state temperature offset,
then reruns the full circuit with each local BJT temperature. Factory
thermal-resistance maximum/specification, not measured potted package:
- ITT 1972 BC414C p.64, 420°C/W (leads held ambient 2mm from case),
https://www.bitsavers.org/components/itt/_dataBooks/1972_ITT_Transistors.pdf
- Fairchild TIS98 200°C/W, https://www.alldatasheet.com/html-pdf/54805/FAIRCHILD/TIS98/404/1/TIS98.html
- Fairchild 2N5087 200°C/W, https://www.farnell.com/datasheets/46864.pdf
- Semelab 2N3053 175°C/W, https://www.electrokit.com/upload/product/40323/40323053/2N3053.pdf
- SGS-Thomson 2N4036 175°C/W, https://radio-hobby.org/uploads/datasheet/32/2n40/2n4036.pdf

All four steady-state tests converged to within 0.05°C; 14–18
fixed-point iterations per case, no target harmonic fitting.
| Circuit | Load | Fixed 25°C THD % | Self-heated THD % |
|---|---:|---:|---:|
| 10p | 600Ω | 0.00045551 | 0.00046040 |
| 10p | 1GΩ | 0.00047271 | 0.00047364 |
| q9 | 600Ω | 0.00322974 | 0.00323681 |
| q9 | 1GΩ | 0.00321659 | 0.00322096 |

Q7/Q8 rise ~15.9/15.6°C loaded and ~14.0/13.5°C unloaded after
self-consistent temperature feedback; driver Q5/Q9 ~19/20°C. The thermal
corner does not explain the hardware load-dependent THD trend.

This is a **steady-state free-air/package diagnostic**, not simulated real
potted thermal transfer. No invented thermal capacitance, dynamic thermal
coupling, or bias-stabistor temperature tracking. The 1971 API catalog
states thermally conductive epoxy, so determining the thermal resistance
matrix and coupling to the bias diodes needs actual module data.

## Reproduction and remaining gate

Run from research/doa2520 using Python NumPy, SciPy and native ngspice:
```sh
OPENBLAS_NUM_THREADS=1 python checkpoint6_load_audit.py
OPENBLAS_NUM_THREADS=1 python checkpoint6_followup.py
OPENBLAS_NUM_THREADS=1 python checkpoint6_stability_native.py
OPENBLAS_NUM_THREADS=1 python checkpoint6_thermal.py
```
Audit data is simulation, not hardware measurement. The topological gate
remains blocked: verify trace/compensation variant, exact test-fixture
topology, original output-device and bias-network matching/thermal
tracking, hardware load-dependent THD and stability. Do not move to the EQ
or replace the circuit with a waveform shaper.
