# Design notes: macros, packed hitlists, clock pacing, the 512-row method

**Current work: section 6, the 512-row method** (author's decision, 2026-12-31). Section 5 is abandoned and kept as a record.

Design decisions and the measurements behind them. Numbers are in `Claims.md` and `Benchmark/`.

## 1. Macros (in `reactor/`)

A macro is a native block that stands in for a gate-level subcircuit (kinds so far: `dff`, `dffsr`). It reduces size (a gate-level DFF is 10 gates), gives glitch-free evaluation, and keeps every state readable through the API. Measured: macro flops against gate-level flops make rx-prop 1.37x (ITC99) to 1.63x (ISCAS89) faster by suite, with 0 mismatches against Icarus on all suites.

**Pieces**

| Piece | What it is |
|---|---|
| macro gate | `MacroGate(Gate)`, type `MACRO_GATE_ID = 12`, `TOTAL = 13`. Holds `kind`, `outs`, and the core pointer in `hitlist.data` (`size = 0`, `capacity = 0`, so the loops never walk it). |
| inputs | Ordinary edges from the sources into the macro gate, in pin order. |
| output pins | The IC's own `IC_OUTPUT_PIN` gates with no source, written directly by the core. `connect` refuses a macro gate as a source and the pins as targets. |
| `MacroCore` (`reactor/Macro.h`) | C++ base class: `n_in`, `n_out`, input and output locations, `memory[]` (each input's value at the previous evaluation), `changed[]`, `init`, virtual `eval(G, self)`, `reset()`. Adding a kind is one subclass and one table entry (`MACRO_KINDS`, `make_core`). |
| packaging | `make_macro(kind) = load_ic(macro_map(kind, init))`: an ordinary IC (input pins, macro gate, output pins) that the UI draws as a block. `DFF.json` (init 0) and `DFFSR.json` (init X) are macros; `*_gate.json` keep the gate-level flops for tests. |

**Behaviour**
* **Dispatch.** One type test per pop (not per edge) in `propagate`, both phases of `sweep` and `complete_task`. The engine sets the macro gate's output to `MACRO`, calls `m.eval(...)`, counts the changed output pins in the evaluation count, and queues them. Cost for circuits without macros: one never-taken branch per popped gate (measured within 0.3% of the previous build).
* **Queueing on every input change.** The engine queues a gate when `evaluate()` returns a different output from the stored one, and for a macro gate `evaluate()` only reflects the parity of the inputs equal to 1, so a change such as unknown to 0 does not alter it. Before each core call the engine therefore stores `MACRO` (= 3, defined next to `UNKNOWN = 2` in `Const.pxd`) in the macro gate's output. `evaluate()` produces only 0, 1 or 2, so the next input change differs from the stored value and the macro is queued again; the core compares its inputs with `memory`. The value has to differ from 2 as well, because the engine writes 2 into a target whose source went unknown: with `MACRO = 2` an input going unknown no longer queues the macro (tested). Storing before the call matters for speed: the same store after the call cost 1 to 3.5% on circuits without macros through code generation, before the call 0.
* **Alternative measured and not adopted.** A per-edge `force` byte (in the unused bytes of `Profile`) that ORs into the queue test works equally well but costs 6 to 10% on every circuit, including those without macros. The flags-bit variant tested on the target cost 4 to 8%.
* **Edge detection and the shift-register race.** Outputs are visible as soon as the macro gate pops. A core detects the clock edge from the current clock value (`memory[CK] == 0 && ck != 0`) and samples D from `memory`, the value at its previous evaluation, so flops clocked by the same edge all sample before any of them changes. With the current D instead, a shift chain matched the gate-level flop in 8 of 16 runs (sweep). Limit: a data change in one wave and the clock edge two or more waves later samples the new data, as in a zero-delay gate-level netlist.
* **Unknown values and power-up (decided 2026-10-26).** A DFF (no reset pins) starts at 0 on its first evaluation (`q.output == 1`); a DFFSR keeps an unknown Q unknown until a clock edge or an asynchronous input loads it. There is no separate start-up step and the `init` value stored in the circuit files is no longer used by the cores. At the clock edge the DFF core samples D as it is (an unknown D gives an unknown Q); the DFFSR core samples an unknown D as 0 (`memory[D] == 1`). Reasoning: a flop that can be reset is expected to be, while a flop with no reset pins has no other way to get a defined start and so behaves like an FPGA register with a defined initial value. Verified against Icarus on the tv80 Z80 workload (0 of 1,278,872 compared bus bits differ) and on b07, b14, b15, b17, b20, usb_phy, aes_core, wb_dma, mem_ctrl, pci_spoci_ctrl, sasc, spi and i2c. Variants measured and not adopted: starting every unknown Q at 0 (the gate-level flop resolves to 0, as does Verilator by default) leaves the tv80 program correct but 223,618 of 1,278,872 bus bits differ from Icarus from half-cycle 25, because Icarus keeps non-reset flops at `x` until they are clocked; and sampling an unknown D as unknown in DFFSR leaves mem_ctrl with 181 (propagate) and 124 (sweep) mismatches against Icarus, which the `== 1` line avoids (investigated 2026-10-25, cause still open: all mismatches fall on the first vector after the reset phase, on control flops Icarus holds at 1 and Darion at unknown or 0; during the reset phase no gate is unknown although the standard rule gives a known value from its current inputs, and propagate and sweep agree on every named net under the benchmark runner's stimulus). Real hardware powers unreset flops up to arbitrary values, 4-state simulators start them at `x` and Verilator at 0 or random (measured 2026-10-25), so no single start value is the real-world answer and an unknown/zero/random setting remains an option (`TODO.md`). Against Verilator (2-state, every flop starts at 0; state compared from vector 50, `verify_state.py`, propagate and sweep identical, 2026-10-26) the plain-DFF-at-0 rule gives 0 mismatching bits on b07, b14, b15, b17, b20, usb_phy, pci_spoci_ctrl and spi, and 242,517 (sasc), 319 (i2c), 4,968 (aes_core), 1,347,708 (wb_dma), 5,662,016 (mem_ctrl); starting every unknown Q at 0 gives 0 on sasc and i2c and 2,825, 174,524 and 180,000 on aes_core, wb_dma and mem_ctrl. None is exact on those three designs (not investigated; wb_dma has a known uninitialized register).
* **DFFSR.** RN = 0 resets and wins over SN = 0; otherwise SN = 0 sets; otherwise an unknown RN or SN gives an unknown Q; otherwise a rising clock edge loads the D stored while the clock was low (an unknown D loads 0). A clear or set also takes over the stored D (4.5, since 2026-12-31). Compared with the library cell `DFFSRX1` in Icarus over all 81 combinations of previous Q, RN, SN and D in {0, 1, unknown} (measured 2026-10-25), the macro differs in 18: the cell uses a "possible outcomes" rule for an unknown RN or SN (the result is known if every outcome agrees, for example D = 1 with RN = 1 and an unknown SN gives 1), and gives unknown for an unknown D; the macro gives unknown or 0 there. A version that implemented the cell's rule (75 of 81 equal) was written and removed because no design check depends on it: tv80 and the 13 IWLS designs give identical results with and without it, and the cases only occur briefly at power-up.
* **Sort and optimize.** Macro gates are collected during `_topological_sort`; `sync_core` refills the core's locations afterwards. `build_ic` keeps a macro's output pins (retyped to `BUFFER`).
* **Locations, not pointers, inside the core,** so the gate-vector growth in `Store.get` needs no fix-up.
* **Timed mode.** The macro gate's delay is 0 (`Global_delay[MACRO]`, arrays sized 13); the dispatch exists in `complete_task`.
* **Sweep and macro flops.** A macro's Q writes are back edges (the Q pins are roots placed before the macro gate), so 28 to 38% of sweep's evaluations on b15, b17 and s38584 run through the propagate fallback.
* **Evaluation counts.** `eval_count` includes the output pins a macro changed (two per flop change), in all three modes, so macro designs report 0.4 to 4.4% more evaluations than before in propagate.

**Verification (2026-10-25):** integrity 28,265 passed; timing suites unchanged; state against Icarus 0 mismatches in propagate and sweep on b07, b14, b15, b17, b20, usb_phy, aes_core, wb_dma, mem_ctrl, pci_spoci_ctrl, sasc, spi and i2c; macro flops against the gate-level `DFF_gate.json` and `DFFSR_gate.json` from power-up in toggle, ring, Johnson, swap and counter circuits (10 of 10 identical), plus DFFSR single flop, shift chain, ring and counter scenarios (16 of 16 identical each); unknown-clock cases; 0 wave-limit hits on 12 macro designs from power-up; an oscillating ring clocking macro flops behaves the same as before.

**Known differences from the gate-level flop (not resolved).** After an input pin is disconnected or a neighbouring flop is hidden, the gate-level flop turns unknown (its gates propagate X through held state) while the macro keeps its state. Cutting RN or SN makes the macro Q unknown until the pin is reconnected and then resolves to 0, whereas the gate-level flop keeps clocking. An unknown clock currently counts as a rising edge (`ck != 0`). A read of the macro gate's own output returns `MACRO` (3).

**Decisions and rationale:** C++ virtual `eval`, not Python (no GIL in the loop); not inherited from IC (a macro is a gate, the IC only packages it); no separate output type (IC output pins); no library UDP emulation (a plain DFF kind, verified against Icarus instead); no seeding at start.

**Not built:** combinational macros, RAM/ROM, bus multiplexer, high-impedance values, UI drawing of macros, macros inside user-created ICs (`build_ic` keeps the macro in simple cases; nested save and load is untested).

## 2. Packed hitlists (in `reactor/`)

After `optimize()` reorders the gates, every gate's fan-out list is copied into one block in gate order, so a wave walks the edges in memory order.

* **Ownership is carried by the sign of `capacity`** (`int32_t`): positive means the list's own malloc'd array with that many slots (freed with the list, grown by realloc); negative means a slice of the packed block with `-capacity` slots (never freed; appends after removals stay inside the slice, and when it needs more it mallocs a new array, copies and turns positive); zero means no storage (empty, or a macro gate's core pointer with `size = 0`). `slots()` returns the slot count for either sign. Removing an edge only lowers `size`; repacking in the next `optimize()` returns the memory. `uint32_t` sizes stay (vga_lcd's clock fan-out is 33,833).
* **Earlier encoding and the bug it hid.** The first version marked a slice with `capacity == 0` and `size > 0`. `grow()` then sized the new array at 2 entries regardless of the slice length, so any edit after `optimize()` that added an edge to a gate with two or more fan-outs overflowed the heap (found with AddressSanitizer in the edit fuzz, 2026-10-25). The signed capacity removes the ambiguity.
* **Mechanism.** `pack_gate` in `reactor/Profile.h`; the block is `Circuit.edge_block`, created only in `optimize()`, freed after the old gate vector is cleared, and by `clearcircuit` and `__dealloc__`. The gate struct (24 B), `Profile` (16 B) and the hot loops are unchanged.
* **Result.** The packed edge store is 1.5 to 1.75x smaller (no malloc headers or rounding). On a clean heap the old `optimize()` already placed lists almost in order by accident (97 to 100% adjacent), so the speed gain is 1.03 to 1.09x there; on a fragmented heap 1.27x (vga_lcd up to 1.61x). On real netlists scaled past the L3 size the gain peaks near the cache size (1.1 to 1.3x, DRAM fills down 1.3 to 2.4x at identical instructions and branch behaviour). Details in `Benchmark/9700X.md`.
* **Tests (2026-10-25).** Random acyclic circuits optimized and then edited (edges added until lists outgrow their slices, a second `optimize()`) match an unoptimized twin in 240 of 240 comparisons, with no AddressSanitizer errors. With disconnects added, 26 of 240 runs differ on this build and on the build before the capacity change; the cause is partially unknown inputs (section 2b).
* **Also found and fixed:** `Circuit.generate()` kept a pointer into the gate vector across `getcomponent()` calls; loading a second large netlist into one circuit crashed. It now indexes the vector each time.

## 2b. Connect and unknown sources (fixed 2026-10-25)

`Gate.connect` calls `process()` on a source whose output is unknown, which recomputes it (for example a NOR of an unknown and a 1 becomes 0) and wrote the new value without notifying the source's other targets. Those targets kept their old unknown output although all their inputs were known. `Circuit.connect` now propagates from the source as well when its output changed. Found with an invariant check on random circuits (a fully connected gate with known inputs must hold its function's value): 57 to 58 of 60 circuits violated it before the fix, in propagate and sweep, optimized or not; 0 of 200 after. The fix is independent of layout, so it also explains the earlier difference between optimized circuits and their unoptimized twins after edits.

Remaining differences between an optimized circuit and its unoptimized twin after disconnects (about 7% of runs): every one starts at a gate with an unknown or disconnected input. A gate whose source goes unknown is set to unknown without evaluation, while a later evaluation triggered by another input counts an unknown input as not equal to the seed (optimistic), so the output of a partially unknown gate depends on which input changed last, and that order differs between layouts. Gates whose inputs are all known always agree. Measured over all 54 combinations of six two-input gate types and inputs in {0, 1, unknown}, each reached from every start state in both orders (propagate and sweep identical; the reference table matches Icarus in all 54 entries): the 30 combinations with both inputs known or both unknown are correct and path-independent; the 24 combinations with exactly one unknown input depend on the path. In 16 of them Darion can give a definite value where the standard 4-state result is unknown (AND(1,X), OR(0,X), NAND(1,X), NOR(0,X), every XOR and XNOR); in 8 it can give unknown where the standard result is definite (AND(0,X), OR(1,X), NAND(0,X), NOR(1,X)). The standard result is among the possible outputs in every case. The optimistic evaluation is deliberate (author, 2026-10-25). Unknown is a debugging marker, not a hardware value, and a gate with some known inputs evaluates from the known ones so that cross-coupled latches, and therefore gate-level flops, start from design mode. Measured against Icarus (4-state, standard rules): a NAND SR latch with S = R = 1 from power-up stays Q = x, QN = x, and a toggle flop built from two NAND D latches stays x through four clocks; in Darion the same latch resolves to Q = 0, QN = 1 (propagate and sweep) and the gate-level flops run. Any rule that makes a gate with one unknown input unknown (the standard controlling-value rule for the cases without a controlling value, or "any unknown input gives unknown") would leave these loops unknown, as Icarus does. The path dependence is the part to resolve: a source going unknown forces the target to unknown without evaluation, while a later evaluation triggered by another input resolves it. Wrong paths in the 24 one-unknown combinations, 204 of 972 against "any unknown gives unknown" and 212 of 972 against the standard rule; neither is the intended rule, so these numbers only size the order dependence. Options and constraints are in `TODO.md`.

## 2c. IC file loading (fixed 2026-10-25)

`Circuit.get_ic` indexed `crct[LOCATION]` on any JSON file without checking its length, and `reactor/` is compiled without bounds checks. Loading a plain circuit file with fewer than three gates as an IC (the IO test `test_load_circuit_as_ic`, one NOT gate) therefore read past the end of the list, and the garbage it found sometimes looked like a list, after which `IC.configure` reserved a map of that garbage size (`std::bad_alloc`, 140737488355213 buckets, or a segmentation fault). The outcome depended on the heap layout: the committed code passed this test every time until additional tests changed the layout, and then 18 of 30 integrity runs aborted (found with `gdb` catching the throw and dumping the Python stack). `get_ic` now returns `None` unless the file is a list with at least `MAP + 1` entries, `crct[ID]` is the IC id and `crct[LOCATION]` and `crct[MAP]` are lists. Integrity runs afterwards: 40 of 40 plain and 10 of 10 under `MALLOC_PERTURB_` pass. The IO test now asserts that the result is `None` and that nothing was raised.

## 3. Gate order for the sweep

The design and its evidence are in `Sweep_Methods.md` (sections 12 to 18). Rules any order must follow:

* `optimize()` runs no simulation, so the order comes from the wiring only.
* It must not depend on IC names or on ICs, and has to work for flops built from plain gates.
* Loops without a 2-gate latch must be cut as well.
* Dense, uniformly clocked arrays (LFSR, Johnson counter, latch counters) were 3 to 26% slower under an earlier order. Check them.

## 3b. Clock pacing: slices, scale and anchors (in `reactor/`, 2026-12-25)

How timed mode shows a running clock at the speed the user chose, without freezing the window. Code: `run_slice` and `task_manager` in `Circuit.pyx`. The method is known from game loops and real-time simulation; it is described here because the reasons are not visible in the code.

**The problem.** There are two clocks. *Engine time* (`Global_Clock`, in ps) moves only when events run. *Real time* (`now_seconds()`) moves by itself. A visual simulator has to keep them in step, or nobody can follow the circuit. The engine also shares one thread with the window, so while it works, nothing is drawn.

**The slice.** `run_slice` works for at most 4 ms and returns; `task_manager` then sleeps for at least 1 ms, and the window draws and handles clicks. `run_slice` never waits and `task_manager` never works (except when no clock runs, see below).

**The scale turns engine time into real time.** Engine time is in picoseconds, real time in seconds. Nothing links them until a rate is chosen:

    pace_scale = DELAY / cycle        real seconds per ps; DELAY = 1 / watch speed, cycle = HIGH + LOW of the fastest clock

With a 10,000 ps cycle at 10 cycles/s, 1 ps lasts 0.00001 s on screen, so a flip every 5,000 ps comes every 0.05 s. The scale is what makes a flip *wait*. With a scale of 0 every flip is due at once and the engine runs as fast as it can, so the watch speed means nothing. It changes only what is seen: the order and the engine times of all events stay the same.

**The anchor says where to count from.** The scale converts a length of time, not a moment. `anchor_engine_time` and `anchor_real_time` are one moment written on both clocks:

    due = anchor_real_time + (task.time - anchor_engine_time) * pace_scale

`due` is the earliest real time at which a flip may run, not a deadline. Every flip is measured from the anchor and not from the previous flip, so small delays in waking up do not add up. A new watch speed or clock delay sets a new anchor; otherwise the new rate would also apply to the time already passed.

**The three checks, at every clock flip**

| Check | Meaning | What happens | Keeps |
|---|---|---|---|
| `now > end` | the 4 ms are used up | return 0, go on in the next slice | the window alive |
| `due > now + 0.001` | the engine is ahead | return the time left, sleep | the chosen speed |
| `now > due + 0.25` | the engine is far behind | move the anchor to now, run the flip | the clock watchable |

Between the last two (up to 1 ms early or 0.25 s late) the flip simply runs, so small delays are caught up. Gates never wait: they react as soon as they reach the front of the queue. Between flips the 4 ms are checked every 64 events.

**Why the anchor has to move.** After a freeze many flips are overdue. With the old anchor none of them waits, so they fill the slices one after another. The window draws only between slices and shows each gate's latest value, so the user sees one jump instead of the steps. A counter goes from 5 to 15 and the simulator has lost what it is for: showing the change. If a circuit is always too heavy for the chosen speed, the engine would also chase real time forever. Moving the anchor gives up the lost real time and nothing else: no flip is skipped.

**Measured** (Ryzen 7 9700X, one run each; "never moves" is a temporary build without the third check)

| | Anchor moves | Anchor never moves |
|---|---:|---:|
| 1 gate, 100 cycles/s, 1 s freeze: flips in the first 3 ms after it | 1 | 200 |
| 300,000 gates, 10 cycles/s, 0.6 s freeze: flips in the first 0.25 s after it | 5 | 17 |
| the same: back in step with real time | never, stays 12 flips behind | after about 0.25 s |

The scale, on a clock with one gate:

| Watch speed | `pace_scale` (s per ps) | Flips per second |
|---|---:|---:|
| 10 cycles/s | 0.00001 | 19 |
| 100 cycles/s | 0.000001 | 199 |
| no limit (`DELAY` = 0) | 0 | about 23 million |

**Limits**
* 4 ms, 1 ms, 50 ms (longest sleep, so changes are noticed) and 0.25 s are judgements, not measured best values.
* Above roughly 30 cycles/s the screen cannot show every flip in any case: the window looks for changes about 60 times a second.
* With several clocks the fastest one sets the scale, and all share one anchor, so they keep their ratio.
* Without a running clock there is no cycle to scale. `task_manager` then runs one batch of waiting events every `DELAY / 10` seconds.

## 3c. Why Icarus shows X where Darion shows 0 or 1 (2026-12-25)

A flop without a reset has no defined value at power-up. The two simulators treat that differently, and both on purpose:

* **Icarus** keeps the value unknown (X) until the circuit itself forces a known one. A flop can be clocked many times and stay X, when its next value depends on its own unknown value (a counter without a reset, for example). X means "not decided by the design", which helps to find a missing reset.
* **Darion** lets each latch settle to 0 or 1, as real hardware does. The difference to a real chip: there the value can be different at every power-up, while Darion starts these flops the same way every time (at 0 in the circuits below).

So an X in a comparison is not an error of either simulator, and those bits are skipped. **Limit:** a circuit that only works because its flops happen to start at 0 looks right in Darion. To judge a design, its reset must be tested, or several starting values tried.

**Checked** on ISCAS89 with the same gate-level flop in Icarus and the same vectors, 1,000 per circuit. The vectors hold only 0 and 1, so the test script does not put the X there. "Known start" gives every flop a value before the first clock edge, in four ways: all 0, all 1, random, and the opposite of that random start.

| Circuit | Output bits | X, no known start | X, known start | Skipped bits that change with the start | Known bits that change with the start | Darion against Icarus started at 0 |
|---|---:|---:|---:|---:|---:|---:|
| s27 | 2,000 | 6 | 0 | 6 | 0 | 0 differ |
| s420 | 2,000 | 476 | 0 | 272 | 0 | 0 differ |
| s1423 | 10,000 | 0 | 0 | 0 | 0 | 0 differ |
| s5378 | 98,000 | 1,283 | 0 | 1,279 | 0 | 0 differ |
| s9234 | 78,000 | 12,015 | 0 | 3,748 | 0 | 0 differ |
| s13207 | 304,000 | 85,077 | 0 | 27,296 | 0 | 0 differ |
| s38417 | 212,000 | 46,401 | 0 | 38,638 | 0 | 0 differ |

The X bits that did not change are either the same for every start, where Icarus is too careful (it does not see that `a AND NOT a` is 0 when `a` is X), or need a start that was not among the four. The usual ISCAS89 scripts show no X because their flop model starts at 0 (`initial Q = 0`).

## 4. Designs for open work (moved word for word from `TODO.md`, 2026-12-22)

Many tests at once (for later, after the paper) is in section 6. The earlier one (`optimize()`, loop detection, bitmap sweep; `Sweep_Methods.md` section 18) was closed on 2026-12-31.

### 4.1 High-impedance values

* **High-Z, option A (no engine change):** a tri-state buffer as `AND(data, enable)` and a bus as an N-input OR gate. A floating bus reads 0 and contention is not visible.
* **High-Z, option B:** a high-impedance value (3, written by a `tribuf` macro), the four hot-loop checks `new_output != UNKNOWN` changed to `new_output < UNKNOWN` so ordinary gates treat Z like unknown (same single compare; confirm no cost with the pinned benchmark protocol), and a `bus` macro that resolves N drivers (all Z gives Z, one driver gives its value, agreeing drivers give that value, disagreeing drivers give unknown). Verify against Icarus (`bufif1`, `tri`). **Preferred over option C (2026-10-25):** unknown is a debugging marker with no hardware meaning, while high impedance is a real state of tri-state nets, so they are different kinds of value and should be different values; it also it keeps the X/Z distinction at the resolver (a driver producing X still contaminates the bus) and allows value-for-value comparison with Icarus on `tri` nets. Use 3 for Z and move the `MACRO` sentinel to 4 so the two never share a value. **Z must pass through IC pins (found 2026-10-25 by reading the loop):** an IC input pin is implemented as an ordinary BUFFER-type gate, and the unknown branch of the loop would turn a driver's Z (and any Z/X change) into plain unknown before it reaches a `bus` macro. Set a free `flags` bit (bits 4-6 are unused) on IC input and output pin gates only in `Store.get` (a pin is wiring, which carries Z; a BUFFER gate is logic and turns Z into unknown, as in Verilog) and, in the unknown branch, assign `target.output = new_output` for flagged gates and `UNKNOWN` for all others (the branch is rare, so the known-value path is unchanged). NOT, BUFFER, AND, OR and the other gates stay unflagged, so a floating input into them still reads as unknown; no primitive gate ever writes Z, only the `tribuf` and `bus` macros do. Scope: `reactor/` only. `reactor_oop/`, `engine/` and the UI are not changed for this; they do not model Z, so tri-state circuits are not compared across engines. Inside `reactor/`, check the places that assume outputs are 0 to 2 (save/load, `getoutput`, truth tables), and have the unknown-input count treat Z as unknown.
* **High-Z, option C (author's idea, 2026-10-25):** reuse unknown (2) as high impedance outside design mode. A Z at a gate input is handled like unknown by the existing evaluation (Z behaves as X at gate inputs). It still needs a `tribuf` macro (unknown when disabled) and a `bus` macro to join several drivers into one net, since every input pin has one source. Cost: the resolver cannot tell a disabled driver from a driver producing a real X, so an X from one driver is ignored while another driver is active. Floating and contended buses both read as unknown.

### 4.2 Macros

* **What word-level macros gave (2026-12-30, scratch copy of the C++ engine):** `propagate()` with adder, multiplier, ALU, mux, select, decoder, ROM, RAM and register as macros, against the same circuit from gates: 15.0x on a 4-bit computer, 15.3x on an 8-bit one, 4.9x to 49x on multiply-accumulate circuits. One-bit modules gave little (Python engine: 1.06x on the 8-bit computer). On 54,144 random designs the macro order with registers last was wrong on 0, sorting registers like ordinary macros on 3,679. Limits: answers from our own integer model, small circuits, one machine. Files (local): `scratch/2026-12-30-modules/`.
* Memory macros: ROM (combinational read), RAM (synchronous write, combinational read), image loader, circuit-file save and load of the contents, peek/poke/dump API, parameterized width and depth. Decide how the combinational read settles (address bits arrive in different waves).
* Combinational macros need sort support: a macro gate has no outgoing edges and its output pins are roots, so `optimize()` cannot place consumers after it. The sort should treat input-to-output-pin as a dependency for combinational kinds.
* Power-up setting for macros (optional): the rule is now "a DFF starts at 0, a DFFSR stays unknown until a clock edge or an async input loads it" (`Design_Notes.md` section 1; the stored `init` value is unused and could be removed from the format). A circuit setting (unknown, zero, or random with a seed) would let Verilator-like and silicon-like starts be compared on the same netlist; a seed sweep shows whether a design depends on unreset power-up state (candidate: the tv80 workload, whose cycle trace differs between the unknown and the zero start while its program result is the same). Measured against Verilator on 13 designs (`Design_Notes.md` section 1): the zero start matches it better (sasc and i2c exact, wb_dma and mem_ctrl 8x and 31x fewer mismatching bits) and the unknown start matches Icarus (and tv80); a setting would let each oracle be compared in its own mode. Find why aes_core, wb_dma and mem_ctrl still differ from Verilator with a zero start. Also check whether the old disagreement between the tv80 Verilator testbench and Icarus is the 2-state start. Add `verify_state.py --workload tv80` to the regular checks, since the integrity suite does not run it.
* mem_ctrl needs the DFFSR unknown-D-loads-0 sample to match Icarus (181 propagate and 124 sweep mismatches without it, all on the first vector after the reset phase, on control flops Icarus holds at 1). DFF samples an unknown D as unknown; DFFSR as 0, which differs from the library cell (x). The macro's asynchronous handling differs from the cell in 18 of 81 single-flop combinations (`Design_Notes.md` section 1); closing that gap is optional because no design check depends on it. Investigated (`Design_Notes.md` section 1): not spurious unknown gates, not the asynchronous rule, not a propagate/sweep difference under the runner's stimulus. Next: dump the RN, SN, D and clock of one mismatching flop over the first 50 vectors in Darion and Icarus (the verifier only exposes Q).
* Follow-ups on the flop macros: strict rising edge (`ck == 1`) instead of `ck != 0`; the same unknown-D rule in DFF and DFFSR; the behaviour of a cut RN or SN; hide/reveal and disconnect behaviour compared with the gate-level flop (`research/Design_Notes.md` section 1, known differences); a UI-visible mapping for the macro gate's output value; macros inside user-created ICs (nested save and load); the unused `init` field.

### 4.3 Partially unknown inputs

* Partially unknown inputs: make the result independent of event order without losing latch start-up. Constraint (author, 2026-10-25): unknown is a debugging marker and a gate with some known inputs must still evaluate from the known ones, because that is what starts cross-coupled latches and gate-level flops from design mode (Icarus's 4-state rules keep them `x`, `Design_Notes.md` section 2b). Rejected: "any unknown input gives unknown" and the standard controlling-value rule, which would leave such loops unknown. Candidate: a gate is unknown only when every connected input is unknown, and otherwise evaluates from its known inputs on every path (drop the forced unknown on a trigger). That still needs a stored count of unknown inputs per gate, so the output can return to known when an input resolves and can become unknown when the last known input goes: for example counted like unconnected pins in `inputlimit`, with a per-edge unknown flag (`Profile` has five unused bytes). The 24-byte gate has no spare byte and a larger struct was measured to cost time (`Claims.md` Claim 13, struct size), and the edge update runs for every circuit, so measure the cost first with the pinned protocol, and check every gate-level flop design (`DFF_gate.json`, `DFFSR_gate.json`, ITC99 and ISCAS89 raw-gate netlists) still starts and matches Icarus.

### 4.4 Saving wire paths (2026-12-26)

Wire paths are worked out again each time a project opens. Saving them would remove that search (0.47 s for 232 parts and 438 connections) and bring the wires back exactly as they were left. Decided to wait, and to build it together with corners that can be moved by hand, which need it.

* **What to save:** only the corners. The ends are the pins, and each corner changes just one number, x or y. One flag says whether the first piece is horizontal. This adds 7 to 15% to the file (10 KB on 67 KB, six files measured); saving every point adds 25 to 54%.
* **Where:** next to the `wire` number of each input pin, because an input pin has only one wire.
* **Check when opening:** the path must still fit its two pins (a file edited by hand, or a gate whose size changed). If not, search as today.
* **Old files** have no paths. They open as today and are fast after one save.
* Saved paths must also go into the `LineMap` when opening, so that new wires keep away from them.
* Wire bundles are a separate design: `Wire_Bundles.md`.

### 4.5 A simpler DFFSR macro (author's design, 2026-12-28; in `reactor/` since 2026-12-31)

The macro copies the master-slave flip-flop. The remembered D (`memory[D]`) plays the first latch.

| Pins | First latch (`memory[D]`) | Q |
|---|---|---|
| Clock low ("listener") | follows D | keeps its value |
| Clock rises 0 to 1 ("executioner") | keeps its value | takes the first latch |
| Clock stays high | keeps its value, D is not read | keeps its value |
| Clear or set on ("hijacker"), any clock | becomes 0 (clear) or 1 (set) | becomes 0 or 1 |

Clear wins over set. The first form of `DFFSR::eval`. `reactor/Macro.h` has the same rules written as one list: clear, set, unknown clear or set, clock low, rising clock, otherwise hold.

```cpp
void eval(CPP_Gate *G, CPP_Gate *self) noexcept override {
  const uint8_t ck = G[inputs[CK]].output, was = memory[CK];
  const uint8_t rn = G[inputs[RN]].output, sn = G[inputs[SN]].output;
  uint8_t &first = memory[D];  // the first latch
  uint8_t v;                   // the new Q
  memory[CK] = ck;
  n_changed = 0;
  if (rn == 1 && sn == 1) {
    if (ck == 0) { first = G[inputs[D]].output; return; }  // clock low: the first latch listens to D, Q holds
    if (ck != 1 || was != 0) return;                       // clock stays high: nobody listens
    v = first == 1;                                        // rising edge: Q takes the first latch
  } else {
    v = first = rn == 0 ? 0 : sn == 0 ? 1 : 2;             // clear (wins) or set takes over the first latch and Q
  }
  CPP_Gate &q = G[outputs[Q]], &qn = G[outputs[QN]];
  if (q.output == v) return;
  q.output = v;
  qn.output = v == 2 ? 2 : !v;
  changed[0] = outputs[Q];
  changed[1] = outputs[QN];
  n_changed = 2;
}
```

**What it fixes.** The old macro kept storing the real D during a clear. If the clear ends in the same wave as a rising edge, Q wrongly takes that D. This is why self-clearing counters fail (`Sweep_Methods.md` 23.2). With this design the first latch holds 0, so Q stays 0.

**Measured in a scratch copy.**
* Same Q as today's code with the separate clear rule (`Sweep_Methods.md` 23.4), from every reachable state with 0/1 inputs.
* Same Q as a 9-gate NAND flip-flop with clear in 694,644 single input changes. The set pin was not compared with gates.
* Same outputs as today on 10 real circuits. All five checks of `tests/run_checks.py` pass.
* 1.10x in `propagate()` and 1.07x in today's sweep (9 circuits that use this macro), because the falling edge now returns early.

**Unknown pins.**

| Unknown | Rule |
|---|---|
| Clear on | Q = 0, whatever the other pins are |
| Clear or set | Q unknown (set on with clear unknown gives 1) |
| Clock or D | Q keeps its value |
| Stored D at a rising edge | Q = 0 |

* **Do not make Q unknown when D is unknown.** Tried: a counter then stays unknown for ever, even during reset, because its D comes from Q.
* **Do not make Q unknown when the clock is unknown.** Four integrity tests want a flop to keep its value while its clock wire is cut.
* **Do not store an unknown D as unknown yet.** A version that follows the exact 0-or-1 table was right by itself, but changed 5 of 10 real circuits: gates evaluate from their known inputs (4.3), so an unknown Q becomes made-up values behind the next gate. mem_ctrl is one of the five (4.2).

**Limits.** With clear ending in the same step as a rising edge and D = 1, gate-level flops have no single answer: the 9-gate one never settles and `DFFSR_gate` takes D. Staying cleared is a choice. The wrong values of `propagate()` on long gated clocks are a separate problem. "Q waits" (`Sweep_Methods.md` 23.3, 23.4) is one idea for it, still open: it has not been judged with chips built from gate-level flops. The plain `DFF` is not rewritten.

Files (local): `scratch/2026-12-28-macro-eval/`.

**Checked again, 2026-12-31. Status: in `reactor/` since that day. All five checks pass; a clear or set that ends together with a rising clock gave the wrong Q before and the right one now.** In the texts and tables of this section, "today" means the macro before this change.

*Where the errors come from.* A gate gets its new output the moment a signal reaches it. A macro is queued and reads all its inputs one wave later, when other signals may have moved on. It then sees a clock edge and a later (or earlier) change of D or RN together. The logic of the flop is not the cause: today's code gives the same answer as the ten-gate flop (`tests/src/DFFSR_gate.json`) wherever that flop has a clear answer. This design protects against the late reading when a clear is involved.

Test: 4,200 random counters and state machines, every flop after every step, against 60 chips with random gate delays. Circuits where all chips disagree and no race came first (31 exact ties left out: the same flop drives clock and D):

| `propagate()` with | Real errors | Speed, 10 macro circuits | Speed, 2 without macros |
|---|---|---|---|
| today's macro | 24 (20 self-clearing, 4 gated clock) | 1.00x | 1.00x |
| **this design** | **4** (gated clock) | **1.04x** | 1.00x |
| this design, each signal taken in as it arrives | 0 | 0.95x | 0.92x |
| this design, macros first in every wave | 0 | 0.88x | 1.01x |
| flops built from gates | 0 | | |

*Order of the checks.* All 120 orders of clear, set, clock low, rising clock and clock high were compared with the ten-gate flop in every reachable state. The 12 best have clear and set before the clock, and this design is one of them: clear > set > clock low > rising clock > clock high. With nearly equal gate delays it differs from the ten-gate flop in 3 of 172 clear cases, all with clear or set changing at the same instant as the clock edge. That is the choice described under Limits. Taking the new D at a rising edge instead of the stored one breaks shift registers: 221 of the 4,200 circuits wrong.

*The last 4 circuits.* A clock gated by a flop, `AND(clk, q)`, with D straight from the same flop. Built from transistors (ngspice, generic 0.18 um models, not a foundry kit; three kinds of flop, 25 chips each):

| Circuit | D from | Chips that agree with `propagate()` |
|---|---|---|
| 1100034, 600087, 1200021 | QN | 223 of 223 |
| 2500002 | Q | 6 of 74 |

In hardware QN changes after Q, so D from QN is still old when the gated clock rises. The delay chips changed Q and QN at the same instant and were wrong there. So one real error is left, and the two arrival methods above would break the three circuits that are right. **Known limit: a clock gated by a flop's Q, with D wired straight from the same Q.**

*Not checked:* the 20 self-clearing circuits as transistors, the timed mode and `sweep()` on these circuits.

Files (local): `scratch/2026-12-31-macro-fix/` (the code by priority: `Macro_author_priority.h`), `scratch/2026-12-31-rows-macros/`, `scratch/2026-12-31-gated-clock-spice/`.

## 5. Final design of `optimize()` for the sweep (abandoned 2026-12-31, never in `reactor/`)
**Abandoned by the author on 2026-12-31.** Kept as a record, not as a plan.

**What it could do.** One `sweep()` plus `propagate()` gave the right answer on flops built from plain gates: 0 real errors on 212,460 generated circuits (today's sweep: an estimated 8,600) and 0 wrong bits on 27 real circuits against Icarus. 1.29x of today's sweep, 1.01x of `propagate()`.

**Why we moved on.** It makes one test at a time right, not fast, and `propagate()` already gives right answers at that speed. The 512-row method (section 6) runs 512 tests at once: about 119x of `propagate()` on real circuits with macro flops, 39x with hand-built flops in waves. It needs none of this order: with macros the sort meets no loops, and waves need no order at all.

Tested only in scratch.

**The idea.** `sweep()` is not meant to do everything. It goes through the gates once and leaves the rest to `propagate()`. So the order has one job: leave the *right* work. A clock path is either done completely by the sweep or left completely to `propagate()`, never half.

**The stored order:**
```
inputs | ordinary gates | flop-clocked latches | clock gates + latches driven by clk, nearest the clock first
```

| Part | Why it stands there |
|---|---|
| Ordinary gates in front | When a flop changes, the sweep has already passed the logic behind it. `propagate()` does that logic afterwards, so every other flop still stores the old value, as in hardware. |
| Flop-clocked latches before the clk-driven ones | Their clock comes out of another flop. When it changes, the sweep has passed them, so `propagate()` does the whole job. |
| Clock gates and clk-driven latches last, by distance | The clock closes a latch before new data can reach it. |

**Words.** *Latch gates*: gates that feed each other. *Flop-clocked latch*: its clock comes from another flop or latch, as in a ripple counter. A gated clock (`clk AND enable`) is not one, `clk` still reaches that latch.

**Steps:**
1. **Find back edges.** One full DFS from the inputs. A wire to a gate that is still open on the DFS path is a back edge.
2. **Find latches.** At each back edge, check whether the two gates feed each other. Gates with one input (NOT, BUFFER, IC pins) and gates with all inputs from one source, as `AND(x, x)`, count as wire. Those gates are latch gates.
3. **Measure the distance.** BFS from the marked clock over all gates. The first visit gives the distance.
4. **Follow the clock** from the mark and stop at the first latch gate on each path. Gates passed on the way are clock gates. Latches reached are driven by clk, all others are flop-clocked.
5. **Sort the ordinary gates** topologically by DFS, with latch outputs counted as inputs.
6. **Write the list** in the order above. Inside the last two parts, sort by distance.

The clock is marked by the student: input limit 255, or a clock name (`clk`, `clock`, `ck`, `pclk`).

**What changed from the design of 2026-12-30:** the extra rule for one-input gates on the way from a latch to another latch ("step 3" in the scratch notes) is gone. Step 4 replaces it.

**Which circuits it must get right.** Every circuit whose result does not depend on gate delays. If other delays change the result, the circuit has a race and is not judged. Proposed test, the same for every order: 400 Icarus chips with random gate delays 5-15 must all agree.

**Results** (generated circuits, wrong values):

| | Order of 2026-12-30 | This design |
|---|---|---|
| Two failures known before | 2 | 0 |
| 16,551 older circuits (one has no fixed answer and is left out) | 0 | 0 |
| 12,337 new circuits, real errors | 1 | 0 |
| 12,337 new circuits, races that all of the first 56 chips had agreed on | 2 | 1 |

* Speed: within about 2% of the order of 2026-12-30 on 6 real circuits, 0.88x to 1.14x of `propagate()`.
* The remaining race is an SPI circuit (seed 2396731289): a flop makes the clock and another flop changes the data on the same edge. 40 of 40 ngspice chips and 395 of 400 Icarus chips give the expected value, 5 give ours. `propagate()` gets it right.

**Final check, 2026-12-31** (plan and pass marks written first; order not changed; `scratch/2026-12-31-final-check/README.md`): **passed.**
* 27 real circuits against Icarus: 0 wrong of 26.9 million bits. 19 computers and MACs running programs: all right.
* 212,460 new generated circuits: 0 real errors by the rule above; 2,518 races.
* A stricter look at the races left 36 doubtful circuits (20 of them wrong with `propagate()` too). Counting all 36 as errors gives 1 in 5,900. One, an SPI circuit cut by nested IC pins, is wrong only with this order.
* Speed: 1.01x of `propagate()` on average over 10 real circuits (0.88x to 1.39x), 1.29x over today's sweep; ripple counters up to 32 flops 1.14x to 1.18x of `propagate()`.

**Tried and dropped:** all gates by distance from the clock (112 certain errors in the 12,337 circuits; 259 in the older ones), and logic stored between the latches (384 in the older ones).

**Not known yet:**
* What happens when no clock is marked: then every latch counts as flop-clocked.
* The output latch of a 7474 is not reached by the clock directly, so it also counts as flop-clocked. A variant that keeps it in the sweep (method 30) gave the same number of errors and the same speed. The plain rule was kept because it is simpler.
* Flop macros and registers with this order.

Code (local): `scratch/2026-12-31-leave/engine/Order.h`, method 29. That file holds every order tried, so the version for `reactor/` should be written fresh. Results: `scratch/2026-12-31-leave/README.md`.

### 5.1 What is built first: the macro sort (2026-12-31)
**Replaced the same day by section 6.** The macro sort is still needed, but for the 512-row method and not for `sweep()`. The measurements below stand.

```
gate loop in the circuit (hand-built latch)?
   yes -> propagate()   (optional: the sweep with the latch ordering above)
   no  -> sweep()       (combinational, or macro flops)
```
The macro sort is the design above without its latch steps: `inputs | Q pins | gates by DFS | macros and clock gates`. `optimize()` must learn that a macro drives its Q pins.

**Speed against `propagate()`**, 57 real circuits with macro flops, same final values on every gate (checked 2026-12-28). Timed again on 2026-12-31, one circuit at a time on one core, another scramble of the gate list:

| Order | 2026-12-28 | 2026-12-31 | More than 5% faster / slower (2026-12-31) |
|---|---|---|---|
| Today's sort | 0.79x | 0.78x | 1 / 52 circuits |
| **Macro sort** | 1.02x | **1.00x** | 13 / 11 circuits |

By kind of change (2026-12-31, macro sort): clock rises 1.08x, clock falls 1.16x, data inputs 0.67x.

**Why this order of work:**
* With macros the sweep and `propagate()` are equally fast, so speed does not decide. The sweep was right in all 32 long clock paths where `propagate()` failed 9 (`Sweep_Methods.md` 23), and the 512-row method needs the sorted list.
* The 512-row method is about 10x faster than both (2,000 submissions: 0.51 s, sweep 5.1 s, `propagate()` 6.3 s).
* On gate-level flops the latch ordering is only 1.01x of `propagate()`.

**What it costs on gate-level flops: no known real error.** 400 random misses of each method in the final check were judged by the same rule (400 Icarus chips with random gate delays; all agree = real error, otherwise a race):

| Method | Unexpected of 212,460 | Real errors in the 400 judged | Estimated real errors in total |
|---|---|---|---|
| Today's sweep | 15,627 | 220 | about 8,600 (7,800-9,300) |
| Order of 2026-12-30 | 2,129 | 17 | about 90 (57-143) |
| `propagate()` | 6,437 | **0** | 0 (at most about 60) |
| Latch ordering (section 5) | 2,518 | **0** | 0 (all 2,518 were judged) |

So `propagate()` differs from the expected value more often, but in the sample only on circuits with a race. In 25 of its 400 (19 of the latch ordering's 400) no chip gave our value; the stricter second look was not done for `propagate()`. Script: `scratch/2026-12-31-final-check/judge_sample.py`, `sumsample.py`.

**Not tested:** the macro sort in C++ (the order was made in Python), macros inside user ICs, edits after `optimize()`, circuits that mix macros and hand-built latches.

## 6. The 512-row method (author's direction since 2026-12-31; not in `reactor/` yet)
All work moves here. It replaces the bitmap sweep and the plans for a faster `sweep()`. Nothing is built before the author has gone through this section.

**The idea.** One bit per test. An AVX-512 register holds 512 bits, so one AND instruction calculates a gate for 512 tests at once. It is meant for the judge: the same circuit, many tests. A single test gains nothing.

**What stays.** `propagate()` is the engine of the editor and the reference for every check. `sweep()` stays as it is, for the one start sweep in the editor.

### 6.1 Two modes, chosen by the engine
```
gates left over after the sort (a loop without a macro)?   yes -> waves
does any flop's clock come from another flop?              yes -> waves
otherwise                                                      -> sorted sweep
a test that does not settle                                    -> propagate(), that test alone
```

| | Sorted sweep | Waves |
|---|---|---|
| A step | calculate the marked gates once, in order; then all flops whose inputs changed; repeat until nothing changes | calculate all marked gates and flops from the old values, then change them together; repeat |
| Needs an order | yes | no |
| Hand-built latches | no | yes |
| Flops clocked by flops | **no** | yes |

A gate is marked when one of its inputs changed in any of the 512 tests.

**Why no loop has to be cut.** A Q pin holds a stored value, so it is known before the sweep starts, like an input. The sort begins at the inputs and the Q pins and stops at every flop. A counter's loop therefore ends at the flop. The circuit is still sequential: the loop goes round once per clock edge.

**Why flops clocked by flops need waves.** A sweep finishes all logic at once, as if it had no delay. A flop far down a clock chain then sees data that should still be on its way. This is timing, not order, so no sort can fix it.

### 6.2 The flop
Read the inputs of all flops first, then write any Q. Per flop, 512 tests at once:
```
rose  = CK & ~old CK
Q     = (stored D & rose) | (Q & ~rose)
Q     = (Q | ~SN) & RN
```
The prototype uses this form. To do: the same rule as in 4.5, where a clear or set also takes over the stored D. Not tested here yet.

### 6.3 Speed
One core, packing of the inputs included, against `propagate()`:

| Circuits | Sorted sweep | Waves |
|---|---|---|
| 10 real circuits, macro flops | **119x** (22x s420 to 600x des_perf) | |
| the same, 5 of them | about 120x | about 25x (15x to 42x) |
| 120 small random circuits, macro flops | 58x | 57x |
| 9 real circuits, hand-built flops | 99x (partition, see 6.6) | 39x |

Without packing, the small circuits reach 370x and 334x. How the 58x / 57x row was calculated is not written down; recompute it before using it. The comparison is with our own engine.

**Against Verilator (78 circuits, 512 separate short tests, one core, macro flops; `scratch/2026-12-31-head-to-head/`).** Above 20,000 gates the sorted sweep is 91x faster than normal Verilator and waves 2.26x. Verilator written by hand with 512-bit wires is about 3x faster than our sweep, but it must be compiled per circuit and catches up only after at least 2 x 10^8 test cycles. For one long test our method is 5.6-7.6x slower than Verilator. Say all three sentences together, never the 91x alone. Other simulators that run many tests at once are still to be compared.

### 6.4 Accuracy
| Circuits | Sorted sweep | Waves |
|---|---|---|
| 10 real circuits with macros, against `propagate()` | 0 wrong gates | 0 wrong gates (5 circuits) |
| 383 random circuits, all flops on the input clock | 0 different | 0 real errors |
| 3,817 random circuits, flops clock flops | 24 with real errors | 0 real errors with ideal one-gate flops in the chips |
| 11,480 random circuits, flop-made clocks or self-clearing; chips with flops of 6 NANDs (2027-01-01) | not judged | **198 wrong at gate delays 1-2, 62 at 1-3** (`propagate()`: 114 and 0, flop macro; 0 with flops built from gates, `Failed_Paths.md`) |
| 205,264 generated circuits with hand-built flops, known answers | 0 real errors (partition, run on 77,693 of them) | 0 real errors |
| Random circuits of the same run | 15 real errors (partition) | 1 real error |

A real error is a value that all random-delay chips contradict. Everything else that differed was a race. **The count depends on the chip:** with a normal clock from an input nothing ever differed; where a flop makes a clock, chips with one-gate flops and chips with 6-NAND flops give different counts. Always say which chip was used.

*Open:* only 6 of the 512 tests were compared in the macro runs. Waves differ from the corrected `propagate()` on 21 circuits that are not judged yet. In three circuits the chips contradict both. The chips changed Q and QN at the same instant, which hardware does not (4.5), so the counts can still move.

**Limitation: the bit-parallel sweep (called sorted sweep here) can be wrong when a flop clocks another flop.** It has nothing to do with loops or with the gate order. The sweep gives logic no delay, so a flop whose clock arrives late can already see new data that in a real circuit is still on its way.

*Example.* `clk` clocks A and B, B clocks C, C clocks E, and E's D comes from A through a row of gates. With 8 or more gates in the row, E must take the old value; the sweep gives it the new one.

| Clock of E passes through | Gates before E | Sweep | Chips (Icarus, 10-gate flops, random delays) that agree with `propagate()` / with the sweep |
|---|---|---|---|
| 1 flop | 2 to 32 | right | 30 / 30 of 30 |
| 2 flops | 8 to 32 | **wrong** | **30 / 0** of 30 |
| 3 flops | 16 to 32 | **wrong** | **30 / 0** of 30 |

A sweep written again from zero and the C++ prototype fail in the same cases. With only a few gates in the row the chips disagree with each other: a race, no right answer. Waves are right wherever the chips agree.

*How often.* The 4,200 random circuits of the table above, by the longest clock path:

| Clocks pass through at most | Circuits | Real errors of the sweep |
|---|---|---|
| 0 flops (clock from an input, gates allowed) | 383 | 0 |
| 1 flop, clear from an input | 1,786 | 0 |
| 1 flop, circuit clears itself | 352 | 7 |
| 2 or more flops | 1,679 | 17 |

A clear that comes from a flop is one more flop delay, like one more clock step. Plain ripple counters are right in the sweep (300 of 300), because each D comes from the flop's own QN and cannot change before its clock.

*Rule:* any clock pin that reaches back to a flop or RAM output -> waves. Allowing one flop was tried and is not safe by itself (the 7 above). It would need a second condition, that no clear or set comes from a flop. Not worth it now: 1 of 57 real circuits has such a clock. Files (local): `scratch/2026-12-31-clock-chain/`.

### 6.4b Newer results, not yet in the plan above (2027-01-01, scratch)
For later; nothing of this is built. One computer, small random circuits for the accuracy.
* **Waves first, then one sweep (the author's idea; set aside by the author on 2027-01-02 as outdated, because it breaks on flops built from gates. Next idea: 6.6, loops in waves and the rest sorted, much later).** Waves run only until no changed signal can reach a clock, clear or set pin; then one sorted sweep finishes. Same answers as full waves on all 14,560 random circuits (Python model). On 57 real circuits with macro flops it takes 1.47x the time of the plain sweep, full waves take 7.1x. DMA: 1.19 ms against 2.15 ms. It has the same errors as waves (6.4). A fixed number of waves is not safe.
* **Hand-built flops among macro flops:** the gates in loops must be marked like clock pins. Without the mark 679 and 863 real errors on 1,400 circuits each, with it 0 and 1.
* **Longer rows** (one core, random inputs, every gate of every test checked, 0 wrong; table: `research/data/row_length.csv`). Tests per second against 64 tests at once, geometric mean:

| Tests at once | 128 | 256 | 512 | 1,024 | 2,048 | 4,096 | 8,192 | 16,384 | 32,768 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Waves, 46 circuits | 1.9x | 3.8x | 7.1x | 10.9x | 15.6x | 18.7x | **20.1x** | 18.9x | 17.7x |
| Plain sweep, 31 circuits without flops | 2.2x | 4.3x | 7.3x | 10.5x | **12.3x** | 11.6x | 9.6x | 7.8x | 6.8x |

  Over 512 the computer still works on 512 bits at a time; the gain comes from doing more tests each time a gate is visited. 4,096 beats 512 on all 46 circuits with waves (1.1x to 4.1x, middle 2.8x). Of the 10 circuits above 30,000 gates, 8 are best at 2,048 or 4,096 (`square` and `hyp` at 8,192): longer rows mostly no longer fit in the 32 MB cache.
* **How close waves come to the sweep** (added 2027-01-02, from the same table; time of waves / time of the plain sweep, geometric mean). On circuits without flops, 30 that ran at every length:

| Tests at once | 64 | 512 | 2,048 | 4,096 | 8,192 | 16,384 | 32,768 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Waves / sweep | 58 | 54 | 43 | 34 | 26 | 22 | 21 |
| Gate runs per gate (sweep: 1) | 9.6 | 11.3 | 11.9 | 12.2 | 12.4 | 12.5 | 12.7 |
| Cost of one gate run / sweep | 6.0 | 4.8 | 3.6 | 2.8 | 2.1 | 1.8 | 1.6 |

  Each at its own best length, 31 circuits: 36, from 2.5 (`c17`) to 4,011 (`sqrt`); waves win on none. ISCAS-85 15, EPFL 60. Longer rows make one gate run nearly as cheap as in the sweep, but not the number of runs, and that is what is left. The gap also closes because the sweep gets slower above 2,048. Inputs are random, so almost everything changes: the worst case for waves. On 57 real clocked circuits with macro flops, 512 tests, waves take 7.1 times and waves first, then one sweep 1.47 times the plain sweep.
* **How much of a gate run is useful.** Tests in which an input of the gate really changed, ISCAS-89 with gate-built flops: 20 of 64 (31%), 37 of 128, 69 of 256, 130 of 512 (25%). The share falls slowly, so each doubling brings about 1.9x more useful work. ISCAS-85 27% and EPFL 18% at 512.
* **Against Verilator, clocked circuits with gate-built flops** (15 ISCAS-89, Verilator with real flops, one test at a time, one core): 512-test waves give 2.7x its tests per second (13 of 15 circuits). With 4,096 about 7.6x, combined from two separate runs. The checking of outputs and Verilator's build time are not in these numbers. Verilator rewritten by hand with wide wires was not run on this set; on others it beats us (6.3). On loop-free circuits a sweep is far better than waves (29x on ISCAS-85 and 85x on EPFL, 64 tests).
* **How many tests when several cores work:** the largest batch whose values, over all copies, fill at most 80% of the shared cache. 0.993 of the best speed on average on 8 circuits, worst 0.87; always 512 reached 0.885 and 0.26.
* **Narrower registers:** 128, 256 and 512 bits against 64: sweep 1.61x, 2.58x, 3.29x; waves 1.06x, 1.38x, 1.56x.

Folders: `scratch/2027-01-01-macro-order/` (raw result files lost in a crash, numbers from its README: rerun before a paper uses them) and `2027-01-01-all-rows/`.

### 6.5 What is needed from `optimize()`: nothing new
Today's `optimize('sweep')` already gives a topological order when the flops are macros: 0 backward wires on 57 real circuits (checked 2026-12-31). The 512-row code makes two checks on the finished list:
1. **Latch:** a wire from a gate stored at or after its reader. All 15 circuits with gate-level flops have such wires, 11 combinational ones have none.
2. **Clock:** a flop's clock pin that reaches back to a Q pin. The order cannot show this, because such a circuit sorts without a problem. 1 of the 57 circuits has it (DMA, 3 of 2,192 flops). The check is one walk back from the clock pins that visits every gate at most once: 0.33 ms on vga_lcd (289,919 gates, 17,079 flops), 0.05 ms on b17, once per circuit.

Either one -> waves. No loop cutting, no latch ordering, no clock marked by the student.

### 6.6 Limits and open decisions
* Only 0 and 1, no unknown. No timing, no editing.
* RAM: every test has its own address, so 512 memories and a lookup per test.
* Machines without AVX-512 need a narrower version (256 or 64 tests).
* Order of building, suggested and not decided: waves first, because they handle every circuit, then the sorted sweep with waves as its check.
* Optional, the research part, **much later (author, 2027-01-02)**: a partition for hand-built flops. The loops (latches) and the clock path run in waves, the combinational rest in one sweep, repeated until nothing changes. First results: 99x of `propagate()` against 39x for waves (9 real circuits). Still wrong on memories made of latches and when a flop makes a clock (`scratch/2026-12-31-rows-latches/README.md`).

Files (local): `scratch/2026-12-31-rows-macros/`, `scratch/2026-12-31-rows-latches/`, `scratch/2026-12-31-gpu/`.
