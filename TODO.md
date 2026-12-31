# TODO

Rewritten 2026-12-22, updated 2026-12-30. The scratch scripts and folders named here are in `scratch/archive-2026-12-23.tar.xz`. Three parts: **[Open](#open)**, **[Works in scratch, not in the app yet](#works-in-scratch-not-in-the-app-yet)** and **[Done](#done)**. Findings are in `research/Claims.md`, sweep work in `research/Sweep_Methods.md`, ideas that did not pay off in `research/Failed_Paths.md` (check it before any speed work), long designs in `research/Design_Notes.md` section 4.

---
# Open
Order decided by the author on 2026-12-30: **easy gains, new `optimize()`, sweep, then probably macros.** Every engine change goes into a scratch build first, then into `reactor/` with the author's approval, then `python tests/run_checks.py`.

Added 2026-12-31: the **512-row method** (section 5) comes after the flop macros: `optimize()`, macro flops, 512-row method.

## 1. Easy gains and normal fixes (first)
* [ ] **Simpler DFFSR macro** (small, author does it, design and code in `Design_Notes.md` 4.5): the remembered D acts as the first latch, and clear or set takes over both it and Q. Fixes self-clearing counters, 1.10x in `propagate`, tested in scratch. Then: write the plain `DFF` the same way (with the next item), rebuild, `python tests/run_checks.py`, changelog. With register modules the same rule took self-clearing counters from 37-48% wrong to 0 of 9,024 (`scratch/2026-12-30-modules/cpp`). Small, so it is here and not in section 4.
* [ ] **Flop macros behave alike:** DFF samples on `ck != 0`, DFFSR on `ck == 1`; DFF keeps an unknown D, DFFSR loads 0. Rerun the 13 Icarus comparisons and tv80 after the change.
* [ ] The text reader in `tests/src/benchmark_iwls.py` leaves some pins unconnected (`[0:0]` inputs of wb_dma, three nets of DMA). It only runs when the `.json` copy is missing, as in a fresh clone. Use `scripts/iwls_parser.py` there, which is right.
* [ ] `--rtl` / `--gls` flags on the remaining test scripts, in place of `DARION_GLS_FLOPS`.
* [ ] Write the findings of 2026-12-29 and 30 into `research/` (`Sweep_Methods.md`, `Related_Works.md`, `Failed_Paths.md`). They are only in the READMEs of `scratch/2026-12-29-trace-failures`, `2026-12-30-split` and `2026-12-30-modules`.
* [ ] Find and read the papers still missing in `research/papers/README.md`. Also the full GL0AM paper, close to our sweep work. (The Southampton paper, Ravel-XL, was read on 2026-12-30: see `Related_Works.md` 0.8.)
* [ ] Optional: the two "clean-up" notes in `editor/circuit/commands.py` (`ConnectCommand`, `SwapWireCommand`).

## 2. New `optimize()`: the gate order
**START HERE. Final design, decided 2026-12-31: `research/Design_Notes.md` section 5.** It replaces the order and the steps described below, which stay as history.
* [ ] Go through the design with the author, step by step. **Nothing is built before the author fully understands it.**
* [x] Final check passed (2026-12-31): 27 real circuits, 212,460 generated ones, 19 computers. Still to test: flop macros and registers with this order, and no clock marked.
* [ ] Write it fresh in a scratch build, then move it into `reactor/` (author's approval).

Built and tested in scratch (2026-12-28), checked again against Icarus (2026-12-30).

**Problem.** `sweep()` goes through the gates once, in stored order, and hands changes that point backwards to `propagate()`. Today's order from `optimize('sweep')` does not know which gates form latches or where the clock goes. New data can then reach a latch before the clock has closed it, and the flop stores the wrong value. In the test circuits, where `propagate()` is right, today's sweep is wrong in 3.4% of the ordinary designs and 9.5% of the random state machines.

**The new order:** inputs | ordinary gates | clock and latch gates, nearest the clock first. The clock then travels through the latches the way it does in `propagate()`.

**How `optimize()` finds it:**
1. Run today's DFS. Gates in a loop, and everything behind them, stay stuck.
2. Take out all pairs of gates that feed each other (the usual latch) and let the DFS go on where it stopped.
3. If gates are still stuck, there are longer loops. For each back edge, walk forward along `hitlist` from the reader to the source; the path is the loop. Look first only at gates stored between the two, then everywhere. Take out the shortest loops, continue the DFS, repeat until nothing is stuck.
4. Count the distance of every gate from the clock (BFS). This step is needed: with only the clock's own gates sorted, plain 7474 shift registers come out wrong in 35% to 51% of the gate orders.
5. Write the list: inputs, ordinary gates by DFS, then the latch gates and the clock's own path, sorted by distance.

**The clock is marked by the student:** input limit `INFINITE` (255), or a clock name (`clk`, `clock`, `ck`, `pclk`). There is no automatic search. If nothing is marked, the sweep is not faster and pulsed latches can come out wrong.

**Limit for tangles.** The loop search gives up after a fixed amount of work, and today's order stays. Worst case tested: 27 ms at 20,000 gates. None of the 58 real circuits reaches it.

| Where `propagate()` is right | Today wrong | New wrong |
|---|---|---|
| 36 sound designs, 19,206 circuits | 659 | 0 |
| Random state machines, 18,412 | 1,744 | 65 |
| Flops as ICs, 10,794 | 623 | 0 |
| Flops as ICs inside bigger ICs, 5,190 | 298 | 1 |
| Random pieces cut into ICs, 24,422 | 2,004 | 170 |

Speed on 57 real circuits: 1.20x over today's sweep (1.43x over 50k gates), about equal to `propagate()` (1.21x over 50k). `optimize()` takes 1.3x as long.

**Known limits.** It is not a proof. It still fails on some state machines with a divided clock, on self-clearing counters, and when an IC boundary cuts through a latch, because every pin adds a gate delay. For judging, `propagate()` stays the safe choice.

Code: `scratch/2026-12-28-cpp-order/engine_forward/Order.h` (about 115 lines) and its call at the end of the sort in `Circuit.pyx`. Details: `Sweep_Methods.md` 22.6e.

**Checked against Icarus (2026-12-30).** 8,624 circuits where every simulated chip gives the same answer: today's sweep 94.69% right, `propagate()` 99.28%, the new order 99.41%, Digital 99.33%. What is left: latch memories, two-phase latch pipelines and a few divided clocks (`scratch/2026-12-29-trace-failures`).

These numbers count a circuit that does not settle as wrong, even at power-up before a latch is written. Judged by values only, on 16,551 circuits: today's sweep 94.83%, `propagate()` 99.99%, latch-first order 99.93% (12 wrong, all with a divided clock or a push button as clock); table in `research/data`.

* [x] Same order as the tested Python version, limit for tangles, ICs (2026-12-28, scratch).
* [ ] (Not needed for the final design, which does not use `take_out`.) Fix the bug in `Order.h`, `take_out`: a gate already waiting in `ready` tells its readers twice, so some real loops are missed.
* [x] *Decided 2026-12-31: those latches are left to `propagate()`, see `Design_Notes.md` section 5.* Decide on the rule for clocks made by a flop (the gates between that flop and the latches it clocks join the clock group). With the bug fix: 51 to 45 wrong on the old circuits, but 42 to 44 on new ones, so no clear gain. The split needed it, and that is parked: probably leave it out.
* [ ] Where the clock comes from: the student's mark first, then a clock pin stored in the IC, then the name. The stored pin gave 0 wrong in 5,457 circuits of flop ICs. Finding that pin when an IC is saved is untested.
* [ ] Registers and flop macros: their outputs count as inputs, and they go last with the clock path. Logic macros: inputs, macro, its outputs, then the readers. Do not sort registers like logic macros: 3,679 of 54,144 wrong, against 0 (`scratch/2026-12-30-modules/cpp`).
* [ ] `optimize('simulate')`: try plain first-reached BFS instead of the topological BFS (1.16x for `propagate` over 50k gates, about even below; scratch only). Measure its build time, macros and ICs. The sweep keeps its own order. Also test orders for the timed mode.
* [ ] Right answers and the time `optimize()` takes, on the usual sets: small random families, 156 circuits, RISC-V, edits after `optimize()`, macro flops, Icarus and Verilator.
* [ ] Move it into `reactor/` (author's approval): `Order.h`, the call, the clock mark. Then `python tests/run_checks.py`, the speed tables, `CHANGELOG.md`.
* [ ] App: a way to mark an input as the clock.

## 3. Sweep (after the new order)
**Decided by the author (2026-12-30): one full sweep, then `propagate()`, as today, with the new order.** No split, no repeated sweeps, no handling of back edges in the middle of a sweep (`Failed_Paths.md`, "Handling back edges in another way").

Plan: `Sweep_Methods.md` section 18, without its time order (dropped 2026-12-26, `Failed_Paths.md`). The bitmap alone does not fix wrong answers (`Sweep_Methods.md` 10.4), the order of section 2 does most of that.
* [ ] **Bitmap sweep with the new order.** Wrong on as many circuits as the plain sweep (51 of 8,624). Slower or equal on small computers and RISC-V so far (0.88-0.96x of `propagate()`), so measure large circuits before adding it.
* [ ] Loop detection in C++: leftovers in list order, alarm after too many sweeps. After the alarm, look for a repeated state before calling it endless (2V and k+1 are not proven bounds). Measure its cost.
* [ ] When `propagate()` reaches its limit, try the sweep before the timed queue (16.1; tested in a copy).
* [ ] Speed of the C++ build against `propagate` and today's sweep. The "before" numbers are stored (2026-12-25, 80 circuits, three pinned runs): `scratch/2026-12-25-todo-tests/results/speed_summary.json` (taken before the audit: measure `usb_funct`, `ac97_ctrl`, `mem_ctrl` and `vga_lcd` again, their clocks changed).
* [ ] Move it into `reactor/` (author's approval), then measure Claim 5 again. Use `propagate` for judging.
* [ ] **Truth-table groups, after the sweep** (`Sweep_Methods.md` section 19): 1.43x over the new sweep on real circuits in a test program, up to 5.6x. First decide how a folded gate is read and edited, and how unknown values work.

## 4. Macros (probably, after the sweep)
**Why:** whole modules gave 15x on 4-bit and 8-bit computers and 49x on a 32x32 multiplier with adder, against gates, in a copy of the C++ engine (2026-12-30). One-bit modules gave little (Python engine).
* [ ] **Word-level macros:** adder, multiplier, ALU, mux, select, decoder, counter, comparator, shifter. The first six exist in scratch (`scratch/2026-12-30-modules/cpp/engine/Words.h`, with ROM, RAM and register).
* [ ] ROM and RAM, with loading, saving and reading of the contents.
* [ ] Register file, and an N-bit register with enable and reset.
* [ ] Sort support: put the macro-to-Q edge into `optimize()` (sweep 1.21x over `propagate` with macro flops, scratch only) and the same for combinational macros. First check mem_ctrl, whose final state changed with this edge. The order to use is in section 2.
* [ ] **Q waits** (separate, to decide): macro outputs come out only when nothing else changes. Fixes `propagate` on long gated clocks (`Sweep_Methods.md` 23.4).
* [ ] **mem_ctrl** needs DFFSR's unknown-D-loads-0 rule to match Icarus. Find out why (`Design_Notes.md` 4.2).
* [ ] **Clock delivery with macro flops.** Every flop is woken on both clock edges: 49% of `propagate`'s evaluations on b19, about 89% on vga_lcd. Idea, untested: do nothing on the inactive edge, and touch only flops whose D differs from Q on the active one.
* [ ] High-impedance values: option B, a real Z value with `tribuf` and `bus` macros (`Design_Notes.md` 4.1).
* [ ] Loose ends: a cut RN or SN, hide/reveal and disconnect, the UI value of a macro gate, macros inside user ICs, the unused `init` field.
* [ ] Optional: a power-up setting (unknown, zero, seeded random).
* [ ] After RAM and ROM: run a RISC-V core and tv80 with their memory inside the circuit.

## 5. Judge (with the web version, built by the author)
* [ ] **Judge** (design decided 2026-12-25; the author builds it with the web version). No engine change needed, and no `truthTable()`.
  1. Each question gives the pin names, like a function signature: inputs `A`, `B`, outputs `Sum`. The judge loads its own copy of the file and finds the pins by label. Labels survive saving and loading (checked).
  2. Check the labels before testing, because the engine does not: no duplicates (it accepts two inputs called `A`), spaces trimmed, nothing missing or extra, inputs are variables and outputs are output pins.
  3. A test is a list of steps: set inputs, expect outputs. It starts with a reset through the circuit's own `rst` pin, not the engine's `reset()`, which only goes back to power-up. The reset rules are under Done, "Same answer in any gate order".
  4. No `rst` pin: plain logic needs no reset, a latch is set through its own inputs, a memory is written before it is read.
  5. Creating a `Circuit` puts the whole program in design mode: set the mode again afterwards.
* [ ] **Judge: missing resets it can still miss.** One flop without a reset, in circuits of 8 to 100 flops: with 30 mid-run resets, 6 of 200 were still accepted in some gate orders and rejected in others. That flop held 0 at every reset, so only its power-up value was wrong. Unknown starting values would show it (`Design_Notes.md` 4.3).
* [ ] **Judge checking in C++:** one function that runs all test rows and counts the wrong ones. Checking from Python is 39% of the time of a small job, 5% of a large one (`scratch/2026-12-26-arena-judge`). Building circuits without Python objects is a bigger step, to decide after this one.

* [ ] **512-row method: many tests at once** (decided 2026-12-31: after `optimize()` and the flop macros). One bit per test, 512 tests in one AVX-512 register, every gate computed once in sorted order. Tested in `scratch/2026-12-31-gpu`; start with `demo.py` and `demo_flop.py`.
  1. Needs the sorted list from `optimize()`, and flops as macros. A flop built from gates is a loop and cannot run this way.
  2. A separate, read-only `run_rows()` beside the engine, for the judge and truth tables. Not inside `propagate()` or `sweep()`.
  3. Three plain cases (AND, OR, XOR) and an optional invert. SIMA was 16-21% slower here on small circuits and does not fit 512 rows. One more case for the flop: `rose = CK & ~old; Q = (D & rose) | (Q & ~rose); Q |= ~SN; Q &= RN`. Read the D of every flop before writing any Q.
  4. If a gate reads a later gate (a loop, such as a student's latch), use the normal engine for that circuit.
  5. Check: same answers as the macro engine and Icarus. So far: 89 repository circuits against Icarus, outputs equal; every flop equal on the clocked IWLS circuits, except a race in `ac97_ctrl`.
  6. Limits: only 0 and 1 (no unknown), no timing, no editing. A clocked circuit gets 512 separate runs, not one long run split up.
  7. Speed: 2,000 submissions in 0.51 s on 8 cores, Icarus 61 s. Without flops it could be built before the macros.

## 6. Later: other machines (at the very end, once the engine is finished, decided 2026-12-25)
* [ ] Laptop: why `propagate` loses ground to Icarus on ISCAS85 while `sweep` gains.
* [ ] An ARM and an Intel machine (`Research_Notes.md` 6b); only one older x86 is covered.

## 7. Paper (last, after the engine is finished, decided 2026-12-25)
* [ ] **Main figure** - cumulative ablation: add one optimization at a time and measure each step, in the full engine. Include packed hitlists and macro dispatch, and record both in `Benchmark/9700X.md`. Measured 2026-12-26 on 14 circuits without macros (1.90x in four steps, last section of that file); macro dispatch and the drawing are still open.
* [ ] **Gate order:** say what is ours and what is not (`Related_Works.md` 0.8). Known: clock logic first, then flops, then data logic (US 7,080,365). Not found so far: the gates inside latches sorted by distance from the clock, and the measurement over many flop designs.

* [ ] **Redo the Verilator times on the IWLS circuits.** The stored ones go through the vendor cell library. The same circuits as plain Verilog, also with ready-made flops, ran 4 to 25 times faster on 11 circuits (`scratch/2026-12-31-gpu/vclean.py`). Until then, do not claim that Darion matches or beats Verilator there. Build one circuit at a time: six at once froze the machine.
* [ ] **Measure Verilator's time from load to verdict** on about 20 judge submissions. The 14 minutes for 2,000 is an estimate.

## Parked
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
Built and tested in a copy. Each one still has an open item above.
* New gate order for the sweep, clock marked by the student: 1.20x and far fewer wrong answers (section 2)
* Bitmap sweep, with today's order and with the new one (section 3)
* Split: latches in waves, logic in one sweep (parked)
* Word-level macros: adder, multiplier, ALU, ROM, RAM, register (section 4)
* Truth-table groups, 1.43x, in a test program (section 3)
* Trying the sweep when `propagate()` reaches its limit (section 3)
* Macro-to-Q edge in the sort, 1.21x (section 4)

---
# Done
Newest first in each group. Details: `CHANGELOG.md` (from 2026-12-24), `research/Claims.md`, `research/Design_Notes.md`.

### App and clocks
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
* [x] Fewer re-evaluations within a wave: optional, and nothing depended on it (2026-12-25)
