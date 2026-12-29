# Hardware-only validation checkpoint

Acceptance target: physical vintage 5/5/5-frequency 550A, not any third-party
plugin. Other software plots in the earlier research are secondary orientation
only. Gain excursion, center/corner frequency and Q must each be tested within
5% where identifiable; curve residual is separately normalized to the measured
gain excursion, not to near-zero dB points. A partial pass is not a whole-unit
match. No changes to the original gain ladder or approved loaded 2520.

## Direct manufacturer graph

[API The BOX operator manual, p22](https://apiaudio.com/docs/manuals/TheBOX_Manual_ver0.pdf).
This is API's later seven-frequency 550A family response graph; its individual
specimen, drive, terminations and raw data are not provided. The graph is
low-resolution and trace/axis readings are approximate (roughly 0.15–0.30 dB
pixel uncertainty). 55 separated full-boost LF shelf trace points were
read without adjusting the curve to the simulation. Frequencies were
calibrated from the printed LF labels. This is corroboration of the older
switch network, not a proof of the exact original revision.

| LF nominal | Samples | RMS dB | RMS / plateau |
|---|---:|---:|---:|
| 50 Hz | 12 | 0.2068 | 1.55% |
| 100 Hz | 16 | 0.0988 | 0.74% |
| 200 Hz | 10 | 0.2424 | 1.82% |
| 300 Hz | 8 | 0.3023 | 2.27% |
| 400 Hz | 9 | 0.1082 | 0.81% |

Aggregate RMS 0.1951 dB (1.46% of 13.33 dB), worst point 0.542 dB
(4.06%). Chart plateau boost/cut +13.333/-13.434 dB versus circuit
+13.220/-13.244 dB (0.85%/1.41% absolute relative errors).
Retain the original resistor ladder. No fitted correction. Full cut
curves, intermediate steps, peak Q, HF and the vintage hardware specimen
remain unqualified. Reproduce with `full_metrics.py` and
`api_chart_compare.py` (requires generated all_curves.npz).

## Bandpass

Current native connected-circuit corners 59.87 Hz and 17.383 kHz.
API graph visual lower -3 dB estimate 59.8–66.0 Hz, but its text
specifies nominal 50 Hz / 15 kHz. The lower graph is consistent with
the circuit; the upper graph's scale is too uncertain to quantify.
Relative to the printed nominal values the differences are 19.7% and
15.9%. Do not declare a 5% pass, or force component values to nominal
by inventing a correction. Need a revision-identified measured trace.

## Magnetic material and actual transformer measurements

* [Cleveland-Cliffs M6 CARLITE measured data, p25](https://www.clevelandcliffs.com/_assets/_c27fa9725e0f08b1726d6b525a551cd6/clevelandcliffs/db/1190/10487/file/CLF_ProductData_CARLITE_052021.pdf):
  ASTM A773 DC loops at 1, 1.3, 1.5 and 1.7 T; separate 50/60 Hz
  measured core loss table, ASTM A804. Material specimen is not an
  assembled original transformer. 150 traced half-loop pairs and
  transcribed loss rows are included; see scripts for digitization.
* [CineMag CMOQ-2 datasheet, steel variant](https://cinemag.biz/output/PDF/CMOQ-2.pdf)
  measured level-dependent THD. Its amplitude panel does not label
  source/termination/stimulus reference. Separate FFT panel states
  2:2, 40 ohm source, 600 ohm load; not necessarily same as amplitude panel.
* [JLM actual hardware comparison](https://www.jlmaudio.com/shop/jlm2503-output-transformer.html)
  and [THD sweep](https://www.jlmaudio.com/shop/images/source/JLM2503_800.jpg):
  compares three originals and a replacement (red). The product page
  has an apparent AP3503 typo; graph labels AP2503 and the context is 2503.
  Originals cluster around 0.1–0.12% at 20 Hz, 0.020–0.030% at
  100 Hz and below 0.01% near 1 kHz. Approximate graph readbacks only.
  No input level, winding hookup, stimulus reference, or source/load
  impedance is published. Do not infer a calibration or a score.

### Candidate model tests — NOT accepted

Four-winding reciprocal circuit retains electrical loading, leakage,
DCR, parasitic C and eddy losses. Inverse stateful Jiles–Atherton fit
to alternating measured M6 loop points (with separate held-out points):
18.75% train and 16.23% held-out relative L2 error in H; therefore
insufficient. Fitted Ms reaches lower optimization bound at 1.7 T,
also a warning against treating this as an identified material model.
Source data is physical, but the fitted law has not qualified.

Positive excess-loss field (Bertotti-type) fitted only to measured 50/60 Hz
loss table, not to a desired audio curve. JA + eddy without extra term
58.79% relative RMS loss error; additional field 1.28% on training and
7.54% held out. This is not evidence of correct harmonic behavior, and
extrapolation below 0.1 T and beyond 60 Hz is unqualified.

Native SPICE transient suite: 34/44 complete, ten fail. Even nominal linear
model had nonzero extracted THD due to settling/numerical residual. Do not
use these numbers as final distortion measurements. Periodic harmonic
balance with actual electrical four-winding core port and physical
nonlinear MMF, 4096 samples, 128 harmonics: all 98 cases converged, linear
control gives zero distortion by construction. This is a periodic research
solver, not production broadband DSP.

| f | input dBu | CineMag steel chart, approx THD | JA candidate | JA + excess loss |
|---|---:|---:|---:|---:|
| 20 Hz | 0 | 0.055% | 0.00331% | 0.407% |
| 20 Hz | +14 | 0.029% | 0.02808% | 0.252% |
| 20 Hz | +28 | 0.40% | 0.36123% | 0.548% |
| 50 Hz | 0 | 0.040% | 0.000614% | 0.194% |
| 50 Hz | +14 | 0.013% | 0.00249% | 0.335% |
| 50 Hz | +28 | 0.013% | 0.04151% | 0.119% |

Fixture for simulated entries is 2:2, assumed 40 ohm source and 604 ohm
load, and forum-reported CineMag-sample winding data (exact variant
unknown); also evaluated 150 ohm source in JSON. These are screening
comparisons to measured replacement hardware, not a precise original-unit
match. The nonlinear model does not follow the measured level dependence;
even the one close point at 20 Hz +14 dBu is insufficient. Neither
candidate replaces the default. The baseline is a research electrical
equivalent and its nonlinear response remains unqualified. Further work
requires original transformer measurements with specified hookup/load/level,
harmonic breakdown, and phase response; distinguish 2520 driver distortion
from core distortion. No overall percentage, VST3 or final runtime claim.

Reproduction: `digitize_m6.py` (coordinates independently saved as CSV),
`fit_ja.py` (compiles ja_integrator.cpp), `m6_dynamic_loss.py`,
`xf_nonlinear_tests.py`, `xf_harmonic_balance.py`,
`hardware_transformer_compare.py`. JSON evidence in full_evidence/.
