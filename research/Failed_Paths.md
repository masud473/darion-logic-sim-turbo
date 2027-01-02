# Failed paths: do not retry without new evidence

**Checked 2027-01-02.** Entries from 2026-12-22 on were compared with their stored results and agree. Entries of October, 2026-12-16 and 2026-12-19 have no data left: the numbers here are all there is, so do not build a paper on them. Which failures are worth publishing: `Audit.md`.

Ideas that did not pay off. Check here before starting any speed work. From October 2026 on they were measured; the older ones come from the git history and mostly have no numbers.

Speedups are relative to the engine as it was (above 1.00x is faster). December 2026 tests: Ryzen 7 9700X, one pinned core, interleaved repeats, scratch builds; the engine was not changed. Scripts and raw data were not kept (deleted 2026-12-19); the numbers here are the record.

## Gate ordering (2026-12-16)

| Idea | Result | Why it failed |
|---|---|---|
| RCM order, `propagate` | 0.60-1.06x | Ignores the order in which waves visit gates |
| DFS order, `propagate` | 0.88-1.11x | Small wins on arithmetic circuits, losses on control logic |
| DFS reverse postorder, `propagate` | 0.67-1.11x | Same |
| Simulated annealing on jump distance (1-10 min per circuit) | 0.80-1.14x, usually slower | It improved the score, not the runtime |
| Other orders for `sweep` | At most 1.07x over the current DFS, except vga_lcd (up to 1.21x) | DFS is already close to the best order found |
| Order learned from a short activity run | 1.05-1.25x alone, **0.95-1.04x on top of prefetch** | Prefetch already removes the same waits |
| ML ordering | Not tried | The learned order above already shows there is almost nothing left to win |

**Reopen only if** you have real netlists well past 500k gates. Past L3 (copies of real circuits, 1.4-1.8M gates) the learned order still gave 1.15-1.8x on top of prefetch. It needs activity data, which breaks the rule that `optimize()` runs no simulation.

**Update 2026-12-23:** plain first-reached BFS (not topological) had not been tried. It is 1.16x faster than the current order for `propagate` over 50k gates and even below that (`Research_Notes.md` 3b+++).

## Priority-key topological orders (2026-12-19)

Kahn's algorithm with a priority key for the next ready gate, compared with the current `optimize()` (BFS for prop, DFS for sweep). Details: `Benchmark/9700X.md`, "Propagate: where the remaining time goes".

| Key | Result | Why it failed |
|---|---|---|
| File position (netlist line) | Worse almost everywhere, prop up to 1.5x slower | The netlist order has no relation to wave order |
| Level (longest path) | Prop 1.004x geomean (vga_lcd 1.15x, others down to 0.94x); sweep 1.3-2x slower on c6288 and div | Ties BFS on prop; breaks sweep's depth-first locality |
| Chain (follow single fan-out, then lowest level) | Worse than BFS on sequential prop; best only on div | No single order wins on every circuit |

Ordering headroom for prop: 1.00-1.08x at most on circuits that fit in L2. Misses come from sparse activity, not layout.

## Prefetch variants (2026-12-16)

The version that works: rolling look-ahead 16/8/4 in `propagate`, only when more than 16 gates are queued. 1.19x average on 8 real circuits. It works, but was not adopted (decided 2026-12-25).

| Idea | Average, real circuits | Why it failed |
|---|---|---|
| Prefetch the whole wave first | 0.85x | Likely: large waves overflow L1, plus extra passes over the wave |
| Blocks of 32 gates | 1.01x | Likely: the extra passes cancel the gain |
| Remove the "more than 16" check | 1.14x (worse than 1.19x) | On large circuits, small waves hold under 1% of the gate visits |
| Prefetch a list when its gate is queued | 0.98x | Likely: extra work on every edge |
| Prefetch up to 8 targets per gate | Worse than first target only, on all 6 circuits | Likely: extra loop and branches |
| `sweep`: look ahead for marked gates | About 0.8x on most optimized circuits | Likely: a check on every scanned gate |
| `sweep`: prefetch while processing an active gate | 0.93-1.30x | Helps b17, b19 and des_perf, where `propagate` with prefetch is still faster; hurts c6288 |

Prefetch can also lose up to 12% on optimized, very regular synthetic circuits. Keep it behind a switch.

## Predicting cascading from the netlist (2026-12-16)

Predictor: the number of different arrival times at each gate's inputs. 60 circuits.

| How the engine is chosen | Average loss, random inputs / one input toggled | Worst case |
|---|---|---|
| Netlist predictor | 12% / 25% | 11x slower |
| **Time both engines on 8 vectors (use this)** | **1.0% / 0.8%** | **1.37x slower** |

The netlist shows where cascading can happen, not whether the inputs trigger it. On `div` the best engine flips with the input pattern.

## Before October 2026 (from the git history, added 2027-01-02)

All 632 commit messages were read (623 on `main`, 9 on other branches), and the code changes behind each step below. This lists what was built, used for a while and taken out again. **Almost nothing was measured at the time**, so the last column gives the reason only where the code or the commit message shows it. Do not quote a speed from this table. Dates and commits of the steps that stayed: `data/evolution.csv`.

| In use | Tried | What happened | Commits |
|---|---|---|---|
| 2025-12-19 to 12-21 | Ask all inputs again, by recursion, each time an output is read | Replaced by pushing changes forward; flip-flops could not be built before that | `73e3c92`, `0ceea0f` |
| 2025-12-23, one day | Cut the wire that closes a loop, or cut it and compute again ("Circuit Stabilizer") | It changes the circuit the user drew. Replaced by marking the gate as unstable | `76d03a5`, `d2dbf56`, `9d135fb`, `4b90790` |
| 2025-12-31 to 2026-01-03 | Find a deadlock by parity; a fallback that undoes the last wire | Removed after three days, while fixing bugs in it | `212d8ca`, `4bfc162`, `b132c98` |
| 2026-01-03 to 04-04 | Mark every gate behind a loop as "error" (first called poison, then burn) | One loop makes the gates behind it useless until a reset. Today the gates keep 0 and 1 and go on in timed mode | `93b8819`, `04aefae` |
| 2026-01-09 to 02-20 | A wire that changes twice means a loop ("fuse") | **Wrong: a loop-free circuit can do that too.** Run again 2027-01-02: one input, a NOT, an XOR and a NOT behind it give "error" in one wiring order and the right answer in the other. Replaced by counting waves | `0163efc`, `3e1ded0`, `8c93b87` |
| 2025-12-21 to 2026-01-09 | Spread changes by recursion | Replaced by a queue, "high speed gains" | `0163efc` |
| 2026-01-09, one day | Draw first, apply all changes later ("stage") | Removed "due to potential bugs" | `fb65801`, `5da8a8f` |
| 2026-01-14 to 01-16 | Hidden copies of gates with negative numbers for ICs ("ghost gates") | Removed when ICs could be saved and loaded | `10277ad`, `a0c05bb` |
| 2026-01-17 to 02-20, and 03-29 to 04-30 | A mode of its own for circuits with flip-flops | Taken out twice. One engine does both | `5f57c6f`, `8c93b87`, `0a822a5`, `730b17a` |
| 2026-02-07 to 02-11 | Keep the visited wires in a hash set | Replaced by a mark on the wire itself | `b6388d7`, `513afbd` |
| until 2026-02-13 | One record per target with a list of its pins | Replaced by one small record per wire | `e48f8c1` |
| 2026-02-17 to 02-20 | Depth-first stack instead of a queue, and target lists sorted by address | Replaced after three days by waves | `47b7f73`, `8c93b87` |
| 2026-02-22 to 03-08 | One growing list for all waves instead of two lists that swap | Back to two lists while fixing a bug | `adaffa4`, `0913d48` |
| 2026-02-26 | PyPy | "Failed" in the commit message; no number and no code kept | `cb922c8` |
| 2026-01-12 to 03-01 | ICs inside ICs stay as nested objects while simulating | Dissolved into plain gates when an IC is made | `bd34da3`, `623eb99` |
| 2026-03-17 to 09-05 | Wires store the number of a gate instead of its address | Needed at first, because the gate list could move in memory. Addresses came back; numbers measured 13-14% slower later (next section) | `702f465`, `a8c9602` |
| 2026-03-29 to 04-08 | After the limit, run the gates one by one in the order they came, without time | Replaced by a queue sorted by time, with a delay per gate type | `0a822a5`, `31976d7` |
| 2026-03-30 to 04-03 | `wake_up` in the background task | Removed to keep it simple | `5e54cd1`, `7a4c4fe` |
| 2026-04-23 to 08-16 | `sweep()` visits every gate each time | Now skips gates that nothing changed | `d90348c`, `d2dda8b` |
| until 2026-08-15 | Gate order found depth-first from the outputs backwards | The sort from the inputs won; the code stayed as a comment until November | `862d157` |
| 2026-08 | Compare with Logisim | Dropped: accuracy, and the program is tied to its window. Done again without the window on 2026-12-26 | `dcbfaf9` |
| 2026-02-20 to 10-03 | Limit of V waves for all circuits | Raised to 2V; since 2026-10-14 V+1 for loop-free circuits and 2V for the rest | `8c93b87`, `e35502e`, `c1d996d` |

## Older failures (October 2026)

| Idea | Result | Source |
|---|---|---|
| Place gates by depth, then fan-out | No effect on `propagate`; `sweep` 2x slower on c6288 | `Benchmark/9700X.md`, fan-out loop mispredictions |
| Pad fan-out lists to even length | Slower on b15 in every form | same |
| Flatten each wave into one edge list | 0.90x average | same |
| Split each wave by fan-out | 1.10x average, 2.0x on c6288, but 3-9% slower on regular designs; not adopted | same |
| Index edges instead of pointers | 13-14% slower | `Benchmark/9700X.md` |
| Level or index sort keys, grouping rules, islands, stored-profile order (`sweep`) | Worse, neutral or mixed | git history of `Design_Notes.md`, section 3 |

## Sweep bitmap variants (2026-12-19)

Variants of the bitmap sweep that lost against the plain one (`Benchmark/9700X.md`, sweep bitmap section):

| Idea | Result |
|---|---|
| Re-read the bitmap word from memory each step | c6288 0.70x (store-forwarding chain) |
| Branchless same-word store; sliding 64-gate window; 8/32/64-gate block flags | Worse, or still lose on dense inputs |
| "Warp": step through a word bit by bit instead of `ctz` | Worse everywhere (b17 1.07x against 1.32x) |
| Linear loop with a bitmap probe every 16 sweeps | Worse on busy inputs |
| Mid-sweep bail-out to linear on local density | Local density misleads (b17); always starting with the bitmap costs dense circuits 0.84-0.87x |
| Two-level summary bitmap | Best on big sparse combinational (div, bar), costs sequential (b17 1.20x against 1.29-1.38x) |
| Density threshold 0.15 or 0.20 instead of 0.30 | No gain; 0.15 costs des_perf sparse 8% |

## SCC / Tarjan layout (closed 2026-12-22)

The October and December "SCC layout" was faster, but not because of SCC. Separated into parts, the gain comes from cutting the loop inside each latch and from the depth-first order. SCC itself adds nothing.

| Test (linear sweep, sequential circuits) | Result | Meaning |
|---|---|---|
| Latch-pair cut + Tarjan (the December layout) against latch-pair cut + plain DFS | 1.15x and 1.15x over prop | Tarjan only supplied a DFS order |
| Largest SCC left after the latch cut | 2 gates | Nothing left for SCC to find |
| Kahn + SCC, no latch cut | 0.98-1.00x over today's sweep | SCC alone gives no gain |
| Few-breaks loop cuts with SCC and without | 1.28x both | Stripping already finds the loops |
| Repeating SCC after every cut | Over 15 s on b18 | Too slow |

Why it cannot help: SCC says which gates are on loops together, not where to cut them. In a synchronous circuit most of the logic is one big component through the flops.

Replaced at the time by the arrival order (`Sweep_Methods.md` section 12), which was itself dropped on 2026-12-26. **Reopen only if** the order inside a component stops mattering, or loops have to be evaluated as separate blocks.

Data: `scratch/2026-12-22-december-ablation/`, `scratch/2026-12-22-latch-cut-layout/`, `scratch/2026-12-22-activity-order/` (local, not in git; since the 2026-12-22 cleanup in `scratch/archive-2026-12-22.tar.xz`).

## Other sweep-order ideas (2026-12-22)

Relative to today's sweep, 48 sequential circuits, unless noted.

| Idea | Result | Why it failed |
|---|---|---|
| Activity score as sort priority | About 1.01x | Adds nothing over a plain DFS order |
| Clock placed first | 0.95-1.00x | Loses the whole gain of the loop cuts |
| Cutting random gates | 1.10-1.11x, against 1.29x | More backward connections |
| Buckets instead of a priority queue | 1.25x, against 1.29x | About 4x faster to pick cuts, but its tie order picks worse ones |
| Holding internal (ripple) clocks last as well | Big ripple counters 1.15x, against 1.90x | Only the input clock should be last |
| Cutting at IC names or `FLAG_BOUNDARY` | Banned (author) | Depends on names, not wiring |

## Levelized event queue (2026-12-22)

One bucket per level, lowest level first. Same evaluations as the bitmap sweep, but 0.88x of its speed on sequential and 0.94x on combinational circuits even with the best variant per row. Better than today's sweep on sequential circuits (1.40x), so it is a fair baseline, not a replacement. Details: `Sweep_Methods.md` section 10. **Reopen only if** the bitmap is ruled out.

## Linear sweep and density switch (2026-12-23)

The bitmap was chosen as the only sweep at that time (dropped 2026-12-31, see below) (`Sweep_Methods.md` section 11; 156 circuits, same order and handoff for all).

| Test | Result | Meaning |
|---|---|---|
| Linear walk as the only sweep | 0.88x of the bitmap, 0.23x at worst | Scans idle gates |
| 30% density switch | 0.98x of the bitmap overall; 1.10x on real sequential circuits over 50k gates | Not worth a second walk |
| Every clock reader first in the order | Right answers, but slower on GLS flops (0.77x against 0.83x of `propagate()`, generated circuits) | Only clock readers inside a latch pair need it |

**Reopen the switch only if** real sequential circuits over 50k gates become the main use.

## Sorting all gates by arrival time (2026-12-23)

**Dropped for good 2026-12-26** (author), after checking that the order itself was right (`scratch/2026-12-26-bitmap-step1`, `topo.py`). It was exactly topological on the 20 loop-free circuits. On the 57 with loops, 70,892 of 3.87 million wires pointed backward without being in a loop, because `optimize()` skips wires into flop pins (`FLAG_BOUNDARY`); today's order has the same ones. An exact version (`Exact.h`, 0 such wires) was no better: against today's order 0.96x with the scan, 0.97x with the bitmap, 0.98x for `propagate`. Evaluations are the same within 0.3%.

A tie with the depth-first topological order (0.99x on 78 real circuits, two runs); stacking loop gates adds nothing. Details: `Sweep_Methods.md`, section 13. **Reopen only if** `optimize()` may try two orders per circuit and keep the faster one (1.027x), or to use arrival times for finding loops, which works.

## Loop detection: what not to do (2026-12-23)

Loop detection itself works (`Sweep_Methods.md` sections 15, 16 and 18). These parts do not:

| Idea | Result | Why |
|---|---|---|
| Exact number of loops as a working number | Finished on 11 of 40 real circuits; b02 (112 gates) has 21,116 loops | Grows explosively. Use the number of cuts |
| Number of cuts to predict the sweeps | Rank correlation 0.3 on real circuits, 0.01 on generated ones | k is up to 39,685, real circuits need 2 to 5 sweeps |
| "More than 2^k + 1 sweeps proves oscillation" with leftovers in the order found | 212 of 7.6 million runs went over the limit | The start order is part of the state. It holds in list order |
| Repeated-state test that ignores the start order | 14 settling runs of 7.6 million called oscillating | Same reason |
| Marked edges (reader reached before writer) taken as loops | 42% are not in a loop | Paths that meet again also mark; check that the signal comes back |
| Stacking the gates of a loop together | 1.00x | They are already close, and big knots cannot be stacked |

**Reopen the exact count only if** a small circuit has to be explained to a user.

## Fitting the timed mode's delays to a cell library (2026-12-23)

`type + inputs + fan-out` fitted to GSCLib 3.0 (180 nm), then compared with the library's own tables on 34 netlists. No wires; the reference calculation is ours, not OpenSTA.

| | Today's numbers | Fitted numbers | One line per library cell |
|---|---|---|---|
| Single gate, mean error (fan-out 1-8) | 15% | 4% | not measured |
| Critical path against the library, spread over circuits | 40% | 41% | 18% |
| Later of two inputs named correctly | 91.6% | 91.0% | 97.9% |

The error comes from splitting AOI/OAI/MX/adder cells into several gates and from ignoring drive strength, not from the numbers.

*The table was measured before 2027-01-02, when a gate going to 1 became 10% slower than one going to 0. Not repeated.*

The fitted numbers are in `reactor/Circuit.pyx` since 2026-12-23 (the user's decision: real units and better single gates), with NOR refitted to avoid a negative base. This does not change the path result above.

**Reopen only if** gates keep their library cell name, so each cell and drive strength can have its own delay line.

## No memoization (branch `nomemo`, September and October 2026; measured 2026-12-24)
Gates re-read all inputs instead of keeping a per-edge memo and a running count. Time against the engine just before it (10 circuits, geometric mean): first version `propagate` 1.21x, sweep 1.25x; second version, which evaluates each gate once per wave when its turn comes, 1.18x and 1.09x. The second version did beat the memo on c6288 (0.92x, sweep 0.84x) and in the sweep on c880, c7552 and voter (0.90-0.95x), but was 1.63x slower on b17. Today's engine: 0.63x and 0.80x. **Still open:** evaluating once per wave while keeping the memo. Data: `scratch/2026-12-24-nomemo/`.

## Orders that should make the sweep always right (2026-12-27)

Flip-flops built from gates, known answers. Background and designs: `Sweep_Methods.md` section 21.

| Idea | Result | Why it failed |
|---|---|---|
| Latch cut: latch pairs first, clock readers first | Fixes the 7474 family, breaks Earle and covered mux latches (up to 30% wrong) | Latches now come before the clock's inverter, so the hold path opens too late |
| Latch cut with the clock's own gates (NOT, AND) in front | Fixes both, breaks shift registers of the bare mux latch with a delayed clock (47%) | Every design needs a different order |
| Clock stored last | 7474 shift registers of 2-8 bits 46% wrong, longer ones 72-100%; 21% with random input order | Moves the clock gates behind the latch outputs |
| Clock stored first | 7474 shift registers 0, gated clocks still about 9% wrong | The gate in the clock is still placed late |
| All inputs moved to the end after sorting | No gate ever differs, speed 0.98-1.02x on 7 circuits | The sweep starts at the readers; an input's own place is never used |
| Sort first, then place leftover loops latch by latch | At the end of the order it passes all flop designs except the delay-based ones, but 1,902-4,234 of 49,042 older circuits are wrong (today 3,613) | Also breaks this project's flop with a latch-gated clock (1-3%) |

**Reopen only if** the order can use more than the wiring, or the sweep gets gate delays.

## Two-phase `propagate()` (2026-12-27)

Each wave first updates the inputs of all readers, then evaluates every touched gate once. The answer then cannot depend on gate order.

| Test | Result |
|---|---|
| Speed against `propagate()`, 73 real circuits | **0.80x**, faster on none (sequential 0.82x, loop-free 0.73x) |
| Waves / input updates | 1.01x / 1.10x, so the cost is the second pass, not more waves |
| Power-up, 12 flop variants without a clear pin | Never settles, all 12. `propagate()` settles 11 |
| 41 older circuit types with reset | 125,005 of 125,005 right, same as `propagate()` |
| Real circuits from a settled start | ss_pcm, wb_dma and ac97_ctrl never settle (cause not traced; left out of the speed row) |

Why it oscillates: both sides of a latch flip together for ever. Updating at once, as `propagate()` does, lets one side go first. The price is an order-dependent answer when data and clock change in the same step.

This is our own strict version. DigiSim uses the same idea but updates stuck gates one at a time, so its latches do settle. **Reopen only if** independence from gate order is worth 20% of the speed, and then with such a step for stuck gates.

Files (local): `scratch/2026-12-27-two-phase/`, `-latch-groups/`, `-inputs-last/`, `-flop-styles/`.

## Handling back edges in another way (2026-12-30)

Today the sweep finishes its pass, then gives the back edges to `propagate()`. Ideas of the author, tested in an exact model of the engine on circuits with one right answer in Icarus: 8,624, and 7,927 fresh ones. Wrong circuits (first set / fresh set). Strict rule: a circuit that does not settle counts as wrong. By values only the first row is 458 / 398 and 6 / 6. Numbers from the Python model; the C++ copy in `data/` differs slightly in two rows:

| Back edges go to | Today's order | New clock-distance order |
|---|---|---|
| **`propagate()` after the pass (now)** | 458 / 399 | **51 / 42** |
| `propagate()` at once, only behind the pass | 1,175 / 1,084 | 470 / 429 |
| `propagate()` at once, whole circuit | 2,536 / 2,351 | 2,212 / 2,165 |
| `propagate()` at once, latch gates only, the rest after the pass | not run | 345 / 285 |
| The sweep: pointer jumps back at once | 1,201 / 1,099 | 470 / 429 |
| The sweep: finish the pass, then sweep again from the first back edge | 471 / 412 | 95 / 85 |

* **At once fails** because the clock edge has reached only part of the gates when the pass stops. Changes that start there can overtake it. In the one failure that was traced, the waves ended the pulse of a pulsed latch before the pass had reached the latch.
* **Sweeping again** fails mostly on clocks divided by a flop. Speed in a C++ copy, with a bitmap, against `propagate()`: 4-bit computers 0.68x, 8-bit 0.74x, RISC-V 1.04x, 32x32 multiplier 2.94x. The split (latches in waves, logic in one sweep, `TODO.md`, Parked) is faster on all of them.
* The number of gate updates stays about the same in all of them. The "at once" versions were not built in C++ or timed.

**Reopen only if** the pass can tell that a clock edge has reached every latch it feeds. Sweeping again stays useful as a part of the split, not alone.

Files (local): `scratch/2026-12-30-instant-propagate/`, `-jump-back/`, `-split/`.

## Split: latches in waves, ordinary logic in one sweep (2026-12-30, parked)

Right on all 15 computers and 4 multiply-accumulate circuits tried. Version A sweeps everything and sends backward changes into latches through waves; version B always runs the latches in waves.

| | A | B | Today's sweep |
|---|---:|---:|---:|
| Speed against `propagate()`: 4-bit computers | 0.82x | 0.94x | 0.71x |
| 8-bit computers | 0.88x | 1.02x | 0.72x |
| RISC-V | 1.21x | 1.38x | 0.70x |
| 32x32 multiply-accumulate | 4.69x | 4.90x | 0.77x |
| Wrong of 7,927 fresh circuits (new order: 42, `propagate()`: 58) | 82 | 108 | 399 |
| The same, new order used when a flop makes a clock | 39 | 59 | |

* **Why it fails alone:** with flop-made clocks it changes who wins between clock and data.
* With word-level macros it gains nothing in the Python engine (0.88-0.95x of waves): few glitches are left to save.
* A fix for whole latches looked best on the circuits it was made for and was worse on fresh ones. Always test a fix on new circuits.

**Reopen only** for many tests at once (`Design_Notes.md` 6.6, much later), with a check for flop-made clocks. Earlier work: `Related_Works.md` 0.12.

Files (local): `scratch/2026-12-30-split/`, `scratch/2026-12-29-trace-failures/`.

## Measurement traps

1. **Compare with the cheap fix first.** The learned order looked like a 1.24x win until prefetch was the baseline.
2. **Jump distance is a misleading score.** Rank correlation with runtime was -0.11 to 0.54. A simulated L2 cache gave 0.71 to 1.00.
3. **`cache_test.py` chains cannot show prefetch.** Only one gate is active per wave. Its optimized trees and fan-out circuits are also tidier than real ones.
4. **Time the same order twice in every run.** Large circuits varied by up to 5%, and unoptimized synthetic circuits at 1M gates by up to 36%.
5. **EPFL MtM circuits are random functions**, not real designs. Do not base decisions on them.
6. **Test both busy and quiet inputs.** The best engine can change.
7. **Hold reset off in sequential benchmarks.** With a random reset, designs sit in reset about half the time. That made the bitmap sweep look 1.6x faster than prop on b14 (0.94x with reset held off). Check reset polarity in the netlist: aes_core `rst` and vga_lcd `rst_i` are active-low.

8. **Check that a setting is really set.** The switch comparison of 2026-12-22 ran with a density limit of 0, so it never applied its rule. Record how often each path was taken.

9. **A repeated state must include everything the next step uses**, also the order of a queue (2026-12-23). A test that left it out looked right and was wrong a few times per million.
10. **Delete the generated C++ and `.so` files before rebuilding a copied engine.** Copying resets the file times, so the build silently kept the old code (2026-12-23).

11. **Q and QN do not change at the same instant.** In a real flop QN comes after Q. Delay chips that change both together blamed `propagate()` in 3 circuits where transistor-level chips agree with it (2026-12-31, `Design_Notes.md` 4.5).

12. **Ask which part failed before blaming the rule** (2027-01-02). "114 circuits wrong" was charged to `propagate()`; it was the flop macro. Run the same circuit with flops built from gates first.
13. **Do not compare simulators on circuits picked because one of them failed.** Use a random sample.
14. **Give other simulators a fair setup.** Icarus with flops that have no delay looked four times worse than with a delay of 1. In Verilator a reset that is low from the start has no falling edge, so the flops were never reset in the first test.

## Evaluating groups of gates as a block (2026-12-23)

The way ESSENT and LECSIM do it: one active bit per group, all gates of the group evaluated by reading their inputs. 0.66-0.78x of the bitmap sweep, slower on most rows. Placing latch gates last (ESSENT's register order): 0.99x. Table in `Sweep_Methods.md` section 19, with the variant that does work (truth tables).

**Reopen only if** the engine generates compiled code.

## Bitmap sweep (dropped 2026-12-31)

It worked (1.42x of `propagate()` on 78 real circuits: 1.07x on sequential ones, 3.05x without flops; scratch only), but the 512-row method is about 119x per test on real circuits with macro flops, and both need a sorted list. For a single test the plain engine is fast enough. Details: `Sweep_Methods.md`.

**Reopen only if** one single, long test must become faster.

## Sorted 512-row passes for flops that clock other flops (2026-12-31)

Repeating the sorted pass until nothing changes looked enough. It gave real errors on 24 of 3,817 random circuits: a pass gives logic no delay, so a flop deep in a clock chain sees new data too early. Waves gave none with chips whose flop is one ideal gate. *Corrected 2027-01-01:* with flops of 6 NANDs in the chips, waves are wrong on 198 of 11,480 such circuits at gate delays 1-2 and `propagate()` on 114; nothing differs with a normal clock. Both counts are with the flop **macro**; with flops built from gates `propagate()` is wrong on 0 (next section). Waves are still clearly better than sorted passes there.

## Circuits whose flops make their own clock or clear (2027-01-02)

The hardest circuits so far, and where every simulator was put to the test: 2,030 random ones, 8 tests each, judged by 200 chips with random gate delays and flops from 6 NANDs. Wrong = all chips agree up to there and the simulator differs. With a normal clock (210 circuits) nobody is wrong.

| Setting | Circuits wrong, delays 1-2x | 1-3x | What fails |
|---|---:|---:|---|
| Verilator | 1,010 | 832 | No gate delays: new data and the new clock come in the same moment |
| Icarus, no delays | 718 | 514 | Same |
| Icarus, delay 1 on flops and gates | 176 | 80 | Better, still one fixed flop delay |
| Icarus, flops from NANDs, delay 1 | 0 | 0 | Never settles on 373 circuits |
| Timed mode, flop macro (prototype) | 268 | 190 | The macro's output comes too early |
| `propagate()`, flop macro (prototype) | 21 | 0 | The macro reads its clock live |
| Timed mode, flops from NANDs | 7 | 1 | Not looked into yet |
| `propagate()`, flops from NANDs | 0 | 0 | |

Verilog leaves the order of simultaneous events open, so the first rows are not bugs of those tools.

**Race warning by comparing methods: helps, but not enough alone.** A race has no right answer, and `propagate()` settles without a word.

| Warning when | Races caught of 4,473 | False of 11,767 |
|---|---:|---:|
| Waves and `propagate()` settle on different values | 0 | 0 |
| Waves never settle | 51% | 0 |
| Timed mode differs | 28% | 21 |
| Either of the last two | 61% | 21 |
| Macro versions: waves and `propagate()` differ | 23% | 136 |

**Lesson:** agreement is not proof. All methods use nearly equal delays, so they miss a race that equal delays always decide the same way.

**The missed races are metastable-prone** (the author's idea, 2027-01-02). In nearly every chip that takes the rarer ending, both gates of a latch were about to switch and one stopped the other (99%; 0% in steps without a race). They are missed because they are lopsided: a middle of 5 of 200 chips end differently, against 95 in the caught ones. An earlier note of ours said the opposite and was corrected. Details: `Audit.md`, 2027-01-02, section 1.

**Course circuits** (2027-01-02): of 69 circuits from a curriculum, `propagate()` and Icarus are right on all. Verilator is wrong on the 12 self-clearing ripple counters; on mod 3 it stops counting after the first clear. Two counters made from master-slave JK flops (mod 6, mod 12) hold a real race that the warning does not see.

Scripts and data (local): `scratch/2027-01-02-audit/recheck114/`.

## Running macros at another moment in `propagate()` (2026-12-31)

Meant for the 4 of 4,200 circuits that the simpler DFFSR macro leaves (`Design_Notes.md` 4.5).

| Idea | Result | Why not |
|---|---|---|
| Each signal taken in as it arrives | 0.95x with macros, 0.92x without | A test on every wire. Transistor-level chips show that it breaks 3 of the 4 circuits |
| Macros first in every wave | 0.88x with macros | Every wave has to pick out its macros. Same 3 circuits |
| New D at the rising edge | 221 of 4,200 circuits wrong | Breaks shift registers |

## Not settled

- `Benchmark/9700X.md` sequential numbers from before 2026-12-19 were measured with random reset. All speed tables were run again on 2026-12-25; do not use the older ones. The harness itself is fixed (`tests/src/reset_hold.py`).
- `propagate` and sweep power up differently on 11 OpenCores circuits (flops that reset does not cover).
- Multi-clock circuits must be run with `verify_state.py --all-clocks` before comparing methods; otherwise a clock edge can share a step with its data.
- All December results come from one CPU.
- Prefetch has not been tested with macro flip-flops or the integrity suite.
