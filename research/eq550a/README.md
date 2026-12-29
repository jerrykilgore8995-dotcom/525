> **Real-time AP2503 and selected-component EQ checkpoint:** [Circuit and solver validation](REALTIME_CORE_CHECKPOINT.md).

> **User-accepted AP2503 / full 250-setting EQ matrix:** [Accepted EQ checkpoint](ACCEPTED_EQ_CHECKPOINT.md).

> **Latest transformer checkpoint:** [Original winding, magnetic loss and loaded hardware validation](VINTAGE_2503_CHECKPOINT.md).

> **Hardware-only checkpoint:** [Manufacturer curve and magnetic hardware validation](HARDWARE_VALIDATION.md).

> **Latest circuit refinement:** [Output transformer, low shelf and bandpass audit](CIRCUIT_REFINEMENT.md).

> **Latest validation:** [Measured-reference comparison, material candidates and noise/THD checks](VALIDATION.md).

> **Current checkpoint:** the full connected 613-759 research circuit is in [TRACE_NOTES.md](TRACE_NOTES.md). Below is the earlier block-level checkpoint preserved for provenance.

# Vintage 550A circuit research — checkpoint 1

**Not a finished EQ or a claimed hardware match.** The user-approved loaded
2520 baseline is unchanged. This checkpoint builds the traceable hardware
subcircuits of the original 5/5/5-frequency 550A rather than the A-1, current
7-frequency 550A, a 550B, or a digitally fitted peaking EQ. No VST3 yet.

## Primary evidence

- [Vintage API service documentation, PDF pages 3–4, installation and 613-759 schematic](https://funkwerkes.com/web/wp-content/techdocs/MixedProAudio/API-550-Equalizer.pdf).
  Page 2 specifications are **550 non-A**, not direct 550A comparison data.
  Page 3 confirms ±15 V, no gain-trim resistor for unity, high and low input
  and output straps, output capabilities +28/+20 dBm, and pin 11 gain trim.
- [Independent scan, drawing 613-759](https://ms-tas.com/wp-content/uploads/2023/01/550Aschem2.jpg).
- [A3–A6 buffer redraw](https://ms-tas.com/wp-content/uploads/2023/01/API-550A-3-transistor-buffer.jpg).
  The redraw contains a polarity/part-label inconsistency: the Q2 symbol,
  negative-rail collector and complementary emitter-follower bias require
  PNP. The 2N5088 marked in the redraw is NPN. Tested the literal label and a
  2N5087 PNP candidate (manufacturer card); only the PNP candidate buffers.
  Original assembly Q2 marking still requires verification.
- [API 1971 reproduction description](https://apiaudio.com/product/550a-50th-anniversary-edition/).
- [API vintage transformer data](https://durenberger.com/wp-content/uploads/2019/11/APIXFMRS.pdf).
  Four windings with configurable ratios; original schematic shows high
  1:3 and low 1:1 output taps, terminal 4 secondary common.
- [Fairchild 2N5087 model/datasheet](https://www.farnell.com/datasheets/59723.pdf).
- [Fairchild 2N5210 model as distributed in LTspice](https://github.com/mpkopec/ltspice-lib/blob/master/cmp/standard.bjt).
- [Fairchild 2N5210 datasheet](https://www.onsemi.com/download/data-sheet/pdf/2n5210-d.pdf).
- [CAPI BT50 build instructions](https://capi-gear.com/catalog/Build_BT50_Rev_B.php),
  [BT50 topology and historical basis](https://vintageking.com/capi-bt50-eq-500-series-pair-vk01299-used).
  BT50 is based on the original **550**, not a component-identical 550A.
  Useful reference for topology and available hardware, not permission to
  transplant values. [TB550A](https://wiki.diyrecordingequipment.com/projects/tb550a-equalizer/)
  explicitly departs from the original for component availability.

## Implemented physical network checkpoints

- Original 2520 library imported through `render_550a_reference`, no alteration.
- A1/A2 feedback components (separate exposed summing inputs for completing switched networks).
- A3–A6 discrete buffer transistor topology; 39 pF compensation, bias resistors,
  three BJT cards with junction capacitances, nonideal current gain, Early
  effect and charge storage. Candidate 2N5087 input device is explicit.
- Nominal R1/R2/C44 input strapping: 11k series, 7.5k to common, 47p across
  the input. A1 must supply the actual loading in the completed module.
- Original S2 bandpass network: 6.4u, .64u, 680, 6.8k, 560, .01u, 5.6k,
  .001u, 100k return with shunt selector and A6. Includes the R99/R51
  1k/2.2M input in the buffer. 50 Hz–15 kHz hardware specification is reproduced
  approximately in this fixture; not a complete EQ transfer function.
- Physical six gain resistor ladder decks S6A/B, S8A/B, S10A/B, and three
  LF capacitor banks S7A/B/C (switch contact topology, no DSP curves).
- AP2503 four coupled inductors, individually modeled copper DCR with
  copper TCR, optional parallel loss resistance, distributed interwinding
  capacitance, explicit high and low output taps.
- 47-ohm primary coupling-resistor branch in parallel with C41, whose
  exact value is kept required; 250u and 500u are **sensitivity cases**,
  not an asserted BOM. The R106/C47 feedback branch and R76 trim are not
  terminated in the separate output fixture.

## What is **not** qualified

- Inter-deck wiring / actual detent mapping and remaining frequency banks
  including HF/mid and C/D/E deck interconnections, band peak/shelf switching,
  true bypass and feedback summing. The existing high-resolution second scan
  enables tracing; finish that next. Deliberate exception on full EQ render.
- Transformer copper DCR ~6.8/6.7 ohm and ~8.1 nF aggregate capacitance are
  teardown/sample reports, not an exact production spec. L and K are explicit
  unmeasured test bracket values; capacitance distribution is hypothetical.
  The core needs actual B-H, loss and winding characterization. Do **not**
  interpret secondary THD as transformer-generated distortion: the inductor
  network is linear, so it changes the relative harmonics of the driving amp.
  No guessed nonlinear core law.
- No qualified dielectric ESR/distortion values for the new passives yet.
  Native resistor and transistor noise is present; carbon excess noise and
  exact vintage resistor composition must be verified.
- Early transformer sensitivity runs contain both converged results and
  failures (particularly low-level tap floating-winding cases and high-level
  tone cases). These are diagnostic fixtures, not module stability results.
  No changes to 2520 compensation or intentional damping to hide ringing.
- Exact full-module performance, phase, distortion, noise and headroom
  must be compared with hardware after the full schematic is connected.

## Reproduce

From checkout, with existing `research/doa2520` and libngspice:
```
cd research/eq550a
python measure.py
python measure_networks.py
python test_switch_decks.py
```

`evidence/results.json` and `evidence/network_results.json` are numerical
results from the native simulator. The transformer test cases intentionally
span parameter uncertainty. Individual raw waveforms are regenerated locally
rather than checked in; source scans are linked rather than redistributed.

Additional sample evidence: [AP2503 teardown](https://groupdiy.com/threads/ap2503.19680/)
and [AP2503 winding resistance discussion](https://groupdiy.com/threads/api-2503-profile-4804-inductance-resistance.27104/).
These are independent reports, not datasheet tolerance limits.
