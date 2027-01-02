# Changelog

What changed, newest first. Each entry also says what was left out on purpose and what is still open.
Open work is in `TODO.md`. Changes before 2026-12-24 are only in the git history.

## 2027-01-02: Timed mode, a rise takes 10% longer than a fall; research audit

In timed mode a gate going to 1 now takes 10% longer than one going to 0 (commit 78dad4c). Two gates with exactly equal delays could keep a latch flipping for ever; with the difference it settles. In 5,634 circuits handed over to timed mode, cases where every simulated chip settles but the engine did not: 33 of 183 before, 0 after.

The research texts were checked line by line against the stored data, today's code and the sources, and corrected: `research/Audit.md`.

### Not done
- Timed-mode numbers in `research/Sweep_Methods.md` 21-23 are from before this change and were not repeated.

## 2026-12-31: Clear and set take over the whole DFFSR

The DFFSR macro now works like a master-slave flip-flop: the first stage follows D only while the clock is low, and a clear or set takes over both stages. Before, a clear that ended together with a rising clock let Q take D, which broke some self-clearing counters. Measured in a scratch copy: real errors of `propagate` on 4,200 random circuits 24 before, 4 after, and 1.04x speed on 10 circuits with macros. All of `tests/run_checks.py` passes. Design: `research/Design_Notes.md` 4.5.

### Not done
- The 4 circuits left have a clock gated by a flop, with D straight from the same flop.
- The plain `DFF` is unchanged.
- No permanent test covers this case yet.

## 2026-12-27: Gate order and flip-flop designs written up

The engine did not change. An ordered sweep can give a wrong answer depending on the flip-flop design and the gate order. Measured on 17 flop designs, 57 clocked real circuits, Icarus and Verilator: `research/Sweep_Methods.md` section 21. Fixes that failed, and the two-phase `propagate` (0.80x): `research/Failed_Paths.md`. Who else saw it: `research/Related_Works.md` 0.8.

### Not done
- Nothing was changed in the sweep. Self-clearing counters, 7474-type flops with a clear pin, and gated clocks (also with the project's own flops, section 21.7) can still go wrong there; `propagate` is right on all sound circuits tested.
- US 5,805,859 has not been read, and the BibTeX entries are missing.

## 2026-12-26: Each optimization measured on its own

The engine did not change. From the object-based engine to today's `propagate`: 1.90x on 14 circuits (flat gates 1.26x, one rule 1.34x, reordering 1.06x, packed lists 1.06x). Tables: `Benchmark/9700X.md`, last section.
Against other simulators on 12 circuits, without their windows: Logisim-evolution 82x slower than `propagate` (21.5x against timed mode), Digital 7.7x, Icarus 10.2x. All outputs were checked: 0 wrong rows.

### Not done
- Macro flops as a step, and the figure itself.

## 2026-12-26: Large circuits open faster

A circuit with 232 parts and 438 connections took 0.78 s to open, because of the search for free lines (0.07 s with the old curves). Now 0.47 s. The search drops a path as soon as it costs more than the best one, and remembers the price of pieces that come back. All 1,364 paths in six circuits, before and after moving gates, are the same as before.

### Not done
- Opening is still slower than with curves. Saving the paths in the project file would remove the search, but changes the file format.

## 2026-12-26: Wires that start anywhere

### Added
- **A wire can start at an empty input pin** and end at an output pin, a wire, or a component with one output.
- **Dragging a wire** starts a new branch from it.

### Fixed
- Redo could attach a wire to an input pin its gate had dropped, and deleting that wire then failed. The gate now gets its pin back first.
- Deleting a gate while its extra pin was showing raised an error.

### Checked
- 16 checks on starting wires, with simulated clicks, and random mouse actions.

### Decided
- Wire bundles (several wires drawn as one line) worked but were taken out again: too much to learn at once. The design is in `research/Wire_Bundles.md`.

### Not done
- Deleting a gate still cuts other gates fed by the same output.

## 2026-12-26: Signals no longer lie on top of each other

Each wire chose its path without looking at the others, so different signals often shared one line and could not be told apart. A wire now sees which lines are taken and moves to a free one beside them.

### Changed
- A wire keeps its simple path if that is free. Otherwise it tries lines nearby, away from other gates (`route_beside` in `editor/circuit/wirepath.py`).
- Only the wires of a gate that moves look for a new path; the others stay. Wires whose two gates move together keep their shape.

### Result
Length of wire lying on another signal, in canvas units (one grid step is 12):

| Circuit | Before | Now |
|---|---|---|
| 8-bit binary adder | 46,392 | 0 |
| 4-bit adder-subtractor | 4,121 | 99 |
| XOR Error Latch | 113 | 0 |
| JK counter, two on one canvas | 5,340 | 240 |

Opening the 8-bit adder takes about 0.2 s. Dragging one gate of the counter takes at most 14 ms per step.

### Not done
- In tight places a little overlap remains, and wires can still pass behind gates.
- Paths are not saved. They are worked out again on opening, so a wire can take another free line than before.

## 2026-12-26: Redo no longer loses a wire

After undo and redo of a new wire, its output pin did not know the wire, so saving left it out and it was gone after reopening. The same happened when the wire replaced another one on an occupied pin. Both are fixed in `editor/circuit/commands.py`. Checked by saving and reopening after undo and redo, and with random mouse actions that compare every wire with its pins.

## 2026-12-26: Right-angle wires

Wires were curves, one per input, and hard to follow. They are now straight lines on the grid. The engine, undo and the save format did not change; old circuits open with the new wires.

### Changed
- Wires run straight and turn just before the input pin, so branches of one output share a line. They go around their own two gates.
- A dot marks each place where a wire splits.
- Clicking a shared line selects every wire that runs through it; past the split it selects one.
- The path is worked out in the new file `editor/circuit/wirepath.py`, only when an end moves, not on every signal change.
- A wire that was only just started shows a dot on its pin. A first version drew nothing there, and going back to the pin and cancelling crashed the app.
- Wires can be clicked right up to a gate or lamp. Its invisible click zone, one grid step wide, used to take the click. Within 8 units of an output pin, a click still starts a new wire.

### Checked
- 20,000 random pin placements: every wire reaches both pins with right angles only. In 340 of them, with the pins very close or facing away, the wire doubles back over itself.
- Off-screen in the real canvas: select, delete, undo, save and load, move, rotate, an IC, and two demo projects. Dragging an output with 200 wires costs about 10 ms per step.
- Four random runs of about 35,000 mouse actions each (draw, cancel, delete, undo, redo, drag): no crash.

### Not done
- Wires can pass behind other gates.
- Corners cannot be moved by hand.
- `demos/projects/Adder using ICs.json` crashes the engine when its IC is loaded. It also happens without the editor.

## 2026-12-26: Select and delete one wire

Clicking a wire selected every wire of that output, marked them with one dashed box, and Delete removed them all. The engine did not change.

### Changed
- **Click** selects only the wire under the mouse. **Ctrl+click** adds or removes one, **double-click** selects every wire of that output, and a selection box takes only the wires it touches.
- Selected wires are highlighted along their length; the dashed box is gone.
- **Delete** removes only the selected wires, and undo brings them back.
- Only the line itself can be clicked, not the empty space enclosed by the curves.

### Checked
- Simulated mouse clicks in the real editor canvas (off-screen): select, delete, undo, redo and drawing a new wire.

### Not done
- Deleting a gate still removes every wire of the outputs that feed it, also those going to other gates.
- Right-clicking an input pin cuts its wire, except within about 10 units of the canvas centre.

## 2026-12-25: Same answer in any gate order, with a reset first

The answer could depend on the order in which the gates were stored. Testing with a reset first solves this for correct circuits. The engine did not change; the rules are in `TODO.md` (Done).

### Checked
- **Real circuits:** all 43 IWLS circuits with their gates shuffled (4 orders, 2 for the four largest), in `propagate` and in `sweep` after `optimize()`. Every gate had the same value in every order.
- **Against Icarus:** no wrong value in either mode wherever Icarus knows it (all nets; a sample of up to 20,000 on the largest circuits).
- **Random circuits:** 600 circuits of up to 1,900 gates, 20 orders each, with asynchronous or synchronous resets and a divided clock, in `propagate`, sorted `sweep` and timed mode. All 48,000 runs matched a separate Python model.
- **Planted faults:** one wrong gate was caught in 197 of 200 circuits.

### Changed
- Two comments in `tests/src/benchmark.py` said `sweep` is right in any gate order. It is not: it needs `optimize()` first.

### Not done
- A single flop with a missing reset can still slip through: with 30 mid-run resets, 6 of 200 such circuits were accepted in some orders and rejected in others.
- Flops that no reset reaches keep a start value that is not defined by the circuit.
- Timed mode was not run on the real circuits.
- The fallback text reader in `tests/src/benchmark_iwls.py` leaves some pins of wb_dma and DMA unconnected. The stored speed results used the `.json` copies, which match the proper reader, so they are not affected.

## 2026-12-25: Benchmark scripts fixed, all speed tables rerun

The benchmark scripts did not always give every simulator the same job. They are fixed, and all 88 circuits were measured again (`Benchmark/master_test.md`). The engine did not change, and `propagate` takes about the same time per vector as in October.

### Issues and fixes

| Issue | Effect | Fix |
|---|---|---|
| Icarus's input file was mirrored (ITC99, OpenCores, DMA) | Icarus saw about a quarter of the clock edges and looked too fast | The script was fixed on 2026-12-20; the stored tables are now redone |
| Darion ran `usb_funct` on the wrong clock | It had too little work, so its speed there was false | All simulators find the clocks with the same function |
| The second clock of `ac97_ctrl`, `mem_ctrl`, `usb_funct` and `vga_lcd` was random data | Simulators could disagree | All clocks run together, one cycle per vector |
| The simulators started the timed part from different states | Not the same job | Same warm-up for all |
| Reset was on from the very start | Verilator never saw it switch on; one `mem_ctrl` output was wrong | Reset is off for one step first |
| Verilator read text while it was timed (ISCAS85, EPFL) | Little | Text is read before the timer starts |
| Icarus ran 1,000 vectors on the four largest circuits, scaled up | An estimate instead of a measurement | It runs all of them |
| Pure Python times of ISCAS89 were scaled up twice | 100 to 1,100 times too high | Scaled once |

### Result
- **Check:** on all 89 circuits every simulator now gets the same inputs and clocks, and the outputs agree wherever Icarus knows the value.
- **`propagate` against Icarus** (October in brackets): ITC99 8.6x (3.8x), OpenCores 6.5x (4.1x), DMA 6.3x (5.4x), ISCAS85 9.8x (9.6x), ISCAS89 5.5x (5.3x), EPFL 12.8x (12.6x), EPFL_large 8.8x (8.8x), hyp 11.2x (8.3x). Faster on all 88 circuits.
- **`sweep` against `propagate`:** 0.82x on ITC99 (1.04x) and 0.86x on OpenCores (0.92x), because random resets no longer keep the circuits idle. On deep arithmetic it stays far ahead: 9.9x on EPFL_large. On hyp it is about 2,500x faster than Icarus (1,756x), a single-circuit maximum.
- **About the same:** Verilator is ahead on all 88 circuits (7.4x on ITC99, 13.5x on OpenCores), and the OOP engine is about 2x slower than `propagate`.
- **Same gate-level flip-flops in every simulator** (57 circuits): about level with Verilator overall (0.92x), 1.39x ahead above 30k gates, 12x ahead of Icarus. Verilator's weak case, so not a general lead.
- `research/Claims.md`, `research/Research_Notes.md` and `research/Sweep_Methods.md` use the new numbers.

### Decided
- Edits through the sweep in COMPILE mode are dropped. The paper figure comes last.

### Not done
- Memory and load tables were not repeated (October).
- On `steppermotordrive`, `ss_pcm` and `tv80` Icarus leaves more than half of the outputs unknown, so there was little to compare.
- Each table is a single run; differences of a few percent mean nothing.

## 2026-12-25: Test batch for the TODO list

No engine change. Results are in `scratch/2026-12-25-todo-tests/` (not in git).

### Measured
- Flop states of all 43 IWLS circuits: 0 mismatches against Icarus, and against Verilator for the 36 circuits it ran on (1,000 cycles, the seven largest 300 and without Verilator).
- Outputs at 5,000 vectors: ISCAS85 11 of 11, ISCAS89 15 of 15, EPFL 11 of 11.
- Edit cost, pinned and repeated: 0 wrong gates in 78 runs, slowest edit 11.2 ms; Icarus needs 0.17 to 4.65 s to compile the same circuits (`research/Claims.md`, Claim 8).
- Speed baseline to compare a new `optimize()` with: 80 circuits, three pinned runs. Geometric mean against Icarus: `propagate` 7.9x, `sweep` 7.0x.

### Fixed
- **tv80 in Verilator.** The testbench allowed memory writes during reset. Verilator starts every flop at 0, so the active-low write strobe looked active at the first clock edge and the first program byte became `00`. With writes blocked during reset (`verify_state.py`), Verilator matches Icarus on all 1,278,872 bits with all three flop libraries. The Icarus trace did not change. Neither the netlist nor a flop model was wrong.

### Added
- `DARION_GLS_FLOPS=1` (`--gls-flops` in `master_test.py`) now also covers ISCAS89: Icarus and Verilator get the same gate-level flop as Darion in the verifier, the benchmark and the memory test. Off by default. 15 of 15 circuits agree. X bits in Icarus are skipped and counted.

### Not done
- Speed of the tv80 program in Verilator.
- Edit cost of a visual simulator, and of hyp.
- Verilator rebuild times above b17.

## 2026-12-25: Gate-level flop with set and reset

### Fixed
- **Q pulsed during reset.** With reset held and D = 1, each rising clock edge put a 151 ps pulse on Q of `DFFSR_gate`, and the same happened with set held and D = 0. RN and SN now also block the two gates between the latches. Still 10 gates. Over 3,000 random steps: 360 false pulses before, none after, the same in Icarus. Clock to Q is 4 ps slower.
- **That also fixes wrong final values.** A flop clocked by the Q of a flop held in reset took the pulse as a clock and flipped, in `propagate` and timed mode in all 200 gate orders tried and in `sweep` in 191. Now 0 in all three.
- Changed in `tests/src/DFFSR_gate.json`, `demos/ICs/DFFSR_gate.json` and the gate-level library given to Icarus and Verilator (`iwls_sequential_harness.py`).
- The 43 IWLS netlists were converted again (51,343 flops, each changed by those two wires only). They are not in git; the old ones are in `scratch/2026-12-25-iwls-json-old-flop/`.

### Tests
- New: C9 in `test_timing.py` (Q and QN stay still while reset or set is held).
- State of every flop against Icarus with the new netlists, `propagate` and `sweep`: 42 of 43 circuits without a mismatch (300 cycles, the seven largest 30).

### Documented
- Why Icarus shows X where Darion shows 0 or 1, with a check on seven circuits (`research/Design_Notes.md` 3c, `tests/README.md`).

### Not done
- `mem_ctrl` with `--gls-flops` still differs from Icarus in 9 timer flops, as before the fix. This is a zero-delay race in the gate-level Icarus run, not in Darion: with 10 ps per flop everything agrees.
- Benchmark tables of IWLS circuits were measured with the old flop.
- Projects that already contain this flop keep the old one until it is loaded again.

## 2026-12-25: Test scripts merged

About 2,300 lines fewer in `tests/`, same results: identical verifier reports on c880, s5378 and b14, identical evaluation counts on s27, s5378, b14 and spi.

### Changed
- `verifier.py` now covers all suites and finds the suite from the netlist.
- The clocked runner that `benchmark_89.py` and `benchmark_iwls.py` each had is now one class in `tests/src/sequential_runner.py`.
- Small helpers that existed three to six times are in `tests/src/common.py`.
- The `--verify` pass of the three benchmark scripts is one function. It checks every circuit before it stops, and `benchmark.py` now verifies with the verifier's own random vectors.
- The verifier's temporary files go to the system's temporary folder, not next to the netlists.
- In the verifier's JSON, `reactor_oop` is now `rx_oop`, as in the other scripts. `--dump-json` is gone, use `--output`.

### Fixed
- On IWLS circuits the verifier said PASS when an engine had crashed. It now says FAIL and shows the error. The outdated Python `engine/` crashes there, so use `--no-engine`.
- The verifier crashed on ISCAS circuits when `reactor_oop` was not built. It now skips that engine and says so.

### Removed
- `verifier_89.py` and `verifier_iwls.py`.

### Not done
- The report and command-line parts of the three benchmark scripts still overlap.
- `integrity_test.py`, `test_timing.py`, `cache_test.py` and `cache_perf.py` were not touched. `cache_test.py` still has its own older `perf` switch.

## 2026-12-25: Tests

### Added
- `tests/run_checks.py`: the regular checks in one command (integrity, both timing suites, RISC-V, tv80), about 20 seconds.
- `tests/riscv_test.py`: six programs on six gate-level RISC-V systems, checked against an emulator, in propagate and sweep. The netlists are generated on the first run, so none are kept in git.

### Fixed
- `perf` reports could come out empty, because `perf` was switched on before it was listening. The benchmark scripts now wait until it confirms, and a report without samples says so (`tests/src/perf_control.py`).
- `verify_state.py --workload tv80` reported success even after a mismatch. It now returns an error.

### Not done
- Projects with ICs saved before 2026-09-05 are not converted, on purpose.
- Verilator is not part of the regular checks.

## 2026-12-25: Clock loop cleanup

### Changed
- The two saved times in `run_slice` are now called `anchor_engine_time` and `anchor_real_time`: one moment, written on the engine's clock and on the real clock.
- `toggle_timed`, `step_timed`, `batch_toggle_timed` and `run_clock_timed` are marked as only for testing.
- `reveal()` says that several deletes must be undone newest first. The app's undo already does that.
- `research/Design_Notes.md` section 3b explains the slices, the scale and the anchors, with measurements.

### Removed
- A check in `run_slice` for simulated time starting over. With 64-bit time it cannot happen.

### Not done
- `reveal()` does not refuse a wrong order, it only documents it.

## 2026-12-24: Clocks and simulated time

### Fixed
- **A clock with a delay of 0 froze the app.** 0 now counts as 1 in the engine.
- **Switching ticking off did not stop the async loop.** The clock stopped flipping but kept booking events. Now it books its next flip only while ticking is on, so the loop runs out of events and ends.
- **Simulated time started over after 4.29 ms, and with several clocks one could then stop.** Time is now 64-bit and lasts about 213 days. Timed simulation also got about 20% faster (6 circuits, same results), because an event's time and gate are compared as one number.
- **Simulated time never went back to 0.** It does now when the loop ends, after `simulate()`, and in `reset()` and `clearcircuit()`. While the timing diagram is recording, time keeps going, because the trace needs increasing times. `reset()` and `clearcircuit()` stop the recording.
- **Switching ticking off and quickly on again made a clock flip from two chains of events.** The older event is now dropped.
- **An input stayed stuck after unticking "Enable Clock Mode" during ticking.** It accepts clicks again.
- **The Frequency box did not match the clock.** It set a pause between batches of events, so 100 gave about 6 clock cycles a second, and until it was first changed there was no pause at all. Now it is the number of clock cycles per second on screen. With several clocks it sets the fastest one, and the others keep their ratio. Within 0.2% from 1 to 100,000 on a 60-counter, which could reach about 1.4 million without the box's limit.
- `writetojson` and `readfromjson` lost the clock setting and the delays. Inputs with delays now save them in one extra field. Other rows keep their format, and older files still load.
- `clearcircuit()` left waiting events behind that pointed at deleted gates. It drops them now.

### Changed
- The clock delay boxes show nanoseconds with three decimals. Projects and the engine still store picoseconds.
- Timing diagram: it can zoom out far enough for the longest run, the ruler shows ns, µs or ms, only the visible part is drawn, and every signal starts at its real level instead of unknown.
- `complete_task` checks for outdated events once, for gates, clocks and inputs alike.
- The Frequency box is now called "Watch speed" and counts cycles per second, because it is not the clock's own frequency. The properties panel shows that one as "Clock speed", worked out from HIGH and LOW (5 ns + 5 ns = 100 MHz).
- It starts at 10 instead of 100. Gates that keep switching without a clock advance ten steps per cycle of that frequency.
- The async loop (`task_manager`) runs for at most 4 ms, then lets the window update. The `time_limit` list is gone.
- `reset()` and `clearcircuit()` share a new helper, `stop_runner()`.
- HIGH and LOW are at least 50 ps in the editor (a 10 GHz clock) and start at 5,000 ps (100 MHz). Old projects saved with 0 get 5,000, and other values below 50 become 50. The engine itself still accepts 1 ps.
- Clock delays can be up to 2,147,483,647 ps, about 2 ms (was 65,000 in the panel and 65,535 in the engine).
- `README.md` describes the current evaluation rule instead of the old "book-array".

### Tests
- New: C6 (stop, restart, quick off and on, `reset()`, `clearcircuit()`), C7 (clocks in `writetojson`) and C8 (real clock rate).
- Updated for the new behaviour: C5 (delay of 0), G5 (time after the loop ends) and H4 (64-bit time).
- Timing suites and integrity tests pass, except the known defect B8.
- The "Enable Clock Mode" fix was checked with a one-off script and has no test in the repo.

### Not done
- The delay boxes still end at 2,147,483.647 ns (about 2 ms).
- The build was not tried on Windows. MSVC has no 128-bit numbers, so it uses the older comparison there.
- Decided against: a separate clock type or a `FLAG_CLOCK` bit. A clock is still an input with `inputlimit = 255`.
- Python `engine/`: not changed, so it still has the old clock behaviour.
- `toggle_timed`: several future changes on one input still lose the ones in between. Only tests use it.
- Timing diagram: plain inputs, such as a reset button, are still not recorded.
- Projects saved before 2026-09-05 with ICs in them use old gate numbers (IC input pin 9, now 8). They load without IC input pins, and are not converted.
- B8 (two inputs changing in the same tick): not changed. Since 2026-12-25 described as a property of the delay model, not a bug (`research/Timing_Report.md`).

## 2026-12-24: Properties panel

### Changed
- The panel sits inside the window, at the top right of the canvas. It opens when the mouse is released and is wide enough for the delay labels.

## 2026-12-24: Delete and undo

### Changed
- `hide()` returns the wires it cut and `reveal()` takes them back. The undo command keeps that list. Same design in the reactor and the Python engine.
- In the editor, Delete, Paste and Add only update the canvas. The engine does all the wiring.

### Fixed
- Undo after clearing the canvas crashed. Clearing the canvas now clears the undo history.
- Pressing Simulate with an IC on the canvas could raise an `IndexError`.
- Undo and redo cancel a half-drawn wire first.

### Tests
- New delete and undo tests in `tests/integrity_test.py`.

### Not done
- Undoing a delete does not restore the stored bits of flip-flops and latches. This is on purpose.
- After undoing a single wire removal, a loop can stay unknown until an input that feeds it changes. This is accepted behaviour.
