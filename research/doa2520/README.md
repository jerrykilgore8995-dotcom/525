# 2520 reference laboratory — checkpoint 01 (not a released model)

The goal is a physically validated 2520 component for a subsequent vintage proportional-Q three-band EQ. This research branch is isolated from the 525 compressor's running model; it does not change the SSL, 525, or any plug-in DSP. No VST3 or hardware fidelity percentage is claimed.

## Reproduce

Python 3.10+, NumPy 2+, ngspice 44.2 (CLI or libngspice). The runner uses the real ngspice engine, not an amplifier macro. Run from this folder:

```sh
OPENBLAS_NUM_THREADS=1 python3 bench.py --out evidence --workers 6
OPENBLAS_NUM_THREADS=1 python3 device_audit.py --out device_evidence
```

Each case writes its exact deck, log, raw waveform or AC trace and derived outputs, including failed rows. The committed checkpoint contains the summary data, selected full frequency/phase/group-delay and output-impedance traces, noise spectrum and device checks. Raw transient files are regenerated, not tracked (hundreds of MB). Temperature = °C, voltage is RMS for dBu, reference 0.775 V. The fixture uses 150 ohm source and gains 1, 2 and 10. Sample/measurement grids are analog SPICE, not DAW aliasing tests.

## Circuit provenance

The comparison baseline is the owner's 525 repository at commit a2ccdc130461211dd43a56bf2481d911972ad53a: spice/discrete-opamps.lib and spice/device-models.lib. Its three 2520 interpretations are preserved: literal drawing, Q9 corrected connectivity, Q9 plus 10 pF from inverting input. Each candidate retains all 33 original packages (9 BJTs, 16 resistors, 5 capacitors, 3 bias diodes); the new stabistor package resolves into two series semiconductor junctions. The trim tap is now exposed. The literal topology is rejected electrically (about 959 mA drawn from positive supply at ±15 V). Neither Q9 nor C5 interpretation is certified to be the actual production unit. The 10 pF topology is used for engineering exploration only.

### Device sources and provenance
- Depotted circuit redraw: https://audioschematics.dk/wp-content/uploads/media/schematics/outboard/API_2520_schematic.pdf ; attribution and revision discussion: https://groupdiy.com/threads/api.44738/ and https://groupdiy.com/threads/origin-of-2520-schematic.62035/ . Multiple vintage variants exist; don't mix nine-transistor and ten-transistor current-source versions.
- Factory 1972 catalog, specs and application fixtures: https://steampoweredradio.com/pdf/api/manuals/api%201972%20schematics.pdf ; DC gain >110 dB, offset 4 mV typical / 10 mV max, rated output >7.75 Vrms at +/-15 V and >11 Vrms at +/-20 V, 75 ohm minimum full-power load, 0.2% THD at rated output. Catalog lists idle current 15 mA at +/-15 V, 26 mA at +/-20 V; rail-current convention and test circuit need reconciling.
- TIS98: National-labelled 1988-09-07 model (pid 18) archived at https://techlib.com/misc/spice.htm . Fairchild datasheet https://datasheet4u.com/pdf-down/T/I/S/TIS98_FairchildSemiconductor.pdf gives junction-capacitance and hfe checks. Authorship label is evidence, not independently authenticated manufacturer file.
- 2N3053: Motorola-labelled published parameters https://github.com/kicad-spice-library/KiCad-Spice-Library/blob/master/Models/Transistor/BJT/BJT.lib ; Central Semiconductor data https://my.centralsemi.com/datasheets/2N3053.PDF . Mirror is not proof of original-lot equivalence.
- 2N4036: MCE model dated 1997-05-27 referring to Motorola Q4/94 databook https://github.com/DenisCooper09/Altium_FrozenLibraries/blob/4efd5bb773fd9ab994542dd1aef906ee7c33f5c3/Libraries/2N4036.mdl . **Not acceptable as validated**: SGS-Thomson https://radio-hobby.org/uploads/datasheet/32/2n40/2n4036.pdf page 2 specifies C_EBO <=90 pF at 0.5 V reverse bias, and the MCE model simulates ~208 pF; typical beta and fT checks alone do not clear this discrepancy. Alternate maker-labelled cards must be compared to original-device measurements, not blindly substituted.
- 2N5087 and 2N5210: inherited Fairchild-labelled archive https://github.com/mpkopec/ltspice-lib/blob/master/cmp/standard.bjt . SKA4693 matched pair is represented in the original candidate by 2N5210; no actual SKA4693 model/lot verification, no measured pair matching, no validated flicker coefficients.
- Motorola MZ2361 original forward-reference datasheet: https://www.bitsavers.org/components/motorola/_dataBooks/1988_Motorola_Rectifiers_and_Zener_Diodes_Data.pdf pp. 495-496 (PDF numbering may differ). 10 mA 1.24–1.38 V at 25 C. Legacy single N=2 SPICE diode gives the wrong sign of temperature coefficient. A two-junction series cell uses the inherited 25 C fit and physically appropriate separate junction temperature scaling. Measured full IV/T curve, Cj, TT and reverse leakage remain unvalidated. The two-junction room-temperature 1.317 V point falls in the datasheet band; 75 C 1.136 V and 125 C 0.952 V are simulated, not digitized measurements.
- Carbon-film proxy Stackpole CF/CFM Rev 4/29/2025: https://www.mouser.com/datasheet/3/1099/1/SEI-CF_CFM.pdf . Typical excess noise 0.15 uV/V through 91k, 0.32 uV/V 100–910k, measured per decade; 0.2 and 0.4 uV/V limits. TCR limits below 10 ohms +/-400 ppm/C; 10–9.99k 0 to -400; 10–99k 0 to -500; 100–999k 0 to -850. The sensitivity corner uses selected extreme TCRs, not a claim of actual vintage parts. Native SPICE resistor Johnson noise (4kTR) and BJT shot/thermal noise are propagated by the physical network. Carbon 1/f excess is computed as an independent small-signal Norton current-noise source per resistor at its actual DC voltage and propagated with its measured-in-simulation complex impedance transfer. This is not a transient noise injection model.
- KEMET leaded C0G proxy: https://www.alldatasheet.com/html-pdf/188973/KEMET/C052G102D1C0G5CA/654/4/C052G102D1C0G5CA.html . Specified 0.15% DF limit at 1 MHz for <=1000 pF, +/-30 ppm/C and minimum IR per spec. Bound is rendered as a physical series ESR and shunt leakage plus C(T). Constant series ESR is a diagnostic extrapolation, not a measured full-band loss curve. Actual 1970s dielectric ID, voltage coefficient, nonlinear charge and absorption unresolved; no arbitrary K2/K3 injected. Resistor voltage coefficients, body inductances and electrothermal time constants also remain unvalidated.

## Local result, ngspice 44.2

104 cases returned data (not 104 hardware validation passes). AC: small-signal complex response, group delay, noise and de-embedded output Z, with supply, gain, load and temperature changes. Tone: K2–K20 magnitudes as dBc, phase and residual separate. Numerical harmonic integration on solver-native time points over eight whole periods. A high-frequency 10 kHz tone has harmonics beyond DAW Nyquist; these are analog circuit predictions, not 44.1 kHz digital output.

Candidate at ±18 V, 25 C, gain 2, 600 ohm load, +17 dBu target:
- 100 Hz 0.00023747% THD; 1 kHz 0.00045398%; 5 kHz 0.00195318%; 10 kHz 0.00385409%.
- 1 kHz K2 −106.90 dBc, K3 −127.05 dBc. Step convergence 0.25/0.125/0.0625 us gives 0.000453976/0.000453979/0.000453979% THD.
- Output noise, 20 Hz–20 kHz: 1.22825 uVrms native; 0.01815 uVrms carbon excess (RSS combined 1.22839 uVrms). Includes fixture noise; excludes unmeasured semiconductor excess noise and actual package noise.
- At 1 kHz output impedance ~1.32 mOhm, small-signal prediction. At unity and at other loads stability must be confirmed in actual settling and loop-return tests, not merely from AC convergence.
- Idle current at +/-15 V only 4.28 mA positive and 4.29 mA negative. Discrepancy against published 15 mA quiescent spec is unresolved, including measurement convention.
- Independent forum 2520 bench at 1 kHz +17 dBm 600 ohm reports 0.0032% THD+N, and 0.0017% without external load: https://groupdiy.com/threads/not-yet-another-1731-discrete-op-amp.43966/ . Circuit gain, setup and analyzer floor need matching; our simulation is substantially cleaner. No evidence for a numerical hardware match percentage.
- The literal drawing and Q9-only topology remain diagnostic; the excessive DC draw or high-frequency peaking is not a valid hardware match.

## Original research acceptance criteria (prior to user-approved scope change)

1. Authenticate one concrete vintage module revision and schematic against an actual trace; resolve Q9/C5 and exact matched pair.
2. Validate individual semiconductor DC current sweeps, IV, capacitance versus voltage, high-frequency gain, junction transit time, temperature and noise; replace suspect 2N4036 card with independently supported measurements.
3. Identify resistor and capacitor vintages/series; measure voltage coefficients, ESR vs frequency/temperature, dielectric absorption, leakage and voltage-dependent charge. Fit only to data; no arbitrary added harmonics. Establish package thermal coupling and mismatch distribution.
4. Characterize open-loop and loaded gain/phase, loop stability, input Z/bias currents, output Z, common-mode/supply rejection, slew, overload recovery, multitone IMD, THD/THD+N vs frequency/level/temperature, and noise. Use published fixture and independent real unit data, reserve holdouts. Reject oscillating or nonconvergent tests.
5. Only after physical reference passes, build real-time form retaining component physics and exact circuit interactions; verify numerical parity and oversampling/alias rejection at 44.1 kHz and CPU at 512. Do not use a generic nonlinear transfer replacement or start the EQ calibration on an unresolved amplifier.

## Checkpoint 02

[Manufacturer-curve fitting, switching, loaded power and stability, independent differential/common-mode fixture, passive stresses](checkpoint2/README.md). Reproducible new diagnostic work; strict gate remains blocked. No default circuit or compressor changes.

### Checkpoint 3 — BC414C input-pair candidate

See [checkpoint3/README.md](checkpoint3/README.md) for the 1972 ITT fit,
independent checks and 84 loaded circuit simulations. The previous reference
remains the default. To render the **opt-in diagnostic** card in the nine-BJT
core, call `render("10p", "published", "cf-c0g-limit", 25,
input_pair="bc414c-itt-fit")`. This is not an assertion that the nine-BJT
schematic is identical to the separately documented ten-BJT early revision.

### Checkpoint 4 — additional hardware/passive evidence

See [checkpoint4/README.md](checkpoint4/README.md) for the previously queued
research fixtures and unresolved hardware references.

### Checkpoint 5 — source-derived ceramic candidates

See [checkpoint5/README.md](checkpoint5/README.md) for actual manufacturer
field-dependent Y5P capacitance curves, frequency-dependent loss fittings,
SL dielectric evidence, the independent Bateman comparison, and 93 completed
ngspice simulations. Opt-in profiles `cf-y5p-r700-sl` and
`cf-y5p-r1400-sl`, with `-linear` controls, retain all original circuit
components and topology. The default is unchanged: exact vintage capacitor
geometry and SL distortion have not been independently identified.

### Checkpoint 6 — physical loading and compensation investigation

See [checkpoint6/README.md](checkpoint6/README.md). Added Vishay SL0 loss-limit
profiles, native transistor port/loading and harmonic attribution, gain and
load sweeps, independent compensation stability checks, and per-device
electrothermal diagnostic. The 47pF C5 topology nearly matches one measured
THD+N point but fails the unloaded comparison and capacitive-load stability;
it remained opt-in research only at checkpoint 6. The revised acceptance below supersedes that project gate.


### Checkpoint 7 — accepted loaded reference for EQ development

The user has explicitly accepted the 47pF C5/BC414C/R700+SL0 model based on
loaded behavior, not hypothetical external-load removal or 1nF shunt
capacitance. See [checkpoint7/README.md](checkpoint7/README.md). Use
`render_550a_reference()` in the next EQ circuit study. Prior diagnostic
records are preserved; their original hardware-qualification warnings still
describe uncertainty, but no longer block development of the loaded EQ.
