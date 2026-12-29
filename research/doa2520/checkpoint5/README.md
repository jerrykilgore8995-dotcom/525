# Checkpoint 5 — measured-material Y5P / SL ceramic research

**Status: implemented in the full nine-transistor SPICE reference as opt-in candidate profiles; 93 simulations completed. Not hardware qualified.** No 525/SSL DSP/550A changes. No harmonic generator or fitting to the output of a 2520. The ten-transistor CA-0252 is a separate revision; its C4/C5 values and connectivity have not been copied into the nine-transistor circuit.

## Evidence and model

- CAPI official 2020 CA-0252 BOM: https://capi-gear.com/catalog/images/build/CA-0252/CAPI_CA-0252-DIY_Rev_A_BOM.pdf : C1 1nF Y5P, C2/C3/C4 47pF SL, C5 4pF SL. For this nine-BJT candidate preserve C1 1nF, C2/C3 47pF, C4 39pF, and diagnostic C5 10pF (or the existing alternative topology). Apply the dielectric choices as a historically informed hypothesis, not a verified nine-BJT BOM.
- Vishay BCcomponents D-series (28510, revision 2010-01-04), https://www.jameco.com/Jameco/Products/ProdDS/15405.pdf : exact contemporary candidate D102K20Y5PF6.L2R (1nF, 50V, K, 2.5mm pitch), alternate 5mm case D102K20Y5PF6.J5R. The component-specific sheet gives loss, insulation and tolerance, not harmonic distortion vs voltage or actual dielectric thickness.
- Vishay Draloric 22019 https://www.vishay.com/docs/22019/cergenin.pdf printed pages 61, 62 and 67: R700 and R1400 identified as Y5P, real typical capacitance versus DC electric field at 1kHz, and measured frequency-dependent DF. Digitized values in ceramic-source-data.json; the C(E) plots have only about 0.5 percentage-point graphical precision, so the very small-field curvature is not independently resolved. No fitted/limited harmonic coefficients. We use ordinary least-squares even field polynomials of order six (R700) and four (R1400), integrate the incremental capacitance to obtain physical terminal charge Q(V), and stamp ngspice's charge-based capacitor. This yields K3 under zero bias and K2/K3 under DC bias naturally. The fit error on the digitized C(E) data is ~0.55 and 0.15 percentage points respectively, not device tolerances. Positive incremental capacitance in the measured interval. The material code inside the specific modern D-series part is unknown; use R700 and R1400 as separate manufacturer-data candidates, not one claimed exact card.
- Electric-field scaling requires the ceramic thickness. Vishay material permittivity 720 and 1500 from https://www.vishay.com/docs/22071/geninforfpowercaps.pdf printed material table. Use the documented 2.5 mm **maximum coated disc diameter** as the area's upper estimate in C=εA/d. Corresponding 1nF thickness estimates 0.031293 and 0.065194 mm. Actual electrode area/thickness, vintage material/brand and rated capacitance under bias remain unmeasured; cannot treat this as exact actual geometry. Both simulated material cases are explicit; no chosen thickness to make arbitrary target THD. Do not extrapolate the field curve beyond 1000 V/mm; audit checks actual stress.
- Frequency-dependent loss uses fitted passive network of series electrode resistance and parallel first-order dielectric relaxation branches. All loss weights are nonnegative for passivity; no bounded nonlinear harmonic fitting. Fit points match digitized DF values, but the number and positions of relaxation modes are not uniquely identified physical domains. The same loss model generates thermal noise and charge-memory behavior; amplitude dependence of DF/hysteresis, separate long-time dielectric absorption, thermal dependence and package ESL are not measured. 25 C only for these fixtures. Leakage is a datasheet minimum-resistance diagnostic, not a typical measured part. At 1kHz R700/R1400 predicted DF ~0.00592/0.00682 including leakage. At 1MHz 47pF SL fit ~0.00035 plus negligible leakage, within AVX maximum 0.001.
- SL: Vishay SL0 is Class 1, and Draloric states class 1 capacitance is effectively independent of DC bias. AVX actual SL data https://www.mouser.com/catalog/specsheets/avx_class-sl.pdf : 0.1% DF at 1MHz for <=100pF, IR >=10 GΩ, TC +350 to -1500ppm/C. Fit the middle of Vishay's measured P100 to N1500 Class-1 loss band as a family-level SL loss proxy, not an SL-specific digitized curve. No manufacturer SL harmonic-vs-voltage data located. No artificial K2 or K3 on C2–C5; zero voltage-dependent distortion in this deterministic model is a missing identified property, NOT evidence actual SL produces exactly zero distortion. The 2008 Samwha/academic SL MLCC paper DOI https://doi.org/10.4313/JKEM.2008.21.7.645 is about a 100nF multilayer, not the pF vintage single-layer parts.
- Independent Cyril Bateman, Electronics World Oct 2002/March 2003 https://linearaudio.net/sites/linearaudio.net/files/Bateman%20EW%2010%202002%20mar2003%2010%20nF%20and%20less.pdf figure 2: 220pF Y5P at nominal 2V and 18V DC, 0.00205% THD, K2 -95.05dBc and K3 -99.81dBc; K2 rose 23dB vs no bias. Different sample, unspecified dielectric thickness/brand, fixture impedance and peak/RMS ambiguity. Our approximate no-refit 220pF fixture (2Vrms, 18V DC, 50kΩ effective drive) predicted R700 0.003112% (K2 -90.14, K3 -119.74), R1400 0.0001766% (K2 -115.07, K3 -143.14). Neither matches both harmonics; neither qualifies as the actual Bateman sample or authentic vintage model. Do not 'correct' this with output-spectrum fitting. The comparison demonstrates the importance of true geometry and nonlinear loss/absorption data. An independent no-bias 5V example from Bateman Sept 2002 uses 100kΩ (~-90dBc K3) and 10kΩ (~-105dBc K3); the R700 material candidate predicts -96.35 and -115.65 respectively. This is evidence for order of magnitude, not exact part match.

## Full 2520 results

At ±18V, gain 2, +17dBu, 600Ω, 1kHz, 125ns max time step:

| Profile | THD % (K2-K20) | K2 dBc | K3 dBc |
|---|---:|---:|---:|
| prior C0G loss corner | 0.000453979 | -106.902 | -127.052 |
| R700 Y5P + SL loss (linear charge control) | 0.000454331 | -106.895 | -127.045 |
| R700 Y5P + SL loss, nonlinear C1 | 0.000454331 | -106.895 | -127.045 |
| R1400 Y5P + SL loss, nonlinear C1 | 0.000454321 | -106.896 | -127.045 |

THD shift under 0.01dB, and nonlinear-vs-linear C1 effect below numerical significance in this topology. The previous direct real-unit 0.0032% THD+N at +17dBm nominal, ±18V, 600Ω, 1kHz is ~16.96dB above the simulated harmonic residual; it is not an equivalent THD measurement (measurement bandwidth 30kHz, unknown gain/source/floor and revision). No percent fidelity claimed. The separate BC414C-derived pair also produces ~0.0004548%, so the discrepancy remains.

Actual loaded R700 stresses, DC / AC RMS:
- C1 1nF Y5P across input-stage collector nodes (via R2 100Ω): -6.64mV / 0.198mV. Peak terminal 6.95mV, field only 0.222V/mm with 2.5mm case assumption.
- C2 47pF SL across Q9 collector–base via R10 800Ω: +16.363V / 5.551V.
- C3 47pF SL across Q5 collector–base via R14 1kΩ: -16.350V / 5.620V.
- C4 39pF SL (vp to q1c): +5.170V / 0.775V.
- C5 diagnostic 10pF SL (im to lower drive): +0.635V / 2.840V.

This is why the Y5P is not the main source of additional coloration in this particular topology. C2/C3 need measured SL **voltage and bias-dependent nonlinear dielectric loss/charge** first; the measurement cannot be inferred from DF. Model and evidence saved even though the result did not close the gap.

93 cases: 40 full circuit transient harmonic simulations (including 100Hz/1k/5k/10k, load/gain reference, two step sizes, alternative input pair); 18 standalone capacitor fixtures; 15 full-circuit AC/OP/noise fixtures; 20 unity-gain 100mV step tests at ±15V into 600Ω || 1nF, both trapezoidal and Gear. All steps settled (tail <100µV). Overshoot is still about 28% with baseline input pair, 36% with BC414C candidate. This is diagnostic stability, not original hardware validation. Harmonic values below numerical residual should not be interpreted as real predicted distortion.

## Reproduction

From research/doa2520 with Python3, NumPy, SciPy, ngspice:
```sh
python ceramic_models.py
OPENBLAS_NUM_THREADS=1 python checkpoint5_ceramic_audit.py
OPENBLAS_NUM_THREADS=1 python checkpoint5_ceramic_audit.py --steps-only --out ceramic_step_evidence
python checkpoint5_gate.py
```
Call render(passive="cf-y5p-r700-sl",temp=25) or render(passive="cf-y5p-r1400-sl",temp=25). Separate -linear suffix profiles remove nonlinear charge only, for controls. Original default remains untouched, as do the C0G diagnostic and all existing transistor models.
