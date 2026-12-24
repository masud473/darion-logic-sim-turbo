# TODO

Rewritten 2026-12-22, updated 2026-12-24. The scratch scripts and folders named here are in `scratch/archive-2026-12-23.tar.xz`. This file lists open work only, shortest path first. Findings are in `research/Claims.md`, sweep work in `research/Sweep_Methods.md`, ideas that did not pay off in `research/Failed_Paths.md` (check it before any speed work), long designs in `research/Design_Notes.md` section 4.

## 0. Next: new `optimize()`, loop detection and bitmap sweep (top priority since 2026-12-23)
One piece of work, in a scratch build first. Full plan: `Sweep_Methods.md` section 18.
* [x] Traced the 9 circuits: only flip-flop start values differ, gone after the first reset (2026-12-23).
* [ ] Loop detection in C++: leftovers in list order, alarm after too many sweeps, proof by a repeated state. Measure its cost.
* [ ] `optimize('simulate')`: try plain first-reached BFS instead of the topological BFS (1.16x for `propagate` over 50k gates, about even below; scratch only). Measure its build time, macros and ICs. The sweep keeps its own order. Also test orders for the timed mode.
* [ ] Right answers: small random families, 156 circuits, RISC-V, edits after `optimize()`, macro flops, Icarus and Verilator.
* [ ] Speed of the C++ build against `propagate` and today's sweep.
* [ ] Find and read the papers listed in `research/papers/README.md`. Dahlgren, LECSIM and ESSENT are done.
* [ ] Move it into `reactor/` (author's approval), then measure Claim 5 again.

## 1. Engine correctness (needed by any circuit judge)
* [ ] **Same answer in any gate order.** A gate with partly unknown inputs can depend on event order. In the judge test, a counter or shift register with its reset unwired was accepted in 7-8% of shuffled gate orders. Design and constraints: `Design_Notes.md` 4.3.
* [ ] **Flop macros behave alike:** DFF samples on `ck != 0`, DFFSR on `ck == 1`; DFF keeps an unknown D, DFFSR loads 0. Rerun the 13 Icarus comparisons and tv80 after the change.
* [ ] **mem_ctrl** needs DFFSR's unknown-D-loads-0 rule to match Icarus. Find out why (`Design_Notes.md` 4.2).

* [ ] **Today's `sweep` is wrong on some circuits built from loose gates** (self-clearing counters; latch-gated 7474 flops: 15-21% of small test runs). Use `propagate` for judging until section 0 is in. Cause: `Sweep_Methods.md` 10.4.

* [ ] **Edits must not wipe the flops.** Moving one wire first makes the gate unknown, and that spreads into the flops (Claim 8, edit cost). One-step `rewire` works in a scratch copy (0 of 448 edits damaged, matches a mux reference). Left: loops made by an edit, macro flops, timed mode, then move it into `reactor/` (author's approval) and use it in the UI/API.
* [ ] **Edits in COMPILE mode** use `propagate`; use the sweep instead (hyp: 0.28 s per edit), and run `optimize()` again after a batch of edits.

* [ ] **Timed mode, same-tick inputs (B8):** two inputs changing in the same tick can delay a pending output (up to one gate delay), and the time can depend on gate order, so `optimize()` can change a timing result, and on an exact reset/clock race a count (4 of 2,100 stress runs). Settled values of loop-free circuits are always right. Apply all changes of a tick before evaluating, or restore the old time when the output flips back. Found with Icarus (`Timing_Report.md`).
* [ ] **A clock with 0 delay freezes the app** (the default when "clock" is ticked): events are drained up to the next edge, which never moves forward. HIGH and LOW: start at 1,000, minimum 1 (1 ps runs, but the counter never moves; `appzero.py`, `mindelay.py`).
* [ ] **The Frequency box is not the clock rate.** `task_manager` sleeps about 7 times per edge on small counters: 100 gives about 13 edges/s. Qt rounds sleeps to whole ms, so 2,000 and above (0.5 ms or less) runs flat out, about 9,900 edges/s. Fix: run the clock in 2-4 ms slices with one short non-zero sleep between them (a prototype reached 1.3-4.3 M edges/s in the real window; `appslice.py`). Never `sleep(0)`: it repaints on almost every edge.
* [ ] **Simulated time never goes back to 0**, not in `reset()` or `clearcircuit()`, and it keeps moving with ticking off. Set it to 0 in both, clear the event queues in `clearcircuit()`, and drop clock events when ticking stops (`noreset.py`).
* [ ] **`toggle_timed` changes the value at once, not at its time:** of two future changes on one input, the first is lost. Carry the value in the event (`twotoggles.py`).
* [ ] **`writetojson`/`readfromjson` lose the clock setting and its delays** (the app's project files keep them; `vardef.py`).
* [ ] **Define `Variable` properly** (now an empty, unused class): delays as 64-bit C numbers in the Python object, "is a clock" as a flag bit instead of `inputlimit = 255`; `CPP_Gate` stays 24 bytes. Raise the delay limit (65,535 in `set_pulse`, 65,000 in `properties.py`) together with 64-bit time.
* [ ] **Timed mode: 32-bit time runs out at 4.29 ms** since delays are in ps: the clock object stops silently, and a circuit that is switching at that moment can go wrong or never settle (`Timing_Report.md`). **Fix built and tested in scratch (2026-12-23, `2026-12-23-time64/reactor64c`), waiting for approval to move into `reactor/`:** 64-bit time, with time and location compared as one 128-bit number; no wrong results, 20% less time on average over 17 circuits. An 8-byte event (`reactor64m`) saves 26% but breaks if waiting events are 2.1 ms or more apart. Test H4 expects the wrap and must be changed with it.
* [ ] **DFFSR_gate: Q pulses during reset** when the clock rises with D = 1. Add RN and SN to the output-stage gates (3-input NANDs), then re-run the state checks; it changes the netlist of every circuit with this flop.
* [ ] Timing diagram: lower `MIN_PPT` and `DEF_PPT` for picosecond times; record plain inputs such as reset; draw the starting value instead of unknown.
* [ ] **`truthTable()` must not change the circuit:** save and restore all state, and refuse or warn when the circuit has loops. Evaluating 64 rows at once would also make it much faster.
* [ ] **Restoring deleted gates out of order** can leave wrong gates; refuse it or document it (`Sweep_Methods.md` 20).
* [ ] After the 2V or k+1 alarm, test for a repeated state before calling it endless; both limits are proven not to be bounds.

## 2. Macros
* [ ] ROM and RAM, with loading, saving and reading of the contents.
* [ ] Register file, and an N-bit register with enable and reset.
* [ ] Sort support: put the macro-to-Q edge into `optimize()` (sweep 1.21x over `propagate` with macro flops, scratch only) and the same for combinational macros. First check mem_ctrl, whose final state changed with this edge.
* [ ] High-impedance values: option B, a real Z value with `tribuf` and `bus` macros (`Design_Notes.md` 4.1).
* [ ] Loose ends: a cut RN or SN, hide/reveal and disconnect, the UI value of a macro gate, macros inside user ICs, the unused `init` field.
* [ ] Optional: a power-up setting (unknown, zero, seeded random); word-level macros (counter, adder, comparator, shifter, mux, decoder).

## 3. Speed
* [ ] **Clock delivery with macro flops.** Every flop is woken on both clock edges: 49% of `propagate`'s evaluations on b19, about 89% on vga_lcd. Idea, untested: do nothing on the inactive edge, and touch only flops whose D differs from Q on the active one.
* [ ] **Prefetch in `propagate`:** 1.19x on 8 real circuits in a scratch build. Decide whether to merge it.
* [ ] Measure packed hitlists and macro dispatch in the full engine and record both in `Benchmark/9700X.md` (only harness numbers are stored for packing; dispatch was within 0.3% but the table is missing).
* [ ] **Truth-table groups, after section 0** (`Sweep_Methods.md` section 19): 1.43x over the new sweep on real circuits in a test program, up to 5.6x. First decide how a folded gate is read and edited, and how unknown values work.
* [ ] `propagate()` at its limit: try the sweep before the timed queue (16.1; tested in a copy).
* [ ] Optional: fewer re-evaluations of reconvergent logic within a wave (a side effect cut c6288's evaluations by 31%).

## 4. Measurements for the paper
* [ ] Edit cost again, pinned and repeated, against Icarus, a Verilator rebuild and a visual simulator on the same edits. Supporting table only: editing is expected of a visual simulator.
* [ ] **Speed of 2-3 visual simulators.** Done without UI on 2026-12-23: Digital (9 circuits) and Logisim-evolution (9), results in `Research_Notes.md` 3b+. Left: one more simulator, Verilator on the same rows, more circuits.
* [ ] **Main figure** - cumulative ablation: add one optimization at a time and measure each step.
* [ ] An ARM and an Intel machine (`Research_Notes.md` 6b); only one older x86 is covered.
* [ ] Laptop: why `propagate` loses ground to Icarus on ISCAS85 while `sweep` gains.
* [ ] tv80 workload: its Verilator testbench disagrees with Icarus. Retest with the nonblocking library.

* [ ] Rerun the stored sequential benchmark tables with the fixed reset (numbers from before 2026-12-19 used a random reset).
* [ ] Why `propagate` and sweep power up differently on 11 OpenCores circuits.

## 5. CPU simulation
RISC-V is done with plain gates: three cores, six programs, checked against an emulator and Icarus (`Sweep_Methods.md` 9.3; files in `scratch/archive-2026-12-22.tar.xz`).
* [ ] Move the RISC-V circuits and their runner into `tests/`, so they are kept in git.
* [ ] After RAM and ROM: run a RISC-V core and tv80 with their memory inside the circuit.

## 6. Test tooling and docs
* [ ] `--rtl` / `--gls` flags on every test script in place of `DARION_GLS_FLOPS`.
* [ ] ISCAS89 scripts: a gate-level flop for Icarus and Verilator (Darion already uses one there).
* [ ] `src/benchmark.py`: `perf` can miss its "enable" signal under load and then prints an empty table. Retry, or fail loudly.
* [ ] Add the tv80 workload to the regular checks.
* [ ] `README.md` line 97 describes the old "book-array", not the current rule. Author to check.

## Parked
* Unverified citations (Digital's oscillation limit, VCS/Xcelium defaults, Wang and Maurer pages, Riedel pages, LCS reference).
* Real timing from a cell library. Fitting per-type delays to GSCLib was tried and does not help whole paths (`Failed_Paths.md`, 2026-12-23); it would need one delay line per library cell and drive strength, then a check against OpenSTA/SDF.

## Done (details in `research/Claims.md` and `research/Design_Notes.md`)
Claims audit, gate mutation fix, SIMA `switch` ablation, timing suites, state verification (0 mismatches against Icarus); fan-in guard; flop-cut experiment (Claim 12, replaced by macros); OOP against data-oriented evidence (Claim 13, both machines); Verilator library fix and master-test re-runs (Claim 9 superseded); pointers against indices and CSR (index edges 13 to 14% slower); packed hitlists with signed `capacity` and macros implemented (`Design_Notes.md`); macro queueing by the `MACRO` output value, start-up rule removed, macro changes counted in evaluations (2026-10-25); heap overflow in hitlist growth after `optimize()` found and fixed (2026-10-25); `tests/` consolidated; `get_ic` bounds fix (a latent out-of-bounds read exposed by heap layout, 2026-10-25); DFFSR checked against the library cell over 81 single-flop combinations (18 differ, no design check depends on them); macro power-up rule decided from the tv80 workload (unknown until loaded, unless `init`, 2026-10-25); Maurer patents and papers read; Digital oscillation test; bug-localisation case study on tv80; Tarjan layout study (dropped 2026-12-22, see `Failed_Paths.md`); code cleanup of `reactor/` (commented-out dead code and unused flag constants removed, 2026-10-25); `connect` propagation fix for recomputed unknown sources and the macro, connect and edit-after-optimize checks added to `tests/integrity_test.py` (2026-10-25).
Since then: ideas already measured are listed in `Failed_Paths.md`; same-netlist comparison with Icarus and Verilator, including des_perf and vga_lcd (2026-12-20, `Sweep_Methods.md` section 6); reset held in all sequential harnesses (2026-12-20); parsers build gate-level flops and the circuit archive was refreshed (2026-12-22); RISC-V programs on gate-level CPUs (2026-12-22); basic circuit judge test (2026-12-22, scratch). Levelized event queue baseline and a check of the packed edge lists on six circuits (2026-12-22).
