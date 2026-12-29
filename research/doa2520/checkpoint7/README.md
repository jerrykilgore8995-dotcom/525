# Checkpoint 7 — accepted 2520 loaded study baseline and 550A handoff

**Status: accepted by user for next-stage EQ circuit development.** No circuit
values, semiconductor cards, or passive nonlinearity changed. Preserve the
full existing discrete network. The explicit render_550a_reference() helper
selects the accepted circuit without changing legacy diagnostic defaults.

Evidence from checkpoint 6:
- 1 kHz, +17 dBu, gain 2, ±18 V, Rload=600Ω: 0.00322985% THD+N
  (0.00322974% THD), measured hardware 0.0032% THD+N under a reported 600Ω
  load, +17 dBm, ±18 V. The residual difference of about 0.93% is relative to
  one reading, not overall fidelity; hardware fixture details remain uncertain.
- 600Ω resistive unity-gain 100 mV step: 4/4 native tests for the chosen
  input-pair and compensation topology settled using trapezoidal and Gear
  methods at ±15 and ±18 V. The 600Ω cases recorded 42.3%/53.5% overshoot,
  1.17/0.89µV tail ripple respectively. High-frequency AC peaking is present.
  No claim of unconditional stability under every possible EQ setting.
- Keep the previously measured 1nF-load ringing and external-load-removed
  THD trend as known, nonblocking diagnostics. No modification to force
  agreement under unrepresentative fixtures. Real EQ loading and
  feedback networks become the active application-specific stability tests.
- Steady-state electrothermal 600Ω diagnostic gives 0.00323681% THD;
  potted thermal coupling is unmeasured. Optional per-device temperatures
  remain supported; do not silently use free-air estimates as actual hardware.

## Next: original 1971-style 550A circuit investigation

Start from the documented five-frequency-per-band, original early-1970s
variant. API identifies its anniversary edition as a reproduction of the
original design, with this frequency count. Source:
https://apiaudio.com/product/550a-50th-anniversary-edition/
Matthew Sutton's independent technical audio service archive has legible
550A and 550A-1 schematics and a separate three-transistor buffer schematic:
https://ms-tas.com/api-550-eq-schematics/
The 2004 reissue/modern seven-frequency version is separate; do not mix
revisions when validating the vintage model. Map actual feedback, filter
switch networks, buffers, output transformer winding/load, supply rails
and bypass/filter modes before adopting specific component values. Preserve
all loading interactions and run the same native circuit in context.
No 550A circuit implementation or hardware qualification is claimed yet.
