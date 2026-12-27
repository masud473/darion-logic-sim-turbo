# Sweep methods

Everything about the sweep, `optimize()` and loops. **Next task: section 18** (new `optimize()` order, loop detection and bitmap sweep, built as one piece). Its evidence is in sections 10 to 17.

* Everything here was measured with scratch builds (copies of `reactor/`) or Python orders. `reactor/` still has the linear sweep of section 1.
* Machine: Ryzen 7 9700X (Zen 5). **Busy** = all inputs random every vector, **quiet** or **sparse** = one input changes per vector.
* Sections 2 and 7, and parts of 1, 4, 8, 9, 10 and 11, were removed on 2026-12-23 because later work replaced them. Section numbers were kept. Ideas that failed are in `Failed_Paths.md`.

---

## 1. The methods

| Method | How it walks | Cost | Where |
|---|---|---|---|
| **`propagate`** | Event-driven waves, first in first out | Evaluations, glitches included | `reactor/`; stays |
| **Linear sweep** | Address order from the first to the last marked gate, testing a mark on every gate | The span, marked or not | `reactor/` today; to be replaced |
| **Bitmap sweep** | One bit per gate; `ctz` finds the next marked gate | Marked gates, plus one word per 64 idle gates | Scratch; the chosen sweep (decided 2026-12-23) |

### 1.1 Bitmap details

* Marking a gate ahead only sets its bit. A mark inside the current 64-bit word goes into the register copy, otherwise into memory.
* Bits are only set ahead of the cursor, so every word is zero when the sweep ends: no clearing pass. An end bit after the last gate stops the loop.
* `FLAG_MARK` is kept only so that a backward change is not queued twice.
* Where the gain comes from (div, sparse): 99% of the span skipped, 80% fewer instructions, 91% fewer L1 misses. Branch misses barely change.
* Cost on dense sweeps: 13% more instructions and a lower IPC (2.77 to 2.51), because the next address depends on `ctz`.

---

## 3. Macro (RTL) flops and the sort edge

A macro flop is one gate (`MACRO_GATE_ID` = 12) whose core (`MacroCore`) lives in `hitlist.data`; `eval` samples `memory[D]` on a rising clock edge and writes the Q/QN pins directly into `changed[]`.

**Problem found:** `_topological_sort` (`reactor/Circuit.pyx`) has no edge from a macro to its Q/QN pins, and `IC.pyx` (lines 86-90) sets `FLAG_BOUNDARY` on flop IC output pins, which the sort ignores as edge targets. So every Q pin is placed *before* its macro; every Q change is a back edge; all flop-driven logic runs in `propagate()`. Sweep with macros was 0.95x of prop.

**Fix tested (scratch build `mb2`):** at all 5 sort sites, follow `MacroCore.outputs[]` from the macro gate (input -> macro -> output). With that edge Kahn's leftover pass cuts nearly every flop loop at the D pin (b14 243/245 flops, b17 1414/1415, mem_ctrl 965/1083). Removing only the `FLAG_BOUNDARY` assignment (`mb1`) changed nothing; the edge is what matters.

```
if info.type == MACRO_GATE_ID:
    mc = <MacroCore*><void*>info.hitlist.data
    for ko in range(mc.n_out):
        oo = mc.outputs[ko]
        if oo >= 0:   # count: in_degree[oo] += 1 | dec: decrement, push at 0 | detect: if in_degree[oo] > 0: backup.push_back(oo)
```

---

## 4. Macro flops against gate-level flops

57 sequential circuits, busy and sparse (114 rows), reset held off:

* Macro flops are **1.52x faster** than gate-level flops for the same circuit with `propagate` (1.37x ITC99, 1.58x OpenCores, 1.63x ISCAS89).
* With the sort edge of section 3 the sweep went from 0.95x to 1.00x of `propagate` on macro designs, and to 1.14x above 30k gates. Measured with the linear/bitmap switch, not with the bitmap alone.
* Right answers: with the edge, the sweep matched `propagate` on every primary output (300 vectors, every row).
* With gate-level flops, `propagate` and sweep differ on 11 OpenCores circuits from the first vector: flops that reset does not cover power up differently.

---

## 5. Measurement traps found on the way

1. **Random reset** (fixed 2026-12-20, see below). A harness that gives reset random values keeps circuits in reset half the time and distorts results (b14: 1.59x with random reset, 0.94x with reset held). With reset held and D = 1, a gate-level flop also races and Q pulses, which costs evaluations.
2. **Reset polarity is per circuit.** Active-low: aes_core `rst`, vga_lcd `rst_i` (drives `RN` directly), tv80 `reset_n`, DMA `HRSTn`, and others. Traced from the netlist (async resets through inverters to RN/SN); sync resets found by holding each value under two input seeds and checking which makes the flops agree. Table: scratch `holdtable.json`, summarised in `Benchmark/9700X.md`.
3. **The warm-up does not reset.** `build_reset_batches` drives all inputs low, which never asserts an active-high reset. Fixed in the scratch driver by asserting reset during the 20 warm-up vectors (`RESET_FIRST`).
4. **The harness loads the prebuilt JSON next to the `.v`.** Hiding `_gate.json` does not switch to macro flops; macro circuits must be rebuilt.
5. **Darion's `getoutput()` returns `T`/`F`/`X`, not `1`/`0`.**
6. **The Icarus timing harness drove the wrong inputs.** It wrote each vector left to right, but `$readmemb` numbers bits from the right, so input *k* received the value meant for input *n-1-k* (the clock and reset landed on other pins). Fixed with the reset change.
7. **Second clocks need their own step.** Changing a second clock together with its data is a race; ac97_ctrl's "prop and sweep differ" was this. Use `verify_state.py --all-clocks`.

**Harness fix (2026-12-20).** `tests/src/reset_hold.py` (with the per-circuit polarity table from trap 2) is now used by `benchmark_iwls.py` (Darion), `iwls_sequential_harness.py` (Icarus and Verilator timing), `verifier.py` (then `verifier_iwls.py`) and `verify_state.py`: reset is asserted during warm-up and held deasserted in every measured vector, for both stimulus kinds; circuits with two resets (i2c, vga_lcd) hold both. Circuits missing from the table fall back to the old port-name rule with a warning. Checked: `benchmark_iwls.py --verify` PASS on b14, aes_core and i2c; `verify_state.py` PASS on b14 and i2c (`--gls-flops`) and on ac97_ctrl in both flop models with `--all-clocks`. Earlier harness timings of sequential circuits (before this date) were taken with random reset; the results in this file were not (they used the scratch driver, which already held reset).

---

## 6. Against Icarus and Verilator

Same 57 circuits (114 rows), **the same stimulus vector for vector** (seed 42, reset held with the per-circuit polarity, reset asserted in the 20 warm-up vectors, 3000 timed vectors), the same machine and core. Each simulator times only its simulation loop, with vectors already in memory (Darion: `batch_toggle`; Verilator: `std::chrono` around the `eval()` loop, median of 3 runs; Icarus: a VPI timer started after the warm-up). Compile time is reported separately. Versions: Verilator 5.054 (`-O3`, single-threaded), Icarus 13.0.

Two flop models, each compared like for like:

* **Gate-level (GLS):** every simulator gets the *same* netlist with Darion's 10-gate NAND flop (`DFFSR_gate`; ISCAS89: an equivalent 2-NOT + 8-NAND `dff`). Darion: fastest of prop / switch / switch + latch cut.
* **Library / RTL:** Icarus and Verilator use their own flop models (GSCLib UDPs in Icarus, nonblocking behavioural registers in Verilator, behavioural `dff` for ISCAS89); Darion uses its macro flop with the sort edge (fastest of prop / switch / switch + edge).

**Repeated 2026-12-25** after the benchmark scripts were fixed, gate-level flops, busy stimulus, one run, with the engine in `reactor/` (better of `propagate` and today's sweep, no scratch build): Verilator / Darion 0.92x over all 57 circuits, 1.39x on the 13 above about 30k gates (b19 5.1x, b18 3.8x, vga_lcd 3.1x), `propagate` alone ahead on 19 of 57; Icarus / Darion 12.3x. The table below is from the scratch builds of 2026-12-20, which were faster on large circuits. In it, `usb_funct` probably ran on the wrong clock in Darion (2 of 114 rows).

Geomean ratios (above 1 = the named simulator is that many times **slower than Darion**):

| Rows | GLS: Verilator / Darion | GLS: Icarus / Darion | GLS: Darion wins vs Verilator | RTL: Verilator / Darion | RTL: Icarus / Darion |
|---|---:|---:|---:|---:|---:|
| all 114 | 1.01x | 13.1x | 45 / 114 | 0.16x (Verilator 6.2x faster) | 10.3x |
| ITC99 (42) | 1.03x | 12.8x | 11 | 0.21x | 13.3x |
| OpenCores (40) | 1.06x | 14.5x | 21 | 0.13x | 9.1x |
| Faraday DMA (2) | 2.13x | 17.0x | 2 | 0.16x | 9.7x |
| ISCAS89 (30) | 0.86x | 11.6x | 11 | 0.15x | 8.5x |
| under 5k gates (56) | 0.86x | 11.7x | 19 | 0.19x | 9.8x |
| 5k-30k gates (24) | 0.70x | 12.7x | 3 | 0.12x | 10.9x |
| over 30k gates (34) | **1.69x** | 16.1x | 23 | 0.17x | 10.8x |

Selected rows (ms for 3000 vectors; ratio = Verilator / Darion):

| Circuit | Gates (GLS) | Act | GLS Darion | GLS Verilator | GLS Icarus | ratio | RTL Darion | RTL Verilator | RTL Icarus | ratio |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| b14 | 14,299 | busy | 170.2 | 50.2 | 2252 | 0.30x | 103.6 | 12.2 | 2102 | 0.12x |
| b14 | | sparse | 144.5 | 46.4 | 1916 | 0.32x | 43.9 | 12.1 | 1727 | 0.28x |
| b17 | 73,475 | busy | 210.7 | 636.6 | 2843 | 3.02x | 147.5 | 43.1 | 1598 | 0.29x |
| b18 | 182,380 | busy | 448.5 | 2558.2 | 7983 | 5.70x | 399.4 | 139.8 | 5088 | 0.35x |
| b18 | | sparse | 344.5 | 2521.4 | 5086 | 7.32x | 277.7 | 137.2 | 2293 | 0.49x |
| b19 | 356,399 | busy | 736.7 | 5392.9 | 14408 | 7.32x | 650.3 | 276.8 | 6128 | 0.43x |
| b19 | | sparse | 742.0 | 5400.6 | 15455 | 7.28x | 647.5 | 253.4 | 5816 | 0.39x |
| DMA | 64,800 | busy | 234.8 | 786.8 | 3719 | 3.35x | 168.4 | 24.1 | 1773 | 0.14x |
| vga_lcd | 443,630 | busy | 1536.4 | 6962.6 | 71733 | 4.53x | 1132.1 | 125.3 | 6386 | 0.11x |
| vga_lcd | | sparse | 1445.7 | 4308.2 | 65982 | 2.98x | 1046.4 | 121.4 | 4514 | 0.12x |
| des_perf | 243,901 | busy | 5572.3 | 5222.1 | 117583 | 0.94x | 3357.5 | 135.2 | 97695 | 0.04x |
| des_perf | | sparse | 2204.0 | 4585.6 | 52614 | 2.08x | 1756.3 | 85.4 | 29425 | 0.05x |
| aes_core | 33,515 | busy | 460.5 | 100.6 | 6125 | 0.22x | 344.6 | 15.2 | 4978 | 0.04x |
| ac97_ctrl | 52,054 | busy | 168.7 | 458.7 | 2701 | 2.72x | 119.5 | 10.5 | 692 | 0.09x |
| s38417 | 45,218 | busy | 214.1 | 492.3 | 2641 | 2.30x | 143.7 | 10.3 | 816 | 0.07x |
| wb_conmax | 60,876 | busy | 207.4 | 117.3 | 6827 | 0.57x | 169.1 | 34.3 | 6152 | 0.20x |
| tv80 | 15,992 | busy | 51.8 | 53.6 | 459 | 1.04x | 35.1 | 8.1 | 117 | 0.23x |
| b04 | 2,249 | busy | 17.4 | 9.6 | 177 | 0.55x | 12.9 | 1.6 | 134 | 0.12x |

Compile time (not in the figures above): Verilator median 2.9 s, up to 385 s (vga_lcd GLS; b19 307 s); Icarus median 0.03 s, up to 5 s. Darion has no compile step (JSON load plus `optimize()`, milliseconds to about half a second; `Research_Notes.md` row F).

Reading:

* **Gate-level netlist: Darion is level with Verilator overall (1.01x), and ahead on large designs** (1.69x geomean above 30k gates; 5.7-7.3x on b18/b19, 3-4.5x on vga_lcd, DMA, b17). Verilator stays ahead on small and mid-size circuits (0.70-0.86x) and on wide datapaths (aes_core 0.22x, wb_conmax 0.57x).
* **Why:** a gate-level flop is a cross-coupled NAND loop. Verilator, a cycle-based compiler, has to iterate such combinational loops until they settle and evaluates the whole compiled netlist on every `eval()` (busy and sparse cost the same: b19 5393 vs 5401 ms). Going from library flops to gate-level flops costs Verilator 9.6x, Icarus 1.9x and Darion 1.5x. Darion's event-driven core and the sweep only touch what changed, and the cost of the loop is a few back edges. This is Verilator's weak case, not its design target; the result says Darion handles gate-level sequential netlists (what the editor builds) well, not that Darion is faster than Verilator in general.
* **The sweep work contributes:** above 30k gates Darion's prop alone is 1.47x Verilator's speed; the fastest method (mostly switch + latch cut) 1.69x.
* **Library/RTL flops: Verilator is 6.2x faster on average (4.8x ITC99, 7.8x OpenCores) and faster on all 114 rows.** That is the known position (`Claims.md` Claim 9: a fixed factor behind a compiled simulator). Darion's macro flop is still an event-driven gate; Verilator's register is one line of straight-line code.
* **Icarus is 10-16x slower than Darion** in both models (both are event-driven; Icarus is 4-state and interpreted).
* Darion RTL (macro flops) against Verilator on the gate-level netlist: Darion 1.54x faster. Not a like-for-like comparison; listed only because it is the closest to "the same circuit as a user would build it".

Correctness of the comparison: Icarus and Darion prop produce the same primary outputs on every vector (0 mismatched bits) on b14, aes_core and wb_dma in both flop models and on s5378 GLS (s5378 with library flops differs only in Icarus X bits from uninitialised flops). On the gate-level netlist also ac97_ctrl, DMA and b19 (busy, 300 vectors): 0 mismatched bits. Verilator itself prints no per-vector outputs in the timing build; its gate-level model was checked with `tests/verify_state.py --gls-flops`, which compares the state of every flop: **b18 PASS** (Darion prop, Darion sweep, Icarus and Verilator agree on all 6.6M bits), b14, b17 and wb_conmax PASS earlier. Two caveats from that check: the DMA Verilator build fails inside `verify_state.py` (it builds in the timing script), and ac97_ctrl FAILs there because `verify_state.py` uses the random-reset stimulus: 65% of flop bits stay X and Icarus and Verilator disagree with each other, as does the stock `reactor/` sweep (prop matches Icarus). That is the gate-level reset race (section 5, trap 1), not the held-reset stimulus used for timing.

Not done: per-row checks for every circuit against Verilator; Verilator multithreaded (`--threads`) or with `-x-assign`/`--no-timing` tuning; the 35 combinational circuits (no flops, so the flop-model question does not arise; the October figures in `Research_Notes.md` row G apply: Verilator 9-16x faster).

---

## 8. Clock last, and finding the clock (2026-12-22)

* **Put the clock inputs last in the order.** The clock triggers everything, so placing it first looks natural, but it loses the gain: loop cuts gave 0.95-1.00x of today's sweep with the clock first and 1.27-1.29x with the clock last (48 sequential circuits, linear sweep with `propagate` for backward changes). The walk covers about a third of the memory it did before.
* **Finding the clock from the wiring:** for each 2-gate loop, take the net that feeds both gates in front of it and trace it back through one-input gates. Right on 48 of 48 sequential circuits and on all 9,292 clocks in random counters. "The input that reaches the most latches" does not work, because resets tie with the clock. A wrong guess should cost speed, not right answers.
* Limits: one gate-level flop design; no gated clocks.

---

## 9. Glitches and RISC-V programs (2026-12-22)

"Sweep alone" means that backward changes start another sweep instead of going to `propagate()`. *Needed* evaluations are the summed fan-out of the gates whose settled value changed; anything above that is glitch work. Speeds are against the faster of two `propagate()` layouts.

### 9.2 Combinational glitches between flops

* **Sweep + `propagate()` does not remove them.** The clock edge reaches the latches as a backward change, and `propagate()` then runs the logic behind the flops.
* **Sweep alone removes nearly all of them:** 1.03-1.17x the needed evaluations. It was faster on 33 of 33 rows where `propagate()` does at least 1.5x the needed work (1.39-212x, geomean 10.6x).
* **Limits:** the 1.5 line was chosen after seeing the data, and only one of the 33 rows is a real design (des_area). The rest are arithmetic cores with flops added.
* On 16 real rows where `propagate()` does at least 1.3x the needed work, sweep alone won all 16 (1.44x).
* **Cutting few gates with many outputs is harmful here:** it also cuts gates between flops that are on no loop (sqrt with flops: about 40x the needed evaluations, against 1.05x with the latch-pair cut).
* Circuits that are almost only storage (66, no arithmetic) have few glitches, and no method gains there.

### 9.3 RISC-V systems running programs

Three cores (single-cycle, multi-cycle, 5-stage pipeline), each with enable muxes or latch clock gating, 63k-76k gates, six programs: 36 runs. Icarus and all 12 Darion modes gave the right registers, RAM and UART text on 36 of 36.

| Method (latch-pair cut) | Speed | Wins | Lowest |
|---|---:|---:|---:|
| Sweep alone, bitmap | 1.36x | 33 | 0.98x |
| Sweep alone, linear | 0.92x | 20 | 0.23x |
| Today's sweep + `propagate()` | 0.67x | 0 | 0.24x |

With the arrival order the bitmap alone reaches 1.41x (12.2). Linear walks lose badly when clock gating leaves most of the circuit idle. The netlists are the author's own (ripple-carry adders, array multiplier), so they glitch more than optimized designs would.

## 10. Levelized event queue as a baseline (2026-12-22)

**Question:** is the sweep fast, or is `propagate()` (first in, first out, re-evaluates gates) an easy opponent? The queue keeps one bucket per level and always takes the lowest level, so like the bitmap it skips idle gates and avoids repeated evaluations (LECSIM style). Levels are longest paths with the latch pairs cut; backward changes start another pass, as in the bitmap sweep run alone. Fixed storage, no allocation while running. Three gate layouts, and a second version without the unpredictable push branch.

76 circuits (56 sequential, 20 combinational), busy and quiet inputs, same build, 5 interleaved repeats, minimum taken, against the faster of `propagate()`'s two layouts:

| Rows | Today's sweep | Bitmap, alone | Queue (level layout) | Queue, branch-free (`propagate` layout) |
|---|---:|---:|---:|---:|
| Sequential (112) | 0.64x | 1.05x | 0.90x | 0.78x |
| Sequential over 50k gates (16) | 0.60x | 1.21x | 1.04x | 0.74x |
| Sequential, glitch ratio 1.3 or more (16) | 0.72x | 1.41x | 1.26x | 1.40x |
| Combinational (40) | 2.54x | **3.07x** | 2.38x | 2.83x |

* **The bitmap and the queue do the same number of evaluations** (ratio 1.000 sequential, 1.002 combinational). The difference is the cost of finding the next gate, not saved work.
* The best queue variant of each row (a choice in the queue's favour) is 0.88x of the bitmap on sequential rows and 0.94x on combinational ones. It wins on 11 of 112 and 11 of 40 rows, mostly busy circuits with glitches (b14, b20, c5315, sin).
* **Today's sweep loses to the queue on sequential circuits** (the queue is 1.40x faster) and is 1.07x faster on combinational ones.
* So the advantage over a stronger event-driven method belongs to the bitmap versions, not to the sweep that is in `reactor/`.

### 10.2 Checks and limits

Correctness: every gate compared with `propagate()` after every checked step (13,792 steps). All methods equal except on wb_dma (undriven nets, known). b19 and vga_lcd timed alone give the same picture (queue 0.85x of the bitmap).

Limits: my own queue, not LECSIM itself (no compiled code); gate-level flops only; one machine; level calculation and layouts made in Python, their cost not counted; not checked against Icarus here.

Trap found on the way: power-up must use the default method. The first runs powered up with whatever method ran before, which gave unreset designs a different start state and looked like wrong answers.

Data: `scratch/2026-12-22-levelized-queue/` (local, not in git).

### 10.3 Is the bitmap alone safe? No, not as built (2026-12-22)
Small random circuits with a known right answer from plain Python, 4 shuffled gate orders each. Scratch engine: 2,581 circuits per family, 10,324 runs per method. Unmodified `reactor/` with its own order: 3,704 circuits, 14,816 runs. `propagate` was correct in every run. Wrong runs:

| family | bitmap alone | bitmap + `propagate` | bitmap alone, readers first | bitmap + `propagate`, readers first | today's sweep (`reactor/`) |
|---|---|---|---|---|---|
| 7474 flop (6 NAND), shift register | 15.6% | 15.5% | 0 | 0 | 0 |
| 7474 flop, one clock, random logic | 1.4% | 1.5% | 0 | 0 | 0 |
| 7474 flop, latch-gated clock | 0 | 0 | 0 | 0 | 15.3% |
| 7474 flop, self-clearing counter | 1.9% | 0 | 0 | 0 | 17.7% |
| GLS flop, self-clearing counter | 0.7% | 0 | 18.7% | 0 | 20.6% |

No wrong runs for any method on combinational circuits, ripple counters, or the GLS flop with one clock, a shift register or a latch-gated clock. Rings that never settle were always stopped and reported.

- **Cause of the 7474 failures (inferred from the wiring, and supported by the fix):** its data gate does not read the clock, so in one pass a flop's new Q can reach the next flop's data gate before that flop has seen the clock edge. The GLS flop closes its input through an inverter evaluated right after the clock.
- **"Readers first"** puts every gate that reads a flop clock before all others. The test was told which nets are clocks; finding them from the wiring is not covered here, and its speed was not measured.
- **Self-clearing circuits** need the handoff to `propagate`, whatever the order.
- Limits: circuits of at most a few dozen gates, always reset at the start, two flop designs, no clock gated by a plain AND, no macros, no Icarus run in this test.
- Files: `scratch/2026-12-22-bitmap-safety/` (`safe.py`, `sum.py`, `summary.txt`).

### 10.4 Why today's sweep is wrong (2026-12-22)
Traced in the engine's own `optimize('sweep')` order. The scratch engine gives the same orders and failure counts as `reactor/` on 300 shared circuits. Each first wrong step was replayed in a Python copy of `sweep()`: 7,201 of 7,201 reach the engine's exact final state, and the same step done as `propagate` waves gives the right answer every time.

**Common cause:** in one pass a change runs through every gate later in the order at once, while a change that has to go backward waits for the next wave. Which signal arrives first is then set by gate order, not by the number of gates on the path. Circuits whose answer depends on arrival order can break.

- **Self-clearing counter (5,144 failures, both flops): a false clear.** Example, mod-3 going 1 -> 2: bit 1 rises within the pass, bit 0 falls one wave later, so the counter briefly reads 3 and clears itself. In every failure the sweep fired the clear and `propagate` did not.
- **Latch-gated 7474 (2,057 failures): new data overtakes the clock edge.** One flop's new Q runs through the logic to the next flop's data gate while that flop's clock change is still waiting. In 1,844 failures every wrong flop had plainly kept the new data value; the other 213 were not classified.
- **Moving only the suspect gates to the front of the same order:** clock readers first gives 0 failures in all three families. Clear logic first gives 0 on the counters and changes nothing on the gated 7474 (2,057 of 2,057 still wrong), so the two faults are separate.
- Clock readers first is not enough by itself for counters: with the latch-cut order and no handoff it was wrong in 18.7% of GLS runs (10.3).
- Not traced: the bitmap's own failures in 10.3.
- Files: `why.py`, `whysum.py`, `why.txt` in `scratch/2026-12-22-bitmap-safety/`.

### 10.5 Clock first or last: effect on correctness (2026-12-22)
Latch-cut order, only the clock's place changed; 8 families, 11,623 runs per method, `propagate` always right.

* Direct readers of the clock hear the edge at once, wherever the clock sits. What moves with it is the logic behind it (clock inverters, clock gates), which goes to the end of the order.
* **Bitmap + `propagate`:** clock last had 0 wrong runs on self-clearing counters (clock first: 0.6% with 7474 flops, 2.7% with GLS) and on latch-gated 7474s (clock first: 0.3%).
* **Bitmap alone:** clock last is not always safer: self-clearing counters 1.8% against 0.9% with 7474 flops, 0.7% against 3.3% with GLS.
* **It does not fix the plain 7474 race:** shift register 16.2% and one-clock logic 1.2% wrong either way, in the same number of runs. That needs clock readers first.
* Files: `clk.py`, `clksum.py`, `clk.txt` in `scratch/2026-12-22-bitmap-safety/`.

## 11. One engine: linear, bitmap or switch (2026-12-23)

Scratch only. Same build, same gate order, same inputs and start state; the systems differ only in how the next marked gate is found. All three hand backward changes to `propagate()`. The switch uses the 30% density rule (it used both kinds of pass in 290 of 312 rows).

**Order (`order.py`, from the wiring only, no names):** cut latch pairs; among the cut gates put the ones that read a clock first (7474 style); then the other cut gates, then DFS, clock last. Putting *every* clock reader first also gives right answers but slows GLS flops (0.77x against 0.83x of `propagate()` on generated circuits), and GLS flops do not need it.

### 11.1 Right answers
- Small random circuits, 11 families, 8,603 runs per system per family: 0 wrong for all three with the handoff. Run alone (no handoff), each is still wrong on self-clearing GLS counters (52-55 of 8,603).
- 156 circuits, 29,669 steps, every gate against `propagate()`: all equal except `wb_dma`, which has undriven inputs and differs even for `propagate()` in another gate order.
- RISC-V programs: 36 of 36 right for every system.

### 11.2 Speed against the faster `propagate()` layout, geomean (lowest)

| Rows | Today | Linear | Bitmap | Switch |
|---|---:|---:|---:|---:|
| All (312) | 0.80 (0.20) | 0.98 (0.20) | **1.12 (0.43)** | 1.10 (0.43) |
| Existing circuits (156) | 0.92 | 1.29 | 1.33 | **1.37** |
| Generated circuits (156) | 0.70 | 0.75 | **0.94** | 0.88 |
| Combinational (78) | 1.73 | 1.72 (0.20) | **2.16 (0.43)** | 2.07 (0.43) |
| Sequential (234) | 0.62 | 0.82 | **0.90** | 0.89 |
| Existing sequential over 50k gates (16) | - | 1.24 (0.81) | 1.17 (0.93) | **1.29 (0.98)** |
| RISC-V programs (36) | 0.55 | 0.98 (0.50) | 1.00 (0.71) | **1.05 (0.69)** |

- Bitmap against linear: 1.14x overall, best 4.35x, worst 0.85x. Against the switch: 1.02x, best 1.34x, worst 0.71x (EPFL sqrt, quiet).
- Share of an always-perfect choice: linear 0.86, bitmap 0.97, switch 0.96.
- **The bitmap is enough as the only sweep** (decided 2026-12-23). The switch earns its extra code only on large real circuits.
- With this order and the handoff, no sweep beats `propagate()` on sequential circuits on average. The gain is on combinational circuits and on large real sequential ones.
- Without the handoff the RISC-V programs run at 1.37x (bitmap), so the handoff costs much of the gain there.

### 11.3 Limits
Order built in Python, its build time not counted; flops of two designs; 78 generated circuits are artificial (random logic, copies of one block); no macros; no edits after `optimize()`; no Icarus run; 7 cores busy at once.

Files: `scratch/2026-12-23-one-engine/` (`order.py`, `cmp.py`, `safety.py`, `gen.py`, `rvrun.py`, `summary.txt`, `rvsummary.txt`).

## 12. Ordering by arrival time (2026-12-23)

The author's idea: let every input switch at time 0, run through the gates with a delay each, and sort by when a change reaches them, either the **first** arrival (shortest path) or the **last** (longest path). Scratch only; bitmap sweep, Python order.

### 12.1 Result

| Order | Wrong answers, with handoff | Bitmap alone | Speed, existing sequential / existing combinational (with handoff) |
|---|---|---|---:|
| First arrival | 0 | self-clearing GLS counters, about 20% | 0.96x / 0.88x |
| Last arrival, latch pairs start at 0 | 7474 shift registers, about 15% | same, and self-clearing counters | 0.99x / 2.92x |
| Last arrival, wave stops on its own path | up to 96% (7474) | same | not timed |
| Wait for the last input, release loops by first arrival | latch-gated 7474, 4.1% | same | not timed on all |
| Section 11 order | 0 | self-clearing GLS counters, under 1% | 0.99x / 3.09x |
| **Arrival order (below)** | **0** | **0** | **1.00x / 3.10x; alone 1.07x / 3.12x** |

First arrival needs no latch or clock search, but in plain logic it runs gates before their last input: 3.4x the needed evaluations against 1.1x (combinational).

**Arrival order:** (1) both gates of every latch pair go to the front, clock-reading ones first, each group sorted by first arrival; (2) everything else depth first, each gate after its last input; (3) clock inputs and the logic only they feed last. Against section 11 it changes only the order among the latch gates.

### 12.2 Bitmap alone, arrival order
- **Right answers:** 0 wrong in 11 small families (8,328 runs each), 10 harder ones (4,756 each: AND-gated and divided clocks, long shift and ripple chains) and a scan of clear values with direct and buffered clocks (4,544 per flop design). On 156 circuits (29,670 steps, every gate) all equal to `propagate()` except wb_dma (undriven inputs). RISC-V: 36 of 36.
- **Speed against `propagate()`:** all 1.16x (section 11 order with handoff 1.13x); existing sequential over 50k gates 1.28x, lowest 1.04x (1.16x, 0.83x); RISC-V 1.41x (1.00x). Small sequential circuits still lose (existing under 2k gates 0.96x).

### 12.3 What to be careful about
- **A tie broke the first version.** Q and QN of a 7474 can be reached at the same time; without "clock readers first", 191 of 2,272 self-clearing runs with a direct clock were wrong, with or without the handoff. The small families missed it (they always buffered the clock); the 5,000-gate circuits caught it.
- **Equal delays only.** With the timed mode's delays (type, fan-in, fan-out) as the clock, the bitmap alone gave about 35% wrong on self-clearing 7474 counters (0 with the handoff). Right answers here mean "as `propagate()`, one step per gate".
- Tests, not a proof. Loops that never settle still need the pass limit and `propagate()`.
- Not tested: macros, edits after `optimize()`, other flop shapes, Icarus on this order, build time in C++.

Files (local): `scratch/2026-12-23-arrival-order/`.

## 13. Sorting every gate by arrival time, and loops (2026-12-23)

The author's question: is sorting by arrival time better than the topological order, can arrival times find loops, and does stacking the gates of a loop help? Scratch only; bitmap sweep alone. All orders keep the same loop cuts, with loop gates first and clock inputs last; only the rest changes. Delays: 1 per gate, or the GSCLib picoseconds now in `reactor/`.

**Finding loops: yes.** When a wave reaches gate u and reader w was already reached, mark the edge u -> w. Round a loop the time steps add to 0, so every loop has at least one marked edge. A marked edge is in a loop exactly when a wave from w comes back to u.
- 78 real circuits (2.87M gates): no loop missed (Tarjan as reference), all 115,742 latch pairs found, no loop left after cutting them. 8,000 random graphs with knots up to 39 gates: 0 missed, 138,283 return checks all right.
- Marking alone is not enough: 42% of marked edges are not in a loop (ordinary paths that meet again), so the return check is needed.

**Speed (two independent runs; speed against `propagate()`, geometric mean):**

| | Topological, depth first | By time, 1 per gate | By time, library | Random topological |
|---|---:|---:|---:|---:|
| 78 real circuits | 1.42 | 1.40 | 1.40 | 1.13 |
| sequential, 2k to 50k gates | 1.09-1.10 | 1.11-1.12 | 1.13 | 0.85 |
| sequential, over 50k gates | 1.29-1.31 | 1.28 | 1.26-1.28 | 0.83 |
| combinational | 3.03-3.05 | 2.89-2.91 | 2.85-2.88 | 2.39 |
| RISC-V programs (36 runs) | 1.42 | 1.46 | 1.43 | not run |

- **A tie overall.** Evaluations and passes are the same, because a sort by last arrival is itself a topological order; only memory layout differs. By time wins or loses by more than 3% on about a third of the rows each, and this repeats (correlation between runs 0.95; 0.45 for the same order timed twice). Best: s35932 1.17-1.19x, spi 1.16x. Worst: c6288 0.57-0.66x, voter (quiet) 0.65-0.69x.
- Picking the better order per circuit in run 1 gives 1.027x over topological in run 2.
- First arrival (all gates): 0.89x of `propagate()`, 3.2x the evaluations on combinational circuits. Hybrids (depth first, latest or earliest arrival next): 0.99x of topological.
- **Stacking loops: no gain** (1.00-1.00x). In aes_core and usb_funct the two gates of a latch are already 2 places apart, and in b17, where stacking cut the gap from 2,830 to 1, the group average still did not move. Whole feedback knots cannot be stacked usefully: they hold 90% of b19 and 46% of the median sequential circuit.

**Right answers:** by time (both delay sets), topological and stacked orders: 0 wrong, bitmap alone, in 11 small families (4,810 runs each) and 10 harder ones (3,226 each; stacked pairs only in the small ones). All sorted-by-time runs equal `propagate()` on all 78 circuits. Library delays used for the loop gates with a depth-first rest: 176 of 4,810 wrong on self-clearing GLS counters, so use 1 per gate for the loop gates.

**New?** Sorting by last arrival with 1 per gate is levelization, known from levelized compiled-code simulators (for example US patent 6,223,141). No source was found for real library delays as the key, after two searches only, and it did not beat 1 per gate.

Files (local): `scratch/2026-12-23-arrival-sort/`.

## 14. Sweeps needed per change, by order (2026-12-23)

Bitmap alone, one input or clock change at a time, every gate compared with `propagate()`. 156 circuits and 6 RISC-V CPUs. A sweep counts when it has gates to walk; a last check that finds nothing can add one start.

| Order | Real sequential (57): mean / most | RISC-V: mean / most | Generated sequential (60): mean / most | Wrong answers |
|---|---:|---:|---:|---|
| Today's (`optimize('sweep')`) | 1.22 / 2 | 1.67 / 3 | 1.22 / 8 | self-clearing counters |
| 22 Dec: few breaks | 2.24 / 11 | 3.12 / 8 | 2.04 / 10 | 7474 shift registers and others |
| 22 Dec: Kahn, latches first | 1.65 / 3 | 2.21 / 3 | 1.86 / 11 | same |
| 22 Dec: latch pairs + DFS | 1.65 / 3 | 2.21 / 3 | 1.84 / 9 | same, and self-clearing counters |
| 23 Dec: clock readers first + DFS | 1.65 / 3 | 2.21 / 3 | 1.72 / 9 | self-clearing GLS counters |
| 23 Dec: first arrival, all gates | 2.75 / 20 | 10.21 / 62 | 2.04 / 20 | self-clearing GLS counters |
| **23 Dec: combined first + last** | **1.65 / 3** | **2.21 / 3** | **1.73 / 11** | **none** |
| 23 Dec: all by time, library | 1.65 / 3 | 2.21 / 3 | 1.59 / 11 | none |
| Shuffled | 4.51 / 25 | 11.04 / 57 | 3.89 / over 2,000 | many |

`wb_dma` (undriven inputs) also differs for several orders, the combined one included.

- **Loop-free circuits (39):** at most 1 sweep for every order in which each gate follows its inputs; first arrival up to 583, shuffled 812.
- **Chains:** a ripple counter or a row of open latches of length N needs N + 1 sweeps in the combined order (65 at 64), so the C++ pass limit of 64 is reached there. No order avoids this for all three chain types.
- **Fewer sweeps is not faster.** Today's order with the bitmap alone: 1.40x of `propagate()` on 78 real circuits against 1.42x for the combined order; sequential over 50k gates 1.10x against 1.30x. Evaluations are equal, but it walks over 1.9x the gates on sequential circuits. So nearly all of the overall gain over today's sweep is the bitmap; the order adds right answers and speed on large sequential circuits.

Files (local): `scratch/2026-12-23-sweep-count/`.

## 15. Counting loops by arrival time; link to sweeps and oscillation (2026-12-23)

**Counting.** (1) Send a signal from every input, 1 step per gate, and note when it first reaches each gate. (2) Mark each connection u -> w where w was reached no later than u. (3) Send a signal on from w; if it returns to u, it is a loop: count it and cut w. (4) Repeat, short loops first, until no loop is left. The count is the number of independent cuts, not of all possible round trips, which can grow exponentially.

- 174 circuits: 2-gate loops counted equal the latch pairs in all 135 with loops; 369,577 of them, plus 24,837 longer loops that go through the uncut gate of a latch (b14: 490 + 27). All loops gone after the cuts. Python time up to 64 s on the largest circuit.

**Cuts and sweeps** (k = cuts). Cut gates go first, so only they can start another sweep, and after a sweep every other gate follows from the values the cut gates sent.
- The limit 2^k + 1 and when it holds: section 16. With k = 0, one sweep is enough.
- Measured: at most k + 1 on all 174 circuits; exact on rows of open latches (k = 64: 65). Random loop circuits: 347 of 348,519 needed more (0.1%, by 1), so k + 1 is a practical limit, not a proof.
- It is not a prediction: real circuits have k = 8 to 39,685 and need 2 to 5 sweeps (section 20) (rank correlation 0.3; generated 0.01).

**Loops and oscillation** (981,517 random circuits, 359,619 with loops; oscillation proved by a repeated state; Python copy equal to the engine on 8,311,703 steps, values and sweeps).

| | Circuits | Oscillate, sweep | Oscillate, `propagate` style waves |
|---|---:|---:|---:|
| No loop | 621,898 | 0 | 0 |
| Only loops with an even number of inversions | 138,464 | 0 | 1,793 (1.3%) |
| A loop with an odd number | 221,155 | 136,623 (62%, power-up included) | not counted at power-up |

- What matters is an odd number of inversions round a loop, not how many loops: with an odd loop the share stays at 60 to 64% for 1 to 4 cuts.
- An odd loop only makes oscillation possible. Every flop that toggles has one; the clock keeps it open for one step at a time.
- The two methods can settle in different states (3% of the random circuits with loops), as in any latch race; this test did not use the clock-readers-first rule.

Files (local): `scratch/2026-12-23-loop-count/`.

## 16. Loops joined together: found, counted, and sweeps to prove oscillation (2026-12-23)

**Found and counted.** Loop or no loop is read from the wiring, with no sweep. Two different counts:
- *Cuts*: gates to cut so that no loop is left. Cheap, works at every size tested. Not the fewest possible and not the number of loops (one gate shared by 8 loops needs 1 cut; the method used 1 to 8).
- *Exact loops*: count the loops through cut 1, then those through cut 2 that avoid cut 1, and so on, so each loop is counted once. Correct on 18 shapes with known answers (160 random gate choices each) and on 278,741 random graphs against a plain count (up to 677 loops in one graph).

| Shape | Loops | Cuts used | Fewest | Most sweeps to settle | Sweeps to prove oscillation: median / 99% / most |
|---|---:|---:|---:|---:|---:|
| One ring | 1 | 1 | 1 | 2 | 3 / 3 / 3 |
| Figure 8, one shared gate | 2 | 1-2 | 1 | 4 | 3 / 4 / 5 |
| Two rings, one-way link | 2 | 2 | 2 | 3 | 3 / 5 / 5 |
| 8 loops through one gate | 8 | 1-8 | 1 | 4 | 4 / 6 / 6 |
| Chain of 8, each shares a gate with the next | 8 | 4-8 | 4 | 10 | 3 / 7 / 15 |
| 8 nested loops | 8 | 1 | 1 | 2 | 3 / 3 / 3 |
| Row of 8 latches | 8 | 4-8 | 4 | 10 | 3 / 7 / 13 |
| Ring of 8 latches | 10 | 4-6 | 4 | 12 | 4 / 7 / 15 |
| 6 gates, each feeds all others | 409 | 5 | 5 | 4 | 3 / 5 / 6 |

**Exact counting does not scale.** Of 40 real circuits with loops under 25,000 gates, 11 finished within 1,000,000 loops and 25 s. s27: 10 cuts, 22 loops. b02 (112 gates): 8 cuts, 21,116 loops. s1488 (765 gates): 27 cuts, over 1,000,000 loops. The engine needs the cuts, not this number.

**Deciding that it oscillates** (18 shapes, 42.5 million settled runs, 3.29 million oscillating).
- Proof: the same state comes back at the start of a sweep. The state must hold everything the next sweep depends on. Leftover gates in list order: gate outputs and input pins. Leftover gates in the order found, as in the scratch engine: that order too.
- With list order the limit is proved: every uncut gate follows from the k values the cut gates last sent, so at most 2^k different states exist after a sweep and more than 2^k + 1 sweeps cannot settle. (The number itself is not new: LECSIM caps its feedback blocks at 2^m + 1 passes for m feedback arcs, `Related_Works.md` 0.3b.) No run went over. In the order found, 212 of 7.6 million runs did.
- k + 1 is a good alarm, not a proof: 0 to 0.05% of settled runs per shape went over it.
- The start order can change the result of a race: 0.2% of runs settled in one order and oscillated in the other.

Not in the engine: start leftovers in list order, alarm after k + 1 sweeps, then compare states. Speed cost not measured. Shapes ran in the Python copy only. Files (local): `scratch/2026-12-23-complex-loops/`.

**Prior work on the loop finder (read 2026-12-23).** Fsimac (Sur-Kolay, Roncken, Stevens et al., 2000, <https://my.ece.utah.edu/~kstevens/docs/ats2000.pdf>), section 4, already finds feedback breadth-first: it cuts where a gate's level is greater than the level of a gate it feeds, accepts more cuts than the minimum, and says this typically gives the fewest iterations. It is a fault simulator tested on circuits of up to 57 gates, with no speed results. So finding loops by arrival or level is not new. Not found there: latch gates placed first with clock readers ahead, a changed-gates-only bitmap, sweep counts and speed on large circuits.

### 16.1 Dahlgren's circuits (2026-12-23)

His DAC 1996 examples: an adder whose carry-out feeds its own carry-in (Fig. 1) and a tree of three of them (Fig. 2a). All loops have an even number of inversions. 1,000 random vectors each, all inputs changing together; the first vector is the one printed in his paper.

| Method | Fig. 1: oscillates | Fig. 2a: oscillates | Settled but wrong |
|---|---:|---:|---:|
| `propagate()` | 42 | 126 | 0 |
| Today's sweep | 0 | 22 | 0 |
| **New order, bitmap alone (C++)** | **0** | **0** | **0** |

- The new sweep settled every vector in at most 2 and 3 sweeps, with the right remainder, and never reached its limit.
- Why: `propagate()` changes both carries at the same moment, so they swap for ever. The sweep evaluates one gate at a time, so the second carry already sees the first. Today's sweep fails because it hands backward changes to `propagate()`.
- The timed mode does not always rescue `propagate()`: 0 of 42 and 40 of 126 settled within 100,000 events, because the adders have equal delays.
- Limits: two small circuits, one adder design. Both stable states are correct here; in general the sweep picks one by gate order and hides that there was a race. Loops with an odd number of inversions can still oscillate.
- **Repair for `propagate()` (tested in a copy of the engine):** when it reaches its limit, give the remaining changes to the bitmap sweep, and use the timed queue only if that fails too. With the sweep's gate order: 0 of 1,000 vectors left oscillating on both circuits, all right. With `propagate()`'s own breadth-first order 21 of 1,000 were left on the tree. A ring of three inversions still ends in the timed queue, as it should.
- Files (local): `scratch/2026-12-23-dahlgren-adder/`.

## 17. Time taken by `optimize()` (2026-12-23)

First `optimize('sweep')` after loading, C++, 174 circuits, 5 fresh runs each, medians. New = latch-first arrival order (scratch C++ build); the rest of the function is the same code.

| Gates | Circuits | New / today |
|---|---:|---:|
| Under 5,000 | 88 | 1.29 to 1.39 |
| 5,000 to 20,000 | 33 | 1.25 to 1.31 |
| 20,000 to 50,000 | 18 | 1.11 to 1.13 |
| Over 50,000 | 35 | 1.09 to 1.13 |

- Slower on 171 of 174, 1.27x on average. In time: b14 2.1 -> 3.0 ms, b19 (356,399 gates) 174 -> 181 ms, vga_lcd 155 -> 158 ms; loading those files takes 11, 738 and 770 ms.
- This build finds loops from latch pairs plus extra cuts. The general shortest-loops-first counter of section 15 exists only in Python (up to 64 s) and is not timed here.
- First test of the C++ build: over 300 random toggles on 124 circuits under 30,000 gates, it differed from `propagate` on 9, always from the first toggle and gone by the 8th (looks like power-up values; not traced). Today's sweep differed on 3, all starting later in the run.

Files (local): `scratch/2026-12-23-optimize-time/`.

## 18. Next task: new `optimize()`, loop detection and bitmap sweep (set 2026-12-23)

**Changed 2026-12-26:** the time order is dropped and today's order stays (`Failed_Paths.md`). The bitmap sweep and loop detection remain.

The author's top priority. The three parts depend on each other: the bitmap alone is only right with the new order, the order needs the loop cuts, and the loop alarm needs the number of cuts.

### 18.1 What each part does

| Part | Job | State |
|---|---|---|
| **New order in `optimize()`** | Latch gates first (the ones that read a clock before the others, then by first arrival, 1 step per gate), everything else depth first after its last input, clock inputs last. Wiring only, no names. | C++ in scratch (`Arrival.h`), first test done (section 17) |
| **Loop detection** | Find and cut every loop, keep the cut count k, warn when a circuit may oscillate, prove it when it does | Cuts: C++ in scratch (latch pairs, then extra cuts for what is left). Alarm and proof: Python only (sections 15, 16) |
| **Bitmap sweep** | The only sweep. Backward changes start another sweep; `propagate()` stays for the handoff and as an engine of its own | C++ in scratch (`Bitsweep.h`), first test done (section 17) |

Nothing here is in `reactor/`. Speed and right answers were measured with orders made in Python (sections 12 to 14); the C++ build has only been checked for `optimize()` time and on 124 circuits.

### 18.2 Loop detection, step by step

1. **In `optimize()`:** cut the loops, store k and mark the cut gates. No cuts means no loops: one sweep is always enough.
2. **Optional warning:** a loop with an odd number of inversions *may* oscillate. Only-even loops never did under the sweep (0 of 138,464 random circuits; tested, not proved). Real flops also contain odd loops (54 of 57 real sequential circuits, all settled), so this is a hint, not an error.
3. **In `sweep()`:** start each sweep's leftover gates in list order. Without this the proof below does not hold.
4. **Alarm** after k + 1 sweeps. Real circuits need at most 5 (section 20), so also compare against a small fixed number; k is up to 39,685 on real circuits and would be reached far too late.
5. **Proof:** after the alarm, save the values the k cut gates last sent and compare after each later sweep. In list order these k values decide everything else, so a repeat proves it never settles. Idea, untested: keep one saved copy and renew it after 1, 2, 4, 8... sweeps, so memory stays at k values.
6. **After the proof** (only seen with odd loops; `propagate()` itself oscillates on some even ones, 16.1): hand over to `propagate()` and the timed queue as today (non-fatal, `Claims.md` Claim 3) and report the gates that are still changing.

### 18.3 Checklist

Scratch build first:
* [x] The 9 circuits whose first toggles differ from `propagate()`: power-up values only (2026-12-23). All 9 are generated counters. In 36 runs (4 seeds, 600 or 3,000 toggles) both states were stable, the first reset removed the difference, and it never came back. Files: `scratch/2026-12-23-trace9/`.
* [ ] Leftover gates in list order; measure its cost.
* [ ] Alarm and proof (18.2). Test with rings, the shapes of section 16 and chains longer than 64, which reach the present limit of 64 sweeps without oscillating.
* [ ] Right answers: Dahlgren's circuits (16.1), `safety.py` families, the 156 circuits, 36 RISC-V runs, integrity and timing suites, `verify_state.py` against Icarus and Verilator.
* [ ] Edits after `optimize()`: a new wire can close a loop that has no cut. The sweep must still stop and be right.
* [ ] Macro flops (add the macro-to-Q edge, section 3), other flop shapes. Drop the `FLAG_BOUNDARY` name cut.
* [ ] Speed in C++: sweep and `optimize()`, against `propagate()`, today's sweep and the Python-order numbers of 12.2.
* [ ] Which engine by default: small sequential circuits still lose to `propagate()` (0.96x under 2k gates).

Then:
* [ ] Move into `reactor/` (needs the author's approval), update `Claims.md` Claim 5 with the measured numbers.

**Done when** no test above gives a wrong answer that `propagate()` gets right, every oscillator is reported, no settling circuit is, and the C++ speed is close to 12.2.

### 18.4 What is known and what may be new

Known already (`Related_Works.md` 0.3 item 6, papers in `research/papers/`):
* finding loops by level or arrival (Fsimac 2000), cutting and repeating, the 2^k + 1 limit (LECSIM 1990);
* one active bit per item, walked in topological order, with several bits checked by one test to skip idle ones (GSIM 2025, for RTL);
* a fixed order with skipping of unchanged groups, and all readers of a register placed before its update (ESSENT 2020, for RTL).

ESSENT also says that tracking single signals usually costs more than it saves, and tracks groups instead. A paper has to answer that with numbers: cost per idle gate of the bitmap, and the comparison with grouped gates in section 19.

Not found so far: the latch-first order (clock readers ahead, clock inputs last) on flops built from plain gates, with backward changes starting another sweep, and measurements of which part gives speed and which gives right answers. The search was short.

After reading Dahlgren (DAC 1996): even and odd loops, and cutting loops to stop an oscillation, are known. Not in his paper: a proof by a repeated state, and an evaluation order that avoids the oscillation instead of repairing it (16.1). The second is the stronger point, but it follows from evaluating gates one after another, so LECSIM-style simulators may share it. Check that before claiming it.

## 19. Methods from the papers, tried on our circuits (2026-12-23)

One C++ program, same netlist, order, start state and inputs for every method; 156 circuits, busy and quiet (312 rows). *Push* is the scratch engine's `Bitsweep.h`, unchanged. Speed is against push, geomean.

| Method | From | All | Real | Real combinational | Real over 50k gates | Lowest |
|---|---|---:|---:|---:|---:|---:|
| **Truth-table groups, up to 6 inputs** | grouping (LECSIM, ESSENT), adapted | **1.32x** | **1.43x** | **1.83x** | **1.66x** | 0.97x |
| Truth-table groups, up to 4 inputs | same | 1.28x | 1.36x | 1.68x | 1.57x | 1.00x |
| Truth tables, no groups (control) | | 1.06x | 1.07x | 1.01x | 1.07x | 0.83x |
| Push without the unknown checks (control) | | 1.04x | 1.04x | 1.03x | 1.05x | 0.94x |
| Latch gates last | ESSENT's register order | 0.99x | 1.00x | - | 1.01x | 0.90x |
| Groups of 8 gates, all evaluated | ESSENT | 0.72x | 0.78x | 1.09x | 0.96x | 0.30x |
| Groups with one reader, up to 8 gates | LECSIM | 0.68x | 0.70x | 1.16x | 0.81x | 0.30x |
| One gate, reads its inputs (control) | | 0.67x | 0.69x | 1.03x | 0.79x | 0.32x |
| Everything, every time | full-cycle | 0.30x | 0.26x | 0.69x | 0.24x | 0.02x |

- **Their grouping does not fit as it is.** Those simulators compile a group into straight code; here every gate of a group still costs a visit.
- **What fits:** a gate whose only reader is one other gate is folded into that reader, as long as the group has at most 6 different inputs. The group becomes one gate with a 64-bit table; an event flips one bit of the table index. Same record sizes as today (24 and 16 bytes) and the same walk. About 21% of the gates disappear (geomean), and 24% of the visits.
- **The controls** show that 4-7% of the gain is from leaving out checks, the rest from grouping.
- **Right answers:** compared with push after each step, about 230,000 states in total: no difference in 310 of 312 rows. The other two are wb_dma, where the test does not model unconnected inputs, so push itself ends in a different state from the engine. Not a verdict on the method.
- One circuit (modn_7474_5000) was run with push and truth tables only; another method ran out of time on it. Methods that read inputs gave other states on 5 more generated counters.

**Not solved, needed before it can go into the engine:**
1. A folded gate has no stored value. Reading it has to compute it from the group's inputs (or the group is opened while it is watched).
2. Unknown values and unconnected inputs: the table knows only 0 and 1.
3. Editing a gate inside a group has to open the group.
4. Time and memory to build the tables in `optimize()`: not measured.
5. It replaces the counting rule (SIMA) in those gates, so it affects Claim 1.

Tables for small groups of gates are not new: a hobby visual simulator already uses them on a CPU, and GPU simulators use tables per gate (`Related_Works.md` 0.3 item 9). Files (local): `scratch/2026-12-23-group-gates/`.

## 20. Stress tests of the limits: V+1, 2V, cuts+1 (2026-12-23)

V = live gates and inputs, k = cuts. Earlier tests used random circuits; these also use circuits built to be the worst case.

| Limit | Holds always? | Evidence |
|---|---|---|
| V+1 waves, no loops | **Yes** (proof, Claim 3) | About 372,000 random circuits with this limit, 23 million steps with live edits: 0 false alarms. The +1 is needed: with V alone it fired once, because a gate that was just deleted can start the last wave |
| V+1 waves, one loop | No counterexample | Every network of 3 or 4 gates: 4.9 million runs with exactly one loop, none that settled needed more |
| 2V waves, several loops | **No, and no fixed multiple of V can** | A 37-gate circuit settles correctly after 65,538 waves (1,771 V). Smallest found: 4 gates and 1 input, 13 waves against a limit of 10. In all 4-gate networks 1,752 of about 32 million settling runs (0.006%) go over |
| k+1 sweeps | **No** | A counter with k cuts, in the engine's own order, needs exactly 2^k sweeps (k = 1 to 16; 65,536 against 17), so LECSIM's 2^k + 1 is almost tight. In all 4-gate networks (index order) 0.14% of settling runs go over |

- **Built circuits:** a shift register whose feedback visits every non-zero state once and stops at zero (2V), and a counter that stops at all ones (k+1). Both settle to a state where every gate agrees with its inputs, so an alarm there is false. Both are artificial.
- **Real circuits (78; 57 with loops):** 275 million input changes with `propagate`. Most waves: 0.38 V (c17), median 0.008 V. The new sweep needed at most 5 sweeps (mem_ctrl), 4 on two others, 3 or fewer on 54. None went over V+1, 2V or k+1. **The earlier "at most 3" came from fewer vectors.**
- **Generated (96):** none over k+1. Chains of open latches come closest (k = 128, 65 sweeps); ripple counters up to 9 when large.
- **What to do:** treat 2V and k+1 as alarms, never as proof. After the alarm, compare states: a repeat proves the circuit never settles, no repeat means keep going.
- **Edits:** restored in undo order, 7.1 million edits gave 0 wrong gates. Restored out of order (a deleted gate comes back after its old pin was rewired) gates can end up wrong. The API should refuse or document that.

Files (local): `scratch/2026-12-23-limits/`.

## 21. When gate order changes the answer: by flip-flop design (2026-12-27)

**Finding.** With flip-flops built from plain gates, the answer of an ordered sweep can depend on the order the gates are stored in. Whether it does is decided by the flip-flop design together with the order. No sweep order we tried is right for every design. `propagate()` and timed mode were right for every working design.

The effect itself is not new (`Related_Works.md` 0.8). What we did not find elsewhere is this comparison by flop design, the exact order condition, and the fixes that fail.

### 21.1 The exact condition for two 7474 flops in a row
Flop A feeds flop B, both 6-NAND 7474s with a clear pin. On a clock edge that changes the data, B wrongly takes A's new value if and only if the order has **A2 < Aq < B4 and Aq < B3**:

* A2 = A's gate that reads the clock and opens on this edge; Aq = A's output; B4 = B's gate that reads the data; B3 = B's gate that reads the clock and should close it.
* In words: the scan carries the edge through A and into B's data gate before B has seen the edge.
* First clock edge, 4,200 circuits, all 6 orders of the inputs: 708 of 708 circuits with this order were wrong, 0 of the 3,492 others.
* Real propagation cannot do this: B's own clock gate is one gate from the clock, and A's output is further away.

### 21.2 Seventeen flop designs
Shift registers, counters and counters with an AND-gated clock, 2-8 bits, known answers, data reset first, gates **and inputs** stored in random order. 17 designs, 13 of them also with a clear pin: 30 variants, 1,000 circuits per variant and circuit type. Percent wrong, range over the three circuit types:

| Flop design | `propagate` | Today's sweep | Latch cut | Latch cut, clock's own gates first |
|---|---:|---:|---:|---:|
| 7474 and 74109 without clear pin; 6-NOR 7474 | 0 | 0 | 0 | 0 |
| **7474 with clear pin** | 0 | **5-22%** | 0 | 0 |
| **74109 with clear pin** | 0 | **5-13%** | 0 | 0 |
| **7474 with clear, drawn with AND + NOT** | 0 | **4-21%** | 0 | 0 |
| This project's flops (`DFF_gate`, `DFFSR_gate`) | 0 | 0 | 0 | 0 |
| Other master-slave (9 NAND, NOR latches, JK), LSSD, dual-edge | 0 | 0 | 0 | 0 |
| **Earle latch pair; mux latch pair with cover term** | 0 | 0 | **0-30%** | 0 |
| Bare mux latch pair, hold path first (delayed clock) | 0 | 0 | 0 | **up to 47%** |
| **74112; pulsed latch (edge detector)** | 0 | **100%** | **100%** | **100%** |
| Bare mux latch pair (faulty design) | 92-94% | 0-18% | 0-44% | 0-51% |

* "Latch cut" = latch pairs first, clock readers first inside that block. The last column was run with 600 circuits per cell.
* **Why this project's flops are safe here:** their clock inverter is in no loop, so the sort places it before every latch gate. A 7474 has its clock gates inside the loops, where the sort has no fixed order for them. They still fail in self-clearing counters (10.3, 10.4) and when a gated clock domain takes data from an ungated one (21.7), which these small circuits do not contain.
* **74112 and pulsed latch** work by gate delay. A sweep has no delays, so no order can help.
* **The bare mux latch** is a faulty circuit (static hazard), not an engine fault. Timed mode gives the right answer there.
* **Clock last makes it worse** on 7474 shift registers (46% wrong). Clock first gives 0 there, but leaves about 9% on gated clocks.
* Section 10.3 shows 0 for today's sweep on 7474 shift registers. That test did not vary where the inputs are stored. **Always shuffle the inputs too.**

### 21.3 `propagate()` and timed mode
* The working flop variants: 52,200 of 52,200 right in each. 41 older circuit types (gated, divided, ripple, self-clearing): 162,594 of 162,594 in each.
* Control: with one wrong gate put in on purpose, the same check caught it in 381-382 of 400 circuits.
* Known limits: data that changes in the same step as the clock gives an order-dependent answer in `propagate()`; the AND + NOT latches and the 74112 can oscillate at power-up without a clear pin; the 74112 needs its slow gates.

### 21.4 Real circuits
Today's sweep against `propagate()`, every gate after every step, 57 clocked circuits, 5 input orders:

* ISCAS89 (15) and ITC99 (21): no difference.
* 14 OpenCores and Faraday circuits differ when each method powers up by itself. From the same start state, with the clocks moved one at a time: no difference in all 14. So it is the start state, not the order.
* ac97_ctrl differs when its two clocks change in one call, not when they change one after the other. wb_dma has 60 unconnected inputs, and there `propagate()` itself differs when the gate order changes.
* Our netlists use this project's flop, which is one of the safe ones. This does **not** show that real circuits with 7474-type flops are safe. The largest circuits got only 8 cycles, and the reference is `propagate()`, not Icarus.

### 21.5 Icarus and Verilator
Same gate-level flops, Icarus 13.0 and Verilator 5.054. Four fixed circuits per design, each written in 40 different line orders. Wrong runs of 160:

| Flop | Icarus | Verilator | Verilator, `-O0` |
|---|---:|---:|---:|
| 7474 with clear | 0 | 38 | 0 |
| 6-NOR 7474 with clear | 0 | 29 | 68 |
| 74109 with clear | 0 | 25 | 0 |
| This project's flop | 0 | 0 | 0 |

* So the order of the lines in the file changes the result in Verilator as well.
* Writing the same flops as `always @(posedge clk)`: 99 of 540 wrong becomes 0 of 540. Putting each flop's gates in a module does not fix it.
* **Be fair to Verilator:** its manual says it does not support building flops or latches out of gate primitives, and it warned about the loops (`UNOPTFLAT`). Report this as a known limit of ordered evaluation, not as a bug found.

### 21.6 What to do with it
* Correct answers on any flop design: use `propagate()` or timed mode.
* Sweep with today's order is **not** safe on this project's flops either: it fails on gated clocks (21.7). The latch cut fixes those, but breaks other latch designs (21.2). None of the sorts we tried is safe for every design. Fixes that failed are in `Failed_Paths.md`, "Orders that should make the sweep always right".
* **Limits of the study:** small circuits (2-8 bits), one engine, percentages depend on the random orders used, inputs changed one at a time.

### 21.7 Realistic designs with this project's flops (2026-12-27)
19 designs with random sizes, 27 to 2,695 gates: UART, SPI, FIFOs, multiplier, CRC, CPU, a small SoC, MAC, FIR, clock gating, dividers, counters. Flops as loose gates or as the ICs in `demos/ICs/`. Every register compared with a separate integer model after every clock edge.

17 designs are sound: Icarus agrees with the model in every run, with zero delay and with one unit per gate. Wrong runs on those 17:

| Method | Loose gates (7,057) | ICs (7,060) |
|---|---:|---:|
| `propagate()`, optimized or not | 0 | 0 |
| Today's sweep, optimized | **518** | **35** |
| Sweep, not optimized | 690 | 0 |
| Timed mode | 765 | 0 |

* **Sweep** fails in 4 designs: register file with gated clocks, the SoC (gated clocks), AND-gated clock, and a counter whose clear is held by a latch (the only one that also fails with ICs). In the gated ones, an ungated flop's new Q reaches a gated flop before the gated clock does (inferred from which registers fail, not traced).
* **Latch cut: 0 wrong of 5,686** on the same 17 designs (scratch engine; today's sweep 235, clock stored last 277).
* **Timed mode** fails only on the three gated designs, as loose gates. These are hold violations in the circuit: the gated clock arrives late. With 4 buffers in the data path it is 0 of 2,218. The buffers do not help the sweep (448).
* **Two self-clearing clock designs are not sound:** the clear is decoded while the bits are still changing. Icarus is wrong on them as well (zero delay 117 of 193 and 147 of 194), and so is `propagate()` (about half and two thirds). Earlier self-clearing counters passed because they were built differently.
* Speed against `propagate()`: sweep 0.72x (loose gates) and 0.74x (ICs), timed 0.30x, 19 small designs.
* Control: a wrong gate put in on purpose was caught in 89% of runs. The rest was not examined (some changes do not alter any register).
* Limits: at most 2,700 gates, inputs change only while the clock is low.

Files (local): `scratch/2026-12-27-realistic/`, `scratch/2026-12-27-latch-place/`, `-flop-styles/`, `-propagate-timed/`, `-repo-circuits/`.
