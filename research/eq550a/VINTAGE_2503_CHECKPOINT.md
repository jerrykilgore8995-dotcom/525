# Original AP2503 winding and magnetic checkpoint

**2026-12-29 user acceptance:** retain the current winding and periodic core
model as the working reference despite the elevated 50 Hz THD. Freeze the
parameters and move to full EQ validation. Acceptance is a project decision,
not a quantified 100% hardware match; the native transient limitation and
unknown measurement fixture remain documented below. Use
`accepted_reference.accepted_ac()` for AC measurements.

**Decision:** adopt the measured-original winding / material-derived 1.29 H
electrical profile for continued EQ reference investigations. The passive
generalized inverse-stop core is the working nonlinear periodic reference,
not a certified original-unit match, and not a production real-time model.
The original 2520 and EQ gain ladders are untouched. The original nominal
Settings() and previous candidates remain reproducible. No plugin comparison
is an acceptance criterion.

## Physical evidence

* [Original API 1972 transformer table, page 17](https://steampoweredradio.com/pdf/api/manuals/api%201972%20schematics.pdf#page=17):
  75-ohm primary rating, minimum loads 75/300/600 ohms in 1:1/1:2/1:3,
  30 Hz–20 kHz within 0.5 dB, +30 dBm maximum. These are nominal
  manufacturer specifications, not a documented THD threshold.
* [CJ original 2503 disassembly, posts 17–18](https://groupdiy.com/threads/ap2503.19680/):
  four flat quadfilar 29-AWG wires, 286 turns, approximately 80 ft/strand;
  original measured aggregate capacitance ~8.1 nF with varnish.
  The linked original B-H chart and cut sheet could not be retrieved
  from their historical image host; they were not fabricated.
* [Original DCR bench report](https://groupdiy.com/threads/api-2503-profile-4804-inductance-resistance.27104/):
  6.8 ohm primary / 6.7 ohm secondaries; 200–300 mH recollection with no
  stimulus or frequency. Other bench measurements are 1.3 H/8.8 ohms
  on a Fabio reproduction and 3.2 H/18.5 ohms on a CineMag sample.
  Do not use these clone DCRs as the original.
* [Ed Anderson](https://groupdiy.com/threads/api-mic-pre-with-yamaha-parts-completed.15010/):
  no intentional core gap. [CJ geometry](https://groupdiy.com/threads/api-mic-pre-with-yamaha-parts-completed.15010/page-6):
  625 EI, nominal 5/8-inch square core stack; [M6 winding guidance](https://groupdiy.com/threads/how-to-make-audio-transformers.47497/).
  Geometric path length 0.10 m and stacking factor 0.972 remain
  approximate; physical mean magnetic path, material grade/lot and
  leakage L/capacitance matrix are not all directly measured.
* [Partridge/Lee typical silicon-steel magnetizing current harmonics,
  Audio March 1956 Table II](https://www.worldradiohistory.com/Archive-All-Audio/Archive-Audio/50s/Audio-1956-Mar.pdf#page=33):
  K3 and K5 at specified peak flux, zero source impedance. Generic material
  evidence, not identified as AP2503 or as M6. [Wolpert table](https://www.dissident-audio.com/Transfos/Papers/Wolpert_Audio_Xfmr_Design_Manual.pdf#page=81)
  is **29M4**, not M6; not used as M6 coefficients.
* [Jensen Hofer, 1986](https://www.technicalaudio.com/pdf/Jensen_Transformers/Jensen_Application_Notes_and_Papers/Transformers_in_Audio_Design_Hofer_SVC_1986.pdf#page=3):
  actual steel THD curves, 50-ohm source/600-ohm load, 20/30/50/100Hz.
  Numeric chart image could not be retrieved; source corroborates physical
  mechanism and source/load dependence rather than a quantitative pass.

## Material law and independent validation

Inverse Prandtl–Ishlinskii stop operators with positive weights, density
spread over physical switching thresholds, reversible monotonically
increasing field, nonnegative flux-dependent multiplier, eddy loss from
lamination thickness/resistivity, positive viscous and Debye relaxation.
All parameters fitted to measured Cleveland-Cliffs M6 DC loop/loss data
and the separate published generic magnetizing current harmonic table,
not to an arbitrary audio transfer. Alternating sample/flux holdouts.
These are material-model parameters, not measured per-domain values.

| Candidate | DC H held-out relative L2 | M6 50/60Hz loss relative RMS holdout | Generic harmonic ratios relative RMS holdout |
|---|---:|---:|---:|
| Previous JA | 16.23% | 7.54% (with excess-loss candidate) | not fitted |
| Smooth stop | 36.37% | 1.99% | 37.89% |
| Generalized positive stop | 13.86% | 1.11% | 41.93% |

The generalized candidate is much better on actual material power loss but
still fails the 5% global DC-loop and generic harmonic-ratio gate.
Its zero-field inverse slope derives an approximately 1.290 H one-winding
inductance using N=286 and geometry, no artificial gap; retained leakage
hypothesis 25 uH per winding and measured aggregate C distributed as before.
A lower 0.25 H candidate is separately bracketed. No hidden EQ correction.
The positive stop multiplier depends on instantaneous flux only and the
loop contribution remains dissipative; unrestricted broadband validation
and actual steel identification remain open.

## Actual isolated transformer electrical checks

Native ngspice linearization at relaxed small signal, original copper
and all four reciprocal windings, DCR temperature coefficient, series
leakage, measured aggregate C, classical eddy resistance and positive
magnetic-loss admittance; source impedances 0.1/6.8 ohms are explicitly
assumed brackets. Max deviations 30Hz–20kHz for the three rated output taps:

| Ratio / rated load | 0.1 ohm source | 6.8 ohm source |
|---|---:|---:|
| 1:1 / 75 ohms | 0.02191 dB | 0.01891 dB |
| 1:2 / 300 ohms | 0.00711 dB | 0.01773 dB |
| 1:3 / 600 ohms | 0.04723 dB | 0.03777 dB |

All six within original API ±0.5dB envelope under stated conditions.
At 30 Hz, 1:3 with 600 ohms and 0.1 ohm source, +21.581 dBu source
produces +29.985 dBu output, 0.04142% simulated THD and 0.903 T peak
flux. This is transformer-only, not full module clipping/headroom or
a hardware THD acceptance point (API provides no matching THD limit).

## Direct vintage THD sweep (JLM)

[JLM's three original 2503 sweeps](https://www.jlmaudio.com/shop/jlm2503-output-transformer.html)
[chart](https://www.jlmaudio.com/shop/images/source/JLM2503_800.jpg).
Digitized 16 points (black/gray/cyan apparent original envelope, red
replacement excluded); axis 0–1% THD with ~0.00215 percentage point/pixel.
Stimulus, ratio, termination, analyzer floor, and unit history unspecified.
The four training frequencies 12/20/50/100 Hz constrain *fixture only*;
no magnetic parameter modified to match the sweep. All 12 other frequencies
held out. Best discrete screening condition 1:1 into 75 ohms,
10-ohm source, +18 dBu input (assumed, not JLM conditions).
Native four-winding port + exact stop-state periodic solver:

| f | Original chart envelope THD | Simulation |
|---|---:|---:|
| 12 Hz | 0.384–0.575% | 0.432% |
| 20 Hz | 0.116–0.142% | 0.121% |
| 50 Hz | 0.0343–0.0472% | 0.0571% |
| 100 Hz | 0.0193–0.0300% | 0.0289% |
| 200 Hz | 0.0107–0.0236% | 0.0169% |
| 1 kHz | 0.00644–0.01288% | 0.00341% |

Nine of 16 within the observed original span; ten within span expanded
by 5%. Four training (3 inside), 12 holdouts (6 inside, 7 within expanded).
On held-out frequencies deviation outside original range RMS 20.98%,
worst 46.95% (1k). This is *conditional* agreement, not hardware match.
Continuous fixture refinement reduced training center log-RMS to 1.103dB
but different ratio/load hypotheses yield virtually indistinguishable
errors, proving source/level are not identifiable from this chart.
Refinement only 6/16 inside actual envelope, so retain the discrete
conditional screen for reporting, show both results and don't promote
a fit based on choosing the fixture with best apparent score.
No fake analyzer noise or artificial 1k harmonics.

## Connected 550A recheck

Using the exact demagnetized linearization (not large-signal nonlinear
transient): flat response deviations around 0.154dB into 600 ohm and
0.278dB into 10k at the inclusive 30/20k endpoints, within API's published
later-unit 0.5dB envelope. Recalled 0.25H hypothesis produces 0.832dB
and 1.634dB at 30 Hz, respectively. Native 55-point manufacturer shelf
comparison retained 0.19524dB RMS and 0.54193dB worst; +13.226/-13.246dB
at 200Hz shelf, original ladder unchanged. Bandpass -3dB corners
59.872Hz and 17.382kHz remain unresolved versus 50/15k nominal.

Exact C++ stop-state periodic model coupled back into native SPICE
linearized **complete** 550A transistor circuit (not an output waveshaper);
solve DC flux balance via Brent root and AC harmonic balance iteratively.
32/32 converged at 20/50/100/1k, 0/+4/+12/+18dBu input, 600/10k loads.
The actual modeled 2520 output DC offset -46.4mV through R104 contributes
to magnetic bias; calculated biased core K2 and K3 are in JSON.
This test isolates the transformer harmonics: transistor/cap large-signal
nonlinear effects are not included in the AC-linearized port test.
Unbiased isolated transformer gives only odd harmonics by symmetry;
no arbitrary K2. No claim that modeled flux history is the original's
measured DC history.

The attempted 100-stop native nonlinear SPICE differential state deck
timed out / gave invalid DC in initial runs. It is not approved for
native transient or installed in the default netlist. The initial
fixed-point DC HB also failed; replaced with the scalar DC MMF root
rather than hiding residuals. Both failure evidence and working periodic
code included. This is a useful nonlinear reference for further EQ work,
not a finished realtime production core or a 95% certification.

## Reproduce
`fit_stop_core.py`, `fit_smooth_stop_core.py`, `fit_generalized_core.py`.
`transformer_profiles.equivalent(candidate="vintage_linearized")` for
AC; `candidate="vintage_core"` is the experimental native state deck.
`vintage_fast_validation.py` builds the exact C++ periodic solver and
screens fixtures; `vintage_fixture_refine.py`, `vintage_api_spec.py`,
`vintage_eq_recheck.py`, `vintage_connected_hb.py` reproduce evidence.
All JSON in full_evidence. No third-party plugin target.
