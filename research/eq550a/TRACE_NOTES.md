# Checkpoint 2 — interconnected vintage 550A research circuit

## Connectivity and source

Reference is drawing 613-759, vintage API service PDF page 4:
https://funkwerkes.com/web/wp-content/techdocs/MixedProAudio/API-550-Equalizer.pdf
and its independent scan:
https://ms-tas.com/wp-content/uploads/2023/01/550Aschem2.jpg
No images copied into repo. The current nominal settings are the original
five frequency groups (API's 1971 recreation, [862 specs](https://apiaudio.com/product/862-50th-anniversary-edition/)).
The five **cumulative** positions of the capacitor contact segments were
confirmed by cross-reading the curved wafers and testing the circuit without
changing the drawn nominal capacitances. A single contact interpretation
produced wrong centers (for example at LF: 112,205,613,1122,434 Hz; MF:
750,1631,2901,7286,4870 Hz). Cumulative selection produces the expected
frequency family. Every capacitor remains an individual circuit element.

A = split resistor ladders with positions 1–5 cut, 6 neutral, 7–11 boost.
B = mirrored Q-setting resistor ladder. C = mirrored shelf resistor ladder.
D/E (MF C/D) = cut/boost source-selecting shorting segment; center gap.
HF cut side R8 -> A6 and boost side R7 -> A1: HF output p1 -> A4, p11
returns to A1 inverse summing node. R48 feeds neutral contact from hbus.
S9A/B common rail hbr, S9A to hbus and S9B to peak throw. S9C between
C-deck wiper and shelf throw. S5 wiper is the gain A-deck wiper.
MF cut side R59 -> A4, boost side R58 -> fbout (R106/C feedback node).
MF p1 -> A3; p11 -> A5. C56 and C43 span the corresponding cut and boost
paths. S11A/B banks connect from gain wiper and mbus to common B-deck
rail. LF cut R33 -> A3, boost R32 -> A5. LF p1 -> A2 positive input via
R83; p11 -> A2 inverse summing input. C39 from LF p11 to A5. S7A/B
common on B-deck rail; S7C lies between lbus and C-deck wiper. S4 shelf
connects A-deck wiper directly to C-deck wiper. C14 is series in the LF
shelf return; C38 is HF shared shunt return coupling. S1 opens the
three returns when EQ is out; S2 independent bandpass.
Full source graph is in full_circuit.py, with two complete DOA2520s,
four buffers, individual switch resistors/capacitors, actual transformer
strapping, R76 gain trim, and series supply diodes. No parametric EQ
equation, independently cascaded biquad, fitted transfer function, harmonic
injection or change to DOA2520.

## Decisions requiring hardware confirmation (not target-fitted)

- R27 LF shelf series resistor read as 6.34k; MF neutral resistor is 10k;
  verify blurred marks with better scan. R43–47 and R23–26 read from scan.
  C45/C50 nominal 1nF each is the scan reading; check last digit.
- Q2 input PNP 2N5087 candidate from earlier redraw polarity test; the
  other two are the published Fairchild 2N5210 model. Stage closure does
  not establish the actual part identities or per-stage variants.
- Power CR1/CR2 anonymous rectifier symbols: GI/LTspice 1N4001 candidate
  (card reproduced in *Fundamentals of Layout Design for Electronic
  Circuits*, p.34, https://www.ifte.de/books/pd/pd_chap3_figs.pdf).
  Loaded rails ±14.25V, external pins ±15V. External supply is ideal
  and no LED/supply ripple or PSU impedance is asserted.
- C41 value remains unclear: 500uF candidate for this run; AP2503 L=0.25 H,
  K=.9999, 8.1 nF distributed sensitivity model. DCR from sample reports.
  Core hysteresis/saturation and actual capacitor loss/ESR still unqualified.
  AP2503 teardown B-H photo is referenced by CJ but the old image URL is
  unavailable: https://groupdiy.com/threads/ap2503.19680/ .
- Optional `pet-sl0-limit` profile uses manufacturer upper-limit DF at
  1/10/100 kHz (where specified) and minimum insulation resistance,
  and existing SL0 limit model for pF caps. The CAPI BT50 BOM
  documents polyester parts but does NOT establish original 1971 materials:
  https://capi-gear.com/catalog/images/build/BT50/BT50-Main_Rev_B_PCB_BOM.pdf
  https://www.tdk-electronics.tdk.com/inf/20/20/db/fc_2009/B32520_529.pdf
  This profile is limited to the selectable caps, not bulk electrolytics;
  its losses are passive, resistive/charge storage, and not a nonlinear PET
  distortion curve. No fabricated voltage coefficients. All six loss
  sensitivity runs completed, maximum difference 0.153 dB over 20–20k.
- Candidate nominal circuit is not hardware-qualified, nor real-time DSP.
  Exact dielectric types, ESR, carbon composition/film excess noise,
  transformer B-H/inductance/loss and more original hardware measurements
  remain mandatory before claiming a percentage match.

## Actual measurements (native ngspice)

- 79 initial mode AC runs and exhaustive 250 individual single-band active
  settings (150 peak, 100 shelf) all completed. DC bias and AC convergence
  are not the same as unconditional transient stability.
- Largest peak extrema error from labeled gain across 150 peak cases:
  0.502 dB. Unmodified scan values yield centers 53/103/205/307/434,
  387/794/1496/2985/4870 and 4870/6879/9716/12589/16788 Hz at +12.
  No tuning to force identical centers; upper endpoints remain deviations.
- At 200 Hz the measured half-boost dB bandwidth Q increases .324 to .603
  from +2 to +12; at 1.5k .311 to .596; at 10k .328 to .607.
  This is direct evidence of proportional Q, not a prescribed Q curve.
- Flat at 600Ω, 1 kHz gain +0.234 dB; 30 Hz +1.195 dB absolute and
  20 kHz +0.068 dB. At 10kΩ, +1.262 dB gain at 1k;
  LF response remains too elevated to claim matched hardware.
- 150-cycle warmup (1 kHz, 600Ω, actual +4.234/+17.234 dBu output):
  harmonics K2–K20 0.006101% / 0.024170%. K2 −84.96 / −72.47 dBc,
  K3 −100.19 / −92.57 dBc. No nonlinear transformer or extra capacitor
  distortion modeled; no stochastic transient noise. Settled harmonic
  residual is under 0.0003%, **not** THD+N with measured noise added.
- Native linear noise 20 Hz–20 kHz: −91.43 dBu at 600Ω, −90.38 dBu at 10k.
  Additional excess/dielectric noise absent from default nominal profile.
- Loaded fast edge evidence: 100mV, 100ns source edge can ring around
  1.79 MHz at 600Ω; tail 25mV p-p at the output. 10kΩ tail ~1.3mV.
  With 20us finite edge, 600Ω fitted tail residual ~0.477mV p-p; 10kΩ
  ~0.0053mV. Does not establish that ringing disappears; no compensation
  adjustment, no hidden damping, unresolved actual magnetic parameters.
- Source values/mappings and all numerical evidence are in this checkpoint.
  Graph plot represents native simulation, not measurement from an API unit.

## Run from research/eq550a

Python 3.10+, numpy/scipy, libngspice, and matplotlib for plot. 
```
python full_measure.py
python full_metrics.py
python full_dynamic.py
python full_settle.py
python loaded_edges.py
python passive_cases.py
python plot_full.py
```
The 250-setting JSON/CSV and plot are checked in. Raw waveforms and
full complex per-setting traces regenerate locally. Source scans are
linked rather than redistributed.
