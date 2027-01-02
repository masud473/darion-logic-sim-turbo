# Related work and prior art

What other people have done, what that means for our claims, and the bibliography. The papers are in `research/papers/`; its `README.md` lists what is there, what was read, and what still has to be found.

* Sections 1 to 4 (older text that section 0 had corrected) were removed on 2026-12-23. The other section numbers were kept.
* Entries in section 5 were checked against Crossref. That confirms the metadata, not that the paper was read; read status is in 0.3b and the papers README.

## 0. Prior art, checked

### 0.1 References

* Verilator has no peer-reviewed paper of its own: cite the software and its version.
* The two Agrawal/Dally entries (1989, 1990) are unread. Do not cite them.
* Abramovici, Breuer and Friedman (1990): chapter 3 read in large part on 2027-01-02 (scan, text by OCR: check quotes against the page). It counts inputs for AND, OR, NAND, NOR (pp. 59-60) and asks for the same with XOR as exercise 3.13 (p. 88). It does not call XOR incompatible with counting.
* **Second check, 2027-01-02.** The sources on disk were compared with this file again. What changed is corrected in place below; the short verdict per part is in `Audit.md`.

### 0.2 Claims about other tools

| Claim in this file | Verdict | Source |
|---|---|---|
| Verilator `--converge-limit` defaults to 100 | **Version dependent.** 100 in the 4.x manuals and in the 5.020 source; the current online guide says 10000. **The installed Verilator 5.052 (used for every measurement here) generates `convergeLimit: 10000`** (checked 2026-10-22 in the C++ it emits for a one-gate module). Cite 10,000 with the version: the change came in 5.048 (2026-04-26). Installed now: 5.054. | Verilator `docs/guide` at tags v4.106, v4.228; `V3Options.h` at v5.020; current guide. State the version. |
| Logisim oscillation limit defaults to 1,000 | **Confirmed.** "The default of 1,000 ... number of clicks of the internal hidden clock (a simple gate takes just one click)"; the manual also says it may report false oscillation on very large circuits. | Logisim 2.7 docs, Simulation tab and "Oscillation errors". |
| Digital oscillation handling | **Verified in source.** Default limit 1,000 micro-steps (`oscillationDetectionCounter = 1000`), then 100 more steps collecting the oscillating nodes, then an error ("seems to oscillate"). An optional `setRecoverFromOscillation` mode introduces random-order noise ("use with extreme care ... covers bugs ... very slow"). | `Model.java`, Digital 0.31 and current master. |
| Digital's evaluation model | **Documented by its author:** without noise, "the steps of the model are calculated in a synchronized way ... you can observe oscillations in the model, which makes it impossible to start the model. So a RS-FF typically does not start because of oscillations." With noise, nodes are updated in random order. | Class comment of `Model.java`. This also explains why gate-level latch designs such as the tv80 export fail to start in Digital: observed directly, the limiter raises "Logic seems to oscillate" at the first vector and `errorOccurred` closes the model without throwing to the caller. |
| VCS and Xcelium defaults | Not verified; do not state numbers. | - |
| ModelSim `IterationLimit` | Previously "verified from forum quotes", not from the manual; cite the manual of the version used. | - |

### 0.3 New prior art found (important for the novelty claims)

1. **Maurer, US Patent 5,856,933 (priority 3 June 1994, filed 1997, granted 5 Jan 1999) and US 6,131,081 (divisional, filed 1998, granted 10 Oct 2000), "System and method for digital simulation of an electrical circuit", University of South Florida; both lapsed for unpaid maintenance fees (5,856,933 in 2011, 6,131,081 in 2008).** Both were read in full on 2026-10-21 (Google Patents text); the detailed comparison is in 0.5. They describe, for the same eight gate types (AND, NAND, OR, NOR, XOR, XNOR, NOT, BUFFER): a per-gate **count of inputs at the dominant value**, incremented or decremented on each input change; AND/NAND, OR/NOR, XOR/XNOR and NOT/BUFFER processed identically with **output inversion ignored during counting and applied later**; and **XOR, XNOR, NOT and BUFFER handled by input change events alone** ("any change in an input ... implies a change in the output"). This is the same family as SIMA. So classical literature could handle XOR/XNOR by counting.
2. **P. M. Maurer, "Event driven simulation without loops or conditionals", ICCAD 2000, pp. 23-26 (DOI 10.1109/ICCAD.2000.896445). Read in full on 2026-10-21** (four pages, the ICCAD version). Summary in 0.5. In short, all state is held as code addresses (EVCF, "Event-Driven Conditional-Free"), explicitly borrowed from virtual-function tables in place of type codes. Conditional-free event-driven evaluation is therefore prior art; Darion reaches it arithmetically instead of through indirect jumps.
2b. **Maurer's earlier papers behind the patents** (found through the 2000 paper's references; metadata checked against Crossref; the 1994 and 1996 papers were read in full, Shadow 1993 was not): "The Inversion Algorithm for Digital Simulation", ICCAD 1994, pp. 258-261, DOI 10.1109/ICCAD.1994.629776 (the paper version of the patents; the 2000 paper lists pp. 259-61); "The Shadow Algorithm: a scheduling technique for both compiled and interpreted simulation", IEEE TCAD 12(9):1411-1413, 1993, DOI 10.1109/43.240088 (the 2000 paper misprints it as V11 No 12); W. J. Schilp and P. M. Maurer, "Unit delay simulation with the inversion algorithm", ICCAD 1996, pp. 412-417, DOI 10.1109/ICCAD.1996.569831. **The 1996 paper is the closest source for `propagate()`** (waves, decision on arrival, cancelling inside one time slot; see 0.10). **Cite the 1994 Inversion paper as the primary source for counting with deferred inversion**, with the patents as supporting references.
2c. **A. S. Teiche (Apple Inc.), US Patent 10,331,830 B1, "Heterogeneous logic gate simulation using SIMD instructions", filed 13 June 2016, granted 25 June 2019. Read 2026-10-21 (abstract, summary and the shuffle and popcount embodiments).** In a compiled (oblivious) simulator, up to 16 gates of *different* types are evaluated by one SIMD instruction:
   - Sum the gate's inputs (1 = true), add a per-type "operator value", then use the result as an index into a lookup table (`VPSHUFB`) or as the operand of a population count.
   - The tables cover NOR/NOT, AND, OR/BUF, NAND, XNOR and XOR for 2-input gates, with 4-state variants.

   **This is prior art for branch-free, count-based evaluation of mixed gate types, and must be cited.** It differs from SIMA in the following ways:
   - Its count is recomputed from all inputs at every evaluation, where SIMA's is a seed-relative count updated incrementally in O(1) per input change through the per-edge cached contribution.
   - It selects the type through a table offset or, in its bit-count form, by adding a type number and counting bits without any table. SIMA uses the seed, a mask (0xFF existence, 0x01 parity) and an invert bit.
   - It is compiled and SIMD-batched, where SIMA works inside an event-driven, scalar propagation loop.
   - Its examples use 2-input gates, where SIMA supports any fan-in up to 255.
   - Gate values live in registers within a compiled block, where SIMA keeps every output in the gate record, readable through the API.

   Found by a targeted search on 2026-10-21; no source combining an incremental seed-relative count with a single mask/invert rule in an event-driven simulator was found.
3. **Driesen and Hölzle, "The direct cost of virtual function calls in C++", OOPSLA 1996, pp. 306-323 (DOI 10.1145/236337.236369), and "Accurate indirect branch prediction", ISCA 1998 (SIGARCH CAN 26(3):167-178, DOI 10.1145/279361.279380).** The cost of virtual dispatch and its dependence on indirect-branch prediction are established results. The OOP-versus-flat attribution in Claim 13 is a measurement in a new domain, not a new phenomenon.
4. **Maurer, "Is compiled simulation really faster than interpreted simulation?", ICVD 1996, pp. 303-306 (DOI 10.1109/ICVD.1996.489615). Read in full on 2026-10-22** (the author's copy is a 13-page manuscript whose reference [1] is still "submitted for publication", so check the printed ICVD text before quoting page-specific wording). What it shows:
   - The Inversion Algorithm runs compiled or interpreted with "virtually the same run-time code"; on ISCAS85 (5,000 random vectors, SUN IPC) the interpreted form is at most about 60% slower on the smallest circuit and under 5% on the largest.
   - Time to the first simulated vector: compiled 12.1-193.8 s, interpreted 0.6-14.4 s (more than 10x), extrapolated to 3 h 48 min versus 17 min for a quarter-million-gate circuit. "First simulation results can be obtained much faster using the interpreted form."
   - The fixed interpreted engine is proposed as "an ideal vehicle" for incremental compilation, because "precompiled portions of the circuit will consist only of data structures which can be loaded or replaced as needed".
   - The LCC versus event-driven break-even activity is quoted as 1-3%.
   - **What it does not say:** nothing about instruction caches or code footprint.
   - **What it does anticipate:** the turnaround argument of Claim 8. A fixed, prebuilt engine that loads the circuit as data, gives first results far sooner than a compiled flow, and runs within a small factor of it is Maurer's 1996 argument. Cite it (with LECSIM's own statement that parse and compile time is one of its two major problems) as the origin of that trade-off; Darion's contribution is the measurement at 10^5-gate scale against a current compiled simulator, not the observation.
5. **Related interactive / programmatic tools not yet cited:** PyRTL (Clow et al., "A Pythonic approach for rapid hardware prototyping and instrumentation", FPL 2017, DOI 10.23919/FPL.2017.8056860; Python-embedded, instrumentation framework, simplicity over performance), cocotb (drives an external HDL simulator from Python through VPI/VHPI/FLI), DigitalJS (Materzok, "DigitalJS: a Visual Verilog Simulator for Teaching", 8th Computer Science Education Research Conference, 2019, pp. 110-115, DOI 10.1145/3375258.3375272), and Digital's own `Model` API (internal, not a supported public API).

6. **Loop finding, loop cutting and oscillation (added 2026-12-23, for the next task, `Sweep_Methods.md` section 18).**
   - **Sur-Kolay, Roncken, Stevens, Chaudhuri and Roy, "Fsimac: a fault simulator for asynchronous sequential circuits", Asian Test Symposium 2000, pp. 114-119 (DOI 10.1109/ATS.2000.893612). Section 4 read** (author's copy: <https://my.ece.utah.edu/~kstevens/docs/ats2000.pdf>). Finds feedback breadth-first and cuts where a gate's level is greater than that of a gate it feeds. Accepts more cuts than the minimum because this "results in a lower (typically minimal) number of iteration cycles per frame". Largest circuit 57 gates, no speed figures. **Finding loops by level or arrival time is therefore prior art and must be cited.**
   - **LECSIM** (0.3b, A+++; the DAC 1990 text was read in full on 2026-12-23) finds loops by depth-first search, may break the long feedback paths first and keep the short flop loops as blocks, and reports that "many circuits need only one iteration". It caps a feedback block at 2^m + 1 passes for m feedback arcs. The limit in `Sweep_Methods.md` section 16 is the same number and is not new.
   - **Guo et al., "General-Purpose Gate-Level Simulation with Partition-Agnostic Parallelism", DAC 2023 (DOI 10.1109/DAC56929.2023.10247907). Loop and levelization parts read.** Levelizes circuits with feedback by removing the edges inside sequential cells and iterating until convergence; up to 11x on CPUs and 30x on GPUs over Synopsys VCS. It needs latches and flops as library cells; Darion's case is latches and flops built from plain gates.
   - **Peter Dahlgren, "Oscillation control in logic simulation using dynamic dominance graphs", DAC 1996, pp. 155-160 (DOI 10.1145/240518.240547). Read in full on 2026-12-23.**
     - *Detects* oscillation by counting events against a fixed limit. No proof by a repeated state.
     - *Finds* the loops only after that, in the part of the circuit that is still switching, by a depth-first search. Loops that depend on each other are merged, and the rest are put in order (which loop controls which).
     - *Fixes* it: cuts the loops, forces each cut gate to its last definite value and simulates again. 5% and 11% more events on two circuits.
     - **Even and odd loops are his point already:** an even number of inversions behaves like memory with two stable states; an odd number may oscillate or settle. Do not present this as new.
     - He states that earlier simulators only had a limit followed by unknown values, and that he knew of no other logic-level simulator that could handle his circuits.
     - *Against ours:* he repairs an oscillation after it happens in an event-driven simulator. The in-order sweep does not start it on his circuits (`Sweep_Methods.md` 16.1).
   - **Chen et al., "GSIM: Accelerating RTL Simulation for Large-Scale Designs", DAC 2025 (arXiv 2508.02236). Evaluation parts read. Closest prior art for the bitmap sweep.** One active bit per node or supernode, evaluated in topological order, and several active bits tested with one condition (`if (active[7:0] != 0)`) to skip idle ones. Differences: RTL, compiled, registers split so that the graph has no cycles. **The idea of skipping idle items by testing a group of bits must be credited to it.**
   - **US 7,076,416 (2006), relevant parts read.** Levelizes clock logic first, then sequential, then data logic, for cycle-based simulation. A loop is an error there.
   - **US 5,784,593 (1998), relevant parts read.** Breaks combinational feedback loops where it can, otherwise inserts a "watchpoint" and repeats, with a limit on the number of repeats.
   - **US 5,062,067 (1991), relevant parts read.** Levelized simulation in which a feedback group is treated as one component.
   - **Neiroukh, Edwards et al. 2006 and 2008.** Analyse cyclic circuits one strongly connected component at a time with three-valued logic, to make them acyclic. Synthesis, not simulation.
   - **ESSENT** (0.3b) describes repeating a combinational loop as one block until it settles, but assumes its designs have none; it places all readers of a register before its update where that is safe.
   - Not found, after a short search: latch gates first with clock readers ahead of them, on flops built from plain gates, combined with a bitmap that visits only changed gates.
7. **An interactive schematic simulator with a speed study:** Yujie Wang, "A High Performance Digital Circuit Simulator for ISSIE", final-year project report, Imperial College London, 2023 (skimmed). Up to 15x over ISSIE's own earlier simulator. So visual simulators have been optimized before; do not write that nobody has done it.

8. **Interactive or editable simulators (added 2026-12-23).**
   - **Burghoorn, Buhan and Batina, "Vogls", arXiv 2607.15782, 2026. Design and results read.** Verilog simulator with a bytecode interpreter and a compiled mode. "Interactive" there means pause, fork, inspect and change *state*; the design is constant, so a circuit edit means compiling again. PicoRV32 at RTL: interpreter 48.9 s, compiled 1.8 s, Icarus 104.1 s, Verilator 1.4 s; compiling takes 0.005 s, 1.9 s, 0.02 s and 7.3 s. On its timed gate-level AES design the compiled mode needs 93 s to build. **It claims to be first to combine compiled speed, full timing and fine control of state, so do not claim "interactive and fast" without saying "editable".**
   - **Skinner, Possignolo, Wang and Renau, "LiveSim", ISPASS 2020 (DOI 10.1109/ISPASS48437.2020.00028). Read in full on 2026-12-23. Closest work on speed after an edit.**
     - *Method:* each Verilog module becomes C++ compiled with g++ -O2 into its own shared library. After a code change only the changed module is compiled and swapped in, register values are copied over, and the run restarts from a checkpoint about 10,000 cycles back. Older checkpoints are checked in the background.
     - *After a change:* 1.5-2 s for 1 to 256 RISC-V cores, mostly parsing and compiling. Full build 4.7-176 s; Verilator 8-327 s, and not finished after 24 h for 256 cores.
     - *Speed:* slower than Verilator on 1 and 4 cores (1,974 against 2,378 kHz on one core), faster on 16 and 64 (1,223 against 718 kHz on 64). Reason: it shares code between copies of a module, so the instruction cache is not flooded. Checkpoints cost 10-20%.
     - *Keeps state across an edit:* old registers keep their value, new ones start at 0. **Better than Darion today**, where a rewire can wipe the flops (Claim 8).
     - *Tested on one design family* (a mesh of equal RISC-V cores) at RTL. Nothing on gate-level netlists, Icarus, visual simulators, combinational loops, or a gate-by-gate check of results. No user study.
     - *It claims* the first hot reload architecture for hardware simulation. Do not claim "first to keep simulating after an edit".
     - *Against ours:* Darion runs no compiler, and one wire or gate usually takes microseconds to milliseconds. The two times are not directly comparable: theirs is a source change in a module including compilation, ours is one gate.
     - Its text and tables disagree on some speeds (718 and 1,223 kHz are called 4x4 in the text, 8x8 in Table VII). Quote the table.
   - **Hallsby and Dinda, "Hardware Deserves a REPL", LATTE 2026. First half read.** Position paper: slow feedback is the main problem of hardware design. No simulator speed results in the part read. Useful as motivation.
   - **`digital_logic` (Rust, github.com/Sayanthegamer/digital_logic, first commit 2026-06-29). Documentation read, code not checked.** The closest *visual* tool: flat arrays, edits applied in place, loop groups found by SCC, machine code at run time, tables for groups of up to 6 inputs, a limit of 100x the gate count (size-based from 2026-07-02), stops with an error. Not peer reviewed; no speed measurements, no comparison with Icarus, Verilator, Logisim or Digital; tested only against its own reference mode.
   - **Savolainen, "Digital logic simulator comparison in educational purpose", bachelor's thesis, University of Oulu, 2020. Read in full on 2026-12-23.** Logisim 2.7.1 against CircuitVerse. Its "efficiency" section is a table of limits (gate inputs, bit widths, clock setting offered), not a measurement: no timing, no circuit sizes, no Icarus or Verilator, no check of results. **Useful for motivation:** it says teaching simulators must be "efficient enough to simulate basic circuits" and that "their efficiency is not on a par with enterprise software", without a number or a source. That is the gap stated, not filled.
9. **Tables for groups of gates (added 2026-12-23).** `digital_logic` does it on a CPU. Chatterjee, DeOrio and Bertacco, GCS, DATE 2009 (relevant parts read) uses one table per single gate type on GPUs, so it is not an example for groups. **The idea is not new; only our measurements could be.**

### 0.3b Reference reading status, complete list (2026-10-21)

**A. Read (full text or the relevant sections):**
- Maurer US 5,856,933 and US 6,131,081 (full); Maurer ICCAD 2000 (full); Teiche/Apple US 10,331,830 (shuffle and popcount embodiments).
- **Beamer and Donofrio, DAC 2020 (ESSENT). Read in full on 2026-12-23.** An RTL simulator generator (C++ from FIRRTL).
  - *Goal:* evaluate each signal at most once per cycle ("singular"), skip what did not change, and fix the order at compile time. Names three kinds of cost: repeated evaluation, scheduling, and detecting changes.
  - *Method:* joins signals into groups of about 8 or more without creating loops between groups, one `active` flag per group, in a fixed order. A group clears its own flag, evaluates everything inside, and sets the flags of its readers with a branch-free OR (related to Darion's branch-free enqueue).
  - *Why groups:* it says tracking single signals usually costs more than it saves. **This argues against our per-gate bitmap, so we have to answer it.** Our answer: 64 idle gates cost one test, and the engine has one fixed loop instead of generated code per signal.
  - *Registers:* everything that reads a register is placed before the register's own update, so the old value is read first and the update needs one step. **Prior art for ordering around state elements; cite it with our latch order.** Theirs works on RTL registers that are already known; ours works on latches made of plain gates.
  - *Loops:* registers are split into input and output; a combinational loop becomes one block that may be repeated. The paper then assumes there are none left.
  - *Activity:* about 1-2% of signals change per cycle on three RISC-V designs running programs. Our 9.5-10.4% (Claim 9) is per gate, with random inputs and flops built from gates, so the two are not comparable.
  - *Speed:* 1.5-11.5x over Verilator and 7.2-29.3x over a commercial simulator, on an Intel i7-7820X.
  - *Points to:* Chatterjee, DeOrio and Bertacco, gate-level simulation on GPUs with groups of gates (DAC 2009, not read; ACM TODAES 16(3), 2011, parts read, see 0.12).
- Driesen and Hölzle, OOPSLA 1996 (abstract and introduction, copy on aminer). C++ programs spend a median 5.2% of their time in dispatch (13.7% "all virtuals"), and the overhead is "likely to increase moderately" on future processors. Darion's ~2x per-gate dispatch cost is consistent: a gate evaluation is tiny, so dispatch dominates it.
- Clow et al., FPL 2017 (PyRTL, introduction). A Python HDL for design, simulation, tracing and testing; "simplicity, usability, clarity and extensibility, rather than performance or optimization, are the overarching goals".
- **NEW: Shiple, Brayton, Berry and Sangiovanni-Vincentelli, "Logical Analysis of Combinational Cycles", UC Berkeley ERL Memorandum UCB/ERL M02/21, 24 June 2002** (open, relevant sections). It presents:
  - Brzozowski and Seger's ternary simulation: TernSim-A and TernSim-B each "converge in at most m steps" by monotonicity.
  - Malik's algorithm: topological rounds, "convergence is guaranteed within k rounds, where k is the number of feedback vertices".
  - Brzozowski and Seger's Theorem 6: a binary network with m bounded delays may need up to (2^m − 2)·D time to pass its transients.
  - **Relevant to V+1/2V.** Linear bounds are known for monotone ternary *analysis*; the known general bound for binary settling is exponential, which supports "2V cannot be proven". Darion's contribution is a live-size cutoff in a binary simulator with a non-fatal handoff, not the existence of linear bounds.
- Tool documentation and source: Digital `Model.java` 0.31; the Logisim docs; the Verilator guide; GHDL docs (`--stop-delta`, 5,000); the Vivado error text (10,000).

**B. Known through a reliable secondary source (cite only for what that source supports):**
- Malik 1994: via Shiple et al. 2002 and Edwards 2003's summary (three-valued simulation decides combinational cycles).
- Maurer 1994 Inversion: via the patents, which share its text.
- Driesen and Hölzle ISCA 1998: via the UCSB tech report 1997-19 abstract (two-level indirect-branch predictor, 9.8%/7.3% misprediction).
- EPICS: Mingjun Wang, ..., Huawei Li (ICT, Chinese Academy of Sciences, and CASTEST), "EPICS: Efficient Parallel Pattern Fault Simulation for Sequential Circuits via Strongly Connected Components", DAC 2025, pp. 1-7, DOI 10.1109/DAC63849.2025.11132928. Closed access (Unpaywall and Semantic Scholar: no open copy, no arXiv version, checked 2026-10-21). Full abstract read:
  - Parallel-pattern *fault* simulation of sequential circuits (ISO 26262 coverage); 5.94x over a commercial tool.
  - Simple loops are compiled into larger nodes; for large SCCs, "loop entrance nodes" are selected "based on indegree analysis", with lazy propagation for internal nodes; compiled and event-driven simulation are mixed.
  - *Closest point to Darion:* in-degree-based entry selection resembles Darion's forced placement when Kahn's sort stalls. The difference to check in the full text: EPICS does it per identified SCC (static SCC analysis first), Darion does it globally with no SCC identification. Until the full text is read, describe EPICS only by its abstract. *Status 2026-10-21:* the author could not obtain the PDF (paywalled); cite from the abstract only. Safe wording: "EPICS [wang2025epics] targets parallel-pattern fault simulation of sequential circuits; it compiles simple loops into larger nodes and, for larger SCCs, selects loop entrance nodes by in-degree analysis, mixing compiled and event-driven simulation." Do not state how EPICS identifies SCCs, its iteration limits, or its loop-handling cost, since the abstract does not say.

**A+. Maurer, "The Inversion Algorithm for Digital Simulation", ICCAD 1994, pp. 258-261: read in full on 2026-10-21 (4 pages, ACM copy).**
- Same content as the patents: dominant-value counting for AND/NAND/OR/NOR; XOR/XNOR/NOT/BUFFER as "trivial" (any input change implies an output change); net values eliminated; INCREMENT and DECREMENT routines toggling a pointer; shadows per fan-out branch; NOT/BUF elimination; homogeneous and heterogeneous collapsing; LECSIM queues; the same ISCAS85 table on a SUN IPC.
- **New fact: Maurer credits the counting algorithm to D. Schuler, "Simulation of NAND Logic", Proceedings of COMPCON 72, Sept. 1972, pp. 243-245.** Not indexed in Crossref or found online. Cite it as "[Schuler 1972], as described in [Maurer 1994]".
- Its "traditional" counting procedure branches on the input value (`if Value.of.X = Dominant.Value.of.G then increment else decrement`) and then on the count (`if Count = 1` / `if Count = 0`). This is the clearest published baseline for SIMA:
  - Maurer removes the value branch with alternating code pointers, and removes evaluation by never storing values.
  - SIMA removes the value branch arithmetically, with `(new == edge.seed) - edge.last`.
  - SIMA replaces the count tests with one masked AND, while keeping every value.
  The 1994 pseudocode is the closest published form of the algorithm that SIMA reformulates.
- The paper explicitly calls oblivious levelized compiled-code simulation "the primary competition". It does not handle unknown values or loops beyond LECSIM's ("asynchronous cyclic circuits" may need more than one pass, per the patents).

**A++. Fleurkens, "Interactive Modelling and Simulation of Heterogeneous Systems", PhD thesis, TU Eindhoven, 1996, DOI 10.6100/IR456563 (ESCAPE). Read in full on 2026-10-21. Closest prior art for Darion's *positioning*.**
- An event-driven simulator embedded in a graphics editor, sharing one address space. There is no netlist compilation: edits update the simulation model incrementally ("re-simulated without perceivable delay").
- The design can be modified at run time, including fault injection during simulation. It has animation, discrete event monitors, and an API plus a text inter-tool protocol (master and slave modes).
- **Thesis statement 3 (Dutch "stelling", translated): "Using an interactive design and/or simulation system need not come at the cost of the performance of the simulator itself."** This anticipates Darion's "bridge" claim as a claim. Darion must cite ESCAPE and must not present "interactive without losing speed" as a new idea.
- *Difference from Darion:* ESCAPE is a system/RTL-level multi-model simulator (LISP-like HDL, C models, Petri nets, data-flow graphs, PLATO co-simulation). It has no gate-level data-oriented engine, no SIMA-like rule, no live-size oscillation budget, no sweep with runtime back-edge handoff, and no measured OOP-versus-flat attribution. Darion's mechanisms are unaffected.
- *Useful numbers:* monitors cost 2.3-6.3% (Table 2.1), against Darion's changed-gate queue at 0.995-1.004x. Animation nearly doubles CPU time (Table 4.2: 5.0 to 9.4 s), but that includes drawing, which Darion does not measure, so compare engine-side costs only.
- It states that "a compiled simulator can better exploit a cache in a computer architecture than an event driven simulator", the motivation Darion's data-oriented design answers.
- *Secondary confirmations:* LECSIM [Wan90] "compile[s] asynchronous circuits by identifying strongly connected components" (supports Claim 5's comparison). It also cites Maurer, "Two New Techniques for Unit-Delay Compiled Simulation", TCAD 11(9):1120-1130, 1992, for oblivious simulators being limited to zero or unit delay.
- *Related ESCAPE papers (not read):* Fleurkens and Jess, "ESCAPE: A Flexible Design and Simulation Environment", SASIMI '93, pp. 277-288; Fleurkens, "Interactive System Design in ESCAPE", IEEE Workshop on Rapid System Prototyping 1993, pp. 108-113.

**A+++. Wang and Maurer, "LECSIM: A Levelized Event Driven Compiled Logic Simulator", USF Technical Report DA-19, 1988 (the tech-report version of DAC 1990). Read in full on 2026-10-21 (14 pages). Cite the DAC 1990 paper; the DAC text has the same Fig. 5 and the 2^m+1 rule (for m up to 4, otherwise a default of 20).**
- *Preprocessing:* SCCs found by DFS; "the feedback paths in each SCC are identified. By breaking the feedback paths in the circuit, LECSIM is able to assign each gate a level."
- *Small SCCs* (no nested SCCs) are compiled into one code block with local iteration until stable. The cap is **2^m+1 iterations for m feedback arcs**; for large m, or SCCs containing latches, a user-specified default. Exceeding it calls `unstable_error()`.
- *Large SCCs, top-level loop control (Fig. 5):* one queue per level; inserting a block into a level lower than the current one sets `unstable = 1`, and the whole level scan repeats until stable or a user-specified iteration limit. **This is the same test as Darion's `target <= curr`**, so Darion must cite it and not claim the test. (LECSIM decides at code generation where the test is needed and leaves it out elsewhere, p. 495.) Darion's response (event-driven handoff on the same data, live-size budget, non-fatal promotion) and its preprocessing (no SCC/feedback-arc analysis) remain different. Updated in the novelty table and Claim 5.
- *Oscillation bound:* LECSIM's static bound is exponential in feedback arcs (2^m+1), consistent with Brzozowski and Seger's exponential binary bound; it has no size-linear budget. Context for V+1/2V (Claim 3a++).
- *Quotes:*
  - "A primitive gate ... needs only two or three instructions for evaluation, but it may take hundreds instructions to schedule its evaluation": scheduling, not evaluation, dominates. Darion's flag-test enqueue answers this.
  - Compile time is one of two "major problems" (the other is code size): 7.4 to 553 s on ISCAS85 (Fig. 9) against 0.9 to 25 s parse for the interpreter, so LECSIM "is inefficient for the applications where only a few input vectors are simulated after each circuit modification". This is exactly the interactive case; supports Claim 8 (turnaround) as a long-known trade-off that Darion addresses, not a new observation.
  - Levelized compiled simulation loses to event-driven interpretive simulation only below about 1% activity (citing HSS); LECSIM beats FHDL below 10-19% activity. Context for Darion's activity discussion.
  - "We have not yet fully examined LECSIM's performance on sequential circuits."
- Two-valued, zero-delay; no unknowns. Event insertion and dispatch about 12 machine instructions (MC68020), dispatch by computed jump (threaded code).

**A++++. Chilimbi, Davidson and Larus, "Cache-Conscious Structure Definition", PLDI 1999, pp. 13-24. Read in full on 2026-10-21.** Note: this is the *sibling* of the paper already in the BibTeX (Chilimbi, Hill and Larus, "Cache-Conscious Structure Layout", pp. 1-12, still unread). Both can be cited.
- Internal organisation of a structure: hot/cold *structure splitting* (Java, automatic) and *field reordering* by temporal affinity (C, the `bbcache` tool).
- Results: splitting cut L2 miss rates 10-27% and improved run time 6-18% beyond co-location (co-location alone 16-29% fewer L2 misses, 10-20% faster). Field reordering in SQL Server 7.0: 2-3%.
- Conclusion: "structure layouts are better left to the compiler or runtime system".
- *Relevance:* the standard citation for hot-field packing, which is what the 24-byte `CPP_Gate` does by hand. Its gains are layout gains of 2-28%, the same order as Darion's harness finding that layout is a small effect next to dispatch and the evaluation rule unless memory is scattered (Claim 13). Cite it as the layout baseline; the vtable/dispatch attribution remains Darion's measurement.

**Not the paper we needed:** Ullrich and Lückerath, "An Introduction to Discrete-Event Modeling and Simulation", Simulation Notes Europe (about 2017). A general discrete-event tutorial (future event list, Surfside Java framework), not Ernst G. Ulrich's 1969 CACM paper. Nothing in it bears on Darion; do not cite.

**A+++++. Ulrich, "Exclusive Simulation of Activity in Digital Networks", CACM 12(2):102-110, 1969, DOI 10.1145/362848.362870. Read in full on 2026-10-21.**
- *Selective trace:* only about 1% of elements are active at once (citing Case et al. 1964); following "paths of activity" saves about 88% of run time at a 12x overhead factor. Origin citation for event-driven gate simulation.
- *Wave view:* active set A1 drives destination set B1; the responding subset becomes A2, "and thus a new wave of activity is started", until an empty set ends it. This is the conceptual ancestor of Darion's wave-counted `propagate` (and of counting waves against a budget), though Ulrich sets no wave limit.
- *Element model:* a descriptor cell holds the type code, the full input/output bit pattern and a **schedule marker** set when the element is scheduled. That is prior art for Darion's per-gate "already queued" flag test. Behaviour is a per-type subroutine selected by the type code (the dispatch-by-type that SIMA removes).
- *Decide on arrival and cancel (added 2027-01-02, missed in the first reading):* p. 106 and Fig. 5 have one marker per element, a decision when the change arrives, and a "cancellation event" that removes an already scheduled one. So "decide at once, send later" and "queue once, cancel" both start here.
- *Scheduling:* the Δt-loop, a circular table of time slots with modulo-L insertion and constant cost per event, i.e. the timing wheel. Fan-out lists are circular so a whole fan-out is one event.
- *Feedback:* with real element delays, "manual preprocessing and/or extra programming to detect and handle feedback loops is unnecessary", and "unrealistic zero-delay-element simulations are avoided, and the possibility of program-induced feedback loops is therefore eliminated".
  - *Relevance:* event-driven simulation never needed loop analysis (Ulrich 1969); levelized simulation did (LECSIM: SCCs, feedback-path breaking, iteration caps). Darion's sweep keeps levelized order without the analysis by falling back to the event-driven engine on back edges. It combines the two lines of work and does not claim loop tolerance as new.
- *Stated disadvantage:* every element must be initialised to consistent states before simulation starts.
- Clocked systems: skip-and-scan of the wheel; clocked elements rescheduled to the next clock edge.
- *Observability, an early mention (checked 2026-10-22):* Ulrich lists as an advantage that selective path simulation "leads to advantages for output and display" (selective output of the active paths). It is a one-line remark, not a design for interactive use; it can be cited for the idea that activity tracking also serves observation.

**A (added 2026-10-22, every quoted figure above re-checked against the text; those PDFs are still to be copied into `research/papers/`):**
- Ulrich 1969, Maurer 1994, Maurer ICCAD 2000, LECSIM (tech-report version), Chilimbi-Davidson-Larus, Shiple et al. 2002, Fleurkens 1996: each statement in A+ to A+++++ was checked against the PDF text (OCR for the scanned ones). All match; LECSIM's cap was confirmed as 2^m+1 from the page image (text extraction drops the superscript).
- Maurer 1996 (ICVD): read in full, see 0.3 item 4.
- Chilimbi, Hill and Larus 1999, "Cache-Conscious Structure Layout" (the paper in the BibTeX): abstract and introduction. Cache-conscious placement of pointer structures (`ccmorph` clustering and colouring, `ccmalloc` allocator): 4-5x on microbenchmark trees, 28-194% on Olden programs, 42% on RADIANCE and 27% on VIS. Supports "layout of pointer-linked data matters" as known; Darion's harness measures how much of that applies to a gate graph (Claim 13: small unless placement is scattered and exceeds cache).
- Edwards 2003, "Making Cyclic Circuits Acyclic": synthesis method that turns a cyclic circuit into an equivalent acyclic one for the inputs where it neither oscillates nor holds state, using Malik's three-valued definition; worst-case exponential. Use only as context ("cyclic circuits are troublesome for most circuit analysis tools"); it says nothing about simulation step limits.
- Driesen and Hölzle 1996: the full paper is in the folder; the quoted 5.2% / 13.7% medians and "likely to increase moderately" were re-checked.

**Not read yet, or not needed:** see `research/papers/README.md`.

**E. Also found, optional:** two 2025 Chinese patents (CN 121981036 A, CN 121981029 A) on SCC-aware simulation (Tarjan/Kosaraju identification, SCCs compiled into nodes, the rest event-scheduled). Static loop analysis again; they support the sweep comparison if a reviewer asks about recent work.

### 0.4 What this does to the novelty claims

| Claim | Status after the check |
|---|---|
| SIMA (one incrementally kept seed-relative count, one mask/invert rule for eight gates, type-agnostic edge update) | **New combination of known ingredients (narrowed 2027-01-02).** Maurer's DATE 2000 paper ANDs one count with masks (to decide whether to send an event) and his online chapter 8 tests the ones-count modulo 2 for XOR. Counting at a dominant value is Maurer's and classical, and branch-free mixed-type evaluation from a sum plus a table is Teiche/Apple's (compiled SIMD). No source found encodes the basis as (seed, mask, invert) over one incremental count, answers existence and parity with one masked AND, or keeps the edge update free of gate type; it is also what makes the homogeneous data-oriented layout possible. Measured benefit: 1.35-1.5x over a type switch (harness), 1.1-1.8x (engine). Wording: "to our knowledge"; see Research_Notes 2.2 "What SIMA really is". |
| Conditional-free gate evaluation | Prior art (Maurer 2000); different mechanism. |
| Data-oriented layout, cache-conscious structures | Prior art as a technique (Chilimbi 1999; DOD practice). Novelty is the measurement in gate-level simulation. |
| Virtual-call cost, `switch` not a fix, predictor effects | Known phenomena (Driesen and Hölzle). Yours: the controlled attribution on 24 real netlists plus synthetic sweeps, and the repeated-sequence effect on the target predictor (a supported hypothesis, mechanism not probed). |
| Bounded topological sweep with back-edge escape | **Distinct mechanism, narrowed after reading LECSIM in full (2026-10-21).** The runtime back-edge test itself is *not* new: LECSIM's top-level scheduler sets an `unstable` flag when a block is inserted into a level already scanned (`index < current_level`) and re-runs the level scan (TR DA-19, Fig. 5). What remains distinct: (1) LECSIM can only assign levels after DFS SCC detection and breaking of the identified feedback paths; Darion uses one Kahn sort with forced breadth-first placement, no SCC or feedback-arc analysis. (2) LECSIM answers a back edge with another full levelized pass, capped by 2^m+1 (small SCCs, m feedback arcs) or a user-specified limit, then an error routine; Darion hands the back edge to the event-driven engine on the same data, under the live-size V+1/2V budget, with non-fatal timed promotion. (3) LECSIM must recompile after every edit (compile time is one of its two stated problems); Darion needs no re-analysis. Verilator (fatal UNOPTFLAT/"didn't converge") and EPICS 2025 (static SCCs) as before. Measured: a live ring in b15/b19 under sweep, promoted, 0 output mismatches afterwards (Claim 5). Claim it "to our knowledge", and cite LECSIM for the runtime back-edge test. |
| 512-row method: many tests at once, sorted sweep or waves chosen by the engine (for later, scratch only; added 2026-12-31) | **No novelty claimed yet.** Running many patterns in one register is old (0.9). Possibly new: one engine that chooses the mode by itself and also runs hand-built latches, and the accuracy study with random-delay chips that separates races from real errors. See 0.9 for the closest works. |
| New `optimize()` order, loop detection and bitmap sweep (closed 2026-12-31, never built in `reactor/`; added 2026-12-23) | **No novelty claimed yet.** Prior art: finding loops by level (Fsimac 2000), cutting and repeating, the 2^m + 1 cap (LECSIM), levelization by last arrival. One active bit per item with group skipping is GSIM (2025). Possibly new: the latch-first order on flops made of plain gates, together with a changed-gates-only bitmap, and the measurements that separate speed from right answers. Needs a proper search first (item 6 of 0.3). Points (1) and (3) of the row above describe today's sweep; the new `optimize()` does analyse loops. |
| Live-size wave budget (V+1 / 2V) and non-fatal promotion | **Partly new (narrowed 2027-01-02).** A limit from the circuit size is old: Bryant 1981 p. 175 ("with this limit set according to the network size", then halt), Maurer's course text (for example 10 times the gate count, counted in gate runs), and the hobby projects `digital_logic` and Boolflow (both 2026, after ours). Going on after the limit is old too: COSMOS sets changing nodes to X (text in US 5,550,760), Digital has a noise mode. Not found: the V+1 proof used as a simulator limit on a live count, and the handoff to gate delays with definite values. Established tools use a fixed constant: Logisim 1,000; Digital 1,000 micro-steps; Verilator `--converge-limit` 100 or 10,000; ModelSim `IterationLimit` 5,000 or 10M; Vivado xsim 10,000 ("Iteration limit 10000 is reached"); GHDL `--stop-delta` 5,000 (GHDL docs). Most stop with an error; Digital also has an optional noise mode. Darion's cutoff is the live gate count, maintained in O(1) under editing. It is proven never to fire on acyclic logic, and firing certifies that a real feedback loop was traversed. Non-convergence is promoted to timed simulation instead of stopping. What is elementary and must not be claimed as new: that acyclic zero-delay logic settles within its depth (the basis of levelized simulation). The contribution is the proven V+1 bound on the live size, together with the non-fatal handoff, measured: 0 false alarms on 30 acyclic circuits up to 101,859 gates, and a real ring caught in 0.92 ms on 356k gates (claims doc 3a+). The 2V sequential tier stays a heuristic. |
| Interactive, observable engine with an API | Logisim, Digital, DigitalJS, PyRTL and cocotb occupy neighbouring points, and ESCAPE (Fleurkens 1996) already stated the goal; the measured result (observation cost under 2%, microsecond calls) is yours. |
| Fast turnaround from a fixed engine that loads the circuit as data (Claim 8) | **Prior art as an argument** (checked 2026-10-22): Maurer 1996 (interpreted Inversion Algorithm, same run-time code, first results more than 10x sooner than compiled, within a small factor in speed) and LECSIM (compile time is one of its two "major problems"). Darion's part is the measurement at current scale and on every suite: load faster than Icarus compiles on all 88 master-test circuits (2.4-30x) and faster than a Verilator build on all 87 that built (143-22,455x). Do not present the trade-off itself as new. |

Overall (revised 2026-10-21, after reading Maurer 1993-2000 and Teiche/Apple 2019 in full and surveying simulator oscillation limits): the general ideas have ancestors (counting at a dominant value, data-oriented layout, levelized settling), and three things were not found elsewhere (narrowed 2027-01-02):
- the combination called SIMA, including an edge update that names no gate type (an O(1) update from per-wire state is Maurer 1994);
- the V+1 proof used on a live, edit-tracking gate count, with handoff to gate delays;
- cancelling a change that is already due in the current wave while its gate still waits in line (0.10).

The measured reversal of Maurer's dispatch trade-off on modern CPUs is a finding in its own right. Together with the verification, the observation-cost results and the case study, this is a design and measurement paper: known ideas joined in one editable engine, with the evidence for what each part is worth. See Research_Notes section 1b.

### 0.5 SIMA versus Maurer's inversion algorithm (patents read in full, 2026-10-21)

**What Maurer describes** (US 5,856,933 and US 6,131,081 share one description; the divisional changes only the claims):
* A *zero-delay, two-valued, levelized* event-driven simulator built on LECSIM (one queue per level, doubly linked lists). The evaluation used C code generated per circuit ("compiled code"); the text says the routines could instead come from a precompiled library.
* **Principle: a gate is scheduled only if its output is guaranteed to change.** A gate's "simulation" is then just an inversion of its output. The test of whether the output changes is moved into *event processing*, per fan-out branch.
* **AND/NAND/OR/NOR:** a count of inputs at the *dominant* (controlling) value. An increment that makes the count 1, or a decrement that makes it 0, means the output changes. AND and NAND are processed identically, as are OR and NOR (the inversion is ignored).
* **XOR/XNOR/NOT/BUFFER:** every input change implies an output change, so the gate is scheduled. For XOR/XNOR, a second change before simulation *de-schedules* it: parity is tracked by queue membership, not by a count.
* **No tests in the hot path:** each fan-out branch ("shadow") holds a pointer to its event routine. INCREMENT and DECREMENT overwrite that pointer with each other, so which operation comes next is held in a code address ("Shadow Technique"; the ICCAD 2000 paper generalises this to "no loops or conditionals").
* **Net values are eliminated** except for nets the user monitors. Monitored nets get an extra fan-out branch that computes their value. Before simulation, consistent initial values come from one zero-delay pass.
* Further optimisations rewrite the circuit: NOT and BUFFER gates are removed, and homogeneous and heterogeneous connections are collapsed (weighted increments such as 0.5/0.25, or a "layered" form).
* Evaluation: ISCAS85, 5,000 random vectors, checked against a levelized compiled-code simulator; about parity with it at 52–64% activity, and faster on c7552.
* **Claims:** the independent claims require either removing all NOT gates, collapsing connections, eliminating net values except user-visible ones, or only scheduling gates whose outputs will definitely change. US 6,131,081 also claims "debugging the initial design" with such a simulator. Darion does none of the circuit rewriting and keeps every net value; in any case both patents have lapsed. (This is a technical comparison, not a legal opinion.)

**Feature by feature:**

| Aspect | Maurer (1994 priority) | Darion SIMA | Same / different |
|---|---|---|---|
| Counting for AND/NAND/OR/NOR | count of inputs at the dominant value | `logic` = count of inputs equal to `seed` (0 for AND/NAND/NOT, 1 for OR/NOR/XOR/XNOR/BUF); for AND/NAND/OR/NOR, `seed` is the dominant value | **same idea** |
| Inversion handled separately | AND≡NAND etc. during processing; output inversion ignored | `flags & 1` invert bit applied in the same expression | same idea, different place |
| XOR/XNOR | every input change implies output change; schedule/deschedule by queue membership | parity of the ones-count, `logic & 1` (mask `0x01`) | **different mechanism** in the 1994 paper and the patents, which have no XOR count. His online chapter 8 does count ones for XOR and tests the count modulo 2. Never claim "first to handle XOR with counting" |
| Per-fan-out-branch state | each branch remembers whether its next event increments or decrements (via a code pointer) | each edge (`Profile`) caches its last contribution `logic` and the target's `seed`; update is `target.logic += curr - profile.logic` | **close analogue**: both keep per-edge state so an update is O(1) without reading other inputs. State this explicitly |
| Conditional-free hot path | yes, by self-modifying routine pointers and generated code | yes, arithmetic: one rule `bool(logic & mask) ^ (flags & 1)` for all eight types; enqueue is branch-free (`size += mark==0 & changed`) | same goal, **different mechanism** (data instead of code addresses) |
| When the output is decided | at event processing; gate scheduled only if output will change | target re-evaluated on every incoming edge and its output compared with the stored one; enqueued only if it changed | different split of work |
| Net values | eliminated except monitored nets | **every gate's output is stored and readable at any time** (the API reads any gate; changed gates go to the visual queue) | **key difference**, and the one that matters for Darion's purpose (observability) |
| Circuit rewriting | NOT/BUF removal, connection collapsing | none: the simulated netlist is the user's netlist, one-to-one | different (Darion trades some speed for observability) |
| Values | two-valued in 1994 and the patents (chapter 8 has a version with an unknown count); needs consistent initial values | 0, 1, unknown: a gate with unconnected inputs (`inputlimit` > 0) outputs unknown, and an edge carrying unknown sets its target to unknown (outside the counting rule), so the circuit can start from all-unknown | different |
| Timing | zero-delay in 1994; unit delay in the 1996 paper | zero-delay waves plus a timed priority queue with load-dependent delays and oscillation promotion | different |
| Implementation | generated C per circuit, or an interpreted form (1994, 1996); linked lists | one prebuilt engine, 24-byte structs in one array, topologically reordered; no code generation | different |
| Evidence | one table, ISCAS85, SUN IPC | ISCAS85/89, ITC99, EPFL, OpenCores; Icarus/Verilator oracles; ablation of the rule versus `switch` | different |

**Statement for SIMA (narrowed 2027-01-02): the combination is ours, not counting, masking or parity.**
- Claim: "The ingredients are known: counting, parity of a count, masking a count, and a separate inversion. We did not find them combined into one stored count and three constants per gate that give the output value of all eight gate types inside an event-driven loop." Do not write "first".
- Plain wording (author's): no lookup table, no special machinery. Each gate has a one-byte count (`logic`) of only the inputs equal to its `seed`, and three configuration values (`seed`, `mask`, invert bit in `flags`). Each fan-out edge caches the target's seed and its own last contribution, so an input change is `target.logic += now - before`, O(1), without reading other inputs. All eight types are evaluated by `bool(logic & mask) ^ (flags & 1)`. Paper sentence: "Each gate keeps a single one-byte count of the inputs equal to its seed value, updated in constant time from per-edge state, and all eight gate types are evaluated by one arithmetic expression, bool(count & mask) ^ invert, with no lookup table and no type-dependent branch."
- Cite as related: Maurer (DATE 2000: one count ANDed with masks; chapter 8: XOR by the ones-count), Abramovici 1990 (exercise 3.13), Maurer (counting with deferred inversion; conditional-free through code addresses; XOR by events) and Teiche/Apple (branch-free count-plus-table evaluation of mixed types in compiled SIMD simulation).
- Scope the "no branch misses" statement to the evaluation step. The hot loop keeps two branches: the unknown-value check and the unconnected-input check. Both are almost always predictable; the misprediction counts in Claim 13 are the evidence.

**Relation to Maurer's work, in summary:**
1. "Darion's gate evaluation follows the counting approach of Maurer [patents; ICCAD 2000]: a per-gate count of inputs at a designated value, updated in O(1) from per-edge state, with output inversion separated from the count."
2. "It differs in three ways: (a) it keeps every gate's value, so any gate can be read during simulation, where Maurer removes non-monitored net values and rewrites the circuit for speed; (b) a single arithmetic rule with a parity mask covers all eight gate types, instead of per-type event routines, and the engine also carries an unknown value; (c) it works on one flat array of equal records, moved in memory by a topological sort." (Not a difference: a fixed engine without generated code. Maurer 1994 and 1996 have that form too.)
3. "The counting idea is not claimed; the work measures what the uniform rule buys over a type switch in the same engine (Claim 1) and over virtual dispatch (Claim 13)."

**The ICCAD 2000 paper (EVCF), read in full on 2026-10-21:**
* **Mechanism.** Every piece of state is a code address:
  * A net's event structure (one per fan-out branch) alternates between `EVUP` and `EVDN` routines, so the net's value is never stored.
  * A gate's dominant-input count is encoded by which routine pair (`UP0/DN0`, `UP1/DN1`, `UP2/DN2`, ...) its `Up`/`Down` fields point to: "the routines themselves are used as the counter, so no explicit count is maintained".
  * Whether an event is queued is encoded by `Schedule` pointing to `QUEUE` or `DEQUEUE`. A second change cancels the queued event.
  * Monitored nets get a "Net Monitor" gate whose routines write ASCII '0'/'1' straight into the output vector.
  * The kernel is only assignments and computed gotos, and needs some assembly language. It has no loops or conditionals except in input-vector parsing.
* **Gate types.** AND/OR/NAND/NOR use the count routines; XOR, XNOR, NOT and BUFFER use a "pass-through" routine that propagates every event. Same as the patents: no parity count for XOR.
* **Model.** Zero-delay, two-valued, on the LECSIM levelized queues. Unit/multi-delay and X/Z are said to be easy extensions but are not shown.
* **Evaluation.** ISCAS85, 50,000 random vectors, 300 MHz UltraSPARC-II. Overhead was removed by subtracting an all-zero-vector run. EVCF is 5-10x faster than a conventional event-driven simulator (60x on c6288) and about equal to the Inversion Algorithm (1994), described as "considerably more versatile".
* **The important point for this project: Maurer's design argument runs the other way from Claim 13.** Section 2 motivates EVCF from object-oriented programming. A gate's type code is replaced by "a table of virtual functions", because "the function addresses are more useful than a plain type code, because we can branch to them directly … No decoding of the type-code is necessary." EVCF then pushes this to the limit: every event executes one or more indirect jumps.
  * Darion measures the opposite trade-off on a modern out-of-order CPU. Per-gate indirect dispatch (virtual call) costs about 2x per edge even with no mispredictions, and up to 2-3x with them. A type switch, also an indirect jump, recovers little. Replacing dispatch with data (one arithmetic rule over flat records) wins (Claim 13).
  * The two results are not in conflict. On a 2000-era in-order SPARC, a type decode cost about as much as a jump, and an indirect jump was cheap relative to the work. On a deeply pipelined, speculative CPU, an unpredictable indirect jump costs a pipeline flush and blocks overlap between neighbouring gates.
* **What to write:** "Maurer [2000] replaced type decoding with code addresses, in the spirit of virtual dispatch, to remove conditionals; on a current out-of-order processor we find the opposite trade-off: per-gate indirect dispatch is the dominant cost, and a branch-free arithmetic rule over flat records removes it (Section 5.3)."
* **What not to write:** that EVCF itself would be slow today. EVCF was not implemented or measured here; that is a hypothesis.
* **Other differences from Darion** (in addition to the table above): EVCF has no net values except monitored nets, while Darion keeps every value. EVCF needs per-circuit data with assembly-level code, while Darion has a fixed engine. EVCF's count is capped by the number of routines generated, while Darion's is an 8-bit counter (fan-in up to 255).
* **Possible related-work paragraph:** Maurer's line of work (Shadow 1993, Inversion 1994/1996, EVCF 2000) is the closest prior art to Darion's evaluation core. It shares the counting idea and the goal of a branch-free hot path, and differs in mechanism (code addresses versus arithmetic on data), in observability (values removed versus kept) and in hardware era.
* The Baylor technical report of the same title (handle 2104/5448) was not compared with this version.

---

### 0.6 The gap (2026-12-23)

**Statement.** Simulators that can be edited while they run are not measured against fast ones; fast ones compile the circuit and run a compiler again after an edit, for all of it or (LiveSim) for the changed module, 1.5-2 s at best. We found no work that measures an editable gate-level simulator against both Icarus and Verilator on large standard circuits and checks every gate. "Found none" means in the papers and searches listed here, not that none exists.

| Group | Edit without compiling | Speed compared with fast simulators | Examples |
|---|---|---|---|
| Visual | Yes | Not found (ISSIE only against itself) | Logisim, Digital, DigitalJS, ISSIE, `digital_logic` |
| Event-driven HDL | No, but compiling is quick | Yes | Icarus, Vogls interpreter |
| Compiled | No | Yes | Verilator, ESSENT, GSIM, LECSIM, Vogls compiled |
| Compiled, partial rebuild | No: recompiles the changed module, 1.5-2 s, keeps state | Yes, one RTL design family, against Verilator only | LiveSim |
| Darion | Yes, usually microseconds to milliseconds (Claim 8) | Yes, 88 circuits | |

**Not new, do not claim:** the goal (ESCAPE 1996), a fixed engine that loads the circuit as data (Maurer 1996), editing while running, keeping state across an edit (LiveSim), flat arrays, loop finding, skipping idle groups by bits (GSIM), tables for groups of gates, a limit that grows with circuit size.

**New as far as we found:** SIMA as a combination; the proven V+1 bound on the live gate count with handoff to timed simulation; the measurements (dispatch cost, cost of watching gates, edit cost, all-gate checks at this scale).

**Only partly filled:** Verilator is still faster on all 88 circuits on each tool's normal flow; edits can wipe flop state and slow the sweep (Claim 8); the new sweep and `optimize()` are not in the engine; no visual simulator except Digital was measured. Speed over Icarus is on two-valued logic plus unknown, where Icarus also handles high impedance.

### 0.7 Smaller gaps, checked against the papers and the engine (2026-12-23)

"Open" means not found in the papers here or in short searches, not that nobody has done it.

| Question | Closest work | What Darion has | State |
|---|---|---|---|
| How fast are visual simulators, on standard circuits, against Icarus and Verilator? | ISSIE 2023 against itself; Savolainen 2020 and others compare features only | Darion on 88 circuits; Digital and Logisim-evolution on 9, engines only, no UI (`Research_Notes.md` 3b+) | **Mostly done.** Needs one more visual simulator and Verilator on the same rows |
| Why is an editable engine fast or slow (counters, not only time)? | ESSENT and LiveSim explain it for compiled code (instruction cache); Maurer 1996-2000 on old machines | Ablation and counters on 24 netlists, two CPUs | **Open and mostly done** |
| When is a zero-delay loop proven endless? | Mostly fixed limits; from circuit size in Bryant 1981, Maurer's course text and LECSIM (2^m + 1); Dahlgren repairs without proof | V+1 proof, worst cases for 2V and k+1 (`Sweep_Methods.md` 20), repeated-state test in Python | **Open, half done.** The exponential worst case is known in theory (Brzozowski and Seger); 2^n is already in Eichelberger 1965, p. 97); its use on simulator limits was not found |
| Flops built from plain gates, right and fast in one ordered sweep | LECSIM, Guo 2023 (library cells), Fsimac (57 gates) | New order, 174 circuits | **Open, scratch only** |
| Does checking against a reference find wrong answers in teaching simulators? | Not found | All-gate checks for Darion; Digital fails on a plain latch (Claim 3d) | **Open.** Small extra study |
| Judge for student circuits | Course graders with test vectors for Logisim; no paper found in two short searches | Judge prototype | Open, but a separate education paper |

**Features tested for this:**
- **IC nesting is free, but flattening is a standard idea.** `build_ic` removes the pins of inner ICs. A 1,024-bit adder runs equally fast with ICs of 2 to 1,024 bits (0.11 us per change with `propagate`). Against no ICs at all: 1.0-1.1x slower with `propagate`, 1.5-1.9x with today's sweep, because the remaining pins are gates. Good supporting table, not a gap.
- **Truth tables are right on loop-free circuits, but not a gap.** 8.8 million rows, 0 wrong. A plain Python evaluator that handles all rows at once is 80-290x faster on 16 inputs, so there is no speed claim.
- **Bug:** `truthTable()` changes the circuit. On a latch it flipped the stored bit; on b14 it changed 2,207 of 14,263 gates. It also gives a table for circuits with memory, where a row depends on the rows before it.
- **Macros:** left out until the refactor.

### 0.8 Who else saw gate order change the answer (2026-12-27)

Our results: `Sweep_Methods.md` section 21. **Do not claim to be the first to see the effect.** "Not found" means in these searches.

| Source | What it shows | What it does not have |
|---|---|---|
| **Abramovici, Breuer and Friedman 1990, pp. 48-49** | The same plain latch gets inputs 00, then 11. Cut at Q, QN changes; cut at QN, Q changes: "a critical race". **Oldest direct source, a textbook** | No measurement |
| Eichelberger 1965; Brzozowski and Seger; Shiple et al. 2002 | Theory of races and hazards. Ternary simulation gives a result that does not depend on gate order | No measurement of simulators |
| arXiv 2111.04913 (2021), the vlang paper | Verilator wrong on two circuits (addertree, gcd) because of feedback paths; Icarus and ModelSim right | No study of gate order or flop design |
| DigiSim, github.com/Mani212005/DigiSim, pull request 60 (2026-12-25) | NAND counter wrong in 13 of 150 random placement orders, then fixed | One circuit type, no cause by flop design, no speed |
| Verilator manual | Says flops and latches built from gate primitives are not supported | |
| US 5,392,227 (1992), US 10,423,740 | Patents near the topic | |
| US 5,805,859 (Synopsys, filed 1995, granted 1998, expired) | Background read: a simulator that decides on arrival "is sensitive to the ordering of simultaneous events on a logic gate" | Delays data events at known flops; nothing found on gates inside a latch |

**DigiSim (code read 2026-12-27).** A browser tool for drawing circuits, down to transistors and analog parts, with photo-to-circuit planned. Not related in method:
- Before the fix it evaluated every gate in placement order, up to 50 passes, updating at once. Now it runs waves in which all gates look first and then change together. Gates that keep flipping are then updated one at a time.
- No gate sorting and no bitmap found in its simulation code, and no speed measurements seen.
- Dates: its fix is from 2026-12-25. Our explanation (`Sweep_Methods.md` 10.4) was committed on 2026-12-24 (b5dffd6).
- Suggested sentence: "The same order effect was reported independently in DigiSim, a browser-based simulator, for NAND counters."

**Added 2026-12-28, for the order of `Sweep_Methods.md` 22.6:**

| Source | What it shows | Difference from ours |
|---|---|---|
| US 7,080,365 (Sun, filed 2002, expired) | **Closest.** One pass per cycle: clock logic first (levels traced from the clock), then flops, then data logic | Flops are recognised from HDL code. A loop of plain gates stops the compiler. Read in part (first quarter; rest from a summary) |
| **US 6,848,090** (Cadence, Jain and Reehal, filed 2001, granted 2005, expired) | **Same idea as our clock search** (`Sweep_Methods.md` 22.6d): start from feedback loops, set the candidate clock to 0 and to 1; if one value leaves a loop that stores the old value and the other does not, it is a latch and that signal is its clock | Transistor netlists, for verification and cycle simulation. The candidate clock is the first common point behind the control pins of the enable drivers. Nothing found on clear and set, gated clocks or pulses, nor on using the result to order gates. Description read through a reading agent, 2026-12-28; claims not checked |
| US 6,601,221 (Altera, priority 1992, expired) | Finds cross-coupled NAND latches by removing everything that is not on a loop | Design-rule warnings only; no clock search, no simulation order. Same reading limits |
| Maurer, tech report da14_91 (1991, search summary only) | Cycles cut at the flop's D input, the flop runs after the clock logic | Flops are known parts, not gates |
| Digital-Logic-Sim (Sebastian Lague, 4.8k stars), issue 164 (2023) | "Behavior of circuit depends on order of gate placement". Its current code sorts gates by readiness and picks a random gate inside loops. Issue 466 (NAND counter glitches) is still open | No order for loops |
| Boolflow (dev.to, 2026-10-18) | "the order of the file decides the answer" on an SR latch; fixed by all gates looking first | More passes; no order |
| arXiv 2608.30954 (2026), openMSP430 in VCS | A latch + AND clock gate passes RTL simulation and fails at gate level: an ungated register loses the race with a gated one | A hold problem of the circuit itself (also fails with real delays). Shows the pattern exists in real CPUs, not that a simulator is wrong |

**Second search the same evening: is "latch gates sorted by distance from the clock" known?** Ten web searches, the texts below, Maurer's chapter and LECSIM.

| Source | What it says | Difference from ours |
|---|---|---|
| US 7,080,365 (Sun), levelization section now read word for word; claims not | Clock logic gets levels from the source clock ("level 0"). Then: "All sequential logic components (e.g., flip-flops) are added to the end of the sorted component in an arbitrary order" | **The key difference.** Only the clock logic is sorted, not the storage. A loop of gates "ends or stalls the compilation process" |
| **US 5,392,227** (Logic Modeling, filed 1992, expired) | Describes our failure: a buffer evaluated before a flip-flop makes another flip-flop "miss delayed clock signal 170". Fix: the logic that makes a clock, flip-flops included, is levelized and evaluated before the flip-flops it drives | Flops are known parts. SR latches of NAND gates get an extra storage element ("leveler") "anywhere within a feedback loop" and repeated evaluation, not an order |
| Maurer, "Levelized Simulation", chapter 2 | In a loop, "an unlevelized gate is chosen arbitrarily"; repeat until the feedback nets stop changing. Says this is "not suitable for the simulation of asynchronous circuits in all cases" | No clock, cut place arbitrary |
| US 10,423,740 (Synopsys, filed 2009, active) | Sample the values before the clock changes and use the samples in the latches | No order; known storage elements |
| US 6,009,256 (Axis/Cadence, 1997), read in part | The clock enable reaches the registers before the data | Hardware emulation; no sorting found in the part read |
| Verilator internals, read in part | Dependency order, loops cut and repeated | No order by clock distance found |
| cpu-lego issue 44 (2026-10-05), a plan | Finds latches and flops in gate loops by proof; clock inputs are marked by the user, as here | Turns them into flop elements; evaluation order left to another issue |
| Unit-delay simulation (standard practice) | One equal delay per gate removes these races | Distance from the clock is the arrival time of the clock edge in that model, so our order is a fixed, one-pass form of a known idea |

Not found: storage gates themselves sorted by distance from the clock, or a test of such an order over many gate-built flops. This is not proof that nobody did it. Not read: Sun's claims, COSMOS, HSS, SSIM.

**Ravel-XL** (Riepe, Marques-Silva, Sakallah, Brown, TVLSI 4(1), 1996; relevant parts read 2026-12-30). **Closest on ordering storage:** the code for each latch or flop, with the logic in front of it, is placed in an order that follows the clock phases, sorted by the time of their latching edges (p. 117). Differences from ours: latches and flops are ready-made parts ("synchronizers"), the user gives the full clock schedule, the order is by phase and not by distance inside one clock, gated clocks are supported only in a limited way, and it says circuits with asynchronous feedback "cannot be levelized" (p. 114; it cites LECSIM for repeating until stable). So **do not claim that ordering latches by the clock is new**; the part not found is doing it for the gates inside latches built from plain gates.

**Safe wording:** "Evaluating clock logic first is known. We extend the order to the gates inside latches built from plain gates, sorted by distance from the clock, and measure it."

"Clock logic before data logic" is therefore **not new**. Not found: an order for flops built from plain gates with their loops, checked over many flop designs.

**New as far as we found:** the comparison over 17 flop designs, the exact order condition for the 7474 pair, the fixes that fail and on which design, and the same circuits with only their lines reordered in Verilator.

**To do before submission:** add BibTeX entries for DigiSim, the vlang paper and Eichelberger.

### 0.9 Many tests at once in one register (2026-12-31)
For the 512-row method (`Design_Notes.md` section 6). A web search, not a full review. No direct match was found for the whole combination.

| Work | What it does | Difference as far as known | Read |
|---|---|---|---|
| **PARIS**, Gouders and Kaibel, ICCAD 1991, pages 542-545 | 32 **consecutive patterns of one sequence** in a word; flop values are guessed, then repeated until they stop changing. Three parts: before, inside and behind the feedback | Our bits are independent tests, so nothing is guessed. Real flops, one clock. Its three parts are the ancestor of our optional partition | Through Nair's thesis (Virginia Tech 1994); original not obtained |
| **HOPE2**, Lee, dissertation, Virginia Tech 1993 | Fault copies in a word, **asynchronous circuits**, loops repeated until they settle. Says its results are wrong when a flop's clock path is slower than its data path (p. 86): **that is our limitation in `Design_Notes.md` 6.4** | Latches of plain gates are found and replaced by a flop first | Relevant pages (OCR) |
| Maurer, "Levelized Simulation" (course text, chapter 2, p. 17) | "It is possible to pack several tests into a single word", one sorted pass | Loops cut and repeated in another section, not joined with packing | Almost in full |
| ABC `giaSim`; `gatetime` | One bit per independent sequence, one sorted pass per clock step | Refuse loops of plain gates | Source |
| RTLflow, ICPP 2022 | Many independent stimuli at once on a GPU, RTL | Not one bit per test | In part |
| Kochte et al. 2010 | On a GPU, a full sorted pass beat event-driven. **Says widening pattern-parallel simulation alone "does not yield sufficient benefits"; answer this in any paper.** Our data for the answer: useful share and row lengths, `Design_Notes.md` 6.4b | Fault simulation, combinational; no count of events against word width | In full (authors' copy, 2027-01-01) |
| Ishiura, Ito and Yajima, IEEE TCAD 9(8), 1990 | "Dynamic two-dimensional parallel simulation" on a vector computer; may be close to our long rows | Fault simulation | **Not read. Read before any claim about row length** |
| Abramovici 1990, pp. 139, 156 | A gate runs if any bit changed, and all W tests are computed ("wasted computations"); a full pass wins when W > 1/activity | Textbook rule; our marking is this rule | Those pages |
| arXiv 2612.07223 | AVX-512 for combinational logic | No flops | Search result |
| A pull request for a simulator in Rust | Levelized, 64 tests at once | No waves for latches seen | Search result |

**Do not claim:** running many tests in one register, marking a gate if any test changed, repeating words until they settle, sorted sweeps, doing loop-free parts once, switching between two methods, or treating flops as the place where loops break.

**Not found (say "to our knowledge"):** independent tests in wide words on latches built from plain gates that are run as they are; choosing waves or sweep by checking a circuit for gate loops and flop-made clocks; the measured useful share of a gate run from 64 to 512 tests; row length against cache size for event-driven simulation.

**How waves and sweeps work with many tests (theory; the work itself is for later).**
* *Waves* are unit-delay simulation: every gate looks at old values, then all change together. A late clock stays late, so the order of clock and data is kept. A gate runs if any of the tests changed, and the slowest test sets the number of waves.
* *A sweep* gives logic no delay. It visits every gate once, in order, and is right when no gate loop exists and no flop makes a clock.
* A test that is already settled is not disturbed by further waves: same inputs, same outputs. So each bit should end where its own single run ends (our reasoning, to be tested).
* A test that never settles keeps the whole word running. It needs a limit and a run of its own.

### 0.10 `propagate()` against its closest relatives (2027-01-02)
Each rule was written as a small program from the source and run on the same circuits. Details: `Audit.md`.

| Rule | Decides | Cancels | Against `propagate()` |
|---|---|---|---|
| Two-pass unit delay (Abramovici, Alg. 3.2) | after the whole wave | nothing | Strict unit delay |
| One-pass (Alg. 3.4; the idea is Ulrich 1969) | on arrival | a change due at the same time | Same results as two-pass in 2.28M circuits |
| Schilp and Maurer 1996 | on arrival | inside one time slot; two changes of one gate can wait (Lemma 1) | Same results as the two above |
| Bryant 1981 ("pseudo unit delay"); Icarus with zero delay works this way | at the gate's turn | a change that is gone by the turn | Also settles latches that unit delay cannot; order-dependent |
| `propagate()` | on arrival | inside one wave, **and a change due now while its gate still waits in line** | One mark per gate, never more than one change waiting |

**Finding races by simulation** (for the race warning; known from search summaries, not read): Eichelberger 1965; Seger and Brzozowski 1988, "An optimistic ternary simulation of gate races". Running a model in several event orders is proposed for Icarus (issue 1882). Comparing several modes of one engine was not found.

The last cancel is the one difference in rule. Its price is known: results can depend on the line order, which Abramovici (p. 68) calls "unacceptable". On loop-free circuits no rule was ever wrong and order never mattered.

---

### 0.11 Finding latches from the loops (2027-01-02)

Our method (`Sweep_Methods.md` 22.6b, 2026-12-28): start only from the wires that point backwards in the gate order, take out the shortest loops first, continue the sort, repeat. **Each of the three ideas is known on its own.** "Not found" means in these searches.

| Source | The same | Different from ours | How far read |
|---|---|---|---|
| **US 7,073,141** (Intel, filed 2003, granted 2006). **Closest on the order** | The loop search "may begin, for example, from one or more shortest loops". A latch that is found is replaced by a state element, so that "a further iteration of loop finding" filters out the longer loops through it | Transistor groups, for verification. Loops are found by a depth-first search over "all or substantially all possible loop paths"; no start from backward wires, no gate order for simulation | Loop part and claims 1-26; the claims read do not name "shortest first" |
| **US 6,848,090** (Cadence, filed 2001; also in 0.8). **Closest on the start** | Loops are cut by a delay while the circuit is put in order, and the latch search then looks only at those cuts | Transistor groups. No shortest loops first found | Parts on ordering and latch search |
| **cpu-lego issue 22** (2026-10-05, a plan). **Closest as a whole** | Gate level. Finds the loop groups (SCC), takes the short loops in them, cuts, finds the groups again, repeats until nothing changes | Short loops have a fixed limit of 16 nets. No start from backward wires | Whole issue; code not read |
| US 7,246,334 (National Semiconductor, granted 2007) | One storage node per "minimal combinatorial loop" | One depth-first pass, then tests on each loop. "Minimal" is not a search by length; not repeated | Procedures 1-3, parts of the rest |
| US 6,601,221 (Altera; also in 0.8) | Removes everything that is not on a loop, then looks for a latch and a flop around it | Fixed shapes (4 and 12 gates), for design warnings | Loop part |
| US 6,493,648 | Latches inferred from feedback in a gate netlist | Follows one net at a time, made from HDL code | Parts |
| Shih, Kovijanic and Razdan, ICCD 1990 | SCCs, then loops cut again and again | Flops and latches are already known | Abstract only |
| LECSIM; Fsimac 2000 | LECSIM keeps short flop loops as blocks. Fsimac cuts where a gate has a higher level than the gate it feeds | LECSIM breaks the long loops first | See 0.3b and 0.8 |

* **Not found:** all three together, at gate level, used to order gates for a simulator. This is not proof that nobody did it. Not read: Hudli and Hudli 1994 ("Finding small feedback vertex sets for VLSI circuits"), the papers that cite the Intel patent.
* **Safe wording:** "Starting from the shortest loops and removing each latch before searching again is known (US 7,073,141), and so is starting from the cut feedback wires (US 6,848,090). We combine the two at gate level to order the gates of a simulator, and measure it." Do not write "new" or "first".
* What is ours to show is the measurement: the same latch gates as the full search in 218,262 small tests and on 58 real circuits, in about a ninth of the time (0.6 s against 5.2 s, Python).

### 0.12 Sweep for the ordinary logic, waves for the latches (searched 2026-12-30)

Matters for the author's later idea (`Design_Notes.md` 6.6). **The general idea is known; do not claim it.**

| Source | What it has | How far read |
|---|---|---|
| US 6,466,898 | The compiler splits a design into event-driven and cycle-based regions; the user says which | Relevant parts |
| Guo et al., DAC 2023 | Levelized logic, edges inside sequential cells removed. Library cells, not loose gates | Method part |
| GL0AM, ICCAD 2024 | Registers and clock gates first without delay, then the combinational gates | README and abstract |
| US 4,937,770 | Levelized logic, then latches; gated clocks allowed | Searched for key words only |
| Chatterjee et al., GCS, TODAES 2011 | Event-driven between groups of gates, all gates inside a group | Parts |

Not found: latches and flops made of loose gates, found by the simulator itself, run in waves while the rest is swept; and choosing per circuit when a flop makes a clock. This is not proof that nobody did it.

## 5. Ready-to-Cite Bibliography (BibTeX Format)

```bibtex
% Verified against Crossref on 2026-10-21 (title, authors, venue, year, pages, DOI) unless marked otherwise.
% Content of the cited works was NOT read unless the note says so.

@book{abramovici1990digital,
  author    = {Miron Abramovici and Melvin A. Breuer and Arthur D. Friedman},
  title     = {Digital Systems Testing and Testable Design},
  publisher = {Computer Science Press (W. H. Freeman)},
  year      = {1990},
  isbn      = {0-7167-8179-4},
  note      = {IEEE Press reprint 1994, doi:10.1109/9780470544389}
}

@article{malik1994analysis,
  author  = {Sharad Malik},
  title   = {Analysis of Cyclic Combinational Circuits},
  journal = {IEEE Transactions on Computer-Aided Design of Integrated Circuits and Systems},
  volume  = {13}, number = {7}, pages = {950--956}, year = {1994},
  doi     = {10.1109/43.293952}
}

@inproceedings{shiple1996combinational,
  author    = {Thomas R. Shiple and Vigyan Singhal and Robert K. Brayton and Alberto L. Sangiovanni-Vincentelli},
  title     = {Analysis of Combinational Cycles in Sequential Circuits},
  booktitle = {Proceedings of the IEEE International Symposium on Circuits and Systems (ISCAS)},
  volume    = {4}, pages = {592--595}, year = {1996},
  doi       = {10.1109/ISCAS.1996.542093}
}

@inproceedings{edwards2003making,
  author    = {Stephen A. Edwards},
  title     = {Making Cyclic Circuits Acyclic},
  booktitle = {Proceedings of the 40th ACM/IEEE Design Automation Conference (DAC)},
  pages     = {159--162}, year = {2003},
  doi       = {10.1145/775832.775874},
  note      = {Read 2026-10-22: synthesis of an equivalent acyclic circuit; context only.}
}

@inproceedings{riedel2003synthesis,
  author    = {Marc D. Riedel and Jehoshua Bruck},
  title     = {The Synthesis of Cyclic Combinational Circuits},
  booktitle = {Proceedings of the 40th ACM/IEEE Design Automation Conference (DAC)},
  pages     = {163--168}, year = {2003},
  doi       = {10.1145/775832.775875}
}

@inproceedings{beamer2020exploiting,
  author    = {Scott Beamer and David Donofrio},
  title     = {Efficiently Exploiting Low Activity Factors to Accelerate {RTL} Simulation},
  booktitle = {Proceedings of the 57th ACM/IEEE Design Automation Conference (DAC)},
  pages     = {1--6}, year = {2020},
  doi       = {10.1109/DAC18072.2020.9218632},
  note      = {Read in full, 2026-12-23.}
}

@article{ulrich1969exclusive,
  author  = {Ernst G. Ulrich},
  title   = {Exclusive Simulation of Activity in Digital Networks},
  journal = {Communications of the ACM},
  volume  = {12}, number = {2}, pages = {102--110}, year = {1969},
  doi     = {10.1145/362848.362870}
}

@inproceedings{surkolay2000fsimac,
  author    = {Susmita Sur-Kolay and Marly Roncken and Ken Stevens and Parimal Pal Chaudhuri and Rob Roy},
  title     = {{Fsimac}: a fault simulator for asynchronous sequential circuits},
  booktitle = {Proceedings of the Ninth Asian Test Symposium},
  pages     = {114--119}, year = {2000},
  doi       = {10.1109/ATS.2000.893612},
  note      = {Title, authors, pages and DOI from Crossref, 2026-12-23. Section 4 (feedback identification) read.}
}

@inproceedings{guo2023general,
  author    = {Zizheng Guo and Zuodong Zhang and Xun Jiang and Wuxi Li and Yibo Lin and Runsheng Wang and Ru Huang},
  title     = {General-Purpose Gate-Level Simulation with Partition-Agnostic Parallelism},
  booktitle = {2023 60th ACM/IEEE Design Automation Conference (DAC)},
  pages     = {1--6}, year = {2023},
  doi       = {10.1109/DAC56929.2023.10247907},
  note      = {Verified on Crossref, 2026-12-23. Loop and levelization parts read.}
}

@inproceedings{dahlgren1996oscillation,
  author    = {Peter Dahlgren},
  title     = {Oscillation control in logic simulation using dynamic dominance graphs},
  booktitle = {Proceedings of the 33rd Design Automation Conference (DAC)},
  pages     = {155--160}, year = {1996},
  doi       = {10.1145/240518.240547},
  note      = {From Crossref, 2026-12-23; Read in full.}
}

@misc{chen2025gsim,
  author    = {Lu Chen and Dingyi Zhao and Zihao Yu and Ninghui Sun and Yungang Bao},
  title     = {{GSIM}: Accelerating {RTL} Simulation for Large-Scale Designs},
  year      = {2025}, eprint = {2508.02236}, archivePrefix = {arXiv},
  note      = {DAC 2025, pp. 1--7, doi:10.1109/DAC63849.2025.11133142. Almost all read.}
}

@inproceedings{wang1990lecsim,
  author    = {Zhicheng Wang and Peter M. Maurer},
  title     = {{LECSIM}: A Levelized Event Driven Compiled Logic Simulator},
  booktitle = {Proceedings of the 27th ACM/IEEE Design Automation Conference (DAC)},
  pages     = {491--496}, year = {1990},
  doi       = {10.1145/123186.123349},
  note      = {Read in full: the DAC paper and the tech-report version (Z. Wang, USF VCAPP Lab Technical Report DA-19, 1988).}
}

@article{szygenda1975digital,
  author  = {Stephen A. Szygenda and Edward W. Thompson},
  title   = {Digital Logic Simulation in a Time-Based, Table-Driven Environment},
  journal = {Computer},
  volume  = {8}, number = {3}, pages = {24--36}, year = {1975},
  doi     = {10.1109/C-M.1975.218898},
  note    = {Part of a two-part series; the second part is pp. 38--49 (doi:10.1109/C-M.1975.218900). State which part is cited.}
}

@article{bryant1984switch,
  author  = {Randal E. Bryant},
  title   = {A Switch-Level Model and Simulator for {MOS} Digital Systems},
  journal = {IEEE Transactions on Computers},
  volume  = {C-33}, number = {2}, pages = {160--177}, year = {1984},
  doi     = {10.1109/TC.1984.1676408}
}

@inproceedings{chilimbi1999cache,
  author    = {Trishul M. Chilimbi and Mark D. Hill and James R. Larus},
  title     = {Cache-Conscious Structure Layout},
  booktitle = {Proceedings of the ACM SIGPLAN Conference on Programming Language Design and Implementation (PLDI)},
  pages     = {1--12}, year = {1999},
  doi       = {10.1145/301618.301633},
  note      = {Abstract and introduction read 2026-10-22 (ccmorph, ccmalloc; 28-194\% on Olden).}
}

@inproceedings{chilimbi1999definition,
  author    = {Trishul M. Chilimbi and Bob Davidson and James R. Larus},
  title     = {Cache-Conscious Structure Definition},
  booktitle = {Proceedings of the ACM SIGPLAN Conference on Programming Language Design and Implementation (PLDI)},
  pages     = {13--24}, year = {1999},
  doi       = {10.1145/301618.301635}
}

@article{burch2002logisim,
  author  = {Carl Burch},
  title   = {Logisim: A Graphical System for Logic Circuit Design and Simulation},
  journal = {Journal on Educational Resources in Computing (JERIC)},
  volume  = {2}, number = {1}, pages = {5--16}, year = {2002},
  doi     = {10.1145/545197.545199},
  note    = {Full title confirmed (Crossref subtitle).}
}

@misc{neemann2016digital,
  author       = {Helmut Neemann},
  title        = {Digital: A digital logic designer and circuit simulator},
  year         = {2016},
  howpublished = {\url{https://github.com/hneemann/Digital}},
  note         = {Open-source software (GPL-3.0); evaluation model documented in the class comment of core/Model.java; version 0.31 checked}
}

@misc{verilator_veripool,
  author       = {Wilson Snyder and contributors},
  title        = {Verilator},
  howpublished = {\url{https://www.veripool.org/verilator/}},
  note         = {Software. Verilator has no peer-reviewed paper; the author's talks are listed at veripool.org/papers. State the version used (the installed one: run verilator --version).}
}

@inproceedings{acton2014data,
  author    = {Mike Acton},
  title     = {Data-Oriented Design and {C++}},
  booktitle = {CppCon 2014 (keynote)},
  year      = {2014},
  note      = {Talk; existence verified, content not transcribed here}
}

% --- added 2026-10-21 (prior art found during the audit) ---

@misc{maurer1999patent,
  author       = {Peter M. Maurer},
  title        = {System and method for digital simulation of an electrical circuit},
  howpublished = {US Patent 5,856,933 (filed 1997-04-28, granted 1999-01-05); divisional US 6,131,081 (filed 1998-12-16, granted 2000-10-10)},
  note         = {Expired. Read on Google Patents: per-gate counting of dominant inputs, deferred output inversion, XOR/XNOR/NOT/BUFFER by input-change events.}
}

@inproceedings{maurer2000masks,
  author    = {Peter M. Maurer},
  title     = {Logic Simulation Using Networks of State Machines},
  booktitle = {Proceedings of Design, Automation and Test in Europe (DATE)},
  pages     = {674--678}, year = {2000},
  note      = {Read in full, 2027-01-02.}
}

@techreport{bryant1981switch,
  author      = {Randal E. Bryant},
  title       = {A Switch-Level Simulation Model for Integrated Logic Circuits},
  institution = {MIT Laboratory for Computer Science},
  number      = {MIT-LCS-TR-259}, year = {1981},
  note        = {Read in part: pp. 153--161, 169--178.}
}

@inproceedings{maurer2000event,
  author    = {Peter M. Maurer},
  title     = {Event Driven Simulation without Loops or Conditionals},
  booktitle = {Proceedings of the IEEE/ACM International Conference on Computer Aided Design (ICCAD)},
  pages     = {23--26}, year = {2000},
  doi       = {10.1109/ICCAD.2000.896445},
  note      = {Read in full 2026-10-21; see section 0.5.}
}

@techreport{shiple2002logical,
  author      = {Thomas R. Shiple and Robert K. Brayton and G{\'e}rard Berry and Alberto L. Sangiovanni-Vincentelli},
  title       = {Logical Analysis of Combinational Cycles},
  institution = {Electronics Research Laboratory, University of California, Berkeley},
  number      = {UCB/ERL M02/21}, year = {2002}, month = jun,
  note        = {Open copy at www2.eecs.berkeley.edu/Pubs/TechRpts/2002/ERL-02-21.pdf. Relevant sections read 2026-10-21: ternary simulation converges in at most m steps; Malik's algorithm within k rounds (k feedback vertices); Brzozowski--Seger transient bound (2^m-2)D.}
}

@inproceedings{wang2025epics,
  author    = {Mingjun Wang and Hui Wang and Jianan Mu and Xinyu Zhang and Bin Sun and Yihan Wen and Zizhen Liu and Feng Gu and Jun Gao and Shengwen Liang and Jing Ye and Xiaowei Li and Huawei Li},
  title     = {{EPICS}: Efficient Parallel Pattern Fault Simulation for Sequential Circuits via Strongly Connected Components},
  booktitle = {Proceedings of the 62nd ACM/IEEE Design Automation Conference (DAC)},
  pages     = {1--7}, year = {2025},
  doi       = {10.1109/DAC63849.2025.11132928},
  note      = {Metadata from Crossref. Only title and abstract seen.}
}

@misc{ghdl_docs,
  title        = {{GHDL} Documentation: Simulation and Runtime},
  howpublished = {\url{https://ghdl.github.io/ghdl/using/Simulation.html}},
  note         = {Option --stop-delta, default 5000 delta cycles.}
}

@phdthesis{fleurkens1996escape,
  author = {J. W. G. (Hans) Fleurkens},
  title  = {Interactive Modelling and Simulation of Heterogeneous Systems},
  school = {Eindhoven University of Technology},
  year   = {1996},
  doi    = {10.6100/IR456563},
  note   = {ESCAPE. Read in full 2026-10-21. Thesis statement 3: interactive design/simulation need not cost simulator performance.}
}

@misc{teiche2019simd,
  author       = {Alex S. Teiche},
  title        = {Heterogeneous Logic Gate Simulation Using {SIMD} Instructions},
  howpublished = {US Patent 10,331,830 B1 (Apple Inc.)},
  year         = {2019},
  note         = {Filed 13 June 2016, granted 25 June 2019.}
}

@inproceedings{maurer1994inversion,
  author    = {Peter M. Maurer},
  title     = {The Inversion Algorithm for Digital Simulation},
  booktitle = {Proceedings of the IEEE/ACM International Conference on Computer-Aided Design (ICCAD)},
  pages     = {258--261}, year = {1994},
  doi       = {10.1109/ICCAD.1994.629776},
  note      = {Read in full 2026-10-21. Credits the counting algorithm to Schuler 1972.}
}

@inproceedings{schuler1972nand,
  author    = {D. Schuler},
  title     = {Simulation of {NAND} Logic},
  booktitle = {Proceedings of COMPCON 72},
  pages     = {243--245}, year = {1972}, month = sep,
  note      = {Not found online or in Crossref; cited as given in Maurer 1994. The origin of the counting algorithm.}
}

@article{maurer1993shadow,
  author    = {Peter M. Maurer},
  title     = {The Shadow Algorithm: A Scheduling Technique for Both Compiled and Interpreted Simulation},
  journal   = {IEEE Transactions on Computer-Aided Design of Integrated Circuits and Systems},
  volume    = {12}, number = {9}, pages = {1411--1413}, year = {1993},
  doi       = {10.1109/43.240088},
  note      = {Metadata verified on Crossref; not read.}
}

@inproceedings{maurer1996unit,
  author    = {W. J. Schilp and Peter M. Maurer},
  title     = {Unit Delay Simulation with the Inversion Algorithm},
  booktitle = {Proceedings of the IEEE/ACM International Conference on Computer-Aided Design (ICCAD)},
  pages     = {412--417}, year = {1996},
  doi       = {10.1109/ICCAD.1996.569831},
  note      = {Metadata verified on Crossref. Read in full.}
}

@inproceedings{maurer1996compiled,
  author    = {Peter M. Maurer},
  title     = {Is Compiled Simulation Really Faster Than Interpreted Simulation?},
  booktitle = {Proceedings of the 9th International Conference on VLSI Design},
  pages     = {303--306}, year = {1996},
  doi       = {10.1109/ICVD.1996.489615},
  note      = {Read 2026-10-22 (13-page manuscript copy). Interpreted Inversion Algorithm within a small factor of compiled, first results 10x+ sooner; no I-cache argument. Prior art for the turnaround trade-off (Claim 8).}
}

@inproceedings{driesen1996direct,
  author    = {Karel Driesen and Urs H{\"o}lzle},
  title     = {The Direct Cost of Virtual Function Calls in {C++}},
  booktitle = {Proceedings of the 11th ACM SIGPLAN Conference on Object-Oriented Programming, Systems, Languages, and Applications (OOPSLA)},
  pages     = {306--323}, year = {1996},
  doi       = {10.1145/236337.236369},
  note      = {Full text in the papers folder; medians 5.2\% and 13.7\% re-checked 2026-10-22.}
}

@article{driesen1998accurate,
  author  = {Karel Driesen and Urs H{\"o}lzle},
  title   = {Accurate Indirect Branch Prediction},
  journal = {ACM SIGARCH Computer Architecture News (ISCA 1998)},
  volume  = {26}, number = {3}, pages = {167--178}, year = {1998},
  doi     = {10.1145/279361.279380}
}

@inproceedings{agrawal1989accuracy,
  author    = {Prathima Agrawal and R. Tutundjian and William J. Dally},
  title     = {Algorithms for Accuracy Enhancement in a Hardware Logic Simulator},
  booktitle = {Proceedings of the 26th ACM/IEEE Design Automation Conference (DAC)},
  pages     = {645--648}, year = {1989},
  doi       = {10.1145/74382.74496},
  note      = {Not read. Replaces the earlier entry that mixed this title with a 1990 TCAD citation. Cite only after reading.}
}

@article{agrawal1990hardware,
  author  = {Prathima Agrawal and William J. Dally},
  title   = {A Hardware Logic Simulation System},
  journal = {IEEE Transactions on Computer-Aided Design of Integrated Circuits and Systems},
  volume  = {9}, number = {1}, pages = {19--29}, year = {1990},
  doi     = {10.1109/43.45853},
  note    = {Not read.}
}

@inproceedings{clow2017pyrtl,
  author    = {John Clow and Georgios Tzimpragos and Deeksha Dangwal and Sammy Guo and Joseph McMahan and Timothy Sherwood},
  title     = {A Pythonic Approach for Rapid Hardware Prototyping and Instrumentation},
  booktitle = {27th International Conference on Field Programmable Logic and Applications (FPL)},
  pages     = {1--7}, year = {2017},
  doi       = {10.23919/FPL.2017.8056860},
  note      = {Verified on Crossref. Not read.}
}

@inproceedings{materzok2019digitaljs,
  author    = {Marek Materzok},
  title     = {{DigitalJS}: A Visual Verilog Simulator for Teaching},
  booktitle = {Proceedings of the 8th Computer Science Education Research Conference},
  pages     = {110--115}, year = {2019},
  doi       = {10.1145/3375258.3375272},
  note      = {Verified on Crossref (title "DigitalJS: a Visual Verilog Simulator for Teaching"). Not read.}
}
@thesis{savolainen2020comparison,
  author      = {Savolainen, Ville},
  title       = {Digital logic simulator comparison in educational purpose},
  type        = {Bachelor's thesis},
  institution = {University of Oulu},
  year        = {2020}
}

@misc{burghoorn2026vogls,
  author = {Burghoorn, Gijs and Buhan, Ileana and Batina, Lejla},
  title  = {Vogls: a Fast Interactive Full-timing Simulator for Pre-silicon Power Side-Channel Analysis},
  year   = {2026},
  note   = {arXiv:2607.15782. Design and results read.}
}

@inproceedings{skinner2020livesim,
  author    = {Skinner, Haven and Trapani Possignolo, Rafael and Wang, Sheng-Hong and Renau, Jose},
  title     = {{LiveSim}: A Fast Hot Reload Simulator for {HDLs}},
  booktitle = {ISPASS},
  pages     = {126--135}, year = {2020},
  doi       = {10.1109/ISPASS48437.2020.00028},
  note      = {Read in full.}
}

@inproceedings{hallsby2026repl,
  author    = {Hallsby, Karl and Dinda, Peter},
  title     = {Hardware Deserves a {REPL}},
  booktitle = {LATTE},
  year      = {2026}
}
```

---

## 6. Draft "Related Work" section (rewritten 2026-10-22)

The task of `Sweep_Methods.md` section 18 was closed on 2026-12-31, so the sweep sentences describe today's `sweep()`. Add a paragraph on simulators that run many patterns at once (0.9) when the 512-row method is built. Citations marked "not read" must be read before submission.

> ### Related Work
>
> **Event-driven and levelized simulation.** Event-driven gate simulation goes back to Ulrich's selective trace \cite{ulrich1969exclusive}: only a small fraction of elements is active at once, activity travels in waves from active elements to their destinations, and a per-element schedule marker prevents double scheduling. Levelized compiled simulation evaluates every gate in topological order and is fast when activity is high; LECSIM combines levelized order with event scheduling, but must find strongly connected components and break feedback paths before it can levelize, iterates feedback blocks under a fixed cap, and names parse and compile time as one of its two major problems \cite{wang1990lecsim}. Maurer showed that a fixed, interpreted engine can run within a small factor of its compiled form while giving first results an order of magnitude sooner \cite{maurer1996compiled}. Modern compiled simulators such as Verilator \cite{verilator_veripool} and activity-aware generators such as ESSENT \cite{beamer2020exploiting} occupy the high-throughput end. Darion keeps a levelized walk (`sweep`) and an event-driven wave engine (`propagate`) over one array; back edges found at run time are handed from the first to the second, a test LECSIM already used.
>
> **Counting-based gate evaluation.** Counting the inputs at a gate's dominant value is classical \cite{schuler1972nand}; Maurer's Inversion Algorithm processes AND/NAND/OR/NOR by such a count, XOR/XNOR/NOT/BUFFER by input changes alone, defers output inversion, and removes net values \cite{maurer1994inversion, maurer1999patent}. His EVCF technique then removes state-testing code by holding all state in code addresses, an idea he motivated by virtual-function dispatch replacing type codes \cite{maurer2000event}. Counting also covers XOR through the parity of the ones-count, a textbook exercise \cite{abramovici1990digital}, and one count can be tested with masks \cite{maurer2000masks}. Teiche evaluates mixed gate types branch-free in compiled SIMD code by summing inputs and indexing a table or counting bits \cite{teiche2019simd}. SIMA keeps one incrementally maintained count of inputs equal to a seed value, and evaluates all eight elementary gates by one masked AND and an inversion bit, with a type-agnostic edge update and every gate's value kept for observation. The ingredients are known; we did not find them combined into one stored count and three constants per gate that give the output value of all eight types inside an event-driven loop.
>
> **Dispatch and data layout.** The cost of virtual calls and its dependence on indirect-branch prediction are well studied \cite{driesen1996direct, driesen1998accurate}, and so is cache-conscious layout of pointer structures \cite{chilimbi1999cache, chilimbi1999definition}. On current out-of-order cores we measure the trade-off Maurer argued for in the opposite direction: per-gate indirect dispatch, not type decoding, dominates the cost of an event-driven gate engine, and an ablation attributes most of the roughly 2x gap between an object-graph engine and a flat one to dispatch and the evaluation rule, with layout mattering mainly when memory is scattered and exceeds the last-level cache.
>
> **Zero-delay feedback.** Cyclic circuits are analysed with ternary simulation and related methods, for which linear step bounds are known, while binary settling has only an exponential general bound \cite{shiple2002logical, malik1994analysis}; synthesis can also remove cycles \cite{edwards2003making}. Simulators stop zero-delay loops with a fixed iteration limit, usually with an error: Verilator's `--converge-limit`, GHDL's `--stop-delta` \cite{ghdl_docs}, Logisim's 1,000-step default \cite{burch2002logisim} and Digital's 1,000 micro-steps \cite{neemann2016digital} (commercial defaults were not verified). A limit from the network size was already suggested by Bryant \cite{bryant1981switch}, without a formula, to halt the simulation. Darion derives the limit from the live size of the netlist, maintained in constant time under editing; the limit never fires on acyclic logic, certifies a traversed loop when it does, and hands the remaining activity to timed simulation instead of stopping.
>
> **Interactive and programmatic tools.** Logisim \cite{burch2002logisim}, Digital \cite{neemann2016digital} and DigitalJS \cite{materzok2019digitaljs} are interactive, visual simulators aimed at teaching; PyRTL \cite{clow2017pyrtl} and cocotb make hardware simulation programmable from Python. ESCAPE \cite{fleurkens1996escape} embedded an event-driven simulator in an editor with incremental model updates and an API, and already argued that interactivity need not cost simulator performance. Darion follows that goal at gate level on modern hardware: a load measured in milliseconds, an API that reads any gate, a changed-gate queue whose cost we measure, and throughput that we report against Icarus Verilog and Verilator as reference points rather than competitors.
