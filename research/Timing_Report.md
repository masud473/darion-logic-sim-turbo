# Darion Logic Sim: Comprehensive Timing Verification & Delay Architecture Report

Empirical stress-testing, delay-model analysis, and failure mode differentiation for the Reactor Priority Queue simulation engine.

---

## Executive Summary

The Reactor simulation engine was subjected to a comprehensive 22-topology timing verification and delay stress-testing suite in `tests/test_timing.py --suite topologies`. The suite validates propagation delays, reconvergent fan-out hazards, inertial pulse rejection, setup and hold timing margins, dynamic capacitive loading, and industrial benchmark netlists up to 2,480 gates. A second, independently-checked suite (`tests/test_timing.py --suite extended`, Section 6) establishes how exact the model is, where it deviates from a reference simulator, and where its scope ends.

```
=======================================================================================================================================
EXECUTIVE VERDICT SUMMARY:
  - Timing Failure Modes Reproduced (qualitative)                       : 6
  - Engine Defects Detected by These 22 Topologies (see extended suite) : 0
  - Circuits Passing Functional Spec under Timing Limits                 : 15
  - Analog Physical Boundaries Isolated (SPICE Required)                : 1
  Total Circuits / Topologies Evaluated                                  : 22
  Total Execution Time                                                   : 0.02 seconds
=======================================================================================================================================
```

### Simulator Timing & Verification Rating

| Evaluation Dimension | Result | Technical Assessment |
| :--- | :--- | :--- |
| **Delay Model** | **Exact for its model** | Linear load-dependent delay: intrinsic delay + fan-in port load (`reserved`) + fan-out load (`hitlist.size`). Measured delays equal the formula on all 156 gate/fan-in/fan-out combinations (extended suite A1). Coefficients are fitted to GSCLib 3.0 (180 nm, typical) in picoseconds, for single gates only. An edge to 1 takes 10% longer than an edge to 0, the same for every gate (since 2027-01-02, Section 2); no pin-arc or slew dependence. |
| **Timing-Failure Reproduction** | **Qualitative, at predicted thresholds** | Reproduces 6 canonical timing-failure modes (glitch-clocked DFF, setup/hold overclocking, wave collision, ripple decoder spikes, clock skew race-through, ring oscillator lockup). Thresholds follow from component measurements (for example the T-flip-flop minimum period and the skew race boundary). Not validated against silicon or SPICE. |
| **Benchmark Agreement** | **100% on settled values; event-for-event vs Icarus** | Settled values equal a zero-delay reference on 7 ISCAS-85 circuits up to 2,480 gates (c6288), and the extended suite matches Icarus Verilog gate-level inertial simulation event for event on all nets outside same-tick tie cones. |
| **Inertial Delay Glitch Absorption** | **Verified ($O(1)$)** | Pulses shorter than a gate's delay are discarded in-place via $O(1)$ timestamp invalidation. Rejection threshold swept in extended suite B1. |
| **Test Harness Timing Mechanics** | **Exact at tick resolution** | Clock pulses and input waveforms land on exact integer ticks. One tick is 1 ps; there is no sub-tick resolution. |

---

## 1. Circuit Failure vs. Simulator Defect

In Electronic Design Automation (EDA), confusing a **circuit timing failure** with a **simulator software bug** is a fundamental error. Differentiating them is critical:

| Dimension | Circuit Timing Failure (`HARDWARE FAIL` in the test output) | Simulator Defect (`ACTUAL FAIL`) |
| :--- | :--- | :--- |
| **What Broke?** | **The circuit under test** violates a timing constraint. | **The simulator software** broke in C++/Cython code. |
| **Simulator Role** | Models propagation delays, setup/hold constraints and race conditions, and shows the resulting misbehaviour. | **Software Defect**: Violated discrete-event semantics, corrupted event queues, or mismanaged state. |
| **Zero-Delay Simulators** | Pass these circuits, because they ignore delays. | Would hang, crash or give wrong results. |
| **Hardware Expectation** | A fabricated chip would be expected to misbehave in a similar way (qualitative; not validated against silicon). | A flaw in the simulator code that misrepresents the model. |
| **Fix Required** | Fix the circuit schematic (add pipeline registers, balance clock trees, filter glitches). | Fix the engine code in `reactor/Circuit.pyx` or `reactor/Profile.h`. |

### Why Reproducing Timing Failures Matters

If an engineer designs a sequential circuit with 6 buffers of clock skew, or clocks a feedback loop whose minimum clock period is 348 ticks with a 253-tick ring oscillator:
1. **In a zero-delay simulator:** The circuit reports `PASS`, which hides the problem until the circuit is built.
2. **In Reactor (timed priority queue):** The simulator models load-dependent propagation delays, exposes the hold-time violation, and corrupts the register state.

Reproducing these failures shows that the delay model captures hazards and timing violations that zero-delay simulation cannot see. It is not a substitute for silicon measurement, SPICE, or sign-off timing analysis.

---

## 2. Dynamic Electrical Loading: Fan-In & Fan-Out Degradation

Rather than a fixed delay per gate, Reactor implements a **load-dependent delay model** (intrinsic delay plus fan-in and fan-out terms) directly in Cython.

### Engine Implementation (`reactor/Circuit.pyx`)

From `reactor/Circuit.pyx`:
```python
# Gate delay parameters, in picoseconds (1 tick = 1 ps):
# Index:      0(AND), 1(NAND), 2(OR), 3(NOR), 4(XOR), 5(XNOR), 6(BUF), 7(NOT), 8(PIN_IN), 9(VAR), 10(PIN_OUT), 11(IC), 12(MACRO)
g_delay[:] =  [45,    23,      25,    0,      1,      1,       52,     21,     0,         0,      0,           0,      0]
fi_delay[:] = [4,     4,       16,    19,     30,     30,      0,      0,      0,         0,      0,           0,      0]
fo_delay[:] = [12,    12,      12,    12,     14,     14,      6,      12,     12,        0,      12,          0,      0]
```

The numbers were fitted on 2026-12-23 to the GSCLib 3.0 tables (180 nm, typical): the mean of rise and fall over all input pins, 8.2 fF per reader, 59 ps input slope, fan-out 1 to 8. Mean error against the library was 4% for a single gate (fitted with equal rise and fall, not measured again with the 10% rule); 15% for the earlier unitless numbers at their best scale; the worst case was 30%, a 4-input NOR at fan-out 1.

* **Assumed, because the library has no such cell:** AND above 2 inputs (NAND's slope per input), XOR above 2 inputs, XNOR (same as XOR), and IC pins (12 ps per reader).
* **Whole paths are not more accurate than before** (critical-path ratio to the library varies by 41% between circuits, 40% before), because AOI, OAI, mux and adder cells are split into several gates and drive strength is ignored. See `Failed_Paths.md`.

Event calculation in `reactor/Circuit.pyx`:
```python
delay = self.Global_delay[target.type] + (self.FanIn_delay[target.type] * target.reserved) + (self.FanOut_delay[target.type] * target.hitlist.size)
delay += (delay // 10) * (target.output == HIGH)
calc_time = self.Global_Clock + delay
```

The dynamic delay equation executed on every gate is:
```
fall_delay = Global_delay[type] + (FanIn_delay[type] * fan_in) + (FanOut_delay[type] * fan_out)
rise_delay = fall_delay + fall_delay // 10
```

**Why rise and fall differ (2027-01-02).** With equal delays a pulse going round a loop keeps its width for ever, so a loop that has a stable state could keep switching in timed mode. In 290,271 random looped circuits (4 to 14 gates), cases that passed the wave limit were continued for 50,000 timed events and judged by 300 simulated chips each:

| Cases | Number | Still switching, equal delays | Still switching, rise 10% longer |
|---|---:|---:|---:|
| Every chip settles | 1,536 | 249 | 1 |
| 99% or more of the chips settle | 1,185 | 405 | 21 |
| No chip settles (true oscillators) | 51,785 | 51,785 | 51,785 |

A different but equal rise and fall delay per gate did almost nothing. The 10% is chosen for this purpose, not fitted to the library. Two costs: a high pulse loses the difference at every gate it passes and a low pulse gains it (64 buffers pass a high pulse only above 373 ticks, test B6), and the mean of rise and fall is now about 5% above the fitted value. Data: `scratch/2027-01-02-literature-review/jitter/`.

This has the same linear form as the simplest load-dependent cell-delay models:
```
t_delay = t_intrinsic + (k_in * FanIn) + (k_out * FanOut)
```

Commercial Liberty libraries (NLDM/CCS) additionally index delay by input slew and output load and have measured rise, fall and pin-to-pin arcs. This model does not: it has one fixed rise/fall ratio and no pin or slew dependence (extended suite H6), and the coefficients are one average line per gate type, not a cell table.

### Empirical Proof

* **NOT Gate with Fan-Out = 1:**
  `delay = 21 (intrinsic) + 0 (fan-in) + 12 * 1 (fan-out) = 33 ticks` for a fall, 36 for a rise
  Sinks see a falling output at `t = 33`.
* **NOT Gate with Fan-Out = 8:**
  `delay = 21 (intrinsic) + 0 (fan-in) + 12 * 8 (fan-out) = 117 ticks` for a fall, 128 for a rise
  Unloaded buffers behind a falling output toggle at `t = 169` (117 + 52).

The gate driving 8 loads is **84 ticks slower** (92 for a rise) purely due to fan-out loading in the delay model.

---

## 3. Physical Driver Model: Waves as Physical Transients & State Supersession

In physical hardware (silicon, PCB traces, transistor drains):
1. **A Wire Has Only One Active Potential: "Now" (`V(t_now)`)**:
   A physical wire cannot hold future commitments. You cannot tell a physical wire at `t = 0`: *"Be 1 at t = 10, and be 0 at t = 20."*
   A function generator or driver transistor actively applies voltage at `t = 10`, and pulls it to ground at `t = 20`.
2. **Superseding Old Transient States**:
   Before the next wave, all intermediate logic levels across the circuit are transient. If an input driver transitions again while a previous disturbance is in flight, the active physical driver potential **supersedes** prior transient states. The latest driver state takes physical precedence.
3. **Waves Are Transient Electrical Responses**:
   When an input transitions, electrons charge and discharge downstream gate capacitances. That ripple through logic gates is a transient wavefront in flight.
4. **UI Synchronization at Wave Boundaries**:
   Darion Logic Sim's interactive canvas renders the settled state at the end of each wave. Intermediate logic levels are transient; downstream circuits evaluate and settle before the UI updates the display frame. Sequential pulse sequences (e.g. clock signals) naturally execute as a sequence of waves (as implemented in `run_clock_timed`).

---

## 4. Detailed Breakdown of the 22 Evaluated Topologies

### Category 1: Timing Failure Modes Reproduced

1. **Dynamic Hazard Clock Trigger (Test 7):**
   * *Topology:* Reconvergent fan-out (3 inverters on slow path) driving an AND gate connected to a DFF clock input.
   * *Timing Defect:* Reconvergent delay creates a 102-tick dynamic hazard pulse (1 inverter gives 33 ticks, which is filtered).
   * *Resulting Behaviour:* The pulse exceeds the flip-flop's 60-tick minimum clock pulse width. The clock fires spuriously, corrupting stored memory `Q` from 0 to 1.
2. **Setup/Hold Overclocking Violation (Test 8):**
   * *Topology:* T-Flip-Flop (DFF + XOR feedback), minimum working clock period = 348 ticks over the 6 cycles tested (366 over 40 cycles; with equal rise and fall it was 332 and 350).
   * *Timing Defect:* Driven with an overclocked clock period of 120 or 240 ticks.
   * *Resulting Behaviour:* Feedback data arrives after the clock edge (setup violation). Counter suffers lost/corrupted toggles (`[0, 1, 1, 1, 1, 0]`) instead of `[1, 0, 1, 0, 1, 0]`.
3. **Unregistered Combinational Wave Collision (Test 10):**
   * *Topology:* ISCAS-85 `c432` (203 gates, longest structural path = 1369 ticks).
   * *Timing Defect:* Vector 1 injected at `t = 450` ticks without pipeline registers while Vector 0 is still in flight.
   * *Resulting Behaviour:* Fast paths of Vector 1 overtake slow paths of Vector 0. Output sampled at `t = 1350` yields `[1, 1, 1, 1, 1, 1, 1]` instead of `[1, 0, 1, 1, 0, 0, 0]`.
4. **Asynchronous Ripple Counter Decoded Bus Glitch (Test 12):**
   * *Topology:* 2-bit asynchronous ripple counter with a buffered second-stage clock, driving a 2-to-4 decoder (without the buffer the skew is shorter than the decoder delay and is filtered).
   * *Timing Defect:* When counting 1 -> 2, Q0 falls before Q1 rises due to flip-flop propagation delay.
   * *Resulting Behaviour:* A transient false state `(0, 0)` persists long enough that Channel Y0 emits a false 163-tick pulse on the bus, momentarily double-selecting bus lines `[0, 1, 0, 1]`.
5. **Pipeline Clock Skew Race-Through (Test 13):**
   * *Topology:* 2-stage shift register with 6 buffers of clock skew on DFF2's clock line.
   * *Timing Defect:* Clock edge arrives at DFF2 after DFF1 has already latched and presented its new output.
   * *Resulting Behaviour:* Hold time violation causes data to race through two pipeline stages in a single clock cycle (`Q1 = 1, Q2 = 1`).
6. **Ring Oscillator Natural Overclocking Lockup (Test 16):**
   * *Topology:* 3-gate ring oscillator (natural period = 253 ticks) driving a T-Flip-Flop (minimum working clock period = 348 ticks).
   * *Timing Defect:* The ring oscillator's frequency exceeds the sequential feedback bandwidth.
   * *Resulting Behaviour:* Counter skips edges and outputs `[0, 0, 1, 1]` instead of `[1, 0, 1, 0]`.

---

### Category 2: Functional & Timing Specification Met (Settled Values Match the Zero-Delay Reference)

1. **Inverter Chain Propagation Delay (Test 1):** 4-stage NOT chain propagates sequentially in 175 ticks (falling stages 45 ticks, rising 49 with the load of the probe buffers, the final rising stage 36); probes confirm discrete step delays.
2. **4-Bit Ripple Carry Adder (Test 2):** Full carry-chain ripple latency verified; sums settle to `[0, 0, 0, 0]` with Cout = 1.
3. **Dynamic Hazard Glitch Detection (Test 3):** Reconvergent AND gate captures transient 102-tick pulse, cleanly settling to static 0.
4. **Static-1 Hazard MUX 0-Dip (Test 4):** 2-to-1 MUX captures transient 168-tick 0-dip during select line transition, settling to static 1.
5. **SR NOR Latch Pulse Filtering (Test 5):** Rejects sub-threshold pulses (< 51 ticks); sets cleanly on valid pulses (>= 51 ticks).
6. **Master-Slave DFF Clock Width (Test 6):** Sub-threshold clock pulses (< 60 ticks) are rejected; valid pulses (>= 60 ticks) latch data.
7. **ISCAS-85 Benchmark Suite (Test 9):**
   * `c17` (13 gates): Max latency 162 ticks — 100% bit-exact match across 20 vectors.
   * `c432` (203 gates): Max latency 979 ticks — 100% bit-exact match across 10 vectors.
   * `c499` (275 gates): Max latency 1090 ticks — 100% bit-exact match across 10 vectors.
   * `c880` (469 gates): Max latency 1090 ticks — 100% bit-exact match across 10 vectors.
   * `c1355` (619 gates): Max latency 1463 ticks — 100% bit-exact match across 10 vectors.
   * `c1908` (938 gates): Max latency 1571 ticks — 100% bit-exact match across 10 vectors.
   * `c6288` (2,480 gates, 16-bit multiplier): Max latency 5482 ticks — 100% bit-exact match across 5 vectors.
8. **Wave-Synchronized Multi-Pulse Transitions (Test 11):** Sequential wave pulses propagate and settle bit-exact before UI frame boundaries. Because intermediate states within a wave are transient, new driver states supersede older transient states, and each wave settles completely before the next wave begins.
9. **Latch Simultaneous-Release Tie-Break (Test 14):** There is no metastability model. A symmetric latch released at one tick is resolved deterministically by gate allocation order (`gate_loc`), so the winner depends on creation order. A reference simulator with equal delays (Icarus) oscillates instead (extended suite H3).

---

### Category 3: Analog Physical Boundaries (SPICE Required)

1. **Capacitive RC Charge Integration (Test 15):**
   * *Discrete-Event Model:* Memoryless inertial delay drops sub-threshold pulses independently, providing clean digital noise filtering.
   * *Analog SPICE Domain:* A high-frequency pulse train continuously injects charge into load capacitance (`Q = C * V`), gradually crossing the switching threshold voltage (`V_th`). Continuous RC differential equations are outside discrete-event simulation scope.

---

## 5. Verification Execution Instructions

To execute the complete 22-topology timing verification suite:

```bash
python tests/test_timing.py --suite topologies
```

### Verified Runtime Metrics
* **Total Execution Time:** 0.02 seconds (20 milliseconds).
* **Memory Footprint:** Priority queue memory stays bounded (including synchronous draining of clock variables, which pops expired `time_limit` entries; no growth over 6×10⁶ clock toggles in `tests/test_timing.py --suite extended`, case H5).
* **Exit Code:** 0 (Clean exit, zero unhandled exceptions).

---

## 6. Extended Verification (`tests/test_timing.py --suite extended`)

```bash
python tests/test_timing.py --suite extended          # about 11 seconds; add -k E to run one tier
```

48 cases in tiers A to H. Every expectation is derived independently of the engine: the documented delay formula, a pure-Python reference simulator, Icarus Verilog gate primitives with the same per-gate delays, and structural path sums or static timing analysis. Four deliberately broken engine builds (inertial rejection off, fan-out term dropped, same-tick order reversed, the old `inputlimit` fan-in term) are each caught by the suite.

### What is established

* **Delay formula:** exact on 156 gate-type x fan-in x fan-out combinations: falls equal the formula, rises the formula plus 10%.
* **Structures:** ripple-adder latency equals the structural path sum and is exactly linear in width (4 to 64 bits); ring-oscillator period is exactly linear in stage count and load; Kogge-Stone scales logarithmically.
* **Benchmarks:** 108,228 committed events on ISCAS-85 equal the reference simulator exactly; 45,024 were also compared event for event with Icarus on nets outside same-tick tie cones. ISCAS-89 s27, s382 and s1423 match the zero-delay reference above sharp minimum clock half-periods of 400, 600 and 1200 ticks (coarse sweep).
* **Flip-flop timing:** one sharp capture boundary per polarity (setup 12 and 48 ticks for D rising and falling); clock-to-Q is flat and then rises one tick per tick of D lateness near the boundary (time borrowing).
* **Composition:** the toggle flip-flop minimum period (298 ticks) equals `(cq_r + cq_f + d_loop rise + d_loop fall + K_r + K_f) / 2` from separate component measurements, and the clock-skew race boundary matches its prediction at all 15 skew values.
* **Glitch activity:** committed transitions per functional transition are about 14x on c6288 versus about 1.0 to 2.1x on the other ISCAS-85 circuits.
* **Memory:** the synchronous drain no longer grows the `time_limit` queue (fixed; verified by case H5).

### Known deviations and limits

* **Same-tick tie-break:** when two different nets change in one tick, the engine applies them in `gate_loc` order, a deterministic stand-in for physical skew. An evaluate-once-per-tick reference (and Icarus) can differ: at least 26 of 92,824 random ISCAS vectors on c1908, c2670 and c3540 (test F2; once per tick explains every one listed), and 1 of 106 tie-free random circuits. Settled values are always correct. A pulse exactly as wide as a gate's delay is likewise accepted or rejected by allocation order.
* **Changes in the same tick (B8): a property of the model, not a defect (decided 2026-12-25).** The engine applies two changes of one tick one after the other, as if one came just before the other.
  - *Why this is reasonable:* two real signals never change at exactly the same moment, and a gate output that is still on its way can be affected by the next input change. The state between the two changes is a real transient, and the last state is the one that settles.
  - *Example:* an OR gate with a 75 ps rise delay; `a` rises at 10, then at 15 `a` falls and `b` rises. Output rise, by how much later `b` rises than `a` falls:

    | `b` later by | Icarus | Darion |
    |---:|---:|---:|
    | 0 ps | 85 | 85 or 90 |
    | 1 ps | 91 | 91 |
    | 2 ps | 92 | 92 |

    90 means "`a` changed first", 85 means "`b` changed first". Icarus evaluates once per tick, so it always gives 85 for an exact tie.
  - *What it affects:* only the time of a pending output, by up to one gate delay. Settled values of loop-free circuits were right in every test. A synchronous 4-bit counter with random clocks and resets differed from Icarus in 8 of 582 runs, by up to about 70 ps, with equal settled values.
  - *Limits:* the order within a tick follows the gate number, so `optimize()` can move such a time (an AND changed at 53 or at 103). A net on two pins of one gate counts as two changes although it is one wire: XOR(a, a, b) then rises at 120 instead of 115 (test B8, listed as a limit). A reset released exactly on a clock edge can change a count; real flip-flops are unpredictable there as well.
  - *A simplification shared with Icarus:* a cancelled change starts its full delay again. A real output continues from the voltage it has reached.
  - *If an exact tie ever has to match Icarus:* apply all changes of a tick, then evaluate each gate once. The reference model's `tick_atomic` mode does this and matches Icarus in all 8 runs.
* **The 10% rise rule, checked 2027-01-02** (`scratch/2027-01-02-audit/algo/`, 5,634 random circuits handed over to timed mode, 300 chips with random delays each). Runs still switching with equal delays and with the rule: where every chip settles 33 -> 0 of 183; where at least 99% settle 37 -> 1 of 122; where none settles, all 5,024 still run, which is right. It never settled in a state no chip reaches. That unequal rise and fall delays change the width of a pulse is textbook knowledge (Abramovici et al. 1990, pp. 52-53); the rule is a choice, not a measurement of silicon.
* **Linear load model:** one fixed rise/fall ratio for all gates, no pin-to-pin or slew dependence, and coefficients fitted to single library gates only (Section 2).
* **Three ISCAS-89 circuits (s420, s5378, s9234) looked different from Icarus in the timed benchmark; explained 2027-01-02, no error.** They have no reset, so some flops never get a known value in Icarus (32 of 33, 11 of 407 and 122 of 461 pins end as X), and the benchmark counts an X as "not equal". No pin was 0 in one and 1 in the other. With Icarus started from Darion's own state every pin was compared after every step: 763,110 values, 0 wrong, with today's 10% rule. A gate changed on purpose was reported in all three. Files (local): `scratch/2027-01-02-timed-iscas89/`.
* **These delays are for the timed mode only.** The new gate order planned for `optimize()` (`Sweep_Methods.md` section 18) also uses arrival times, but with 1 step per gate: with the delays of Section 2 on the loop gates, 176 of 4,810 self-clearing counter runs were wrong.
* **No analog behaviour:** no metastability, no RC charge integration (Test 15), no wire delay.
* **Capacity:** gates support up to 255 inputs (enforced by the engine: `Gate.setlimits` rejects larger sizes and the JSON loader raises; test H1); **since 2026-12-24 simulated time is 64-bit (about 213 days; test H4)**; before that it was 32-bit and ended at 2^32 ticks, 4.29 ms (about 2.1 million cycles of a 2,000 ps clock; 1.2 s of `run_clock_timed` on a 4-bit counter). **The old 32-bit rollover was not safe (2026-12-23, `wrap3.py`, `wrap4.py`):** with a clock edge 0 to 899 ps before the limit, a 4-bit synchronous counter was wrong for 43 of 900 offsets and never settled for 57, a mod-10 ripple counter 178 and 170; when the circuit is idle at the limit nothing goes wrong. With the real clock object, scheduling the next edge raises an ignored `OverflowError` (`complete_task`) and the clock stops; a clock with both phases 0 does not advance simulated time. **Fix, tested in a scratch copy (2026-12-23, `scratch/2026-12-23-time64/`) and in `reactor/` since 2026-12-24:** with 64-bit time (about 213 days in ps) the same 2,700 offsets give 0 wrong and 0 unsettled, 11,200 shifted runs of 7 counters give identical traces, and event counts match the 32-bit engine row by row on 5 circuits. Time against 32-bit (geometric mean, 17 circuits): 1.05x with 64-bit alone, 0.94x with a branch-free `Task` compare added (0.88x with that compare on 32-bit). Large circuits gain less: vga_lcd 1.17x, des_perf 1.02x. **Best version (`reactor64c`): time and location compared as one 128-bit number, 0.80x** (vga_lcd 0.95x), same checks, 0 wrong. An 8-byte event with a wrapping 32-bit key (`reactor64m`) reaches 0.74x but fails when two waiting events are 2^31 ps or more apart. Measured cause: branch misses per event fall from 3.96 to 1.6 (c6288) and 1.07 to 0.32 (vga_lcd).
* **Hierarchy:** an IC's pin gates add delay (the IC form of the D-FF has a clock-to-Q 52 ticks slower than the same flop built from plain gates).

### Counters and reset glitches (2026-12-23, `scratch/2026-12-23-counter-timing/`)

Measured with equal rise and fall delays. With the 10% rule of 2027-01-02 a smaller check was made: 26 self-clearing ripple counters (mod 3 to 31, six-NAND flops, 4 wirings) run fully in timed mode, 1,040 runs, 0 wrong, the same as with equal delays. The numbers below were not repeated.

Seven counters built from the gate-level DFFSR IC (4-bit synchronous and ripple, mod-10 and mod-6 ripple with self-clear, mod-10 synchronous with asynchronous and with synchronous clear, Johnson). All count correctly. In 2,100 random runs (clock period, reset times, half of the resets released next to a clock edge) every gate change equals the reference model and the recorder equals the true changes of the probes. In the wider run of 4,200, Icarus agrees in 4,074 of the 4,082 runs without same-tick ties; the other 8 are the case above. With one gate delay changed by 1 ps in the reference, the comparisons fail, as they should.

- **Are same-tick changes ever wrong? (`ties.py`, `edge.py`, gate-level flops, ties included.)** Six ISCAS85 circuits (c17 to c7552, 40 vectors, slow and with a new vector while still switching): settled values equal plain logic and Icarus every time, in three gate orders. The time of 0-1.5% of the gate changes differs from Icarus, 7% on c1355 (many equal XOR paths); `optimize()` moves up to 0.33%. Counters, 2,100 random runs, half of the resets released next to a clock edge: repeats are identical; 7 runs differ from Icarus in some gate at a check time, 4 of them in the count. In those 4 the reset ends on the exact tick where the flop decides: 1 ps earlier or later both tools agree, and the two sides give the two different answers. In 4 runs `optimize()` changed a value at a check time.
- **Self-clear glitch (expected):** the mod-10 ripple counter shows the count 10 for 424 ps before it clears.
- **DFFSR glitch (flop design), fixed 2026-12-25 in `DFFSR_gate.json`, test C9:** before the fix, with reset held low and D = 1, every rising clock edge puts a 151 ps high pulse on Q. RN and SN do not reach the two gates that drive the output latch. Icarus shows the same. Feeding RN into the gate that drives Q, and SN into the one that drives QN, removes it (reset side tested; counts still right).
- **Probes:** a probe delays by 52 ps and hides pulses of 52 ps or less.
- **Diagram zoom:** `MIN_PPT` = 0.25 shows at most about 4,000 ps in 1,000 pixels and the default 16 about 60 ps, set before the delays were in ps.

### Claim boundary

Supported: an exact, deterministic, load-dependent discrete-event delay simulator that agrees with Icarus gate-level inertial simulation, and reproduces hazards, setup windows, minimum clock periods and clock-skew races at their predicted values.

Not claimed: agreement with real silicon or SPICE, path delays calibrated to a cell library, sign-off-quality timing, or analog and metastability behaviour.
