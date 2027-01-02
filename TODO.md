# TODO

Rewritten 2026-12-22, updated 2026-12-31. Scratch folders up to 2026-12-23 are in `scratch/archive-2026-12-23.tar.xz`, later ones lie open in `scratch/` (index: `scratch/README.md`). The audit of 2027-01-02 is in `research/Audit.md`. Three parts: **[Open](#open)**, **[Works in scratch, not in the app yet](#works-in-scratch-not-in-the-app-yet)** and **[Done](#done)**. Findings are in `research/Claims.md`, the 512-row method in `research/Design_Notes.md` section 6, older sweep work in `research/Sweep_Methods.md`, ideas that did not pay off in `research/Failed_Paths.md` (check it before any speed work), long designs in `research/Design_Notes.md` section 4.

---
# Open
**Order since 2027-01-02 (author): first the audit and the paper about the ensemble (section 7), then many tests at once (section 1).**

**Direction of 2026-12-31 for the engine: everything moves to the 512-row method.** It runs 512 tests at once, one bit per test. `optimize()` can stay as it is (section 2). The bitmap sweep is dropped, the 512-row method is far faster. `propagate()` stays: it is the engine of the editor and the reference for every check. `sweep()` stays in `reactor/` as it is (one start sweep in the editor) and gets no more work.

Order of work: **1. 512-row method with the two checks of section 2, then 3. judge.** Section 4 can be done at any time. Engine changes go into a scratch build first, then into `reactor/` with the author's approval, then `python tests/run_checks.py`. The to-dos of the old direction are in `research/Sweep_Methods.md` section 24.

## 1. 512-row method (START HERE)
Design, rules and numbers: `research/Design_Notes.md` section 6. The engine chooses the mode, never the user:

| Circuit | Mode | Speed against `propagate()` |
|---|---|---|
| Every flop is a macro clocked straight from an input, or there are no flops | sorted sweep | about 119x (10 real circuits, 22x to 600x) |
| A flop clocks another flop, a gate with a flop behind it drives a clock, or a hand-built latch | waves | about 25x (5 real circuits with macros, 15x to 42x) |
| A test does not settle in waves | that test alone goes to `propagate()` | 1x |

* [ ] **Go through the design with the author**, in small steps, before building.
  Start from `research/prototypes-512/README.md`: the working prototypes of 2026-12-31 (verifier, direct handoff from the engine, thin JSON), their results and limits.
* [ ] **Waves in C++.** Suggested first: they handle every circuit and need no order. Prototypes: `scratch/2026-12-31-rows-macros/rowsm.cpp` (macro flops), `scratch/2026-12-31-rows-latches/rows2.cpp` (hand-built latches).
* [ ] **Sorted sweep** on top, for circuits that pass the clock check (section 2). Waves are its check.
* [ ] Tests that do not settle: a wave limit, then finish them gate by gate, then `propagate()`. Finishing gate by gate exists only in Python.
* [ ] Flop logic: use the author's order (clear, set, clock low, rising clock) in both modes, as in `Design_Notes.md` 4.5. The prototype still uses the older one.
* [ ] **Machines without AVX-512** (the laptop is one): choose the width when building, 512, 256 or 64 tests at once. Not measured.
* [ ] A separate, read-only `run_rows()` beside the engine. Not inside `propagate()` or `sweep()`.
* [ ] Packing the inputs into bits takes most of the time on small circuits. Make it faster, or let the judge deliver packed tests.
* [ ] RAM and ROM: every test has its own address, so 512 memories and a lookup per test. Design it before building the RAM macro.
* [ ] Limits to write into the API: only 0 and 1 (no unknown), no timing, no editing. A clocked circuit gets 512 separate runs, not one long run split up.

**Checks still missing**
* [ ] Compare all 512 tests, not 6 of them.
* [ ] Waves and the corrected `propagate()` differ on 21 of 4,200 random circuits: races or errors?
* [ ] Three circuits where the delay chips disagree with both (500146, 1900115, 2800069).
* [ ] Judge the random circuits again with chips in which QN changes after Q, as in hardware (`Failed_Paths.md`, rule 11). The counts of 2026-12-31 used chips where both change together.
* [ ] The same answers as Icarus on the clocked circuits with macros, in the C++ build.

## 2. `optimize()` for the 512-row method (no redesign needed)
**Author, 2026-12-31: `optimize()` stays as it is for now.** Checked the same day on `reactor/`: with macro flops today's order is already topological on all 57 real circuits, 0 wires point backwards. The 15 circuits with gate-level flops all have backward wires, 11 combinational ones have none (`scratch/2026-12-31-rows-macros/order_today.py`). So the 512-row code only looks at the finished list:
* [ ] **Latch check:** one pass over the wires. A wire from a gate stored later -> waves.
* [ ] **Clock check:** follow every flop's clock pin backwards. If it reaches a Q pin -> waves. Why it is needed: `Design_Notes.md` 6.4, Limitation. Prototype: `scratch/2026-12-31-clock-chain/depth.cpp`. The order cannot show this. Among the 57 circuits only DMA has it, 3 of 2,192 flops.
* [ ] Clocks gated only by inputs (`clk AND enable`): sorted sweep or waves? Not tested on its own.
* [ ] Check macros inside user ICs and edits after `optimize()`.
* **Optional, much later (the research part; the author's next idea, 2027-01-02):** the partition for hand-built flops, latches and clock path in waves, the rest sorted. About 99x of `propagate()` against 39x for waves, 9 real circuits. Latch memories must go to waves (`scratch/2026-12-31-rows-latches/README.md`).

## 3. Judge (with the web version, built by the author)
* [ ] **Judge** (design decided 2026-12-25; the author builds it with the web version). No engine change needed, and no `truthTable()`.
  1. Each question gives the pin names, like a function signature: inputs `A`, `B`, outputs `Sum`. The judge loads its own copy of the file and finds the pins by label. Labels survive saving and loading (checked).
  2. Check the labels before testing, because the engine does not: no duplicates (it accepts two inputs called `A`), spaces trimmed, nothing missing or extra, inputs are variables and outputs are output pins.
  3. A test is a list of steps: set inputs, expect outputs. It starts with a reset through the circuit's own `rst` pin, not the engine's `reset()`, which only goes back to power-up. The reset rules are under Done, "Same answer in any gate order".
  4. No `rst` pin: plain logic needs no reset, a latch is set through its own inputs, a memory is written before it is read.
  5. Creating a `Circuit` puts the whole program in design mode: set the mode again afterwards.
* [ ] **Judge: missing resets it can still miss.** One flop without a reset, in circuits of 8 to 100 flops: with 30 mid-run resets, 6 of 200 were still accepted in some gate orders and rejected in others. That flop held 0 at every reset, so only its power-up value was wrong. Unknown starting values would show it (`Design_Notes.md` 4.3).
* [ ] **Judge checking in C++** (now part of `run_rows()`, section 1): one function that runs all test rows and counts the wrong ones. Checking from Python is 39% of the time of a small job, 5% of a large one (`scratch/2026-12-26-arena-judge`). Building circuits without Python objects is a bigger step, to decide after this one.

## 4. Fixes, at any time
* [ ] Add a test for a clear or set that ends together with a rising clock (DFFSR). `tests/run_checks.py` passes with and without the new macro, so it does not cover this.
* [ ] **Flop macros behave alike:** DFF samples on `ck != 0`, DFFSR on `ck == 1`; DFF keeps an unknown D, DFFSR loads 0. Rerun the 13 Icarus comparisons and tv80 after the change.
* [ ] The text reader in `tests/src/benchmark_iwls.py` leaves some pins unconnected (`[0:0]` inputs of wb_dma, three nets of DMA). It only runs when the `.json` copy is missing, as in a fresh clone. Use `scripts/iwls_parser.py` there, which is right.
* [ ] `--rtl` / `--gls` flags on the remaining test scripts, in place of `DARION_GLS_FLOPS`.
* [x] Findings of 2026-12-29 to 31 written into `research/` (2027-01-02): `Failed_Paths.md` (split), `Related_Works.md` 0.12, `Design_Notes.md` 4.2 (word-level macros).
* [ ] Find and read the papers still missing in `research/papers/README.md`. First Seger and Brzozowski 1988 (race warning) and Ishiura 1990 (long rows). PARIS (Gouders and Kaibel, ICCAD 1991, pages 542-545), the closest work to the 512-row method, could not be obtained; it is known through Nair's thesis. Also the full GL0AM paper. (The Southampton paper, Ravel-XL, was read on 2026-12-30: see `Related_Works.md` 0.8.)
* [ ] Optional: the two "clean-up" notes in `editor/circuit/commands.py` (`ConnectCommand`, `SwapWireCommand`).

## 5. Macros (after the 512-row method)
**Why:** whole modules gave 15x on 4-bit and 8-bit computers and 49x on a 32x32 multiplier with adder, against gates, in a copy of the C++ engine (2026-12-30). One-bit modules gave little (Python engine).
* [ ] **Word-level macros:** adder, multiplier, ALU, mux, select, decoder, counter, comparator, shifter. The first six exist in scratch (`scratch/2026-12-30-modules/cpp/engine/Words.h`, with ROM, RAM and register).
* [ ] ROM and RAM, with loading, saving and reading of the contents.
* [ ] Register file, and an N-bit register with enable and reset.
* [ ] Every new macro needs a 512-row version too. The sort is in section 2. First check mem_ctrl, whose final state changed with the macro-to-Q edge.
* [ ] **Q waits** (open, not proven): macro outputs come out only when nothing else changes. Gives the expected values on long gated clocks (`Sweep_Methods.md` 23.4), but was never judged with chips built from gate-level flops. A related macro change failed that judge.
* [ ] **mem_ctrl** needs DFFSR's unknown-D-loads-0 rule to match Icarus. Find out why (`Design_Notes.md` 4.2).
* [ ] **Clock delivery with macro flops.** Every flop is woken on both clock edges: 49% of `propagate`'s evaluations on b19, about 89% on vga_lcd. Idea, untested: do nothing on the inactive edge, and touch only flops whose D differs from Q on the active one.
* [ ] High-impedance values: option B, a real Z value with `tribuf` and `bus` macros (`Design_Notes.md` 4.1).
* [ ] Loose ends: a cut RN or SN, hide/reveal and disconnect, the UI value of a macro gate, macros inside user ICs, the unused `init` field.
* [ ] Optional: a power-up setting (unknown, zero, seeded random).
* [ ] After RAM and ROM: run a RISC-V core and tv80 with their memory inside the circuit.

## 6. Later: other machines (at the very end, once the engine is finished, decided 2026-12-25)
* [ ] Laptop: why `propagate` loses ground to Icarus on ISCAS85 while `sweep` gains.
* [ ] An ARM and an Intel machine (`Research_Notes.md` 6b); only one older x86 is covered.

## 7. Paper (last, after the engine is finished, decided 2026-12-25)
* [ ] **Main figure** - cumulative ablation: add one optimization at a time and measure each step, in the full engine. Include packed hitlists and macro dispatch, and record both in `Benchmark/9700X.md`. Measured 2026-12-26 on 14 circuits without macros (1.90x in four steps, last section of that file); macro dispatch and the drawing are still open.
* [ ] **Main subject: the ensemble** (author, 2027-01-02): one paper, known ideas made to work together in one editable engine. Plan and evidence: `research/Audit.md`, 2027-01-02, section 2. First step: a mentor.
* [ ] **Second study, later: many tests at once** (512-row method, rows up to 32,768). Results so far: `Design_Notes.md` 6.4b. Running many tests in one register is not new. Possibly ours: one engine that chooses between sorted sweep and waves, hand-built latches included, and the accuracy study with random-delay chips. Closest works: PARIS and HOPE2, `Related_Works.md` 0.9. Answer Kochte 2010 (wider words alone do not help enough).
* [x] **Course circuits** (2027-01-02): 69 from the curriculum, `propagate()` right on all; `scratch/2027-01-02-course-circuits/`. Not built: DMA controller, keyboard/display interface, microprogrammed control.
* [x] **Removal test** (2027-01-02): done, `Audit.md`, 2027-01-02, section 2; scripts in `scratch/2027-01-02-removal-test/`.
* [ ] **Race warning (the author's idea, 2027-01-02):** warn when `propagate()` settles and waves do not, and when timed mode differs. Scratch test: 61% of races caught, 21 false warnings in 11,767 tests. The missed races are lopsided latch ties (metastable-prone); two course counters are among them. Later: warn on the latch tie itself, and the same step twice with another queue order. Details: `Audit.md`, 2027-01-02, section 1.
* [ ] **Fair comparison:** the 119x is against our own `propagate()`. Verilator was measured on 78 circuits (`Design_Notes.md` 6.3). Missing: another simulator that runs many tests at once.
* [ ] **Gate order** (side result): say what is ours and what is not (`Related_Works.md` 0.8). Known: clock logic first, then flops, then data logic (US 7,080,365). Not found so far: the gates inside latches sorted by distance from the clock, and the measurement over many flop designs.
* [x] **Verilator times on the IWLS circuits: the stored ones are fine** (checked 2027-01-02). On the same 11 circuits they are 0.77 to 1.38 times the plain-Verilog times. The 4 to 25 times came from reports in which Verilator ran Darion's gate-built flops (`--gls-flops`), not from the cell library. Claim 9 stands.
* [x] **Time from circuit to verdict** (2027-01-02, 69 course circuits): `propagate()` 0.24 ms, Icarus 5 ms, Verilator 5 s (middle); `Audit.md`, 2027-01-02, section 2. Open: the same with Verilator's library built beforehand, and through the judge itself (JSON in, verdict out).

## Parked
* **Dropped since the change of direction (2026-12-31):** the bitmap sweep (dropped), the latch ordering in `optimize()` (abandoned; what it could do and why: `research/Design_Notes.md` section 5), loop detection for the sweep, trying the sweep when `propagate()` reaches its limit, truth-table groups, a plain BFS for `optimize('simulate')`, and marking the clock in the app. Texts: `research/Sweep_Methods.md` section 24.
* **Split** (latches in waves, ordinary logic in one sweep): parked by the author on 2026-12-30 in favour of one full sweep, then `propagate()`. RISC-V 1.21x (A) and 1.38x (B) of `propagate()`, a 32x32 multiplier 4.7x and 4.9x, small computers 0.8-1.0x. Only for circuits where no flop makes a clock; with that choice A is as accurate as the new order (39 against 42 wrong of 7,927), B is not (59). Left to do if it comes back: the check for flop-made clocks in C++, large real circuits, macro flops (`scratch/2026-12-30-split`).
* Low priority: the Truth Table button changes a circuit with memory (a 4-bit counter lost its count; plain logic is unharmed). Fix: run `truthTable()` on a JSON copy (author's idea). Tested 2026-12-25 on 8 circuits: the original stays untouched and the copy takes 0.2 ms or less. Match the gates component by component, not by position. Warn when the circuit has loops: its table depends on the order of the rows.
* Edits through the sweep in COMPILE mode: dropped by the author (2026-12-25). Edits keep using `propagate`; it only costs time on very deep circuits (hyp: 0.28 s per edit).
* Prefetch in `propagate`: dropped by the author (2026-12-25). It measured 1.19x in a scratch build.
* More visual simulators: not needed, Logisim-evolution and Digital are enough (2026-12-25).
* Same-tick changes in timed mode (B8) are a property of the delay model, not a bug (decided 2026-12-25; `Timing_Report.md`, "Known deviations and limits"). Only if exact ties must ever match Icarus to the picosecond, or `optimize()` must not move them: apply all changes of a tick, then evaluate each gate once.
* Future plan (author's idea, 2026-12-25), much later: in the timing diagram, choose the inputs and outputs and their order first, then run. This would also show plain inputs such as reset, which are not recorded today.
* Maybe never: move a wire in one step (`rewire`), without the unknown in between (decided 2026-12-25). Cutting or deleting a wire makes the gate unknown, and that is right: keeping the old value would hide the edit. A scratch version works (0 of 448 edits changed anything; `Claims.md`, Claim 8). Only needed for a "drag this wire end" action, or if the paper claims that edits keep the state.
* Unverified citations (Digital's oscillation limit, VCS/Xcelium defaults, Wang and Maurer pages, Riedel pages, LCS reference).
* Real timing from a cell library. Fitting per-type delays to GSCLib was tried and does not help whole paths (`Failed_Paths.md`, 2026-12-23); it would need one delay line per library cell and drive strength, then a check against OpenSTA/SDF.

---
# Works in scratch, not in the app yet
Built and tested in a copy.
* **512-row method** with macro flops and with hand-built flops, both modes (section 1)
* Word-level macros: adder, multiplier, ALU, ROM, RAM, register (section 5)
* No longer planned: bitmap sweep, the gate orders for the sweep, split, truth-table groups (`research/Sweep_Methods.md` section 24)

---
# Done
Newest first in each group. Details: `CHANGELOG.md` (from 2026-12-24), `research/Claims.md`, `research/Design_Notes.md`.

### App and clocks
* [x] **Simpler DFFSR macro** in `reactor/Macro.h` (author's design, 2026-12-31, `Design_Notes.md` 4.5)
* [x] **Same answer in any gate order**, by testing with a reset first (2026-12-25). The engine did not change. Rules for tests and the judge:
  1. Reset first, and again at random moments during the test, many times.
  2. Asynchronous reset: check the outputs while reset is on, without clocking. Synchronous reset: clock while reset is on.
  3. Never change data together with a clock edge, or two clocks together. Change data while the clock is low.
  4. Compare with the expected values, not with "all 0".
  5. Use `propagate`, or `sweep` after `optimize()`. Never `sweep` on an unsorted circuit.
  6. Does not cover state that no reset reaches (memories, flops without a reset): write it before reading it.
* [x] 64-bit simulated time, and timed mode about 20% faster (2026-12-24)
* [x] Watch speed in the toolbar matches the real clock rate (2026-12-24)
* [x] Clock delays in ns, at least 50 ps, and the clock's own speed is shown (2026-12-24)
* [x] Timing diagram: zoom, time units, real starting levels (2026-12-24)
* [x] Clocks stop properly, time returns to 0, a delay of 0 no longer freezes the app (2026-12-24)
* [x] `writetojson` keeps clocks and their delays (2026-12-24)
* [x] Delete and undo reworked around `hide()` and `reveal()` (2026-12-24)
* [x] Properties panel docked inside the window (2026-12-24)

### Engine fixes
* [x] `DFFSR_gate`: Q no longer pulses during reset or set, and the 43 IWLS netlists were converted again with it (2026-12-25)
* [x] Inputs and clocks are defined: input limit 0 or 1 is an input, 255 is a clock, and it ticks only while ticking is on. No separate class or flag (2026-12-25)
* [x] Deleted gates come back together, each wire to its own pin. Several deletes are undone newest first, which `reveal()` now says (2026-12-25)
* [x] `toggle_timed` and the functions built on it are marked as only for testing (2026-12-25)
* [x] Memory overflow when a gate's target list grew after `optimize()` (2026-10-25)
* [x] `get_ic` read past the end of short files (2026-10-25)
* [x] `connect` passes on a source that was unknown and gets recomputed (2026-10-25)
* [x] Changing a gate's type in place
* [x] Gates are limited to 255 inputs, larger sizes are refused
* [x] `reactor/` cleaned of dead code and unused flags (2026-10-25)

### Speed
* [x] Packed target lists (hitlists), checked on six circuits (2026-12-22)
* [x] Flip-flop macros, DFF and DFFSR
* [x] Macros queued by their `MACRO` output value, start-up rule removed, changes counted as evaluations (2026-10-25)
* [x] Macro power-up rule: unknown until loaded, unless `init` is set (2026-10-25)

### Correctness checks
* [x] `mem_ctrl` with gate-level flops: Darion was right. The gate-level Icarus run has a race at zero delay; with 10 ps per flop, Darion, Icarus and Verilator agree (2026-12-25)
* [x] New `DFFSR_gate` netlists: all 43 IWLS circuits match Icarus in every flop (1,000 cycles, the seven largest 300), the 36 smaller ones also Verilator; ISCAS85, ISCAS89 and EPFL outputs at 5,000 vectors (2026-12-25)
* [x] Same-tick changes (B8) explained: one change counts as just before the other, as in real wires. With 1 ps between them, Icarus gives the same times (2026-12-25)
* [x] Why `propagate` and sweep power up differently on 11 OpenCores circuits: flip-flops that the reset does not reach
* [x] The 9 circuits where bitmap and `propagate` differ: only flip-flop start values, gone after the first reset (2026-12-23)
* [x] RISC-V programs on gate-level CPUs: three cores, six programs (2026-12-22)
* [x] Basic circuit judge test (2026-12-22, scratch)
* [x] State check against Icarus, 0 mismatches
* [x] DFFSR against the library cell: 81 combinations, 18 differ, no design check depends on them
* [x] Timing test suites
* [x] Digital oscillation test
* [x] Bug-finding case study on tv80

### Measurements
* [x] 512-row method with macro flops: 10 real circuits right, 119x of `propagate()`; 4,200 random counters and state machines, 0 real errors in the right mode with ideal flops in the chips (2026-12-31, scratch; with 6-NAND flops waves do have errors, `Design_Notes.md` 6.4)
* [x] Why macro flops go wrong in `propagate()`: they read their inputs one wave late. Order of the checks inside the flop: all 120 tried against a ten-gate flop, the author's is one of the best 12 (2026-12-31, `Design_Notes.md` 4.5)
* [x] Gate-level flops do not have this error: 0 of 4,200 (2026-12-31)
* [x] The last 4 circuits as transistors in ngspice: hardware agrees with `propagate()` in 3 (2026-12-31)
* [x] All benchmark scripts checked on 89 circuits and fixed, all speed tables rerun; the old Icarus times on ITC99, OpenCores and DMA were wrong (2026-12-25)
* [x] tv80 in Verilator: the testbench overwrote the first program byte during reset; fixed, 0 mismatches with all three flop libraries (2026-12-25)
* [x] ISCAS89 with Darion's gate-level flop in Icarus and Verilator, 15 of 15 agree (`DARION_GLS_FLOPS=1`, 2026-12-25)
* [x] Edit cost repeated and pinned: 0 wrong gates in 78 runs, slowest edit 11.2 ms, against 0.17-4.65 s for an Icarus recompile (2026-12-25)
* [x] Speed baseline for the new `optimize()`: 80 circuits, three pinned runs (2026-12-25)
* [x] Digital and Logisim-evolution without their UI, 9 circuits each (2026-12-23)
* [x] Levelized event queue as a baseline (2026-12-22)
* [x] Same netlist against Icarus and Verilator, including des_perf and vga_lcd (2026-12-20)
* [x] One evaluation rule against a type `switch` (SIMA ablation)
* [x] Object-oriented against data-oriented, on both machines (Claim 13)
* [x] Pointers against indices and CSR: index edges are 13-14% slower

### Tests and tools
* [x] One command for the regular checks: `tests/run_checks.py`, with the tv80 program included (2026-12-25)
* [x] RISC-V programs as a test in the repo: `tests/riscv_test.py`, netlists generated when needed (2026-12-25)
* [x] `perf` reports no longer come out empty: the benchmarks wait until `perf` is ready, and say so if a report has no samples (2026-12-25)
* [x] Parsers build gate-level flip-flops, circuit archive refreshed (2026-12-22)
* [x] Reset is held in all sequential test harnesses (2026-12-20)
* [x] Macro, connect and edit-after-`optimize()` checks in `tests/integrity_test.py` (2026-10-25)
* [x] Verilator library fixed and master tests rerun (Claim 9 superseded)
* [x] `tests/` tidied into one place

### Reading and paper
* [x] Papers: Dahlgren, LECSIM, ESSENT, and Maurer's patents and papers
* [x] Claims audit

### Tried and dropped
More in `research/Failed_Paths.md`.
* [x] Sorting the gates by time in `optimize()`: no faster than today's order, also when made exactly topological (77 circuits, 2026-12-26)
* [x] Converting projects with ICs from before 2026-09-05: not needed, old files are not supported (2026-12-25)
* [x] Tarjan (loop-based) memory layout, dropped 2026-12-22
* [x] Cutting flip-flop loops in the order (Claim 12), replaced by macros
* [x] Fitting gate delays to a real cell library: single gates improve, whole paths don't (2026-12-23)
* [x] Bitmap sweep: surpassed by the 512-row method (2026-12-31)
* [x] Running macros inside the wave, or first in each wave: 5-12% slower for one circuit in 4,200 (2026-12-31)
* [x] Fewer re-evaluations within a wave: optional, and nothing depended on it (2026-12-25)
