# Audits

Every audit of this project goes here, newest first. Each one has its own date and its own section numbers, so name the date when you refer to one: "`Audit.md`, 2027-01-02, section 2". An old audit is not rewritten when something changes later: the next audit says what changed.

| Date | What was checked | Result |
|---|---|---|
| [2027-01-02](#2027-01-02-the-whole-research) | The whole research: claims, numbers, sources and the engine | The engine is right outside race conditions and a few listed cases. The ensemble is the contribution. Several claims narrowed, one withdrawn |

Earlier checks of the claims (2026-10-20 and 2026-10-22) are in `Claims.md`.

---

## 2027-01-02: the whole research

**State:** finished on 2027-01-02. The other files follow it; what was not done is in section 9.

Every claim was compared with the stored data, today's code and the sources, and the engine was tested again. What was wrong is corrected in the other files. This file gives the verdicts: what is ours, what is known, what improved, and what the failures are worth.

**Short answer.** The project is an ensemble, and the ensemble is the contribution: known ideas, some with small changes, made to work together in one editable engine and measured on 88 real circuits and on artificial ones built to break it. The measurements are sound. With flops built from gates, no wrong answer was found outside race conditions. This combination was not found elsewhere.

"Not found" means not in the sources listed in `Related_Works.md` and not in short searches. It is not proof that nobody did it.

### 1. Is the engine right?

| Check (2027-01-02) | Result |
|---|---|
| Regular checks | all pass: 29,063 integrity tests; 22 timing topologies; 41 timing cases plus 7 documented limits; RISC-V 6 of 6; tv80 0 wrong of 1,278,872 bits |
| Every flop against Icarus, `propagate()` and sweep | 0 wrong on 24 circuits (5 ITC99, 19 OpenCores) |
| Outputs against Icarus and Verilator | 37 of 37 circuits (ISCAS85, ISCAS89, EPFL) |
| A separate small copy of the `propagate()` rule against the engine | 271,209 circuits, 2.92M steps, 0 differences |
| Loop-free random circuits, V+1 limit | 660,009 circuits, 0 wrong, never more than depth + 1 waves |
| V+1 on real loop-free circuits | 0 false alarms on 19 circuits |
| SIMA, every fan-in up to 255 | 483,232 checks, 0 wrong |
| 69 course circuits (half adder to a 4-bit CPU), answers from arithmetic, 17,619 steps | `propagate()` 69 of 69, also in 30 gate orders each; timed mode 69; Icarus 69; Verilator 57 (the 12 self-clearing ripple counters) |

**Where it is not right**
* `propagate()`: a clock gated by a flop's Q while D comes from the same Q; long gated clock paths with short data paths (9 of 32 wrong with macro flops); the flop **macro** on about 1% of random circuits whose clocks are made by flops, and only when gate delays differ by at most 2x (details below).
* `sweep()`: self-clearing counters, latch-gated 7474 flops, gated clocks.
* With a normal clock from an input, none of these happen.

**The "114 failures" checked again** (2027-01-02, asked by the author; `scratch/2027-01-02-audit/recheck114/`). They are tight-timing circuits, and they come from the flop macro, not from `propagate()`. On the 114 circuits `propagate()` is wrong on 0 when the flops are built from NAND gates, and with the macro on 0 before a race when gate delays vary 1-3x. Every simulator then ran on 2,030 random circuits of the same kind, same inputs, judged by 200 chips with NAND flops:

| Circuits wrong of 2,030 | Delays 1-2x | Delays 1-3x |
|---|---:|---:|
| `propagate()`, NAND flops | 0 | 0 |
| `propagate()`, flop macro | 21 (1.0%) | 0 |
| Timed mode, NAND flops | 7 | 1 |
| Timed mode, flop macro | **268 (13%)** | 190 |
| Icarus, flops and gates with a delay (best of three settings) | 176 (8.7%) | 80 |
| Icarus, no delays | 718 (35%) | 514 |
| Verilator | 1,010 (50%) | 832 |

With a normal clock (210 circuits) nobody is wrong. Icarus with NAND flops and unit delay is never wrong before a race, but does not settle on 373 circuits; `propagate()` settles on all. **A second flop design as judge:** on 1,006 of these circuits, chips with master-slave flops give the same picture: `propagate()` is wrong on 0 with either gate-built design, also when its flops and the chips' flops differ; Icarus with delays 97, Verilator 522 (delays 1-2x). **Limits:** artificial circuits; Verilog leaves the order of simultaneous events open, so these are not bugs of Icarus or Verilator. **The flop macro is an unfinished prototype** (the author, 2027-01-02): its rows do not count for or against `propagate()`. Still to do there: it is too fast in timed mode (an extra delay of 80 ps took 163 wrong circuits to 15 in a scratch test; `reactor/` unchanged).

**Race warning** (the author's idea, tested in scratch only). When a race has no right answer, `propagate()` settles on one result and says nothing. Running waves beside it gives a warning: on the 2,030 circuits waves failed to settle in 2,297 of 4,473 tests with a race (51%) and in 0 of 11,767 without one. Adding "timed mode differs" gives 61% with 21 false warnings. Where waves settle they always equal `propagate()`. First search (2027-01-02, from search summaries, papers not read yet): finding races by simulation is old (Eichelberger 1965; Seger and Brzozowski 1988, whose method and the unit-delay method are not guaranteed to halt). Running the same model in several event orders is proposed for Icarus (issue 1882). Comparing three modes of one engine was not found. Read Seger and Brzozowski 1988 before any claim.

**The races the warning misses are metastable-prone** (the author's idea, tested 2027-01-02, `scratch/2027-01-02-course-circuits/`). Looked for: a latch tie, both gates of a latch about to switch and one stops the other. In 600 missed races 44% of the chips have one, in 600 caught races 88%, in the 1,200 steps just before them 0%. Among the chips with the rarer ending in a missed race it is 99%. The difference is balance: a missed race is lopsided (middle 5 of 200 chips end differently), a caught one is near a coin flip (95 of 200). Two course circuits are of the missed kind: mod 6 and mod 12 from master-slave JK flops (about 1.7% of chips end wrong). Silence alone means little: about 84% of the silent tests have no race. The chips are gate delays, not voltages, so they show the tie, not a latch that hangs. Not tried yet: warning on the tie itself.

### 2. The ensemble

**How the parts share one state: every wire remembers what its source last announced.** (The removal test shows this is a gain in speed; it did not change right answers.) A gate's count holds what its inputs have told it so far, not what they are now. Example: A feeds D, B feeds C, C feeds D. A and B change in one wave. C already holds its new output, but D still counts the old one until C's turn in the next wave. So the short path arrives before the long one.

| Parts together | What they give that one alone does not | Evidence (removal test, 2027-01-02) |
|---|---|---|
| V+1 + timed mode | No false alarm without loops, and no lost answer if a limit is too low | Fixed limit of 100: false alarms on 8 of 11 loop-free circuits. Stopping there leaves wrong values nearly every time, going on in timed mode never. Limit 1,000: the same on 9 of 300 inputs of `sqrt` |
| Early decision + cancelling | Settling | Without them 373 of 2,030 hard circuits do not settle; with them all do. No wrong answers either way |
| Flat gates + gate order | Gates can be sorted in memory | 1.28x together (objects with SIMA against the full engine), 1.08x for flat gates alone. Sorting objects was not tried |
| `propagate()` + waves + timed mode | They show when not to trust an answer | When the three differ: a real race in 2,731 of 2,731 tests (delays 1-3x). When they agree: a race in 26%, so agreement is not proof |

**What each part costs when taken out** (`propagate()`, 12 real circuits, 9 repeats, geometric mean of cycles):

| Taken out | Slower by |
|---|---:|
| SIMA (type switch instead) | 1.39x |
| Gate order and packed lists | 1.19x |
| Flat gates, among unsorted versions | 1.08x (up to 1.23x on large circuits) |
| Flat gates, order and SIMA, virtual functions instead (the object engine) | 2.07x |
| Early decision and cancelling (strict waves; older test) | 1.25x |
| Wire memory (sources read again; older test) | about 1.2x |

**What the test did not confirm:**
* Flat gates and SIMA do not strengthen each other: together 1.40x, multiplied 1.44x. Most of the 2.07x over objects comes from replacing virtual functions with the one rule (1.62x inside the object engine).
* Taking out the wire memory changed no right answer on the 2,030 circuits, only results of races. It is a gain in speed.
* Stopping at the limit did no harm to the rest of b15 when a ring ran beside it.

**Gate order:** another order changed 1,306 of 16,240 tests, all of them with a race. Where one right answer exists the order did not matter.

`propagate()` was designed for speed: settle fast, answer, and use the slower mode only when needed. Its accuracy was measured afterwards, so the rule was not fitted to the test.

**Still to do for the paper:** look for earlier work on the race warning; larger designs with flop-made clocks. Course circuits are done: 24 of the 69 have flop-made or gated clocks or clears, and ripple counters are real designs for the intended users (students). Icarus is right on all of them too; what sets `propagate()` apart there is the time to a verdict.

**The use the ensemble fits best: a web simulator and a web judge** (the author's goal). A judge gets circuits nobody chose, a new one each time. So it needs no compile, no endless run, no false alarm and right answers on ripple counters, all at once. Measured on the 69 course circuits, one core each, from circuit to every answer (`scratch/2027-01-02-course-circuits/verdict.py`):

| | Middle time | All 69 | Wrong circuits |
|---|---:|---:|---:|
| `propagate()`, flops from NANDs | 0.24 ms | 0.02 s | 0 |
| Icarus | 5 ms | 0.36 s | 0 |
| Verilator | 5,000 ms | 346 s | 12 |

In the time Verilator needs to build, `propagate()` has done at least 2.5 million steps. Limits: small circuits, 4 to 443 steps each; the Icarus time is mostly two program starts; most of Verilator's time is its own library, which a prepared copy would save, leaving roughly a second by an older estimate. For very long runs of one circuit Verilator still wins.

### 2b. Sources of the parts (for the related-work section)

"Gain" is what was measured against the older way.

| Part | Closest source | Same | Ours | Gain | Rating |
|---|---|---|---|---|---|
| Count inputs, push `now - before` | Schuler 1972, Maurer 1994 | The count, and one remembered step per wire | Written as a subtraction on data, not as a branch or a code address | part of SIMA | Re-implementation in another form |
| **SIMA**: one count with seed, mask, invert | Maurer 1994, DATE 2000 and online chapter 8; Teiche 2019 | Counting, parity of a count, masking a count, separate inversion | All of them in one expression that gives the output value of eight gate types | 1.3-1.8x over a type switch in `propagate()`, 1.1-1.6x in the sweep | **Small, real improvement** |
| Decide on arrival, send later | Ulrich 1969; Abramovici Alg. 3.4; Schilp and Maurer 1996 | Everything | Nothing | none | Known |
| **Cancel a change that is due now while its gate still waits** | the same three, and Bryant 1981 | They cancel changes due at the same time | One mark per gate, so never more than one change waiting | section 3 | **Small, real improvement, with a price** |
| **V+1 limit** | Bryant 1981: limit "set according to the network size" | A limit from the circuit size | Exact value with a proof (pigeonhole, as in Bellman-Ford), on a live count while editing | No false alarm possible without loops; fixed limits can fail on large circuits | **Small improvement** |
| 2V limit | Maurer's course text: 10 times the gates | A guess | A guess | none | Known; only a default |
| **Go on in timed mode after the limit** | COSMOS (sets X); Digital (random order) | Not stopping | Goes on with gate delays and keeps 0 and 1 | The rest of the circuit keeps working | **Small improvement** |
| A rise 10% longer than a fall | Abramovici pp. 52-53: unequal delays change pulse width | The mechanism | Used to end a tie | Circuits that should settle but did not: 33 of 183 before, 0 now | A good fix, not an invention |
| `sweep()` with back edges | LECSIM 1990 | Sorted pass, test for a backward change | Hands the change to waves instead of a new pass; no loop search | Fewer gate runs on deep arithmetic (200x on hyp) | Variation; wrong on some circuits |
| **Flat records instead of objects** | Known technique (Chilimbi 1999, Driesen 1996) | The technique | Measured step by step in a gate simulator | 2.08x fewer cycles (middle of 88 circuits) | **Strong measurement, known idea** |
| Flop macros | Every HDL simulator | The idea | Editable, readable in the same engine | 1.4-1.6x by suite | Known |
| Load without compiling | Maurer 1996, LECSIM | The argument | Measured on 88 circuits | Faster than an Icarus compile on 88 of 88 | Known idea, useful measurement |
| Speed against Verilator | | | | Verilator is faster on 88 of 88 | No claim |
| Speed against Icarus | | | | 1.95x to 58x, 88 of 88 | True; Icarus does more per event |

**Where the object engine comes from** (confirmed by the author, 2027-01-02): `reactor_oop` is the project's own earlier engine, from just before gates moved into one flat list (closest version in git: 10-13 March 2026). It was brought back in September 2026 for the comparison and given proper subclasses with a virtual `compute()`. It does the same work as the flat engine (b18: 809M against 808M evaluations). One known unfairness: it never packs its wire lists, worth about 1.06x.

**Speed spot check** (one core, 5,000 vectors, 256-bit builds; stored values at 10,000 vectors in brackets), against Icarus:

| Circuit | `propagate()` | Sweep | Object engine | Verilator |
|---|---:|---:|---:|---:|
| b14 | 13.3x (12.5) | 11.3x (10.8) | 5.2x (4.9) | 180x (168) |
| b15 | 13.2x (11.2) | 9.4x (8.2) | 5.6x (4.7) | 81x (70) |
| aes_core | 11.7x (11.0) | 10.3x (9.8) | 4.3x (4.1) | 375x (358) |

The other speed numbers were compared with the stored tables and not measured again.

### 3. `propagate()` against the older rules, on the same circuits

The older rules were written from their sources. Each ran the same circuits as ours.

**Loop-free circuits:** every rule is right, in every order. There `propagate()` can only win on work.

**Work on ISCAS-85** (3,000 vectors, updates of gate inputs, `propagate()` against strict unit delay): 0.45x on c6288, 0.80-0.87x on seven circuits, 0.97x on c880, and 1.13x (worse) on c499. Bryant's rule needs fewer updates but more gate turns: about the same work in total. Maurer's sorted rule of 1994 needs far less (c6288: 1,989 updates against 25,329), but it only handles loop-free circuits in order.

**Circuits with loops, 1.73 million random ones, 9.2 million steps with one right answer:**

| Rule | Wrong answers | Steps that never settle in some order |
|---|---:|---:|
| Strict unit delay (Alg. 3.2, Alg. 3.4, Schilp and Maurer 1996: all the same) | 0 | 412 |
| Bryant 1981 | 0 | 38 |
| `propagate()` | 0 | 26 |

**Self-clearing ripple counters** (the case where deciding early matters), 26 counters in four wirings:

| Wiring | Bryant 1981, wrong runs of 520 | Icarus, of 260 | Our engine, of 260 | Simulated chips wrong, gate delays 1-3x |
|---|---:|---:|---:|---:|
| Three of the four wirings | 0 | 0 | 0 | 0%, 0%, 30% |
| D and next clock both through a NOT of Q | **173** | **81** | **0** | 30% |

**How to read this**
* The gain over strict unit delay is settling: 26 against 412. The gain over Bryant is small in random circuits.
* The gain in right answers is real but narrow: one wiring, and real chips of that wiring are fragile too.
* Verilog leaves the order of simultaneous events open, so the Icarus result is not a bug.
* The price: with loops, the result can depend on the order of gates in the line. Abramovici (p. 68) calls that "unacceptable". A paper must say so itself and show how rarely it happens.
* An earlier note of ours said Bryant's rule gave 41 wrong answers in random circuits. **That was wrong and is withdrawn:** with more simulated chips, all 23 cases that are still stored turned out to be races.

### 4. Gaps the project fills

Strongest first.

1. **An editable, readable gate simulator measured against Icarus and Verilator on 88 standard circuits, with every flop checked.** Fast simulators compile; editable ones are not measured.
2. **What each part of the speed is worth**, one change at a time: flat records 1.26x, one rule 1.34x, order 1.06x, packed lists 1.06x, together 1.90x.
3. **The old event rules side by side on the same circuits.** The textbook names the choices. We found no measurement of how often they differ, and the result that three of them are the same is useful by itself.
4. **When flops made of gates break an ordered sweep:** 17 flop designs plus 24 more latch types, with the exact condition for the 7474 pair.
5. **Usual limits do not prove oscillation:** a 37-gate circuit settles after 65,538 waves. The theory is old (Eichelberger 1965); the built example for simulator limits was not found.
6. **Simulated chips with random delays as the judge**, to separate "race, no right answer" from "simulator is wrong". Searched only briefly: search again before claiming it.

### 5. What the failures are worth

| Failure | Worth publishing? | Lesson |
|---|---|---|
| No stored gate order makes one pass right for every gate-built flop | **Yes, the best one** | The error depends on the flop design, which the user cannot see |
| Sorted passes fail when a flop clocks a flop (24 of 3,817) | **Yes** | No delay means no hold time. Lee's HOPE2 (1993) names the weakness; we have the count |
| Wave and sweep limits as proof of oscillation | **Yes** | One counterexample is enough |
| Handling backward changes at once, or sweeping again | **Yes** | Finish the pass first: 458 wrong circuits against 1,175 |
| Loop groups (SCC) and arrival-time order | Yes, short | No speed by themselves; the gain came from where the clock is stored |
| Two-phase `propagate()` (0.80x) | Yes, in the `propagate()` paper | Shows what order independence costs |
| The first judge was too kind | Yes, as a method lesson | Ideal flops in the chips hid errors of waves and of a macro change (114 -> 260) |
| Bitmap sweep, gate groups, prefetch | No | They worked; something better came, or they were not worth it |
| Gate orders of October, 16 and 19 December | No | The raw data is gone |

### 6. Rating

| | Out of 5 |
|---|---:|
| **The ensemble** | 4 (was 3; raised for the links in section 2 that the removal test confirmed) |
| Measurement and checking | 4 |
| Value of the failures | 3-4 |
| Ready as a paper | 3: the results are there; the writing, one more search and real circuits of the hard kind are missing |

The parts are not rated one by one: the paper claims the ensemble, not the parts.

These are judgements, not measurements.

**Safe sentence for a paper:** "We combine known ideas, input counting, decision on arrival, a limit from the network size and gate-level timing, in one editable engine, and measure what each is worth on 88 standard circuits."

**Do not write:** first, novel algorithm, faster than Verilator, always right, accurate to silicon.

### 7. Waves and sweep with many tests at once

For later, by the author's decision; only separate test programs exist. How they work and who did it before: `Related_Works.md` 0.9. Results: `Design_Notes.md` 6.3 to 6.4b.

**Promising, as a second study.** 46 circuits, 64 to 32,768 tests per gate, 0 wrong answers:
* 512 tests at once give 7.1x the output of 64, 4,096 give 18.7x. After that the gain stops (8,192: 20.1x, 32,768: 17.7x).
* A gate run stays useful: with 512 tests a quarter of them needed it (ISCAS-89), against 31% with 64. This is the measured answer to the objection that wide words waste their work.
* The limit is the cache, and a simple rule predicts the best size (0.993 of the best speed on 8 circuits, 7 of them new).

**What it is not:** many tests in one word is old. It gives more tests per second, not a faster single test. Verilator written by hand with 512-bit wires is still about 3x faster than our sweep, but needs a build per circuit. On loop-free circuits waves lose clearly to a sweep. Missing: circuits with real workloads, other computers, all tests compared in the macro runs, and a comparison with another simulator of this kind.

### 8. Main corrections made

* Novelty of SIMA and of the limit narrowed; Bryant, Ulrich, Abramovici, and Maurer's DATE 2000 paper and chapter 8 credited.
* "Waves give 0 real errors" holds only for chips with ideal flops.
* The stored Verilator times are fine. The to-do that called them too slow had mixed up two kinds of report.
* IPC of about 4.7 needs the sorted layout; without it the flat engine falls to 1.20.
* Load table (78x instead of 90x on b19), memory (middle 4.7x, up to 195x Verilator's; above Icarus on 52 of 88), macro gain (1.37x on ITC99), test counts.
* "`propagate()` is always right" now names its limits everywhere.

### 9. Not done, and open questions

**Last check (2027-01-02, end of the audit):** the regular checks pass again (5 of 5, the numbers of section 1). Links and section numbers between the research files are right. Added last: the failed paths from before October 2026, the steps of the project (`data/evolution.csv`), the prior art of the latch search (`Related_Works.md` 0.11) and of the split (0.12), and the findings of 29 to 31 December that were only in `scratch/`.

**Not repeated:** flop states of b18, b19, b21, des_perf, vga_lcd and DMA; outputs of EPFL large and hyp; the ablation tables; timed-mode numbers in `Sweep_Methods.md` 21-23 (older than the 10% rule).

**Could not be read:** originals of PARIS, Schuler 1972, Maurer's Shadow paper, EPICS in full, and the Verilog standard. Abramovici and Bryant were read from scans: check every quote against the page before printing it.

**Weak points to admit:** two x86 computers; mostly one flop design in the real circuits; `propagate()` is often the reference; random circuits show that an error exists, not how common it is.

**To test:** is `propagate()` always one of the orders that zero-delay Verilog allows? If so, that answers the objection to order dependence.

**Settled with the author (2027-01-02)**
1. No flop flag in an IC's JSON file: dropped, a bad design.
2. `scratch/` and `research/prototypes-512/` are not backed up. They are on one disk only, so numbers that rest on them cannot be checked again if it fails.
3. The raw results of `2027-01-01-macro-order` were lost in a crash. Run its main table again before a paper uses it (second study).
4. The three ISCAS-89 circuits that differed from Icarus in timed mode: explained, no error (`Timing_Report.md`). Unknown values in Icarus, because these circuits have no reset.

Scripts and logs (local): `scratch/2027-01-02-audit/`.
