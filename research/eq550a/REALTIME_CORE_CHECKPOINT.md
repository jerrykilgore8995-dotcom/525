# EQ tolerance screen, coupled nonlinear reference and real-time AP2503
2026-12-29 — user accepts 95% as the project target. Keep accepted 2520
and AP2503 material/winding parameters unchanged.

## Original schematic / tolerance-selected realization
The original 613-759 scan reads C1=6.4uF, C2=.64uF (polar), C3=.01uF,
C4=.001uF, R13=680, R14=6.8k, R16=560, R17=5.6k. Retain exact nominal
`accepted_ac()`. Alternate interpretation C45=1.2nF from second blurry scan
was tested, did not outperform the paired original 1nF values. No claim of
a corrected BOM from an unreadable digit.

`selected_reference.selected_ac()` is an explicit tolerance-selected
physical circuit realization: EQ capacitor variations within 10%, polar
BPF caps +20%, nonpolar BPF caps +15%. Selected against marked frequencies
and published nominal filter specification; the actual vintage tolerance
classes and specimen component values have not been measured. It is not
a separate verified hardware unit, and nominal circuit remains available.
No digital correction filters; the same native topology and device models.

* 250/250 single-band settings analyzed, 16 additional connected-state runs.
* All 150 bell gains within 4.178% of nominal in dB-detent magnitude metric.
* 143/150 bell centers within 5% of marked frequency (95.33% pass count);
  mean absolute center error 2.458%, worst 8.665%. Seven outliers retained
  and itemized. This is not an overall measured hardware fidelity percentage.
* Bandpass at 600 ohm 49.918 Hz/15.112 kHz; 10k 49.918 Hz/15.116 kHz.
  Direct native response; no exterior equalizer. Manufacturer's 50/15k
  nominal specification: API 1972 ad
  https://www.worldradiohistory.com/Archive-All-Audio/Archive-DB-Magazine/70s/DB-1972-06.pdf#page=2
  and TCS-II manual https://www.manualslib.com/manual/3339593/Api-Tcs-Ii.html?page=25.
* 55-point digitized later API BOX hardware product chart, LF shelf:
  RMS 0.19528 dB (1.465% of published max-detent plateau), worst 0.54215 dB
  (4.066% of plateau). Not raw hardware capture, and not per-point % error
  near zero. Full native magnitude and relative phase exported via matrix
  script; phase not independently hardware-validated.
* 600 ohm flat -0.243 dB at 20Hz, -0.134 at 30Hz, -0.156 at 20k.
  10k ohm +0.629dB at 20Hz remains outside a later +/-0.5dB nominal
  envelope, accepted transformer unchanged. 0.00075dB or less mixed-filter
  superposition residual.

## Native nonlinear / noise tests (nominal schematic, accepted transformer)
13/20 finite-window transistor-path transient cases completed with exact
small-signal transformer linearization; 7 timed out/error (recorded).
13 reanalyzed with weighted harmonic regression, preventing quadrature
leakage from an irregular adaptive timestep grid; no drift removal in
primary result. 100Hz not settled enough for reliable full-path THD.
Drift diagnostic preserved. Native noise with 150ohm source, unweighted
20Hz–20k: 600ohm flat -91.508 dBu, 10k -90.405 dBu; thermal and device noise
only, not verified vintage excess noise, noise spectrum, supply hum.

New nonlinear coupled periodic waveform-relaxation test injects the
calculated material current back at the native magnetizing port, iterates
against actual transistor nonlinear transient flux, subtracts only the
already present linearized loss terms to avoid double counting. Prior
fixed-point DC iteration failed (retained evidence). New scalar DC
magnetic balance preconditioning used the native circuit's measured DC
port sensitivity. Both 1kHz tests satisfy <1% material current residual.
At 600ohm, with full transistor nonlinearities and core feedback:
+4 dBu: THD 0.006098%, K2 -85.00 dBc, K3 -98.14 dBc;
+18 dBu: THD 0.027490%, K2 -71.34 dBc, K3 -90.45 dBc.
Current residual 0.688% and 0.0127% respectively; adjacent prior-window THD
0.006043% and 0.027470%, not exact steady state. Below contemporary API
0.05%/0.07% maxima (TCS 2016 p36); limits are not measured distortion values.
These are periodic tone tests, not a general audio solver. Circuit's
passive component dielectric/nonlinear-loss qualification still incomplete.

## Stateful C++ magnetic port and connected winding solver
No material parameters were refitted. Exact frozen 100 inverse-stop states,
12 relaxation states, reversible H(B), field multiplier and
flux-dependent viscosity, classical eddy loss, causal arbitrary
history; explicit trial/commit for implicit circuit solver. Exact stop update
and Debye pole solution for piecewise-linear flux. Variable-step BDF2
Faraday companion replaces first-order derivative; Newton stamp returns
analytic incremental conductance and source current. 10,000 sampled
Jacobian tests pass 0.1% gradient tolerance, worst relative error
5.996e-8; positive incremental conductance on tested trajectory.

48 high-resolution complex flux paths including bias and reversals:
max relative field RMS error 0.000780%, max nonlinear harmonic vector
relative error 0.003390%. These compare accepted periodic material law,
not original measured hardware. At 44.1k x4/8/16, worst complex fundamental
field error 4.015% / 1.069% / 0.260% vs accepted finely sampled core.
No memory-term reductions. Retained backward Euler comparison evidence
locally; BDF2 dramatically reduces derivative error.

`ap2503_windings.hpp` is the actual sample-by-sample 1:3, four-winding
network, with 6.8/6.7ohm copper winding DCR at nominal 25C, individual
leakage inductances, distributed 8.1nF capacitance and coupled nonlinear
core. Linear network is eliminated once; scalar nonlinear magnetic port
solved at each sample and state committed only when converged. No
transformer saturation waveshaper or EQ fit. 20 tests at 4x/8x,
50/100/1k/5k/10k, 600/10k load, 40ohm drive, +4dBu source.
Max gain difference 0.042052% vs exact native SPICE + accepted core
periodic reference; at most 3 Newton iterations. 8 low frequency reruns
with 1.2s settling correct startup discrepancy. Settled 50/100/1k
relative THD error <=1.72% (same 20k/K20 harmonic range to within grid;
high-frequency total-harmonic reference bandwidth differs, do not
compare their THD directly). Startup magnetic history yields small
even harmonics/bias; periodic centered initialization differs.
Slowest initial single-stream 4x host benchmark 549k material/winding
samples/s (3.1x one-channel 176.4k sample requirement); not a Ryzen
8745HS or complete stereo plugin benchmark. No low tap, full 2520
real-time solver, alias rejection, parameter-switching validation or
VST3 delivered. Actual streaming CPU and full nonlinear block coupling
are the next engineering stage.

## Reproduce
`circuit_tolerance_screen.py`, `tolerance_hf_check.py`,
`selected_eq_matrix.py`, `selected_eq_integration.py`,
`accepted_dynamic.py`, `accepted_dynamic_reanalyze.py`,
`coupled_periodic_test.py` (requires prior vintage_connected_hb port data),
`generate_core_parameters.py`, `ap2503_state_validate.py`,
`ap2503_audio_rate.py`, `ap2503_windings_validate.py`,
`ap2503_windings_settled.py`, `realtime_checkpoint_summary.py`.
Compile Jacobian check: g++ -std=c++17 -O3 ap2503_jacobian_test.cpp -o jacobian;
run ./jacobian. Commit includes results and reproducible sources,
not raw multi-megabyte simulation archives. Hardware-only 95% project
target remains, not asserted for every domain or for full plug-in.
