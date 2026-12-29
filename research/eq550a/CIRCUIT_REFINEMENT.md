# Circuit refinement: low shelf, transformer and S2

**Status:** research equivalent, not a qualified vintage AP2503 or a completed
550A VST3. The 2520 circuit, gain ladders and original schematic nominal
values are unchanged. All response results are native libngspice simulations
of the full electrically connected circuit, or separately labeled winding
fixtures. No fitted transfer-function blocks in the signal path.

## Output network

Primary sources and independent hardware reports:
- [Original API transformer brochure](https://durenberger.com/wp-content/uploads/2019/11/APIXFMRS.pdf):
  equal winding sections, appropriate loads 75/300/600 ohms for 1/2/3 series
  secondary sections. Original 550A is wired for the one- and three-section taps.
- [CJ teardown](https://groupdiy.com/threads/ap2503.19680/): original quadfilar
  winding, aggregate capacitance reported around 8.1 nF with varnish, 4.1 nF
  after varnish removal, 8 nF after new varnish. Exact measurement fixture
  and capacitance matrix not available.
- [GroupDIY winding measurements](https://groupdiy.com/threads/api-2503-profile-4804-inductance-resistance.27104/):
  original DCR around 6.8/6.7 ohms; 200–300 mH is a recollection, not
  a confirmed meter measurement. Fabio reproduction measured 1.3 H/8.8 ohms;
  unspecified CineMag sample measured 3.2 H/18.5 ohms. In this reproduction
  equivalent the measured single-winding resistance is used on all four
  windings; confirm individually before claiming an exact unit.
- [CineMag CMOQ-2 datasheet](https://cinemag.biz/output/PDF/CMOQ-2.pdf).
  Distinct steel, mixed and high-nickel variants are **not** interchangeable.
  Its 2:2 input-impedance test at 1 kHz with 604 ohm termination is a useful
  independent cross-check, not proof that the forum sample was a CMOQ-2S.
- [CAPI transformer catalog](https://capi-gear.com/catalog/), Ed Anderson
  reproduction, and [Sowter 9825 replacement](https://www.sowter.co.uk/specs/9825.htm).
  Commercial replacements corroborate the winding configuration but do not
  publish enough individual winding/core parameters for an exact AP2503 model.
- [API TCS 550A specification](https://apiaudio.com/docs/manuals/TCS_user_2016-02-01.pdf#page=36):
  later 550A implementation unequalized ±0.5 dB, 30 Hz–20 kHz.
  This is a published comparison envelope, not the raw measurements of the
  vintage five-frequency unit. [1971 reproduction](https://apiaudio.com/product/550a-50th-anniversary-edition/)
  has a wider published band, so do not conflate the two specifications.

The output contains **R104 47 ohms in parallel with C41** before the transformer.
The old 250 mH/500 uF candidate yielded +0.961 dB at 30 Hz into 600 ohms
and +1.737 dB into 10k. The isolated winding fixture driven from 0.1 ohm
had only about -0.076 dB at 30 Hz with 600 ohms: bass peaking is largely
the interaction of the output coupling network, driver and inductance.
The prior fixture was not a qualified original transformer.

The CAPI BT50 (related 550, not identical 550A) [BOM](https://capi-gear.com/catalog/images/build/BT50/BT50-Main_Rev_B_PCB_BOM.pdf)
lists the 470 uF 6.3 V Vishay MAL202133471E3.
The [021 ASM datasheet](https://www.vishay.com/docs/28325/021asm.pdf)
specifies max ESR 0.850 ohm at 100 Hz, max impedance 0.640 ohm at 10 kHz
and max 10 uA leakage. The named equivalent implements a positive passive
Foster loss network (series bulk C, R, parallel-RC branches) inferred from
rated ripple-current frequency multipliers under constant dissipated power.
At 100 Hz ESR is approximately 0.850 ohm and 10 kHz impedance 0.597 ohm.
The network includes leakage and native thermal noise of loss resistances.
It does **not** claim those limits represent the exact typical specimen,
nor that frequency multipliers are measured ESR or that this is measured
dielectric distortion. Vintage C41's exact marking remains unconfirmed.

Native 30 Hz–20 kHz results relative to 1 kHz, full circuit:

| Winding/cap profile | 30 Hz 600 ohm | Maximum absolute error | 30 Hz 10k | Maximum absolute error |
|---|---:|---:|---:|---:|
| Original recollection 250 mH / 500 uF | +0.961 | 0.961 | +1.737 | 1.737 |
| Fabio 1.3 H / 470 uF loss network | -0.143 | 0.158 | +0.270 | 0.270 |
| CineMag sample / 470 uF loss network | -0.254 | 0.254 | +0.063 | 0.141 |
| Fabio with M6 material candidate | -0.251 | 0.251 | +0.120 | 0.132 |

All values dB. All six refined flat cases meet the published comparison
envelope in this simulation. CineMag 2:2 fixture input impedance is 678.001
ohms at 1 kHz vs specified 680 ohms (0.294% relative deviation); this is an
impedance validation only. Preserve the previous **unmeasured** ~50 uH
shorted-pair leakage and ~8.1 nF capacitance distribution when substituting
measured L/DCR; K is recomputed from Lsc=L(1-K²). Actual leakage, C matrix,
core losses, phase, and hysteresis still require unit-specific evidence.

The opt-in `transformer_profiles.equivalent()` is the working winding/C41
candidate anchored to Fabio's measured 2503 reproduction. Select
`candidate="cinemag_sample"` for the alternative. `material=True` uses
the already implemented M6 material candidate with reciprocal winding loading,
measured DC virgin curve and eddy loss; not an independently calibrated
hysteretic AP2503. These choices are explicitly not substituted into the
previous nominal baseline. For later runtime implementation, use a stateful
bidirectionally coupled magnetic circuit, e.g. the published
[Jiles–Atherton realtime transformer](https://www.dafx.de/paper-archive/details/S76rs5EkqeCL6m2FH0TDaQ)
and [wave-digital transformer modeling](https://link.springer.com/article/10.1155/2011/347645)
approaches, not an isolated output saturation curve. Nonlinear core THD is
not qualified by these AC tests.

## LF shelf

Traced S7C cumulative bank = 90.5, 43.5, 21.5, 14.7, 10 nF; C14
12.5 uF/25 V in return, R27 read as 6.34k, S6C folded resistor ladder.
The S7 and S6 networks remain physical. The original S6C R27 marking
is not sufficiently legible to independently confirm its last digits;
the groupDIY alternative 550_5.pdf attachment could not be retrieved.
[CAPI BT50](https://capi-gear.com/catalog/Build_BT50_Rev_B.php) is a
related 550, not automatically an identical 550A resistor BOM.

Against the [Tokyo Dawn measured-hardware-derived shelf fit](https://docs.tokyodawn.net/slickeq-custom-models-guide/)
(50 curves, 5 frequency detents, boost/cut, 20 Hz–20 kHz):
- Unmodified reference nominal detent gain: 0.42583 dB RMS.
- Diagnostic ONLY: reference rescaled to actual circuit shelf extremum:
  0.09177 dB RMS. Shape close; not a complete gain match.
- The +12 detent is around +13.1 to +13.25 dB. At 200 Hz, the refined
  Fabio/470 uF equivalent has +13.226/-13.246 dB extrema relative to flat.
- R27 ±1% moves boost to 13.159–13.294 dB, insufficient to fix detent.
- The original [1972 brochure](https://www.worldradiohistory.com/Archive-All-Audio/Archive-DB-Magazine/70s/DB-1972-06.pdf#page=2)
  specifies nominal ±12 dB, so do not claim this discrepancy is correct.
  No resistor hand-tuned to a software reference. No gain correction
  curve. More legible original R27/S6C values and measured detent gain
  must be obtained; otherwise this remains an unresolved circuit issue.
  C14 now accepts the same explicit physical capacitor override interface.

## S2 bandpass

The traced network uses C1=6.4 uF, C2=.64 uF, C3=.01 uF, C4=.001 uF
with R13=680, R14=6.8k, R16=560, R17=5.6k, R15=100k and discrete A6.
New explicit per-capacitor overrides are used in tests, not post-EQ filters.
Native filter-in/filter-out ratio normalized at 1 kHz:

| Physical test | Lower -3 dB | Upper -3 dB |
|---|---:|---:|
| Original nominal | 59.87 Hz | 17.383 kHz |
| 6.8 uF / 0.68 uF | 56.40 Hz | 17.366 kHz |
| HP capacitors +20% | 50.02 Hz | 17.337 kHz |
| HP capacitors -20% | 74.52 Hz | 17.456 kHz |
| LP capacitors +10% | 59.77 Hz | 15.832 kHz |
| LP capacitors -10% | 59.96 Hz | 19.279 kHz |

The TDR measured-hardware-derived filter approximation is 50 Hz/17.5 kHz;
API later literature calls it 50 Hz/15 kHz. The upper corner is close to
TDR without changing component values. A physically plausible +20% pair
of HP capacitors gives the target lower corner, but the original actual
manufacturing tolerance and specimen capacitances are unverified. Preserve
nominal values and expose tolerance cases for test, not an invented exact
fit. With the refined output transformer and C41 the same results are
59.869/17382.775 Hz nominal and 50.023/17337.149 Hz at +20%; transformer
change does not hide filter errors. Phase is recorded but not validated
against a vintage measured complex response.

## Reproduction and results

```sh
python circuit_audit.py
# Generate all_curves.npz from the native full-matrix sweep if absent:
python full_metrics.py
python shelf_filter_audit.py
python refine_equivalent.py
```

JSON evidence in full_evidence/audit_transformer_fixtures.json (48 fixtures),
audit_transformer_installed.json (24 full installed profiles),
audit_lf_shelf.json (50 detents), audit_bandpass.json (6 tolerance cases),
and refined_equivalent.json (12 installed cases including 6 tolerance
runs, capacitor complex impedance, 2:2 fixture, and 2 installed BPF cases).
All cases completed. These are actual simulations, not hardware full-match
percentages. Source scans linked instead of redistributed. No change to the
2520 reference or prior model's nominal signal path.
