# Full circuit validation — 29 December 2026
## Scope
Original five-position-per-band 613-759 circuit using the accepted loaded 2520
library. No target curve is in the audio path. Default component values and
the previously accepted 2520 are unchanged. This checkpoint adds an independent
evaluator, measured-material sensitivity candidates, and a series of tests.
No real-time plug-in or verified overall hardware accuracy claim yet.

## Independent reference evidence
- [Tokyo Dawn SlickEQ custom models guide, measured five-frequency 550A example and section 4.4](https://docs.tokyodawn.net/slickeq-custom-models-guide/):
  the published hardware-derived relationships for Q and first-order shelves
  are sampled at the five hardware gain magnitudes. These are analytical
  approximations to measured curves, NOT raw hardware traces. The evaluator
  builds a standard reciprocal analog transfer with nominal center/gain;
  phase is inferred from that transfer, not measured phase.
- [API 1971 five-frequency anniversary reproduction](https://apiaudio.com/product/550a-50th-anniversary-edition/):
  flat response ±0.5 dB from 20 Hz to 50 kHz, S/N 110 dB (reference not stated),
  +30 dBu maximum output. Separate edition, not the actual vintage specimen.
- [1976 Studio Sound equipment survey](https://www.worldradiohistory.com/Archive-All-Audio/Archive-Recording-Engineer/Archive-Studio-Sound/70s/Studio-Sound-1976-11.pdf#page=38):
  0.07% at +18 dBm, no frequency/measurement trace; specification rather than raw data.
- [API 2016 TCS manual, p36](https://apiaudio.com/docs/manuals/TCS_user_2016-02-01.pdf#page=36):
  ±0.5 dB 30 Hz–20 kHz; high and low strapped noise -90/-98 dBm, 20 Hz–20 kHz
  unweighted; THD maxima 0.05% at +4 dBm and 0.07% at +18 dBm, 30 Hz–20 kHz.
  Contemporary circuit/reference limits, not vintage measured spectra.
- [API The BOX manual](https://apiaudio.com/docs/manuals/TheBOX_Manual_ver0.pdf#page=22):
  band-pass -3 dB 50 Hz and 15 kHz; separate hardware context.

## Comparison results
All 250 single-band gain/frequency/mode curves, over 20 Hz–20 kHz using identical
log-spaced sample grids, normalized to the full circuit's EQ-flat response.
RMS dB deviation: all 0.23950, 150 bells 0.16816, 100 shelves 0.31779.
Low/mid/high bell 0.17279/0.16855/0.16298; LF/HF shelf 0.42583/0.14368.
Worst single-point 1.45268 dB. Half-gain dB definition Q MAPE 4.7120%,
worst 14.80%; center frequency MAPE 3.497% (grid-limited); cut/boost reciprocity
0.05646 dB RMS, 0.39945 dB worst. Relative phase vs *inferred model phase*
1.27243 degrees RMS, worst 10.02 degrees. These do not establish actual
hardware phase or an overall percent match.
See reference_comparison.csv and validation_summary.json.

Flat gain normalized to 1k at 600 ohm: +1.493 dB at 20 Hz, +0.961 at 30 Hz,
-0.167 at 20 kHz, -0.616 at 50 kHz. At 10k: +3.404, +1.737, -0.132, -0.404.
These fail parts of the flat response specification. 2520 drive is roughly
-0.05 dB at 30 Hz; the transformer and coupling branch produce the rise.
Band-pass vs EQ-flat then normalized to 1k: -3.999 dB at 50 Hz and -2.338 dB
at 15 kHz; -3 dB crossing 59.87 Hz and 17.38 kHz. Need verify S2, loading and
capacitor tolerances, not arbitrary fitting.

Native output noise (150-ohm source, 20 Hz–20 kHz unweighted):
- 600-ohm high strap: 20.795 uV rms / -91.427 dBu (1.427 dB below TCS limit).
- 600-ohm low strap: 7.625 uV rms / -100.142 dBu (2.142 dB below TCS limit).
- 10k high strap: 23.446 uV rms / -90.384 dBu (voltage, NOT actual dissipated dBm).
Native transistor and resistor thermal/flicker models only; not qualified
for actual vintage excess noise, hum, supply ripple, or measured spectrum.
At 600 ohm, dBu and 600-ohm-reference dBm are approximately equivalent.

THD: output-referenced nominal 1 kHz, 600 ohm +4/+18 dBm:
0.006018%/0.027826%, K2 -85.37/-71.53 dBc, K3 -98.24/-91.78 dBc.
Both below published maxima. These limits do not establish actual measured THD
or spectrum match. Earlier 150-cycle test at +4.234/+17.234 dBu gave
0.006101%/0.024170%. The 40ms finite settling tests at 100Hz fail adjacent-window
consistency, high frequency tests have substantial nonharmonic/out-of-band
residual and +18dBm 10k timed out. They are recorded but not accepted as
physical THD findings. The material candidate's 1k THD is provisional
0.00685%/0.02616%; candidate not promoted. Longer settling, timestep convergence,
and actual hardware traces are needed. Do not equate a spec limit with a measured value.

## Component investigations
- C41 ESR and leakage are now separately selectable physical circuit elements.
  [Nichicon UES0J221MPM](https://www.nichicon.com/en/part/nichicon/ues0j221mpm/okOoMrH5Rt6f8vhEVUNUjg)
  220uF 6.3V reference, tan delta max 0.24 at 120 Hz, leakage max 41.58uA;
  capacitance-scaled model is a **modern comparison candidate**, not original
  guaranteed electrolytic. For 250uF ESR = 1.273 ohm, for 500uF 0.637 ohm.
  Leakage is a linearized resistance from a limit, not a measured nonlinear
  device law; no unsupported capacitor THD coefficient added.
- [Cleveland-Cliffs CARLITE grain-oriented steel data, DC magnetization chart](https://d1io3yog0oux5.cloudfront.net/_eb4a0ea81b9379a33494f0f08bbd9931/clevelandcliffs/db/1190/10487/file/CLF_ProductData_CARLITE_052021.pdf).
  M6 virgin chart digitized to CSV, monotonic cubic interpolation, converted
  from H(B) to winding current; four windings, leakage, DCR, winding capacitance,
  thin-sheet low-frequency classical eddy loss. Geometry, 286 turns, inductance
  0.25H, coupling and core material are candidates. The 88.4um equivalent
  magnetic joint gap follows from the candidate inductance and geometry;
  10.01k eddy resistance derived from classical low-frequency lamination law.
  Not actual AP2503 minor-loop data; reversible virgin curve is only a
  sensitivity proxy, not validated hysteresis or high-frequency loss.
  600-ohm 30Hz rise changes +0.961 to +0.555 dB for M6/250uF/ESR;
  10k loading then worsens from +1.737 to +2.579 dB. Do not promote candidate.
  Linear .3H/250uF sensitivity gives +0.428 dB at 30Hz into 600 but worsens
  10k behavior. The actual winding impedance, termination and cap value need
  direct confirmation. 
- HF scan sensitivity: paired 1.0/1.1/1.2nF C45/C50 values, first candidate
  15k setting peaks 16.788k; 1.1nF 14.962k; 1.2nF 13.725k. 1.1nF merely
  midpoint sensitivity, not verified BOM. 330/390p inner bank alternatives
  recorded; don't choose a value by target alone. No silent nominal edits.

## Reproduce
From research/eq550a with the existing 2520 runner accessible per TRACE_NOTES,
put its directory on PYTHONPATH (local layout ../doa2520-lab).
Run full_measure.py, full_metrics.py (regenerates all_curves.npz), then
compare_reference.py, refine_probe.py, material_tests.py, noise_compare.py,
spec_tones.py. Transients can take several minutes; explicitly record failures.
The comparison uses no fitted offsets to force improved results.

## Next qualification gates
1. AP2503 measured open/short inductance, loss and ratio/phase vs frequency,
   known winding details and DC B-H minor loops; verified C41 original.
2. Verify remaining HF scan digits, LF shelf and BPF actual component values.
3. Settled/timestep-converged THD vs frequency/output and combined gain
   settings; measured actual vintage EQ curves, phase, noise and harmonic spectra.
4. Only after qualification, move to realtime implementation and verify
   against native circuit under identical loads and levels.
