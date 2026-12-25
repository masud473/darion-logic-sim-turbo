# TODO

Rewritten 2026-12-22, updated 2026-12-24. The scratch scripts and folders named here are in `scratch/archive-2026-12-23.tar.xz`. Three parts: **[Open](#open)**, **[Works in scratch, not in the app yet](#works-in-scratch-not-in-the-app-yet)** and **[Done](#done)**. Findings are in `research/Claims.md`, sweep work in `research/Sweep_Methods.md`, ideas that did not pay off in `research/Failed_Paths.md` (check it before any speed work), long designs in `research/Design_Notes.md` section 4.

---
# Open

## 0. Next: new `optimize()`, loop detection and bitmap sweep (top priority since 2026-12-23)
One piece of work, in a scratch build first. Full plan: `Sweep_Methods.md` section 18.
* [ ] Loop detection in C++: leftovers in list order, alarm after too many sweeps, proof by a repeated state. Measure its cost.
* [ ] `optimize('simulate')`: try plain first-reached BFS instead of the topological BFS (1.16x for `propagate` over 50k gates, about even below; scratch only). Measure its build time, macros and ICs. The sweep keeps its own order. Also test orders for the timed mode.
* [ ] Right answers: small random families, 156 circuits, RISC-V, edits after `optimize()`, macro flops, Icarus and Verilator.
* [ ] Speed of the C++ build against `propagate` and today's sweep.
* [ ] Find and read the papers listed in `research/papers/README.md`. Dahlgren, LECSIM and ESSENT are done.
* [ ] Move it into `reactor/` (author's approval), then measure Claim 5 again.

## 1. Engine correctness (needed by any circuit judge)
* [ ] **Same answer in any gate order.** A gate with partly unknown inputs can depend on event order. In the judge test, a counter or shift register with its reset unwired was accepted in 7-8% of shuffled gate orders. Design and constraints: `Design_Notes.md` 4.3.

* [ ] **Today's `sweep` is wrong on some circuits built from loose gates** (self-clearing counters; latch-gated 7474 flops: 15-21% of small test runs). Use `propagate` for judging until section 0 is in. Cause: `Sweep_Methods.md` 10.4.

* [ ] **Edits must not wipe the flops.** Moving one wire first makes the gate unknown, and that spreads into the flops (Claim 8, edit cost). One-step `rewire` works in a scratch copy (0 of 448 edits damaged, matches a mux reference). Left: loops made by an edit, macro flops, timed mode, then move it into `reactor/` (author's approval) and use it in the UI/API.
* [ ] **Edits in COMPILE mode** use `propagate`; use the sweep instead (hyp: 0.28 s per edit), and run `optimize()` again after a batch of edits.

* [ ] **Timed mode, same-tick inputs (B8):** two inputs changing in the same tick can delay a pending output (up to one gate delay), and the time can depend on gate order, so `optimize()` can change a timing result, and on an exact reset/clock race a count (4 of 2,100 stress runs). Settled values of loop-free circuits are always right. Apply all changes of a tick before evaluating, or restore the old time when the output flips back. Found with Icarus (`Timing_Report.md`).
* [ ] Low priority, only tests use it: **`toggle_timed` changes the value at once, not at its time:** of two future changes on one input, the first is lost. Carry the value in the event (`twotoggles.py`).
* [ ] **Define `Variable` properly** (now an empty, unused class): delays as 64-bit C numbers in the Python object; `CPP_Gate` stays 24 bytes. (A clock stays marked by `inputlimit = 255`, decided 2026-12-24.)
* [ ] **DFFSR_gate: Q pulses during reset** when the clock rises with D = 1. Add RN and SN to the output-stage gates (3-input NANDs), then re-run the state checks; it changes the netlist of every circuit with this flop.
* [ ] Timing diagram: record plain inputs such as reset.
* [ ] Projects with ICs saved before 2026-09-05 use the old gate numbers (IC input pin 9, now 8) and load without IC input pins. Convert them on load, or warn.
* [ ] **`truthTable()` must not change the circuit:** save and restore all state, and refuse or warn when the circuit has loops. Evaluating 64 rows at once would also make it much faster.
* [ ] **Restoring deleted gates out of order** can leave wrong gates; refuse it or document it (`Sweep_Methods.md` 20). Still so after the `hide()`/`reveal()` rework (2026-12-24): if the pin was rewired meanwhile, `reveal()` connects over the new wire and the gate is wrong from then on. Undo in the app restores in order.
* [ ] After the 2V or k+1 alarm, test for a repeated state before calling it endless; both limits are proven not to be bounds.

## 2. Speed
* [ ] **Prefetch in `propagate`:** 1.19x on 8 real circuits in a scratch build. Decide whether to merge it.
* [ ] Measure packed hitlists and macro dispatch in the full engine and record both in `Benchmark/9700X.md` (only harness numbers are stored for packing; dispatch was within 0.3% but the table is missing).
* [ ] **Truth-table groups, after section 0** (`Sweep_Methods.md` section 19): 1.43x over the new sweep on real circuits in a test program, up to 5.6x. First decide how a folded gate is read and edited, and how unknown values work.
* [ ] `propagate()` at its limit: try the sweep before the timed queue (16.1; tested in a copy).
* [ ] Optional: fewer re-evaluations of reconvergent logic within a wave (a side effect cut c6288's evaluations by 31%).

## 3. Measurements for the paper
* [ ] Edit cost again, pinned and repeated, against Icarus, a Verilator rebuild and a visual simulator on the same edits. Supporting table only: editing is expected of a visual simulator.
* [ ] **Speed of 2-3 visual simulators.** Done without UI on 2026-12-23: Digital (9 circuits) and Logisim-evolution (9), results in `Research_Notes.md` 3b+. Left: one more simulator, Verilator on the same rows, more circuits.
* [ ] **Main figure** - cumulative ablation: add one optimization at a time and measure each step.
* [ ] An ARM and an Intel machine (`Research_Notes.md` 6b); only one older x86 is covered.
* [ ] Laptop: why `propagate` loses ground to Icarus on ISCAS85 while `sweep` gains.
* [ ] tv80 workload: its Verilator testbench disagrees with Icarus. Retest with the nonblocking library.

* [ ] Rerun the stored sequential benchmark tables with the fixed reset (numbers from before 2026-12-19 used a random reset).
* [ ] Why `propagate` and sweep power up differently on 11 OpenCores circuits.

## 4. CPU simulation
RISC-V is done with plain gates: three cores, six programs, checked against an emulator and Icarus (`Sweep_Methods.md` 9.3; files in `scratch/archive-2026-12-22.tar.xz`).
* [ ] Move the RISC-V circuits and their runner into `tests/`, so they are kept in git.

## 5. Test tooling and docs
* [ ] `--rtl` / `--gls` flags on every test script in place of `DARION_GLS_FLOPS`. So far only `master_test.py` and `verify_state.py` have `--gls-flops`.
* [ ] ISCAS89 scripts: a gate-level flop for Icarus and Verilator (Darion already uses one there).
* [ ] `tests/src/benchmark.py`: `perf` can miss its "enable" signal under load and then prints an empty table. Retry, or fail loudly.
* [ ] Add the tv80 workload to the regular checks.

## 6. Macros (last: only after everything above, decided 2026-12-24)
* [ ] **Flop macros behave alike:** DFF samples on `ck != 0`, DFFSR on `ck == 1`; DFF keeps an unknown D, DFFSR loads 0. Rerun the 13 Icarus comparisons and tv80 after the change.
* [ ] **mem_ctrl** needs DFFSR's unknown-D-loads-0 rule to match Icarus. Find out why (`Design_Notes.md` 4.2).
* [ ] ROM and RAM, with loading, saving and reading of the contents.
* [ ] Register file, and an N-bit register with enable and reset.
* [ ] Sort support: put the macro-to-Q edge into `optimize()` (sweep 1.21x over `propagate` with macro flops, scratch only) and the same for combinational macros. First check mem_ctrl, whose final state changed with this edge.
* [ ] High-impedance values: option B, a real Z value with `tribuf` and `bus` macros (`Design_Notes.md` 4.1).
* [ ] Loose ends: a cut RN or SN, hide/reveal and disconnect, the UI value of a macro gate, macros inside user ICs, the unused `init` field.
* [ ] Optional: a power-up setting (unknown, zero, seeded random); word-level macros (counter, adder, comparator, shifter, mux, decoder).
* [ ] **Clock delivery with macro flops.** Every flop is woken on both clock edges: 49% of `propagate`'s evaluations on b19, about 89% on vga_lcd. Idea, untested: do nothing on the inactive edge, and touch only flops whose D differs from Q on the active one.
* [ ] After RAM and ROM: run a RISC-V core and tv80 with their memory inside the circuit.

## Parked
* Unverified citations (Digital's oscillation limit, VCS/Xcelium defaults, Wang and Maurer pages, Riedel pages, LCS reference).
* Real timing from a cell library. Fitting per-type delays to GSCLib was tried and does not help whole paths (`Failed_Paths.md`, 2026-12-23); it would need one delay line per library cell and drive strength, then a check against OpenSTA/SDF.

---
# Works in scratch, not in the app yet
Built and tested in a copy. Each one still has an open item above.
* New gate order with the bitmap sweep (section 0)
* One-step `rewire`, so edits don't wipe the flip-flops (section 1)
* Prefetch in `propagate`, 1.19x (section 2)
* Truth-table groups, 1.43x, in a test program (section 2)
* Trying the sweep when `propagate()` reaches its limit (section 2)
* RISC-V circuits and their runner (section 4)
* Macro-to-Q edge in the sort, 1.21x (section 6)

---
# Done
Newest first in each group. Details: `CHANGELOG.md` (from 2026-12-24), `research/Claims.md`, `research/Design_Notes.md`.

### App and clocks
* [x] 64-bit simulated time, and timed mode about 20% faster (2026-12-24)
* [x] Watch speed in the toolbar matches the real clock rate (2026-12-24)
* [x] Clock delays in ns, at least 50 ps, and the clock's own speed is shown (2026-12-24)
* [x] Timing diagram: zoom, time units, real starting levels (2026-12-24)
* [x] Clocks stop properly, time returns to 0, a delay of 0 no longer freezes the app (2026-12-24)
* [x] `writetojson` keeps clocks and their delays (2026-12-24)
* [x] Delete and undo reworked around `hide()` and `reveal()` (2026-12-24)
* [x] Properties panel docked inside the window (2026-12-24)

### Engine fixes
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
* [x] The 9 circuits where bitmap and `propagate` differ: only flip-flop start values, gone after the first reset (2026-12-23)
* [x] RISC-V programs on gate-level CPUs: three cores, six programs (2026-12-22, scratch)
* [x] Basic circuit judge test (2026-12-22, scratch)
* [x] State check against Icarus, 0 mismatches
* [x] DFFSR against the library cell: 81 combinations, 18 differ, no design check depends on them
* [x] Timing test suites
* [x] Digital oscillation test
* [x] Bug-finding case study on tv80

### Measurements
* [x] Digital and Logisim-evolution without their UI, 9 circuits each (2026-12-23)
* [x] Levelized event queue as a baseline (2026-12-22)
* [x] Same netlist against Icarus and Verilator, including des_perf and vga_lcd (2026-12-20)
* [x] One evaluation rule against a type `switch` (SIMA ablation)
* [x] Object-oriented against data-oriented, on both machines (Claim 13)
* [x] Pointers against indices and CSR: index edges are 13-14% slower

### Tests and tools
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
* [x] Tarjan (loop-based) memory layout, dropped 2026-12-22
* [x] Cutting flip-flop loops in the order (Claim 12), replaced by macros
* [x] Fitting gate delays to a real cell library: single gates improve, whole paths don't (2026-12-23)
