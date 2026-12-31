# Papers

PDFs for the literature review. **The PDFs are not in git** (`.gitignore`): the repository is public and most of them belong to their publishers. This list is in git.

What each paper means for our claims: `../Related_Works.md`, section 0.

## Here

| File | What it is for | Read |
|---|---|---|
| `1996-dahlgren-oscillation-control.pdf` | Finding and stopping oscillating loops; even and odd loops | Yes |
| `1990-wang-lecsim.pdf` | Closest old work to our sweep | Yes |
| `2020-beamer-essent.pdf` | Main modern work on skipping idle logic | Yes |
| `2020-skinner-livesim.pdf` | Closest work on speed after an edit: recompiles only the changed module | Yes |
| `2026-burghoorn-vogls.pdf` | Fast simulator that also calls itself interactive; closest wording to our goal | Design and results |
| `2026-hallsby-hardware-repl.pdf` | Argues that slow feedback is the main problem in hardware design | First half |
| `2009-chatterjee-gcs.pdf` | Gate groups and truth tables on GPUs | Relevant parts |
| `2025-chen-gsim.pdf` | Closest to our bitmap sweep: active bits, topological order, skipping idle groups | Evaluation parts |
| `2000-surkolay-fsimac.pdf` | Finds loops by level, as we do | Section 4 |
| `2023-guo-partition-agnostic-gls.pdf` | Fast gate-level simulation with flop loops, CPU and GPU | Loop and level parts |
| `2002-shiple-combinational-cycles.pdf` | How many rounds a loop needs to settle | Relevant sections |
| `2003-edwards-cyclic-acyclic.pdf` | Turning circuits with loops into circuits without | Yes |
| `2006-neiroukh-cyclic-analysis.pdf` | Same topic, one loop group at a time | Main parts |
| `2008-neiroukh-cyclic-transform.pdf` | Longer version of the 2006 paper | No |
| `2020-savolainen-simulator-comparison.pdf` | Logisim against CircuitVerse for teaching (bachelor's thesis); features only, no speed measured | Yes |
| `2023-wang-issie-simulator-report.pdf` | Speeding up a visual circuit simulator (student report) | Skimmed |
| `1991-patent-5062067-fenced-evaluation.pdf` | Levelized simulation, feedback group as one block | Relevant parts |
| `1998-patent-5784593-process-levelization.pdf` | Breaking loops, repeating with a limit | Relevant parts |
| `2001-patent-6223141-levelized-netlist.pdf` | Levelized netlist simulation | Skimmed |
| `2006-patent-7076416-design-nodes.pdf` | Clock logic first in the order | Relevant parts |
| `1996-riepe-ravel-xl.pdf` | Ravel-XL (TVLSI 1996): latches ordered by clock phase, as ready-made parts | Relevant parts (ordering, latches, feedback, limits) |

The patent PDFs are scans without text. Google Patents has the text.

## To find

Most useful first. "Free" means it opens in a normal browser; automatic downloads are blocked there.

| # | Paper | Why | Where |
|---|---|---|---|
| 0 | **Gouders and Kaibel, PARIS, ICCAD 1991, pages 542-545** | **Closest work to the 512-row method (current task): many patterns at once on sequential circuits; only the abstract was read** | Library: search the title on IEEE Xplore |
| 1 | Wang et al., EPICS, DAC 2025 | Loop groups in sequential circuits; only the abstract was read | University library: <https://doi.org/10.1109/DAC63849.2025.11132928> |
| 2 | Maurer, report DA-14 on cyclic circuits, University of South Florida, 1991 | Loops in levelized simulation | Search by title or number; may only exist on request |
| 3 | Dahlgren, VLSI Test Symposium 1997 | Follow-up to the 1996 paper | Library: <https://doi.org/10.1109/VTEST.1997.599460> |
| 4 | Zhou et al., activity-aware partitioning for event-driven RTL simulation, DAC 2026 | Newest work on activity | Free: <https://doi.org/10.1145/3770743.3803973> |
| 5 | Dart, DAC 2026 | Newest work on simulation speed | Free: <https://doi.org/10.1145/3770743.3804258> |
| 6 | Zhang, Ren and Khailany, GL0AM, ICCAD 2024 | Gate-level simulation on GPUs | Free: <https://doi.org/10.1145/3676536.3676675> |
| 7 | Chatterjee, DeOrio and Bertacco, "Gate-level simulation with GPU computing", ACM TODAES 16(3), 2011 | Gate-level, evaluates gates in groups | Search the title on ACM; free access not checked |
| 8 | Lin and Jou, feedback vertex sets, ICCD 1999 and TCAD 2000 | Cutting loops with few cuts | Library: <https://doi.org/10.1109/ICCD.1999.808567>, <https://doi.org/10.1109/43.833199> |
| 9 | Malik, "Analysis of cyclic combinational circuits", TCAD 1994 | Cited, read only second-hand | Library: <https://doi.org/10.1109/43.293952> |
| 10 | Maurer, "The Shadow Algorithm", TCAD 1993 | Scheduling, cited but not read | Library: <https://doi.org/10.1109/43.240088> |
| 11 | Abramovici, Breuer and Friedman, *Digital Systems Testing and Testable Design*, simulation chapter | Standard textbook, cited but not read | Library |

**Already read, but the PDFs are on another computer.** Copy the old `darion_research_papers` folder here: Ulrich 1969, LECSIM (report), Maurer 1994, 1996 and 2000, both Chilimbi 1999 papers, Driesen and Hölzle 1996, Fleurkens 1996.

Cited but not read, low priority: Burch 2002 (Logisim), DigitalJS 2019, Driesen and Hölzle 1998.

Not needed: Bryant 1984, Szygenda and Thompson 1975, Riedel and Bruck 2003, Shiple et al. 1996, Maurer's unit-delay paper of 1996, Agrawal and Dally 1989 and 1990.

## Adding a paper

Save it as `year-firstauthor-topic.pdf`, move its row from "To find" to "Here", then read it and update `../Related_Works.md`.
