# Gate order and back edges: every route on the same circuits (2026-12-30)
`gate_order_routes.csv`: 21 routes and `propagate()` alone. `gate_order_growth.csv`: time of `optimize()` as circuits double in size. Made by `scratch/2026-12-30-all-routes` (local; `table.py` writes both files). C++ copy of the engine, `reactor/` unchanged.

**Columns.** `sort_time_vs_today`: time of the whole `optimize()`, geometric mean over 58 real circuits, today = 1. `wrong_*`, `right_percent`: circuits that give a wrong value where a value is expected, out of 8,624 and 7,927 where every Icarus run with random gate delays agrees with the expected answer. `flips_at_power_up`, `still_flipping_at_end`: circuits (of all 16,551) that do not settle there; not counted as wrong. `strict_*`: the earlier rule, see below. `computers_wrong_of_19`: 15 small computers, tv80 and RISC-V systems, 4 multiply-accumulate circuits. `speed_*`: against `propagate()` alone (over 1 is faster); the computers against its faster layout. `real_*`: 57 real circuits, 8 of them over 50k gates.

**What counts as wrong (changed 2026-12-30).** When `propagate()` reaches its wave limit, the engine puts the waiting gates into the timed queue and the app goes on with them in the background. The first measurement did not run that queue and called every such circuit wrong (`strict_*`). Most of them were latches that nobody had written yet, where Icarus says X. Now the queue runs after every input change (at most 20 events per gate) and only the expected values are compared. With 100 events per gate no route changes by more than 1 circuit, so a difference of 1 means nothing. The strict counts were made again in the same run and are the same as before. The computers and the speed columns were not run again.

**Growth.** `flops`: ordinary design. `tangle`: 1% of the wires go back at random. `rings`: loops that all have another length. `gave_up`: the loop search reached its limit and today's order stays.

**Limits of the data.**
- One machine (Ryzen 7 9700X), 1 to 4 timing repeats per route and circuit, no error bars. Differences of a few percent mean nothing.
- The accuracy circuits are random or made by us, and both sets were looked at while the design was chosen. A last set that nobody has seen is still needed.
- Circuits whose answer depends on the gate delays are left out.
- "split A 76 wrong" in earlier notes (strict rule) is another route: it switches to the new order with `propagate()` when a flop makes a clock. Here split A runs on every circuit.
- `rv_pipe_cg` with "waves at once, everywhere" was timed once, in a run of its own.
- "Today + waves at once, everywhere" differs slightly from the Python-side model of the same idea (2,497 / 2,324 against 2,536 / 2,351). Not traced. "Sweep again" and "jump back" on today's order agree exactly.

## Added 2026-12-31
- `gate_order_later.csv`: orders made after the table above, on the same 16,551 circuits with the same rule. The 1 circuit left with the final design has no fixed answer. `optimize()` was not timed for these three.
- `gate_order_first_round.csv`: the orders of 2026-12-28 (`Sweep_Methods.md` 22.6c): kinds of circuit, out of 570, with at least one wrong result. Another collection (271,373 circuits, only those where `propagate()` is right), so not comparable with the other files.
- `gate_order_final_check.csv`: four methods on the 212,460 new circuits of the final check (`scratch/2026-12-31-final-check/out/gen`). Counts every result that differs from the expected value, races included. All 2,518 of the final design were judged (0 real errors by the rule, 36 doubtful), and 400 of each other method (`Design_Notes.md` section 5).
- "current design" in the older files is the design of 2026-12-30 before its last changes, not the final design (`Design_Notes.md` section 5).

**Plain names used in the charts** (`research/figures/gate_order_tradeoff.py`, local):

| In these files | In the charts |
|---|---|
| today | Original order |
| no cut, topological from the nearest gate | Nearest to the clock goes next |
| clock path topological, logic after latches | Clock gates, latches, then logic |
| clock path topological | Clock gates before all latches |
| logic stored between the latches | Logic between the latches |
| logic after latches | Latches before the logic |
| no cut, by distance | Everything by clock distance |
| pairs only | Finds simple latches only |
| pairs through NOT/BUFFER (current design) | Finds latches through wires |
| loop search | Searches loops of any length |
| design of 2026-12-30 | Design of 30 December |
| final design | FINAL DESIGN |

# Many tests at once: every circuit at every row length (2027-01-01)
`row_length.csv`: 46 circuits with waves, the 31 without flops also with the plain sweep, 64 to 32,768 tests per gate. Made by `scratch/2027-01-01-all-rows` (local; heat maps and bar charts are there). Separate test programs, not the engine.

`ns_per_test`: time per test, mean of 2 rounds (`hyp` 1), the faster of two code styles. `values_mb`: memory for all gate values. `gate_runs_per_gate`: how often a gate ran per step. `round_gap_pct`: difference between rounds. `wrong`: wrong answers, 0 everywhere. ISCAS-89 circuits have flops built from gates.

Limits: one computer (Ryzen 7 9700X, 32 MB shared cache), one core, random inputs, loading and the checking of outputs not included.

# How each part of the simulator changed (2027-01-02)
`evolution.csv`: 50 steps in 8 parts, December 2025 to January 2027, from the git history. Drawn by `research/figures/evolution.py` (local).

`start`: date of `commit`, where the step first appears. `end`: when something else took its place; empty = in use today. `status`: `step` (later improved), `today`, `dropped` (given up). `known_as`, `known_source`: the known idea this part ended at, and where it was published; sources in `Related_Works.md`.

- **Papers came later.** The first paper named anywhere in the repository is in a commit of 2026-10-17 (Ulrich, Maurer, Bryant, LECSIM, Chilimbi). 43 of the 50 steps are older. This shows when the papers entered the project. It cannot show what the author had heard of before.
- "Clock-first order, bitmap" was made in `scratch/` from 2026-12-22 and written up in `8ae1dc2`; it never was in the engine.
- The reasons in `detail` come from the code and the commit messages. Speeds were not measured at the time.
- "Changed twice = loop" was run again on 2027-01-02 with the engine of `3e1ded0`: false alarm on a loop-free circuit of 3 gates, in one of two wiring orders (`scratch/2027-01-02-history/false_loop.py`, local).
