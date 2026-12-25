# Master test reports (Zen 5, Ryzen 7 9700X)

Full-engine reports from `tests/master_test.py`, one section per suite: memory footprint, load and compile time, wall-clock and speedup of rx-prop / rx-sweep / rx-oop / Icarus / Verilator, evaluation counts and PMU counters. The simulation tables of every suite were re-run on 2026-12-25 after an audit of the benchmark scripts (see the note in each section). Memory and load tables are from October.

Contents: ITC99, Opencores, DMA, EPFL, EPFL_large, ISCAS85, ISCAS89, Hyp.

## ITC99

**Execution Parameters:**
- **Target Suite / Path:** `tests/IWLS2005/itc99`
- **Circuits Benchmarked:** 21
- **Simulation Vectors (Phase 3):** 10,000 (Warmup: 10)
- **Verification Vectors (Phase 2):** 100
- **Hardware Profiler:** Linux `perf` kernel PMU counters
- **Sections 3 and 4 re-run 2026-12-25** (one run, Verilator 5.054, Icarus 13.0) after an audit of the benchmark scripts: every simulator now gets the same values on every input in every row, the same warm-up and the same clocks (checked on all circuits). Earlier Icarus times (before 2026-12-25) are wrong: the vector file was mirrored, so Icarus saw about a quarter of the clock edges and looked about 2x too fast. Every simulator ran the full 10,000 vectors. Sections 1 and 2 are from 2026-10-22.
- **Note (2026-10-22):** re-run after the Verilator library fix: Verilator now compiles `iwls_sequential_harness.verilator_gsclib()` (the cell library with its sequential UDPs as nonblocking modules), because Verilator 5.052 lowers the original UDP flops to blocking assignments, which is order-dependent and slow. Icarus uses the original library; Darion simulates every flop as the 10-gate NAND master-slave of `tests/src/DFFSR.json`, so the flop models differ between the three tools (not a same-netlist comparison). The previous report (blocking-UDP Verilator) is in git history.

---

### 1. Zero-Testbench Memory Footprint (Phase 1)

| Circuit | Gates | Cython Reactor | Pure Python | Icarus Verilog | Verilator C++ |
|:---|---:|---:|---:|---:|---:|
| b02.v | 52 | 0.53 MB (28.1 MB peak) | N/A | 0.38 MB (8.3 MB peak) | 0.70 MB (4.4 MB peak) |
| b01.v | 101 | 0.64 MB (28.2 MB peak) | N/A | 0.49 MB (8.4 MB peak) | 0.70 MB (4.4 MB peak) |
| b06.v | 100 | 0.71 MB (28.3 MB peak) | N/A | 0.57 MB (8.4 MB peak) | 0.70 MB (4.4 MB peak) |
| b08.v | 309 | 1.04 MB (28.6 MB peak) | N/A | 1.17 MB (9.1 MB peak) | 0.71 MB (4.4 MB peak) |
| b09.v | 331 | 1.22 MB (30.7 MB peak) | N/A | 1.33 MB (9.2 MB peak) | 0.69 MB (4.4 MB peak) |
| b10.v | 417 | 1.12 MB (28.7 MB peak) | N/A | 1.46 MB (9.3 MB peak) | 0.71 MB (4.4 MB peak) |
| b03.v | 549 | 1.47 MB (29.0 MB peak) | N/A | 1.81 MB (9.7 MB peak) | 0.74 MB (4.4 MB peak) |
| b13.v | 540 | 1.80 MB (29.4 MB peak) | N/A | 2.11 MB (10.0 MB peak) | 0.75 MB (4.4 MB peak) |
| b07.v | 859 | 2.04 MB (29.6 MB peak) | N/A | 3.07 MB (10.9 MB peak) | 0.71 MB (4.4 MB peak) |
| b11.v | 1,046 | 1.91 MB (29.5 MB peak) | N/A | 3.09 MB (11.0 MB peak) | 0.82 MB (4.4 MB peak) |
| b04.v | 1,259 | 2.59 MB (30.2 MB peak) | N/A | 3.73 MB (11.6 MB peak) | 0.70 MB (4.4 MB peak) |
| b05.v | 1,292 | 2.09 MB (29.7 MB peak) | N/A | 3.85 MB (11.7 MB peak) | 0.75 MB (4.4 MB peak) |
| b12.v | 2,937 | 4.94 MB (32.5 MB peak) | N/A | 8.77 MB (16.7 MB peak) | 0.76 MB (4.5 MB peak) |
| b14.v | 10,624 | 15.31 MB (42.7 MB peak) | N/A | 36.80 MB (44.7 MB peak) | 0.92 MB (4.6 MB peak) |
| b15.v | 17,594 | 23.77 MB (53.2 MB peak) | N/A | 56.73 MB (64.7 MB peak) | 1.01 MB (4.7 MB peak) |
| b21.v | 23,092 | 28.02 MB (58.6 MB peak) | N/A | 78.53 MB (86.4 MB peak) | 1.05 MB (4.7 MB peak) |
| b20.v | 23,839 | 27.02 MB (58.0 MB peak) | N/A | 79.95 MB (87.8 MB peak) | 1.07 MB (4.8 MB peak) |
| b22.v | 34,903 | 34.62 MB (65.9 MB peak) | N/A | 119.02 MB (126.9 MB peak) | 1.00 MB (4.7 MB peak) |
| b17.v | 52,250 | 59.12 MB (92.1 MB peak) | N/A | 172.98 MB (180.8 MB peak) | 1.29 MB (5.0 MB peak) |
| b18.v | 132,940 | 137.55 MB (185.2 MB peak) | N/A | 429.06 MB (437.0 MB peak) | 1.78 MB (5.5 MB peak) |
| b19.v | 257,489 | 264.50 MB (335.1 MB peak) | N/A | 827.90 MB (835.8 MB peak) | 2.66 MB (6.4 MB peak) |

---

### 2. Zero-Testbench Load & Compilation Times (Phase 1)

| Circuit | Gates | Cython Reactor | Pure Python | Icarus Verilog | Verilator C++ |
|:---|---:|---:|---:|---:|---:|
| b02.v | 52 | 0.15 ms (0.013 ms opt) | N/A | 4.32 ms | 2.50 s |
| b01.v | 101 | 0.17 ms (0.017 ms opt) | N/A | 4.79 ms | 2.51 s |
| b06.v | 100 | 0.20 ms (0.021 ms opt) | N/A | 4.96 ms | 2.50 s |
| b08.v | 309 | 0.48 ms (0.058 ms opt) | N/A | 7.48 ms | 2.54 s |
| b09.v | 331 | 0.56 ms (0.063 ms opt) | N/A | 7.98 ms | 2.53 s |
| b10.v | 417 | 0.50 ms (0.068 ms opt) | N/A | 8.45 ms | 2.58 s |
| b03.v | 549 | 0.69 ms (0.083 ms opt) | N/A | 10.16 ms | 2.56 s |
| b13.v | 540 | 0.97 ms (0.114 ms opt) | N/A | 10.84 ms | 2.61 s |
| b07.v | 859 | 1.12 ms (0.140 ms opt) | N/A | 14.90 ms | 2.65 s |
| b11.v | 1,046 | 1.03 ms (0.134 ms opt) | N/A | 16.30 ms | 2.60 s |
| b04.v | 1,259 | 1.50 ms (0.187 ms opt) | N/A | 19.24 ms | 2.68 s |
| b05.v | 1,292 | 1.22 ms (0.165 ms opt) | N/A | 18.87 ms | 2.66 s |
| b12.v | 2,937 | 3.20 ms (0.395 ms opt) | N/A | 40.48 ms | 2.93 s |
| b14.v | 10,624 | 10.08 ms (1.249 ms opt) | N/A | 173.71 ms | 4.74 s |
| b15.v | 17,594 | 17.42 ms (2.428 ms opt) | N/A | 278.12 ms | 6.95 s |
| b21.v | 23,092 | 22.20 ms (3.545 ms opt) | N/A | 401.02 ms | 8.10 s |
| b20.v | 23,839 | 23.38 ms (3.947 ms opt) | N/A | 406.81 ms | 8.67 s |
| b22.v | 34,903 | 35.86 ms (8.218 ms opt) | N/A | 614.18 ms | 12.40 s |
| b17.v | 52,250 | 66.34 ms (15.768 ms opt) | N/A | 936.95 ms | 20.26 s |
| b18.v | 132,940 | 253.64 ms (46.697 ms opt) | N/A | 2.36 s | 59.78 s |
| b19.v | 257,489 | 571.30 ms (107.646 ms opt) | N/A | 4.65 s | 139.13 s |

---

### 3. High-Throughput Simulation Performance (Phase 3)

#### Simulation Wall-Clock Time (ms)

| Circuit | rx-prop (ms) | rx-sweep (ms) | rx-oop (ms) | Pure Python (ms) | Icarus (ms) | Verilator (ms) |
|:---|---:|---:|---:|---:|---:|---:|
| b02.v | 3.46 ms | 3.61 ms | 5.54 ms | N/A | 31.91 ms | 0.71 ms |
| b01.v | 4.16 ms | 4.84 ms | 7.70 ms | N/A | 45.40 ms | 0.98 ms |
| b06.v | 5.49 ms | 5.86 ms | 9.29 ms | N/A | 45.77 ms | 0.64 ms |
| b08.v | 10.77 ms | 12.90 ms | 22.77 ms | N/A | 93.28 ms | 1.89 ms |
| b09.v | 14.25 ms | 18.38 ms | 29.66 ms | N/A | 83.35 ms | 1.03 ms |
| b10.v | 10.06 ms | 14.21 ms | 24.71 ms | N/A | 102.73 ms | 1.61 ms |
| b03.v | 15.28 ms | 19.12 ms | 31.05 ms | N/A | 106.18 ms | 1.13 ms |
| b13.v | 18.80 ms | 22.33 ms | 36.58 ms | N/A | 105.40 ms | 1.50 ms |
| b07.v | 20.97 ms | 26.31 ms | 46.80 ms | N/A | 148.98 ms | 4.00 ms |
| b11.v | 22.56 ms | 30.60 ms | 54.75 ms | N/A | 197.24 ms | 3.13 ms |
| b04.v | 59.24 ms | 75.42 ms | 133.26 ms | N/A | 458.64 ms | 5.66 ms |
| b05.v | 25.52 ms | 34.32 ms | 72.05 ms | N/A | 319.46 ms | 4.78 ms |
| b12.v | 53.41 ms | 66.02 ms | 96.99 ms | N/A | 263.22 ms | 9.13 ms |
| b14.v | 569.51 ms | 660.36 ms | 1450.64 ms | N/A | 7107.81 ms | 42.42 ms |
| b15.v | 326.04 ms | 444.68 ms | 771.55 ms | N/A | 3657.60 ms | 51.99 ms |
| b21.v | 936.80 ms | 1088.43 ms | 2505.11 ms | N/A | 11.93 s | 91.59 ms |
| b20.v | 1112.68 ms | 1290.41 ms | 2914.80 ms | N/A | 13.86 s | 104.57 ms |
| b22.v | 1521.74 ms | 1745.23 ms | 4305.81 ms | N/A | 20.09 s | 139.37 ms |
| b17.v | 773.02 ms | 1021.99 ms | 1646.60 ms | N/A | 5059.72 ms | 149.71 ms |
| b18.v | 2377.05 ms | 2501.91 ms | 5105.41 ms | N/A | 17.48 s | 483.73 ms |
| b19.v | 3704.52 ms | 4593.64 ms | 7165.10 ms | N/A | 21.41 s | 1010.34 ms |

#### Speedup Analysis (vs Baseline: Icarus = 1.00x)

| Circuit | rx-prop | rx-sweep | rx-oop | Pure Python | Icarus | Verilator C++ |
|:---|---:|---:|---:|---:|---:|---:|
| b02.v | 9.23x | 8.84x | 5.76x | N/A | 1.00x | 44.75x |
| b01.v | 10.91x | 9.39x | 5.90x | N/A | 1.00x | 46.48x |
| b06.v | 8.34x | 7.81x | 4.92x | N/A | 1.00x | 71.59x |
| b08.v | 8.66x | 7.23x | 4.10x | N/A | 1.00x | 49.33x |
| b09.v | 5.85x | 4.53x | 2.81x | N/A | 1.00x | 80.55x |
| b10.v | 10.21x | 7.23x | 4.16x | N/A | 1.00x | 63.97x |
| b03.v | 6.95x | 5.55x | 3.42x | N/A | 1.00x | 94.21x |
| b13.v | 5.61x | 4.72x | 2.88x | N/A | 1.00x | 70.13x |
| b07.v | 7.11x | 5.66x | 3.18x | N/A | 1.00x | 37.29x |
| b11.v | 8.74x | 6.45x | 3.60x | N/A | 1.00x | 63.09x |
| b04.v | 7.74x | 6.08x | 3.44x | N/A | 1.00x | 81.02x |
| b05.v | 12.52x | 9.31x | 4.43x | N/A | 1.00x | 66.84x |
| b12.v | 4.93x | 3.99x | 2.71x | N/A | 1.00x | 28.82x |
| b14.v | 12.48x | 10.76x | 4.90x | N/A | 1.00x | 167.55x |
| b15.v | 11.22x | 8.23x | 4.74x | N/A | 1.00x | 70.35x |
| b21.v | 12.73x | 10.96x | 4.76x | N/A | 1.00x | 130.23x |
| b20.v | 12.46x | 10.74x | 4.75x | N/A | 1.00x | 132.53x |
| b22.v | 13.20x | 11.51x | 4.67x | N/A | 1.00x | 144.17x |
| b17.v | 6.55x | 4.95x | 3.07x | N/A | 1.00x | 33.80x |
| b18.v | 7.35x | 6.98x | 3.42x | N/A | 1.00x | 36.13x |
| b19.v | 5.78x | 4.66x | 2.99x | N/A | 1.00x | 21.19x |

#### Total Gate Evaluations

| Circuit | Gates | rx-prop Evals | rx-sweep Evals | rx-oop Evals | Pure Python Evals |
|:---|---:|---:|---:|---:|---:|
| b02.v | 53 | 1,390,143 | 1,403,186 | 1,395,352 | N/A |
| b01.v | 103 | 1,866,000 | 1,884,016 | 1,912,597 | N/A |
| b06.v | 106 | 2,523,054 | 2,420,734 | 2,535,684 | N/A |
| b08.v | 313 | 5,088,486 | 5,032,993 | 5,281,722 | N/A |
| b09.v | 332 | 6,497,153 | 6,488,368 | 6,537,905 | N/A |
| b10.v | 423 | 4,566,448 | 4,516,046 | 4,711,395 | N/A |
| b03.v | 553 | 7,553,766 | 7,360,737 | 7,553,766 | N/A |
| b13.v | 550 | 9,850,587 | 9,948,947 | 9,921,718 | N/A |
| b07.v | 867 | 10,936,930 | 11,180,262 | 10,941,990 | N/A |
| b11.v | 1,052 | 9,281,182 | 9,272,557 | 9,345,408 | N/A |
| b04.v | 1,267 | 21,115,653 | 19,943,575 | 21,453,306 | N/A |
| b05.v | 1,328 | 13,047,730 | 13,006,331 | 13,097,879 | N/A |
| b12.v | 2,943 | 24,923,510 | 24,370,277 | 24,933,099 | N/A |
| b14.v | 10,678 | 178,384,426 | 174,665,471 | 178,908,789 | N/A |
| b15.v | 17,664 | 130,192,266 | 134,373,314 | 130,035,369 | N/A |
| b21.v | 23,114 | 283,321,245 | 274,187,463 | 292,085,066 | N/A |
| b20.v | 23,861 | 330,468,132 | 325,619,980 | 333,227,357 | N/A |
| b22.v | 34,925 | 428,843,888 | 414,460,826 | 470,747,279 | N/A |
| b17.v | 52,347 | 309,826,585 | 314,594,455 | 309,737,703 | N/A |
| b18.v | 132,963 | 807,757,401 | 654,360,258 | 809,325,648 | N/A |
| b19.v | 257,519 | 1,330,825,343 | 1,217,713,904 | 1,334,998,070 | N/A |

#### Geo-Mean Speedup Highlights (Baseline: Icarus = 1.00x)

- **rx-prop (Wavefront BFS):** `8.59x`
- **rx-sweep (Linear Compiled):** `7.05x`
- **rx-oop (OOP Graph):** `3.92x`
- **Icarus Verilog:** `1.00x (Baseline)`
- **Verilator C++:** `63.39x`

#### Gate Evaluation Highlights

- **Reactor Sweep vs Propagate Total Evaluations Ratio:** `0.98x` (propagate performed more evaluations)

#### Cross-Engine Comparisons

- **Reactor Sweep vs Propagate Ratio:** `0.82x` (propagate faster)

---

### 4. Hardware PMU & Cache Hierarchy Profiling (Phase 3)

| Circuit | Engine Variant | Instructions | Cycles | IPC | L1 Loads | L1 Misses | L2 Loads | L2 Misses | L3 Loads | DRAM Loads | Branches | Branch Misses |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| b02.v | rx-prop | 11.87M | 5.86M | 2.03 | 35.34M | 181.24K | 181.24K | 2.25K | 6.75K | 25.00 | 7.77M | 16.56K |
| b02.v | rx-sweep (Linear) | 23.01M | 6.10M | 3.77 | 35.23M | 133.14K | 133.14K | 638.00 | 7.07K | 159.00 | 9.58M | 43.77K |
| b02.v | rx-oop (OOP Engine) | 39.93M | 12.69M | 3.15 | 41.07M | 167.03K | 167.03K | 4.51K | 13.08K | 423.00 | 5.53M | 33.98K |
| b02.v | Icarus Verilog | 452.37M | 113.57M | 3.98 | 237.83M | 748.72K | 748.72K | 26.69K | 26.69K | 375.00 | 93.53M | 725.60K |
| b02.v | Verilator C++ | 6.07M | 2.03M | 2.99 | 3.55M | 13.21K | 13.21K | 0.00 | 0.00 | 0.00 | 1.55M | 3.91K |
| b01.v | rx-prop | 37.62M | 7.47M | 5.03 | 39.08M | 208.41K | 208.41K | 8.35K | 11.27K | 386.00 | 7.11M | 23.27K |
| b01.v | rx-sweep (Linear) | 50.06M | 12.02M | 4.16 | 40.65M | 159.40K | 159.40K | 1.88K | 8.68K | 101.00 | 11.07M | 62.44K |
| b01.v | rx-oop (OOP Engine) | 66.24M | 25.55M | 2.59 | 42.10M | 261.37K | 261.37K | 9.59K | 14.53K | 1.02K | 9.96M | 73.18K |
| b01.v | Icarus Verilog | 591.75M | 172.92M | 3.42 | 296.17M | 2.90M | 2.90M | 7.96K | 19.40K | 5.44K | 129.13M | 1.16M |
| b01.v | Verilator C++ | 6.41M | 2.28M | 2.81 | 3.39M | 12.55K | 12.55K | 1.61K | 1.61K | 0.00 | 1.05M | 2.32K |
| b06.v | rx-prop | 20.47M | 13.70M | 1.49 | 55.00M | 154.93K | 154.93K | 2.71K | 8.45K | 518.00 | 13.80M | 56.22K |
| b06.v | rx-sweep (Linear) | 79.34M | 17.70M | 4.48 | 37.34M | 156.27K | 156.27K | 850.00 | 10.52K | 408.00 | 15.34M | 68.16K |
| b06.v | rx-oop (OOP Engine) | 70.58M | 28.85M | 2.45 | 70.38M | 315.29K | 315.29K | 1.67K | 10.51K | 269.00 | 12.82M | 62.97K |
| b06.v | Icarus Verilog | 634.55M | 175.59M | 3.61 | 309.71M | 3.68M | 3.68M | 15.30K | 25.59K | 2.54K | 133.43M | 1.20M |
| b06.v | Verilator C++ | 9.43K | 139.09K | 0.07 | 16.13K | 714.00 | 714.00 | 19.00 | 19.00 | 0.00 | 3.26K | 367.00 |
| b08.v | rx-prop | 132.66M | 37.10M | 3.58 | 77.95M | 467.15K | 467.15K | 5.65K | 14.72K | 1.01K | 24.13M | 141.77K |
| b08.v | rx-sweep (Linear) | 175.94M | 42.27M | 4.16 | 88.36M | 524.92K | 524.92K | 7.36K | 15.20K | 8.45K | 39.83M | 375.74K |
| b08.v | rx-oop (OOP Engine) | 158.27M | 75.71M | 2.09 | 142.07M | 2.70M | 2.70M | 7.01K | 29.17K | 6.99K | 27.30M | 485.47K |
| b08.v | Icarus Verilog | 1.31B | 367.16M | 3.56 | 617.15M | 11.41M | 11.41M | 38.25K | 38.25K | 346.00 | 268.42M | 2.40M |
| b08.v | Verilator C++ | 5.79M | 6.55M | 0.88 | 7.54M | 16.87K | 16.87K | 1.82K | 1.82K | 0.00 | 1.90M | 5.06K |
| b09.v | rx-prop | 186.15M | 45.64M | 4.08 | 91.28M | 358.11K | 358.11K | 927.00 | 5.71K | 455.00 | 21.55M | 328.03K |
| b09.v | rx-sweep (Linear) | 243.35M | 68.70M | 3.54 | 94.00M | 397.57K | 397.57K | 762.00 | 4.42K | 282.00 | 50.74M | 759.45K |
| b09.v | rx-oop (OOP Engine) | 215.71M | 101.62M | 2.12 | 163.56M | 3.87M | 3.87M | 14.23K | 15.73K | 2.52K | 29.50M | 708.99K |
| b09.v | Icarus Verilog | 1.13B | 310.37M | 3.64 | 571.70M | 15.25M | 15.25M | 31.67K | 35.23K | 1.62K | 234.66M | 2.05M |
| b09.v | Verilator C++ | 10.20M | 2.80M | 3.64 | 5.78M | 13.33K | 13.33K | 27.00 | 27.00 | 0.00 | 1.10M | 633.00 |
| b10.v | rx-prop | 132.87M | 36.49M | 3.64 | 74.59M | 545.24K | 545.24K | 14.62K | 15.92K | 4.88K | 23.63M | 216.37K |
| b10.v | rx-sweep (Linear) | 177.94M | 49.94M | 3.56 | 78.05M | 547.65K | 547.65K | 769.00 | 17.44K | 9.43K | 40.81M | 534.51K |
| b10.v | rx-oop (OOP Engine) | 175.06M | 86.62M | 2.02 | 127.80M | 2.55M | 2.55M | 7.25K | 38.25K | 10.90K | 24.24M | 556.50K |
| b10.v | Icarus Verilog | 1.43B | 408.56M | 3.49 | 634.52M | 13.26M | 13.26M | 38.32K | 38.32K | 2.64K | 278.69M | 2.84M |
| b10.v | Verilator C++ | 308.35K | 265.62K | 1.16 | 70.10K | 9.54K | 9.54K | 0.00 | 0.00 | 0.00 | 32.16K | 520.00 |
| b03.v | rx-prop | 168.87M | 47.15M | 3.58 | 115.50M | 878.47K | 878.47K | 1.71K | 9.56K | 1.32K | 27.34M | 256.19K |
| b03.v | rx-sweep (Linear) | 265.24M | 69.55M | 3.81 | 108.71M | 992.94K | 992.94K | 17.04K | 17.04K | 1.68K | 63.55M | 596.87K |
| b03.v | rx-oop (OOP Engine) | 243.04M | 113.71M | 2.14 | 183.43M | 6.01M | 6.01M | 5.11K | 20.75K | 2.28K | 35.09M | 546.37K |
| b03.v | Icarus Verilog | 1.52B | 415.32M | 3.67 | 714.45M | 21.95M | 21.95M | 42.01K | 71.44K | 1.71K | 311.16M | 2.42M |
| b03.v | Verilator C++ | 183.93K | 880.75K | 0.21 | 2.83M | 7.64K | 7.64K | 541.00 | 541.00 | 0.00 | 729.73K | 440.00 |
| b13.v | rx-prop | 284.80M | 64.72M | 4.40 | 134.47M | 885.24K | 885.24K | 1.76K | 14.77K | 6.67K | 38.42M | 118.71K |
| b13.v | rx-sweep (Linear) | 333.09M | 80.09M | 4.16 | 149.91M | 3.32M | 3.32M | 2.16K | 13.33K | 2.35K | 87.21M | 462.87K |
| b13.v | rx-oop (OOP Engine) | 353.28M | 135.74M | 2.60 | 213.76M | 11.73M | 11.73M | 18.36K | 36.69K | 13.06K | 46.62M | 222.09K |
| b13.v | Icarus Verilog | 1.67B | 429.55M | 3.89 | 726.18M | 20.86M | 20.86M | 37.99K | 37.99K | 3.30K | 329.75M | 2.34M |
| b13.v | Verilator C++ | 313.57K | 3.29M | 0.10 | 6.51M | 11.21K | 11.21K | 311.00 | 311.00 | 0.00 | 1.30M | 5.85K |
| b07.v | rx-prop | 299.58M | 72.79M | 4.12 | 143.06M | 3.23M | 3.23M | 4.13K | 8.08K | 261.00 | 36.70M | 76.48K |
| b07.v | rx-sweep (Linear) | 430.64M | 96.80M | 4.45 | 145.10M | 8.48M | 8.48M | 865.00 | 5.50K | 63.00 | 88.59M | 379.23K |
| b07.v | rx-oop (OOP Engine) | 362.82M | 164.30M | 2.21 | 251.53M | 13.09M | 13.09M | 4.72K | 17.27K | 3.50K | 45.93M | 828.17K |
| b07.v | Icarus Verilog | 2.06B | 594.39M | 3.47 | 982.26M | 33.01M | 33.01M | 103.17K | 186.13K | 1.13K | 421.48M | 3.81M |
| b07.v | Verilator C++ | 8.30M | 10.37M | 0.80 | 18.46M | 17.07K | 17.07K | 1.28K | 10.33K | 114.00 | 2.06M | 13.15K |
| b11.v | rx-prop | 274.85M | 75.82M | 3.63 | 138.03M | 2.74M | 2.74M | 3.54K | 13.54K | 2.23K | 34.75M | 759.66K |
| b11.v | rx-sweep (Linear) | 371.36M | 104.89M | 3.54 | 152.76M | 5.96M | 5.96M | 712.00 | 12.44K | 6.35K | 81.22M | 1.27M |
| b11.v | rx-oop (OOP Engine) | 338.77M | 196.32M | 1.73 | 255.37M | 8.06M | 8.06M | 11.67K | 35.80K | 13.31K | 43.25M | 1.92M |
| b11.v | Icarus Verilog | 2.41B | 774.87M | 3.11 | 1.18B | 34.35M | 34.35M | 107.85K | 182.73K | 1.20K | 480.48M | 6.13M |
| b11.v | Verilator C++ | 659.94K | 8.38M | 0.08 | 14.62M | 15.39K | 15.39K | 326.00 | 4.09K | 0.00 | 1.96M | 728.00 |
| b04.v | rx-prop | 646.62M | 209.57M | 3.09 | 279.55M | 13.50M | 13.50M | 12.54K | 19.16K | 7.80K | 74.45M | 2.60M |
| b04.v | rx-sweep (Linear) | 718.13M | 268.19M | 2.68 | 309.19M | 22.42M | 22.42M | 14.92K | 18.58K | 6.34K | 152.66M | 4.52M |
| b04.v | rx-oop (OOP Engine) | 775.99M | 477.46M | 1.63 | 568.28M | 30.26M | 30.26M | 20.31K | 52.75K | 12.72K | 95.24M | 5.21M |
| b04.v | Icarus Verilog | 5.44B | 1.74B | 3.13 | 2.69B | 71.97M | 71.97M | 491.60K | 745.67K | 14.15K | 1.09B | 14.09M |
| b04.v | Verilator C++ | 13.01M | 10.01M | 1.30 | 26.70M | 14.70K | 14.70K | 338.00 | 7.74K | 71.00 | 1.10M | 3.73K |
| b05.v | rx-prop | 407.80M | 90.52M | 4.51 | 158.83M | 3.33M | 3.33M | 762.00 | 5.92K | 484.00 | 44.09M | 108.81K |
| b05.v | rx-sweep (Linear) | 519.11M | 122.60M | 4.23 | 179.40M | 10.96M | 10.96M | 180.00 | 5.68K | 236.00 | 99.34M | 642.63K |
| b05.v | rx-oop (OOP Engine) | 473.55M | 259.29M | 1.83 | 347.25M | 11.41M | 11.41M | 7.66K | 21.82K | 7.77K | 57.34M | 2.21M |
| b05.v | Icarus Verilog | 3.85B | 1.21B | 3.18 | 1.91B | 61.74M | 61.74M | 279.29K | 442.66K | 12.78K | 783.05M | 8.81M |
| b05.v | Verilator C++ | 8.41M | 10.35M | 0.81 | 21.99M | 16.38K | 16.38K | 841.00 | 3.98K | 153.00 | 1.54M | 4.81K |
| b12.v | rx-prop | 757.42M | 192.80M | 3.93 | 301.49M | 22.03M | 22.03M | 1.81K | 11.64K | 3.33K | 79.67M | 428.53K |
| b12.v | rx-sweep (Linear) | 1.00B | 238.11M | 4.22 | 332.49M | 43.22M | 43.22M | 3.24K | 11.78K | 8.34K | 241.12M | 1.41M |
| b12.v | rx-oop (OOP Engine) | 821.81M | 336.57M | 2.44 | 539.97M | 50.14M | 50.14M | 36.57K | 61.96K | 9.95K | 100.94M | 1.31M |
| b12.v | Icarus Verilog | 3.98B | 1.14B | 3.49 | 1.81B | 64.82M | 64.82M | 1.28M | 2.13M | 27.78K | 808.01M | 6.55M |
| b12.v | Verilator C++ | 47.68M | 28.07M | 1.70 | 30.12M | 5.62K | 5.62K | 261.00 | 908.00 | 103.00 | 1.47M | 15.35K |
| b14.v | rx-prop | 5.43B | 2.04B | 2.67 | 2.26B | 207.61M | 207.61M | 598.19K | 1.34M | 38.61K | 562.66M | 29.81M |
| b14.v | rx-sweep (Linear) | 6.21B | 2.38B | 2.61 | 2.40B | 274.96M | 274.96M | 165.64K | 605.89K | 242.37K | 1.00B | 37.80M |
| b14.v | rx-oop (OOP Engine) | 6.14B | 5.17B | 1.19 | 5.20B | 327.56M | 327.56M | 43.79M | 68.50M | 188.92K | 741.03M | 60.74M |
| b14.v | Icarus Verilog | 63.09B | 26.23B | 2.41 | 35.38B | 1.58B | 1.58B | 479.57M | 627.81M | 757.49K | 12.72B | 186.37M |
| b14.v | Verilator C++ | 201.46M | 138.60M | 1.45 | 158.48M | 49.57K | 49.57K | 1.81K | 24.99K | 680.00 | 1.57M | 14.19K |
| b15.v | rx-prop | 3.91B | 1.17B | 3.34 | 1.60B | 143.77M | 143.77M | 968.79K | 2.38M | 543.20K | 404.88M | 8.35M |
| b15.v | rx-sweep (Linear) | 5.62B | 1.59B | 3.53 | 1.88B | 244.25M | 244.25M | 4.26M | 12.69M | 512.11K | 1.17B | 15.79M |
| b15.v | rx-oop (OOP Engine) | 4.45B | 2.76B | 1.61 | 3.27B | 239.71M | 239.71M | 34.60M | 62.63M | 386.06K | 533.57M | 21.10M |
| b15.v | Icarus Verilog | 37.59B | 14.38B | 2.61 | 19.84B | 802.62M | 802.62M | 248.63M | 381.30M | 665.19K | 7.56B | 84.32M |
| b15.v | Verilator C++ | 287.24M | 167.96M | 1.71 | 203.55M | 64.19K | 64.19K | 3.04K | 28.95K | 148.00 | 2.91M | 18.76K |
| b21.v | rx-prop | 8.64B | 3.35B | 2.58 | 3.56B | 349.59M | 349.59M | 25.66M | 47.91M | 185.23K | 888.85M | 43.38M |
| b21.v | rx-sweep (Linear) | 10.31B | 3.89B | 2.65 | 3.84B | 479.42M | 479.42M | 18.68M | 90.13M | 257.63K | 1.81B | 55.56M |
| b21.v | rx-oop (OOP Engine) | 10.08B | 8.95B | 1.13 | 8.60B | 560.44M | 560.44M | 143.40M | 244.81M | 421.13K | 1.20B | 96.08M |
| b21.v | Icarus Verilog | 99.70B | 44.44B | 2.24 | 57.39B | 2.45B | 2.45B | 988.39M | 1.32B | 2.07M | 20.08B | 290.57M |
| b21.v | Verilator C++ | 473.56M | 328.10M | 1.44 | 368.68M | 119.37K | 119.37K | 1.88K | 2.08K | 8.00 | 3.12M | 9.48K |
| b20.v | rx-prop | 10.02B | 3.98B | 2.52 | 4.16B | 415.43M | 415.43M | 23.37M | 46.67M | 213.08K | 1.03B | 54.53M |
| b20.v | rx-sweep (Linear) | 11.93B | 4.61B | 2.59 | 4.49B | 556.41M | 556.41M | 20.46M | 101.98M | 264.44K | 1.98B | 66.87M |
| b20.v | rx-oop (OOP Engine) | 11.46B | 10.40B | 1.10 | 9.94B | 629.95M | 629.95M | 146.43M | 246.32M | 287.28K | 1.37B | 117.46M |
| b20.v | Icarus Verilog | 112.96B | 51.39B | 2.20 | 65.87B | 2.76B | 2.76B | 1.23B | 1.64B | 2.64M | 22.76B | 342.87M |
| b20.v | Verilator C++ | 492.32M | 369.63M | 1.33 | 395.50M | 117.80K | 117.80K | 2.20K | 6.33K | 834.00 | 1.76M | 2.26K |
| b22.v | rx-prop | 13.08B | 5.44B | 2.41 | 5.39B | 557.82M | 557.82M | 75.52M | 144.14M | 258.43K | 1.34B | 69.82M |
| b22.v | rx-sweep (Linear) | 15.59B | 6.25B | 2.50 | 5.85B | 736.15M | 736.15M | 56.50M | 261.60M | 507.17K | 2.72B | 89.91M |
| b22.v | rx-oop (OOP Engine) | 16.24B | 15.37B | 1.06 | 14.22B | 907.08M | 907.08M | 280.25M | 485.82M | 829.91K | 1.92B | 168.24M |
| b22.v | Icarus Verilog | 150.94B | 74.64B | 2.02 | 89.05B | 3.72B | 3.72B | 1.92B | 2.55B | 4.39M | 30.43B | 450.13M |
| b22.v | Verilator C++ | 717.65M | 496.00M | 1.45 | 561.08M | 228.65K | 228.65K | 48.76K | 64.70K | 138.00 | 1.79M | 2.93K |
| b17.v | rx-prop | 9.13B | 2.76B | 3.31 | 3.66B | 357.42M | 357.42M | 38.88M | 120.86M | 292.01K | 906.88M | 10.47M |
| b17.v | rx-sweep (Linear) | 14.03B | 3.65B | 3.84 | 4.35B | 671.47M | 671.47M | 31.00M | 382.77M | 493.18K | 3.24B | 25.51M |
| b17.v | rx-oop (OOP Engine) | 10.35B | 5.87B | 1.76 | 7.04B | 591.14M | 591.14M | 178.71M | 484.22M | 353.61K | 1.23B | 27.09M |
| b17.v | Icarus Verilog | 55.40B | 22.33B | 2.48 | 27.06B | 1.25B | 1.25B | 493.25M | 790.53M | 3.20M | 11.30B | 110.49M |
| b17.v | Verilator C++ | 836.88M | 532.57M | 1.57 | 519.44M | 354.58K | 354.58K | 7.27K | 9.30K | 9.00 | 2.27M | 27.73K |
| b18.v | rx-prop | 24.16B | 8.48B | 2.85 | 9.75B | 909.67M | 909.67M | 182.94M | 645.15M | 272.63K | 2.42B | 64.06M |
| b18.v | rx-sweep (Linear) | 31.25B | 8.93B | 3.50 | 9.57B | 1.52B | 1.52B | 149.27M | 1.39B | 482.96K | 7.66B | 69.45M |
| b18.v | rx-oop (OOP Engine) | 27.41B | 18.22B | 1.50 | 19.84B | 1.54B | 1.54B | 466.38M | 1.45B | 1.13M | 3.23B | 138.97M |
| b18.v | Icarus Verilog | 165.07B | 73.52B | 2.25 | 86.85B | 3.99B | 3.99B | 1.32B | 2.07B | 19.57M | 33.46B | 426.71M |
| b18.v | Verilator C++ | 2.15B | 1.71B | 1.26 | 1.19B | 4.93M | 4.93M | 127.59M | 127.59M | 2.38K | 2.14M | 28.73K |
| b19.v | rx-prop | 39.51B | 13.22B | 2.99 | 15.72B | 1.52B | 1.52B | 343.59M | 1.55B | 1.02M | 3.91B | 50.08M |
| b19.v | rx-sweep (Linear) | 59.44B | 16.40B | 3.62 | 17.80B | 2.98B | 2.98B | 362.96M | 2.93B | 1.46M | 14.69B | 93.74M |
| b19.v | rx-oop (OOP Engine) | 44.81B | 25.55B | 1.75 | 30.54B | 2.60B | 2.60B | 752.07M | 2.80B | 5.09M | 5.28B | 114.29M |
| b19.v | Icarus Verilog | 217.77B | 97.89B | 2.22 | 106.27B | 5.13B | 5.13B | 2.17B | 3.54B | 97.11M | 44.47B | 439.80M |
| b19.v | Verilator C++ | 4.02B | 3.59B | 1.12 | 2.19B | 26.36M | 26.36M | 278.55M | 280.34M | 1.54K | 3.74M | 27.33K |

## Opencores

**Execution Parameters:**
- **Target Suite / Path:** `tests/IWLS2005/opencores`
- **Circuits Benchmarked:** 21
- **Simulation Vectors (Phase 3):** 10,000 (Warmup: 10)
- **Verification Vectors (Phase 2):** 100
- **Hardware Profiler:** Linux `perf` kernel PMU counters
- **Sections 3 and 4 re-run 2026-12-25** (one run, Verilator 5.054, Icarus 13.0) after an audit of the benchmark scripts: every simulator now gets the same values on every input in every row, the same warm-up and the same clocks (checked on all circuits). Earlier Icarus times are wrong (mirrored vector file, see ITC99). `usb_funct` ran on the wrong clock in Darion, and the second clocks of `ac97_ctrl`, `mem_ctrl`, `usb_funct` and `vga_lcd` were random data; all clocks now run together, one cycle per vector. Every simulator ran the full 10,000 vectors. Icarus starts flops at X, and circuits without a full reset keep part of it: `steppermotordrive` 100% of the output bits, `ss_pcm` 83%, `tv80` 71%, `sasc` 49%, `usb_funct` 45%, `usb_phy` and `vga_lcd` 44%, `mem_ctrl` 27%. X values change less often, so Icarus does less work there: with flops starting at 0 it needs 1.9x the time on `tv80` (0.83-1.06x on seven others tried). Sections 1 and 2 are from 2026-10-22.
- **Note (2026-10-22):** re-run after the Verilator library fix: Verilator now compiles `iwls_sequential_harness.verilator_gsclib()` (the cell library with its sequential UDPs as nonblocking modules), because Verilator 5.052 lowers the original UDP flops to blocking assignments, which is order-dependent and slow. Icarus uses the original library; Darion simulates every flop as the 10-gate NAND master-slave of `tests/src/DFFSR.json`, so the flop models differ between the three tools (not a same-netlist comparison). The previous report (blocking-UDP Verilator) is in git history.

---

### 1. Zero-Testbench Memory Footprint (Phase 1)

| Circuit | Gates | Cython Reactor | Pure Python | Icarus Verilog | Verilator C++ |
|:---|---:|---:|---:|---:|---:|
| pci_conf_cyc_addr_dec.v | 184 | 0.58 MB (28.2 MB peak) | N/A | 0.48 MB (8.4 MB peak) | 0.69 MB (4.4 MB peak) |
| steppermotordrive.v | 258 | 1.07 MB (28.6 MB peak) | N/A | 1.07 MB (8.9 MB peak) | 0.80 MB (4.4 MB peak) |
| ss_pcm.v | 648 | 2.44 MB (30.0 MB peak) | N/A | 2.14 MB (10.0 MB peak) | 0.74 MB (4.4 MB peak) |
| usb_phy.v | 715 | 2.59 MB (30.1 MB peak) | N/A | 2.49 MB (10.4 MB peak) | 0.71 MB (4.4 MB peak) |
| sasc.v | 1,125 | 3.28 MB (30.8 MB peak) | N/A | 2.66 MB (10.6 MB peak) | 0.70 MB (4.4 MB peak) |
| simple_spi.v | 1,489 | 3.78 MB (31.4 MB peak) | N/A | 3.99 MB (11.9 MB peak) | 0.71 MB (4.3 MB peak) |
| pci_spoci_ctrl.v | 1,696 | 2.93 MB (30.5 MB peak) | N/A | 5.29 MB (13.1 MB peak) | 0.72 MB (4.4 MB peak) |
| i2c.v | 1,496 | 3.74 MB (31.3 MB peak) | N/A | 5.37 MB (13.2 MB peak) | 0.74 MB (4.4 MB peak) |
| systemcdes.v | 4,326 | 8.04 MB (35.6 MB peak) | N/A | 13.67 MB (21.6 MB peak) | 0.69 MB (4.4 MB peak) |
| spi.v | 4,531 | 7.90 MB (35.5 MB peak) | N/A | 14.99 MB (22.9 MB peak) | 0.71 MB (4.4 MB peak) |
| wb_dma.v | 5,720 | 15.85 MB (43.4 MB peak) | N/A | 15.95 MB (23.8 MB peak) | 0.78 MB (4.5 MB peak) |
| des_area.v | 6,445 | 9.01 MB (36.6 MB peak) | N/A | 18.95 MB (26.8 MB peak) | 0.91 MB (4.6 MB peak) |
| tv80.v | 10,607 | 17.81 MB (45.4 MB peak) | N/A | 31.08 MB (38.9 MB peak) | N/A |
| systemcaes.v | 14,071 | 24.79 MB (53.2 MB peak) | N/A | 40.89 MB (48.8 MB peak) | 1.02 MB (4.7 MB peak) |
| mem_ctrl.v | 16,796 | 29.34 MB (56.9 MB peak) | N/A | 54.03 MB (61.9 MB peak) | 0.97 MB (4.6 MB peak) |
| ac97_ctrl.v | 19,069 | 47.02 MB (74.5 MB peak) | N/A | 65.62 MB (73.4 MB peak) | 0.99 MB (4.7 MB peak) |
| usb_funct.v | 18,282 | 41.78 MB (69.3 MB peak) | N/A | 59.27 MB (67.1 MB peak) | 0.95 MB (4.6 MB peak) |
| aes_core.v | 25,565 | 31.69 MB (62.3 MB peak) | N/A | 78.79 MB (86.7 MB peak) | 1.10 MB (4.8 MB peak) |
| wb_conmax.v | 49,326 | 46.79 MB (79.4 MB peak) | N/A | 144.04 MB (152.0 MB peak) | 1.09 MB (4.8 MB peak) |
| des_perf.v | 111,781 | 204.47 MB (242.7 MB peak) | N/A | 440.60 MB (448.5 MB peak) | 1.84 MB (5.5 MB peak) |
| vga_lcd.v | 187,445 | 374.18 MB (417.9 MB peak) | N/A | 592.75 MB (600.5 MB peak) | 1.92 MB (5.5 MB peak) |

---

### 2. Zero-Testbench Load & Compilation Times (Phase 1)

| Circuit | Gates | Cython Reactor | Pure Python | Icarus Verilog | Verilator C++ |
|:---|---:|---:|---:|---:|---:|
| pci_conf_cyc_addr_dec.v | 184 | 0.17 ms (0.015 ms opt) | N/A | 5.03 ms | 2.55 s |
| steppermotordrive.v | 258 | 0.46 ms (0.058 ms opt) | N/A | 7.17 ms | 2.54 s |
| ss_pcm.v | 648 | 1.29 ms (0.134 ms opt) | N/A | 11.37 ms | 2.58 s |
| usb_phy.v | 715 | 1.45 ms (0.173 ms opt) | N/A | 13.28 ms | 2.62 s |
| sasc.v | 1,125 | 1.82 ms (0.197 ms opt) | N/A | 13.95 ms | 2.61 s |
| simple_spi.v | 1,489 | 2.20 ms (0.246 ms opt) | N/A | 21.00 ms | 2.67 s |
| pci_spoci_ctrl.v | 1,696 | 1.71 ms (0.223 ms opt) | N/A | 24.22 ms | 2.71 s |
| i2c.v | 1,496 | 2.26 ms (0.339 ms opt) | N/A | 28.73 ms | 2.76 s |
| systemcdes.v | 4,326 | 5.19 ms (0.595 ms opt) | N/A | 71.38 ms | 3.25 s |
| spi.v | 4,531 | 5.63 ms (0.739 ms opt) | N/A | 69.14 ms | 3.30 s |
| wb_dma.v | 5,720 | 10.18 ms (0.990 ms opt) | N/A | 72.35 ms | 3.37 s |
| des_area.v | 6,445 | 5.76 ms (0.741 ms opt) | N/A | 92.55 ms | 4.11 s |
| tv80.v | 10,607 | 11.64 ms (1.470 ms opt) | N/A | 155.32 ms | N/A |
| systemcaes.v | 14,071 | 16.35 ms (1.905 ms opt) | N/A | 197.38 ms | 6.86 s |
| mem_ctrl.v | 16,796 | 24.78 ms (4.010 ms opt) | N/A | 270.30 ms | 6.91 s |
| ac97_ctrl.v | 19,069 | 38.56 ms (7.096 ms opt) | N/A | 307.52 ms | 7.59 s |
| usb_funct.v | 18,282 | 32.95 ms (6.161 ms opt) | N/A | 307.31 ms | 7.63 s |
| aes_core.v | 25,565 | 25.83 ms (5.089 ms opt) | N/A | 418.64 ms | 10.13 s |
| wb_conmax.v | 49,326 | 49.67 ms (14.317 ms opt) | N/A | 835.96 ms | 15.65 s |
| des_perf.v | 111,781 | 323.86 ms (64.407 ms opt) | N/A | 2.36 s | 63.72 s |
| vga_lcd.v | 187,445 | 609.23 ms (104.237 ms opt) | N/A | 3.24 s | 106.23 s |

---

### 3. High-Throughput Simulation Performance (Phase 3)

#### Simulation Wall-Clock Time (ms)

| Circuit | rx-prop (ms) | rx-sweep (ms) | rx-oop (ms) | Pure Python (ms) | Icarus (ms) | Verilator (ms) |
|:---|---:|---:|---:|---:|---:|---:|
| pci_conf_cyc_addr_dec.v | 4.55 ms | 5.85 ms | 6.84 ms | N/A | 177.10 ms | 0.42 ms |
| steppermotordrive.v | 9.23 ms | 11.48 ms | 17.17 ms | N/A | 31.97 ms | 0.95 ms |
| ss_pcm.v | 42.96 ms | 55.48 ms | 82.13 ms | N/A | 191.46 ms | 3.42 ms |
| usb_phy.v | 40.67 ms | 47.63 ms | 76.49 ms | N/A | 159.16 ms | 3.36 ms |
| sasc.v | 55.38 ms | 66.06 ms | 102.20 ms | N/A | 181.68 ms | 2.46 ms |
| simple_spi.v | 50.93 ms | 56.36 ms | 86.78 ms | N/A | 171.58 ms | 3.93 ms |
| pci_spoci_ctrl.v | 21.50 ms | 31.05 ms | 39.63 ms | N/A | 132.91 ms | 5.13 ms |
| i2c.v | 54.28 ms | 65.41 ms | 94.84 ms | N/A | 239.37 ms | 5.14 ms |
| systemcdes.v | 413.42 ms | 491.59 ms | 992.42 ms | N/A | 5236.44 ms | 16.09 ms |
| spi.v | 97.12 ms | 132.84 ms | 162.02 ms | N/A | 480.26 ms | 14.86 ms |
| wb_dma.v | 260.03 ms | 291.71 ms | 456.92 ms | N/A | 1381.28 ms | 11.76 ms |
| des_area.v | 507.10 ms | 404.25 ms | 1214.84 ms | N/A | 14.27 s | 19.36 ms |
| tv80.v | 185.29 ms | 235.08 ms | 404.30 ms | N/A | 361.12 ms | 28.14 ms |
| systemcaes.v | 374.98 ms | 448.34 ms | 796.46 ms | N/A | 4393.18 ms | 44.49 ms |
| mem_ctrl.v | 442.50 ms | 553.56 ms | 899.40 ms | N/A | 2063.48 ms | 47.19 ms |
| ac97_ctrl.v | 862.72 ms | 825.45 ms | 1661.76 ms | N/A | 2555.41 ms | 37.66 ms |
| usb_funct.v | 756.09 ms | 879.39 ms | 1520.03 ms | N/A | 2648.65 ms | 45.06 ms |
| aes_core.v | 1606.70 ms | 1809.76 ms | 4354.01 ms | N/A | 17.71 s | 49.52 ms |
| wb_conmax.v | 737.24 ms | 1047.49 ms | 1348.44 ms | N/A | 22.15 s | 120.35 ms |
| des_perf.v | 20.11 s | 20.43 s | 48.07 s | N/A | 345.37 s | 489.37 ms |
| vga_lcd.v | 7118.45 ms | 6664.88 ms | 12.21 s | N/A | 21.68 s | 462.16 ms |

#### Speedup Analysis (vs Baseline: Icarus = 1.00x)

| Circuit | rx-prop | rx-sweep | rx-oop | Pure Python | Icarus | Verilator C++ |
|:---|---:|---:|---:|---:|---:|---:|
| pci_conf_cyc_addr_dec.v | 38.89x | 30.27x | 25.88x | N/A | 1.00x | 418.07x |
| steppermotordrive.v | 3.46x | 2.79x | 1.86x | N/A | 1.00x | 33.66x |
| ss_pcm.v | 4.46x | 3.45x | 2.33x | N/A | 1.00x | 55.91x |
| usb_phy.v | 3.91x | 3.34x | 2.08x | N/A | 1.00x | 47.40x |
| sasc.v | 3.28x | 2.75x | 1.78x | N/A | 1.00x | 74.00x |
| simple_spi.v | 3.37x | 3.04x | 1.98x | N/A | 1.00x | 43.64x |
| pci_spoci_ctrl.v | 6.18x | 4.28x | 3.35x | N/A | 1.00x | 25.89x |
| i2c.v | 4.41x | 3.66x | 2.52x | N/A | 1.00x | 46.56x |
| systemcdes.v | 12.67x | 10.65x | 5.28x | N/A | 1.00x | 325.43x |
| spi.v | 4.95x | 3.62x | 2.96x | N/A | 1.00x | 32.32x |
| wb_dma.v | 5.31x | 4.74x | 3.02x | N/A | 1.00x | 117.50x |
| des_area.v | 28.14x | 35.30x | 11.74x | N/A | 1.00x | 736.97x |
| tv80.v | 1.95x | 1.54x | 0.89x | N/A | 1.00x | 12.83x |
| systemcaes.v | 11.72x | 9.80x | 5.52x | N/A | 1.00x | 98.74x |
| mem_ctrl.v | 4.66x | 3.73x | 2.29x | N/A | 1.00x | 43.72x |
| ac97_ctrl.v | 2.96x | 3.10x | 1.54x | N/A | 1.00x | 67.85x |
| usb_funct.v | 3.50x | 3.01x | 1.74x | N/A | 1.00x | 58.78x |
| aes_core.v | 11.02x | 9.78x | 4.07x | N/A | 1.00x | 357.52x |
| wb_conmax.v | 30.04x | 21.14x | 16.42x | N/A | 1.00x | 184.01x |
| des_perf.v | 17.17x | 16.90x | 7.18x | N/A | 1.00x | 705.74x |
| vga_lcd.v | 3.05x | 3.25x | 1.78x | N/A | 1.00x | 46.91x |

#### Total Gate Evaluations

| Circuit | Gates | rx-prop Evals | rx-sweep Evals | rx-oop Evals | Pure Python Evals |
|:---|---:|---:|---:|---:|---:|
| pci_conf_cyc_addr_dec.v | 216 | 1,075,634 | 1,021,756 | 1,075,634 | N/A |
| steppermotordrive.v | 262 | 4,739,301 | 4,718,271 | 4,739,301 | N/A |
| ss_pcm.v | 657 | 18,871,111 | 18,855,204 | 18,924,491 | N/A |
| usb_phy.v | 733 | 18,428,943 | 18,424,368 | 18,438,557 | N/A |
| sasc.v | 1,137 | 24,108,319 | 23,050,271 | 24,675,956 | N/A |
| simple_spi.v | 1,501 | 23,615,761 | 23,033,094 | 23,773,104 | N/A |
| pci_spoci_ctrl.v | 1,709 | 10,698,191 | 10,586,396 | 10,698,459 | N/A |
| i2c.v | 1,510 | 24,319,239 | 23,754,535 | 24,427,491 | N/A |
| systemcdes.v | 4,391 | 125,469,162 | 117,094,775 | 127,480,465 | N/A |
| spi.v | 4,576 | 43,438,801 | 42,598,864 | 43,470,899 | N/A |
| wb_dma.v | 5,935 | 112,897,469 | 108,016,340 | 113,677,786 | N/A |
| des_area.v | 6,509 | 148,246,724 | 83,498,595 | 152,265,143 | N/A |
| tv80.v | 10,639 | 79,240,766 | 76,550,381 | 80,649,911 | N/A |
| systemcaes.v | 14,200 | 156,450,887 | 151,027,284 | 157,401,852 | N/A |
| mem_ctrl.v | 16,948 | 196,376,429 | 193,583,009 | 196,790,469 | N/A |
| ac97_ctrl.v | 19,117 | 365,571,980 | 364,546,258 | 365,562,083 | N/A |
| usb_funct.v | 18,403 | 304,858,439 | 303,710,535 | 304,928,255 | N/A |
| aes_core.v | 25,694 | 428,925,473 | 419,067,691 | 435,375,497 | N/A |
| wb_conmax.v | 50,742 | 254,067,880 | 244,860,541 | 254,438,696 | N/A |
| des_perf.v | 111,845 | 4,150,219,526 | 3,838,220,726 | 4,157,366,184 | N/A |
| vga_lcd.v | 187,554 | 2,838,171,750 | 2,812,723,582 | 2,838,221,952 | N/A |

#### Geo-Mean Speedup Highlights (Baseline: Icarus = 1.00x)

- **rx-prop (Wavefront BFS):** `6.52x`
- **rx-sweep (Linear Compiled):** `5.59x`
- **rx-oop (OOP Graph):** `3.34x`
- **Icarus Verilog:** `1.00x (Baseline)`
- **Verilator C++:** `87.71x`

#### Gate Evaluation Highlights

- **Reactor Sweep vs Propagate Total Evaluations Ratio:** `0.95x` (propagate performed more evaluations)

#### Cross-Engine Comparisons

- **Reactor Sweep vs Propagate Ratio:** `0.86x` (propagate faster)

---

### 4. Hardware PMU & Cache Hierarchy Profiling (Phase 3)

| Circuit | Engine Variant | Instructions | Cycles | IPC | L1 Loads | L1 Misses | L2 Loads | L2 Misses | L3 Loads | DRAM Loads | Branches | Branch Misses |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| pci_conf_cyc_addr_dec.v | rx-prop | 28.94M | 14.68M | 1.97 | 43.78M | 449.84K | 449.84K | 3.22K | 17.32K | 948.00 | 12.78M | 318.00K |
| pci_conf_cyc_addr_dec.v | rx-sweep (Linear) | 49.11M | 20.49M | 2.40 | 32.59M | 463.44K | 463.44K | 696.00 | 23.86K | 14.80K | 13.60M | 338.76K |
| pci_conf_cyc_addr_dec.v | rx-oop (OOP Engine) | 29.18M | 16.58M | 1.76 | 50.37M | 632.73K | 632.73K | 11.73K | 30.91K | 3.29K | 10.09M | 290.95K |
| pci_conf_cyc_addr_dec.v | Icarus Verilog | 2.56B | 657.68M | 3.89 | 1.00B | 6.48M | 6.48M | 22.70K | 22.70K | 551.00 | 555.25M | 2.87M |
| pci_conf_cyc_addr_dec.v | Verilator C++ | 10.60K | 1.55M | 0.01 | 1.49M | 16.49K | 16.49K | 451.00 | 451.00 | 0.00 | 379.16K | 546.00 |
| steppermotordrive.v | rx-prop | 153.35M | 35.44M | 4.33 | 63.53M | 247.12K | 247.12K | 641.00 | 5.91K | 183.00 | 18.88M | 54.09K |
| steppermotordrive.v | rx-sweep (Linear) | 152.64M | 41.98M | 3.64 | 73.87M | 271.51K | 271.51K | 1.42K | 5.72K | 566.00 | 43.40M | 334.46K |
| steppermotordrive.v | rx-oop (OOP Engine) | 150.07M | 56.98M | 2.63 | 110.12M | 875.32K | 875.32K | 5.08K | 15.59K | 5.96K | 20.71M | 110.48K |
| steppermotordrive.v | Icarus Verilog | 560.25M | 134.27M | 4.17 | 231.33M | 1.03M | 1.03M | 28.48K | 28.48K | 8.62K | 121.63M | 545.27K |
| steppermotordrive.v | Verilator C++ | 4.12M | 2.48M | 1.66 | 5.01M | 12.20K | 12.20K | 31.00 | 31.00 | 0.00 | 1.38M | 8.71K |
| ss_pcm.v | rx-prop | 567.12M | 150.77M | 3.76 | 260.76M | 12.61M | 12.61M | 15.24K | 44.15K | 17.02K | 69.12M | 791.56K |
| ss_pcm.v | rx-sweep (Linear) | 652.98M | 201.38M | 3.24 | 275.15M | 19.34M | 19.34M | 19.67K | 42.61K | 21.97K | 143.36M | 2.47M |
| ss_pcm.v | rx-oop (OOP Engine) | 671.74M | 299.12M | 2.25 | 431.18M | 30.73M | 30.73M | 16.34K | 59.27K | 27.31K | 87.24M | 1.36M |
| ss_pcm.v | Icarus Verilog | 2.74B | 748.44M | 3.67 | 1.23B | 32.97M | 32.97M | 48.32K | 95.73K | 6.08K | 557.28M | 4.56M |
| ss_pcm.v | Verilator C++ | 4.57M | 7.56M | 0.60 | 10.56M | 24.48K | 24.48K | 1.92K | 12.70K | 0.00 | 1.89M | 2.89K |
| usb_phy.v | rx-prop | 542.71M | 142.16M | 3.82 | 251.42M | 12.59M | 12.59M | 16.27K | 21.55K | 11.49K | 64.86M | 598.04K |
| usb_phy.v | rx-sweep (Linear) | 642.32M | 168.40M | 3.81 | 255.72M | 21.25M | 21.25M | 17.52K | 17.60K | 16.02K | 142.70M | 1.64M |
| usb_phy.v | rx-oop (OOP Engine) | 611.51M | 262.72M | 2.33 | 409.91M | 34.12M | 34.12M | 27.28K | 77.51K | 36.64K | 81.09M | 1.04M |
| usb_phy.v | Icarus Verilog | 2.20B | 637.61M | 3.45 | 1.00B | 29.95M | 29.95M | 50.45K | 109.69K | 2.51K | 444.53M | 4.25M |
| usb_phy.v | Verilator C++ | 2.53M | 8.32M | 0.30 | 15.23M | 12.14K | 12.14K | 755.00 | 4.51K | 0.00 | 1.88M | 9.20K |
| sasc.v | rx-prop | 730.17M | 198.03M | 3.69 | 313.65M | 19.74M | 19.74M | 13.09K | 20.54K | 9.09K | 86.04M | 834.99K |
| sasc.v | rx-sweep (Linear) | 829.95M | 235.65M | 3.52 | 329.31M | 31.77M | 31.77M | 2.69K | 21.50K | 8.47K | 184.11M | 2.75M |
| sasc.v | rx-oop (OOP Engine) | 857.09M | 370.40M | 2.31 | 556.21M | 47.52M | 47.52M | 23.38K | 53.62K | 30.14K | 109.49M | 1.57M |
| sasc.v | Icarus Verilog | 2.49B | 718.28M | 3.47 | 1.14B | 34.44M | 34.44M | 169.16K | 267.85K | 1.90K | 500.66M | 4.75M |
| sasc.v | Verilator C++ | 4.02M | 8.73M | 0.46 | 16.46M | 30.18K | 30.18K | 334.00 | 8.95K | 0.00 | 3.14M | 18.00K |
| simple_spi.v | rx-prop | 642.79M | 174.54M | 3.68 | 317.01M | 21.95M | 21.95M | 30.72K | 30.72K | 17.38K | 80.04M | 399.23K |
| simple_spi.v | rx-sweep (Linear) | 849.91M | 201.96M | 4.21 | 311.54M | 36.22M | 36.22M | 14.82K | 17.66K | 15.97K | 198.42M | 1.46M |
| simple_spi.v | rx-oop (OOP Engine) | 801.72M | 307.17M | 2.61 | 517.69M | 54.19M | 54.19M | 22.82K | 68.53K | 10.22K | 102.49M | 635.24K |
| simple_spi.v | Icarus Verilog | 2.71B | 712.04M | 3.81 | 1.17B | 42.95M | 42.95M | 196.32K | 386.95K | 2.19K | 557.10M | 3.69M |
| simple_spi.v | Verilator C++ | 11.91M | 11.00M | 1.08 | 21.91M | 33.81K | 33.81K | 618.00 | 17.85K | 300.00 | 2.07M | 6.85K |
| pci_spoci_ctrl.v | rx-prop | 308.55M | 79.06M | 3.90 | 166.71M | 2.37M | 2.37M | 27.20K | 51.42K | 28.70K | 47.33M | 202.87K |
| pci_spoci_ctrl.v | rx-sweep (Linear) | 497.66M | 114.01M | 4.36 | 174.09M | 17.72M | 17.72M | 12.40K | 42.19K | 29.91K | 120.31M | 706.15K |
| pci_spoci_ctrl.v | rx-oop (OOP Engine) | 366.47M | 145.12M | 2.53 | 257.69M | 19.00M | 19.00M | 26.86K | 59.51K | 13.27K | 55.77M | 404.93K |
| pci_spoci_ctrl.v | Icarus Verilog | 2.28B | 611.54M | 3.74 | 964.63M | 23.54M | 23.54M | 126.30K | 198.75K | 3.35K | 449.53M | 3.31M |
| pci_spoci_ctrl.v | Verilator C++ | 19.86M | 10.91M | 1.82 | 30.56M | 46.29K | 46.29K | 4.45K | 5.68K | 117.00 | 1.51M | 11.17K |
| i2c.v | rx-prop | 669.36M | 181.62M | 3.69 | 334.86M | 23.55M | 23.55M | 40.91K | 40.97K | 13.48K | 83.62M | 741.77K |
| i2c.v | rx-sweep (Linear) | 887.00M | 233.46M | 3.80 | 337.11M | 37.02M | 37.02M | 12.90K | 29.27K | 11.01K | 204.67M | 2.24M |
| i2c.v | rx-oop (OOP Engine) | 830.98M | 336.80M | 2.47 | 541.20M | 54.05M | 54.05M | 8.99K | 63.94K | 10.44K | 105.85M | 1.17M |
| i2c.v | Icarus Verilog | 3.65B | 977.16M | 3.74 | 1.63B | 53.15M | 53.15M | 658.58K | 1.20M | 4.78K | 725.60M | 5.39M |
| i2c.v | Verilator C++ | 1.24M | 6.22M | 0.20 | 14.38M | 27.14K | 27.14K | 831.00 | 15.05K | 54.00 | 1.13M | 1.95K |
| systemcdes.v | rx-prop | 4.05B | 1.51B | 2.67 | 1.74B | 139.12M | 139.12M | 101.33K | 2.26M | 2.21M | 457.52M | 22.51M |
| systemcdes.v | rx-sweep (Linear) | 4.18B | 1.80B | 2.32 | 1.78B | 141.19M | 141.19M | 93.33K | 2.07M | 2.05M | 694.56M | 32.52M |
| systemcdes.v | rx-oop (OOP Engine) | 4.66B | 3.57B | 1.30 | 3.75B | 236.22M | 236.22M | 3.48M | 7.73M | 2.25M | 576.35M | 43.71M |
| systemcdes.v | Icarus Verilog | 49.74B | 19.12B | 2.60 | 26.93B | 1.04B | 1.04B | 233.11M | 313.94M | 314.74K | 9.90B | 143.14M |
| systemcdes.v | Verilator C++ | 87.65M | 50.97M | 1.72 | 58.90M | 21.54K | 21.54K | 504.00 | 43.78K | 385.00 | 2.91M | 8.00K |
| spi.v | rx-prop | 1.34B | 349.15M | 3.83 | 568.33M | 54.89M | 54.89M | 52.41K | 516.42K | 476.51K | 148.21M | 721.11K |
| spi.v | rx-sweep (Linear) | 1.74B | 477.34M | 3.64 | 636.52M | 80.15M | 80.15M | 51.58K | 565.84K | 498.98K | 416.20M | 4.60M |
| spi.v | rx-oop (OOP Engine) | 1.51B | 585.52M | 2.58 | 934.32M | 94.21M | 94.21M | 401.12K | 1.06M | 311.23K | 192.32M | 1.29M |
| spi.v | Icarus Verilog | 7.88B | 2.08B | 3.79 | 3.45B | 116.76M | 116.76M | 5.55M | 8.78M | 43.59K | 1.59B | 9.63M |
| spi.v | Verilator C++ | 81.91M | 44.32M | 1.85 | 56.60M | 56.72K | 56.72K | 2.02K | 11.79K | 28.00 | 1.66M | 11.32K |
| wb_dma.v | rx-prop | 3.74B | 997.83M | 3.75 | 1.52B | 144.83M | 144.83M | 155.28K | 4.31M | 4.14M | 434.26M | 2.66M |
| wb_dma.v | rx-sweep (Linear) | 4.17B | 1.10B | 3.80 | 1.51B | 177.98M | 177.98M | 2.02M | 10.37M | 4.33M | 926.40M | 9.50M |
| wb_dma.v | rx-oop (OOP Engine) | 4.15B | 1.68B | 2.47 | 2.53B | 258.84M | 258.84M | 11.87M | 28.86M | 3.78M | 524.63M | 4.17M |
| wb_dma.v | Icarus Verilog | 21.83B | 5.42B | 4.03 | 9.31B | 190.18M | 190.18M | 29.34M | 55.61M | 267.13K | 4.31B | 18.02M |
| wb_dma.v | Verilator C++ | 72.89M | 41.22M | 1.77 | 50.95M | 25.43K | 25.43K | 1.67K | 8.60K | 7.00 | 2.86M | 7.03K |
| des_area.v | rx-prop | 4.96B | 1.90B | 2.62 | 2.12B | 143.17M | 143.17M | 179.49K | 4.24M | 4.12M | 583.46M | 29.43M |
| des_area.v | rx-sweep (Linear) | 3.32B | 1.52B | 2.18 | 1.45B | 99.32M | 99.32M | 153.61K | 4.58M | 4.40M | 655.79M | 30.30M |
| des_area.v | rx-oop (OOP Engine) | 5.65B | 4.40B | 1.29 | 4.61B | 267.04M | 267.04M | 6.46M | 13.80M | 4.19M | 712.03M | 55.16M |
| des_area.v | Icarus Verilog | 171.21B | 51.78B | 3.31 | 60.37B | 1.43B | 1.43B | 281.86M | 360.80M | 614.80K | 41.62B | 190.01M |
| des_area.v | Verilator C++ | 137.96M | 63.53M | 2.17 | 85.00M | 15.46K | 15.46K | 401.00 | 37.45K | 155.00 | 2.42M | 3.16K |
| tv80.v | rx-prop | 2.37B | 661.79M | 3.59 | 976.20M | 88.84M | 88.84M | 263.63K | 491.57K | 11.43K | 251.82M | 3.14M |
| tv80.v | rx-sweep (Linear) | 3.27B | 845.45M | 3.87 | 1.08B | 143.88M | 143.88M | 50.31K | 84.84K | 19.03K | 747.36M | 7.45M |
| tv80.v | rx-oop (OOP Engine) | 2.78B | 1.44B | 1.93 | 1.91B | 162.13M | 162.13M | 8.62M | 13.98M | 77.89K | 333.25M | 9.35M |
| tv80.v | Icarus Verilog | 6.88B | 2.00B | 3.45 | 2.67B | 118.84M | 118.84M | 4.60M | 7.37M | 210.54K | 1.52B | 8.11M |
| tv80.v | Verilator C++ | 114.70M | 84.96M | 1.35 | 116.43M | 21.26K | 21.26K | 1.03K | 3.02K | 30.00 | 1.65M | 4.95K |
| systemcaes.v | rx-prop | 5.13B | 1.42B | 3.63 | 2.06B | 183.06M | 183.06M | 4.15M | 13.72M | 4.86M | 577.41M | 4.47M |
| systemcaes.v | rx-sweep (Linear) | 6.13B | 1.66B | 3.68 | 2.19B | 256.66M | 256.66M | 5.72M | 25.98M | 3.95M | 1.41B | 16.28M |
| systemcaes.v | rx-oop (OOP Engine) | 5.67B | 2.90B | 1.95 | 3.75B | 325.87M | 325.87M | 63.24M | 133.72M | 4.66M | 710.78M | 12.54M |
| systemcaes.v | Icarus Verilog | 66.44B | 16.77B | 3.96 | 29.43B | 884.93M | 884.93M | 226.73M | 376.28M | 533.70K | 12.32B | 49.77M |
| systemcaes.v | Verilator C++ | 331.14M | 156.86M | 2.11 | 145.09M | 80.77K | 80.77K | 458.00 | 18.30K | 136.00 | 2.52M | 21.17K |
| mem_ctrl.v | rx-prop | 6.05B | 1.62B | 3.75 | 2.40B | 239.39M | 239.39M | 2.89M | 8.29M | 2.15M | 636.51M | 3.28M |
| mem_ctrl.v | rx-sweep (Linear) | 7.66B | 2.00B | 3.84 | 2.61B | 355.86M | 355.86M | 16.70M | 87.77M | 2.21M | 1.75B | 15.58M |
| mem_ctrl.v | rx-oop (OOP Engine) | 6.80B | 3.22B | 2.11 | 4.23B | 416.27M | 416.27M | 105.49M | 236.63M | 2.37M | 818.12M | 6.33M |
| mem_ctrl.v | Icarus Verilog | 28.80B | 8.66B | 3.33 | 12.64B | 405.73M | 405.73M | 180.83M | 319.07M | 686.75K | 5.75B | 28.77M |
| mem_ctrl.v | Verilator C++ | 289.79M | 164.70M | 1.76 | 180.22M | 91.36K | 91.36K | 1.25K | 5.61K | 4.00 | 3.00M | 11.50K |
| ac97_ctrl.v | rx-prop | 11.05B | 3.09B | 3.57 | 4.38B | 431.92M | 431.92M | 39.55M | 138.48M | 1.22M | 1.12B | 1.67M |
| ac97_ctrl.v | rx-sweep (Linear) | 13.37B | 2.95B | 4.53 | 4.41B | 598.51M | 598.51M | 32.48M | 300.24M | 1.66M | 2.99B | 9.20M |
| ac97_ctrl.v | rx-oop (OOP Engine) | 12.50B | 5.94B | 2.11 | 7.70B | 793.86M | 793.86M | 277.50M | 736.91M | 1.34M | 1.48B | 2.91M |
| ac97_ctrl.v | Icarus Verilog | 33.58B | 10.64B | 3.16 | 13.02B | 541.00M | 541.00M | 286.21M | 578.17M | 1.17M | 7.34B | 18.61M |
| ac97_ctrl.v | Verilator C++ | 188.12M | 103.30M | 1.82 | 143.74M | 61.26K | 61.26K | 3.44K | 10.64K | 5.86K | 1.80M | 6.54K |
| usb_funct.v | rx-prop | 9.29B | 2.71B | 3.42 | 3.72B | 375.25M | 375.25M | 44.36M | 113.95M | 2.12M | 954.10M | 4.04M |
| usb_funct.v | rx-sweep (Linear) | 11.31B | 3.16B | 3.58 | 4.02B | 506.54M | 506.54M | 37.62M | 227.02M | 2.20M | 2.54B | 27.51M |
| usb_funct.v | rx-oop (OOP Engine) | 10.51B | 5.44B | 1.93 | 6.61B | 670.08M | 670.08M | 246.25M | 550.23M | 2.03M | 1.26B | 8.26M |
| usb_funct.v | Icarus Verilog | 35.21B | 10.87B | 3.24 | 15.46B | 575.61M | 575.61M | 229.57M | 418.07M | 1.19M | 6.99B | 36.84M |
| usb_funct.v | Verilator C++ | 253.10M | 158.63M | 1.60 | 182.63M | 82.95K | 82.95K | 303.00 | 6.96K | 181.00 | 2.76M | 12.87K |
| aes_core.v | rx-prop | 13.87B | 5.80B | 2.39 | 5.75B | 642.62M | 642.62M | 76.13M | 145.83M | 4.94M | 1.52B | 68.16M |
| aes_core.v | rx-sweep (Linear) | 15.62B | 6.50B | 2.41 | 6.17B | 738.37M | 738.37M | 69.11M | 198.48M | 4.93M | 2.53B | 86.24M |
| aes_core.v | rx-oop (OOP Engine) | 15.89B | 15.60B | 1.02 | 14.73B | 892.40M | 892.40M | 245.27M | 406.22M | 5.30M | 1.93B | 172.54M |
| aes_core.v | Icarus Verilog | 137.73B | 65.32B | 2.11 | 82.29B | 2.94B | 2.94B | 1.62B | 2.05B | 6.44M | 27.05B | 428.91M |
| aes_core.v | Verilator C++ | 308.48M | 169.64M | 1.82 | 203.90M | 133.56K | 133.56K | 1.19K | 40.27K | 1.53K | 1.68M | 4.91K |
| wb_conmax.v | rx-prop | 9.08B | 2.94B | 3.09 | 3.83B | 344.42M | 344.42M | 60.95M | 180.30M | 23.25M | 1.16B | 9.00M |
| wb_conmax.v | rx-sweep (Linear) | 12.50B | 4.03B | 3.10 | 4.41B | 575.37M | 575.37M | 59.03M | 350.40M | 22.76M | 3.07B | 39.11M |
| wb_conmax.v | rx-oop (OOP Engine) | 9.56B | 5.15B | 1.86 | 6.13B | 536.06M | 536.06M | 195.18M | 420.03M | 20.16M | 1.31B | 17.09M |
| wb_conmax.v | Icarus Verilog | 302.70B | 83.40B | 3.63 | 135.67B | 8.23B | 8.23B | 1.34B | 1.95B | 36.78M | 57.61B | 159.07M |
| wb_conmax.v | Verilator C++ | 906.45M | 412.84M | 2.20 | 497.68M | 385.34K | 385.34K | 16.55K | 77.86K | 20.27K | 2.53M | 21.97K |
| des_perf.v | rx-prop | 128.95B | 71.94B | 1.79 | 53.29B | 6.34B | 6.34B | 3.16B | 6.69B | 5.69M | 13.38B | 591.49M |
| des_perf.v | rx-sweep (Linear) | 128.46B | 73.05B | 1.76 | 55.20B | 5.63B | 5.63B | 2.43B | 5.90B | 4.78M | 21.49B | 976.65M |
| des_perf.v | rx-oop (OOP Engine) | 146.24B | 171.95B | 0.85 | 131.52B | 8.60B | 8.60B | 5.79B | 10.07B | 242.58M | 17.37B | 1.28B |
| des_perf.v | Icarus Verilog | 1098.61B | 1245.00B | 0.88 | 703.32B | 28.28B | 28.28B | 24.92B | 32.88B | 8.61B | 221.64B | 3.36B |
| des_perf.v | Verilator C++ | 2.16B | 1.74B | 1.24 | 1.35B | 4.64M | 4.64M | 123.27M | 123.27M | 7.51K | 2.12M | 12.84K |
| vga_lcd.v | rx-prop | 84.89B | 25.40B | 3.34 | 33.36B | 3.38B | 3.38B | 768.59M | 3.99B | 2.61M | 8.47B | 6.41M |
| vga_lcd.v | rx-sweep (Linear) | 105.04B | 23.74B | 4.42 | 33.28B | 4.61B | 4.61B | 706.87M | 5.30B | 2.32M | 23.90B | 62.12M |
| vga_lcd.v | rx-oop (OOP Engine) | 96.02B | 43.48B | 2.21 | 57.74B | 5.76B | 5.76B | 1.72B | 6.81B | 42.73M | 11.31B | 13.91M |
| vga_lcd.v | Icarus Verilog | 211.89B | 91.50B | 2.32 | 80.66B | 4.12B | 4.12B | 2.47B | 3.92B | 178.82M | 47.49B | 121.14M |
| vga_lcd.v | Verilator C++ | 1.45B | 1.64B | 0.88 | 1.17B | 3.40M | 3.40M | 50.83M | 51.32M | 1.37K | 2.26M | 15.68K |

## DMA

**Execution Parameters:**
- **Target Suite / Path:** `tests/IWLS2005/faraday`
- **Circuits Benchmarked:** 1
- **Simulation Vectors (Phase 3):** 10,000 (Warmup: 10)
- **Verification Vectors (Phase 2):** 100
- **Hardware Profiler:** Linux `perf` kernel PMU counters
- **Sections 3 and 4 re-run 2026-12-25** (one run, Verilator 5.054, Icarus 13.0) after an audit of the benchmark scripts: every simulator now gets the same values on every input in every row, the same warm-up and the same clocks (checked on all circuits). Earlier Icarus times are wrong (mirrored vector file, see ITC99). Sections 1 and 2 are from 2026-10-22.
- **Note (2026-10-22):** re-run after the Verilator library fix: Verilator now compiles `iwls_sequential_harness.verilator_gsclib()` (the cell library with its sequential UDPs as nonblocking modules), because Verilator 5.052 lowers the original UDP flops to blocking assignments, which is order-dependent and slow. Icarus uses the original library; Darion simulates every flop as the 10-gate NAND master-slave of `tests/src/DFFSR.json`, so the flop models differ between the three tools (not a same-netlist comparison). The previous report (blocking-UDP Verilator) is in git history.

---

### 1. Zero-Testbench Memory Footprint (Phase 1)

| Circuit | Gates | Cython Reactor | Pure Python | Icarus Verilog | Verilator C++ |
|:---|---:|---:|---:|---:|---:|
| DMA.v | 31,920 | 56.68 MB (85.3 MB peak) | N/A | 103.10 MB (111.0 MB peak) | 1.21 MB (4.9 MB peak) |

---

### 2. Zero-Testbench Load & Compilation Times (Phase 1)

| Circuit | Gates | Cython Reactor | Pure Python | Icarus Verilog | Verilator C++ |
|:---|---:|---:|---:|---:|---:|
| DMA.v | 31,920 | 49.49 ms (9.369 ms opt) | N/A | 505.91 ms | 12.88 s |

---

### 3. High-Throughput Simulation Performance (Phase 3)

#### Simulation Wall-Clock Time (ms)

| Circuit | rx-prop (ms) | rx-sweep (ms) | rx-oop (ms) | Pure Python (ms) | Icarus (ms) | Verilator (ms) |
|:---|---:|---:|---:|---:|---:|---:|
| DMA.v | 990.14 ms | 1128.27 ms | 1864.14 ms | N/A | 6219.02 ms | 87.13 ms |

#### Speedup Analysis (vs Baseline: Icarus = 1.00x)

| Circuit | rx-prop | rx-sweep | rx-oop | Pure Python | Icarus | Verilator C++ |
|:---|---:|---:|---:|---:|---:|---:|
| DMA.v | 6.28x | 5.51x | 3.34x | N/A | 1.00x | 71.38x |

#### Total Gate Evaluations

| Circuit | Gates | rx-prop Evals | rx-sweep Evals | rx-oop Evals | Pure Python Evals |
|:---|---:|---:|---:|---:|---:|
| DMA.v | 32,182 | 389,922,414 | 386,933,178 | 390,142,555 | N/A |

#### Geo-Mean Speedup Highlights (Baseline: Icarus = 1.00x)

- **rx-prop (Wavefront BFS):** `6.28x`
- **rx-sweep (Linear Compiled):** `5.51x`
- **rx-oop (OOP Graph):** `3.34x`
- **Icarus Verilog:** `1.00x (Baseline)`
- **Verilator C++:** `71.38x`

#### Gate Evaluation Highlights

- **Reactor Sweep vs Propagate Total Evaluations Ratio:** `0.99x` (propagate performed more evaluations)

#### Cross-Engine Comparisons

- **Reactor Sweep vs Propagate Ratio:** `0.88x` (propagate faster)

---

### 4. Hardware PMU & Cache Hierarchy Profiling (Phase 3)

| Circuit | Engine Variant | Instructions | Cycles | IPC | L1 Loads | L1 Misses | L2 Loads | L2 Misses | L3 Loads | DRAM Loads | Branches | Branch Misses |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| DMA.v | rx-prop | 12.61B | 3.72B | 3.39 | 5.14B | 470.15M | 470.15M | 66.23M | 218.79M | 13.70M | 1.42B | 6.68M |
| DMA.v | rx-sweep (Linear) | 15.90B | 4.21B | 3.78 | 5.50B | 711.41M | 711.41M | 59.50M | 460.09M | 13.56M | 3.70B | 26.99M |
| DMA.v | rx-oop (OOP Engine) | 13.90B | 6.83B | 2.03 | 8.66B | 827.72M | 827.72M | 288.04M | 849.18M | 12.29M | 1.75B | 13.12M |
| DMA.v | Icarus Verilog | 84.60B | 25.04B | 3.38 | 37.40B | 951.04M | 951.04M | 541.40M | 884.01M | 2.04M | 16.41B | 65.75M |
| DMA.v | Verilator C++ | 578.12M | 305.30M | 1.89 | 339.40M | 259.44K | 259.44K | 5.79K | 47.89K | 17.52K | 2.57M | 19.27K |

## EPFL

**Execution Parameters:**
- **Target Suite / Path:** `tests/EPFL_parsed`
- **Circuits Benchmarked:** 11
- **Simulation Vectors (Phase 3):** 50,000 (Warmup: 10)
- **Verification Vectors (Phase 2):** 100
- **Hardware Profiler:** Linux `perf` kernel PMU counters
- **Sections 3 and 4 re-run 2026-12-25** (one run, Verilator 5.054, Icarus 13.0) after an audit of the benchmark scripts: every simulator now gets the same values on every input in every row, the same warm-up and the same clocks (checked on all circuits). The Verilator testbench turned text into input values inside the timed loop before, which is now done before the timer starts; this changed Verilator's times very little.

---

### 1. Zero-Testbench Memory Footprint (Phase 1)

| Circuit | Gates | Cython Reactor | Pure Python | Icarus Verilog | Verilator C++ |
|:---|---:|---:|---:|---:|---:|
| ctrl.v | 340 | 0.59 MB (28.4 MB peak) | 0.43 MB (33.4 MB peak) | 0.16 MB (8.0 MB peak) | 0.71 MB (4.4 MB peak) |
| int2float.v | 461 | 0.63 MB (28.6 MB peak) | 0.55 MB (33.6 MB peak) | 0.21 MB (8.1 MB peak) | 0.73 MB (4.4 MB peak) |
| dec.v | 576 | 0.78 MB (28.7 MB peak) | 0.71 MB (33.7 MB peak) | 0.21 MB (8.1 MB peak) | 0.62 MB (4.3 MB peak) |
| router.v | 576 | 0.76 MB (28.5 MB peak) | 0.69 MB (33.7 MB peak) | 0.31 MB (8.1 MB peak) | 0.71 MB (4.4 MB peak) |
| cavlc.v | 1,300 | 1.42 MB (29.4 MB peak) | 1.64 MB (34.7 MB peak) | 0.64 MB (8.5 MB peak) | 0.71 MB (4.4 MB peak) |
| priority.v | 2,043 | 1.91 MB (30.0 MB peak) | 2.48 MB (35.5 MB peak) | 0.97 MB (8.9 MB peak) | 0.85 MB (4.4 MB peak) |
| adder.v | 2,547 | 2.41 MB (30.2 MB peak) | 2.93 MB (35.9 MB peak) | 1.22 MB (9.1 MB peak) | 0.79 MB (4.5 MB peak) |
| i2c.v | 2,480 | 2.42 MB (30.3 MB peak) | 2.88 MB (36.0 MB peak) | 1.18 MB (9.0 MB peak) | 0.73 MB (4.4 MB peak) |
| bar.v | 5,526 | 5.45 MB (33.4 MB peak) | 6.84 MB (39.8 MB peak) | 3.23 MB (11.0 MB peak) | 0.80 MB (4.5 MB peak) |
| max.v | 6,025 | 5.79 MB (33.7 MB peak) | 7.18 MB (40.3 MB peak) | 3.41 MB (11.3 MB peak) | 0.89 MB (4.6 MB peak) |
| arbiter.v | 23,618 | 23.36 MB (51.2 MB peak) | 29.18 MB (62.2 MB peak) | 15.18 MB (23.1 MB peak) | 0.88 MB (4.6 MB peak) |

---

### 2. Zero-Testbench Load & Compilation Times (Phase 1)

| Circuit | Gates | Cython Reactor | Pure Python | Icarus Verilog | Verilator C++ |
|:---|---:|---:|---:|---:|---:|
| ctrl.v | 340 | 0.87 ms (0.027 ms opt) | 2.59 ms | 3.71 ms | 2.49 s |
| int2float.v | 461 | 1.09 ms (0.037 ms opt) | 2.85 ms | 3.87 ms | 2.50 s |
| dec.v | 576 | 1.13 ms (0.031 ms opt) | 2.89 ms | 3.75 ms | 2.51 s |
| router.v | 576 | 1.24 ms (0.038 ms opt) | 3.00 ms | 4.18 ms | 2.50 s |
| cavlc.v | 1,300 | 2.63 ms (0.105 ms opt) | 4.75 ms | 6.98 ms | 2.51 s |
| priority.v | 2,043 | 3.73 ms (0.120 ms opt) | 6.14 ms | 9.76 ms | 2.55 s |
| adder.v | 2,547 | 4.39 ms (0.121 ms opt) | 6.92 ms | 11.20 ms | 2.56 s |
| i2c.v | 2,480 | 4.46 ms (0.183 ms opt) | 7.16 ms | 12.20 ms | 2.56 s |
| bar.v | 5,526 | 10.45 ms (0.347 ms opt) | 15.76 ms | 25.07 ms | 3.10 s |
| max.v | 6,025 | 10.86 ms (0.346 ms opt) | 16.42 ms | 26.38 ms | 2.80 s |
| arbiter.v | 23,618 | 44.03 ms (1.779 ms opt) | 61.99 ms | 118.41 ms | 8.24 s |

---

### 3. High-Throughput Simulation Performance (Phase 3)

#### Simulation Wall-Clock Time (ms)

| Circuit | rx-prop (ms) | rx-sweep (ms) | rx-oop (ms) | Pure Python (ms) | Icarus (ms) | Verilator (ms) |
|:---|---:|---:|---:|---:|---:|---:|
| ctrl.v | 45.08 ms | 45.80 ms | 105.29 ms | 2611.16 ms | 403.33 ms | 3.20 ms |
| int2float.v | 43.96 ms | 80.81 ms | 112.71 ms | 2899.32 ms | 495.31 ms | 3.89 ms |
| dec.v | 13.64 ms | 22.24 ms | 21.34 ms | 1335.92 ms | 169.89 ms | 4.39 ms |
| router.v | 64.27 ms | 63.02 ms | 134.36 ms | 3301.34 ms | 722.42 ms | 7.15 ms |
| cavlc.v | 132.43 ms | 232.55 ms | 347.77 ms | 8870.12 ms | 1397.76 ms | 8.40 ms |
| priority.v | 230.54 ms | 227.07 ms | 414.85 ms | 12.95 s | 13.41 s | 44.42 ms |
| adder.v | 376.57 ms | 334.20 ms | 795.12 ms | 24.39 s | 3740.16 ms | 64.41 ms |
| i2c.v | 254.60 ms | 454.74 ms | 545.06 ms | 14.26 s | 2855.38 ms | 26.57 ms |
| bar.v | 594.99 ms | 824.19 ms | 1040.12 ms | 57.35 s | 7145.40 ms | 62.33 ms |
| max.v | 932.27 ms | 1212.57 ms | 2078.86 ms | 64.48 s | 12.37 s | 51.36 ms |
| arbiter.v | 1797.22 ms | 1674.74 ms | 3744.72 ms | 137.13 s | 17.75 s | 175.84 ms |

#### Speedup Analysis (vs Baseline: Icarus = 1.00x)

| Circuit | rx-prop | rx-sweep | rx-oop | Pure Python | Icarus | Verilator C++ |
|:---|---:|---:|---:|---:|---:|---:|
| ctrl.v | 8.95x | 8.81x | 3.83x | 0.15x | 1.00x | 126.00x |
| int2float.v | 11.27x | 6.13x | 4.39x | 0.17x | 1.00x | 127.39x |
| dec.v | 12.45x | 7.64x | 7.96x | 0.13x | 1.00x | 38.69x |
| router.v | 11.24x | 11.46x | 5.38x | 0.22x | 1.00x | 101.02x |
| cavlc.v | 10.55x | 6.01x | 4.02x | 0.16x | 1.00x | 166.31x |
| priority.v | 58.17x | 59.06x | 32.33x | 1.04x | 1.00x | 301.88x |
| adder.v | 9.93x | 11.19x | 4.70x | 0.15x | 1.00x | 58.07x |
| i2c.v | 11.22x | 6.28x | 5.24x | 0.20x | 1.00x | 107.47x |
| bar.v | 12.01x | 8.67x | 6.87x | 0.12x | 1.00x | 114.64x |
| max.v | 13.27x | 10.20x | 5.95x | 0.19x | 1.00x | 240.85x |
| arbiter.v | 9.87x | 10.60x | 4.74x | 0.13x | 1.00x | 100.93x |

#### Total Gate Evaluations

| Circuit | Gates | rx-prop Evals | rx-sweep Evals | rx-oop Evals | Pure Python Evals |
|:---|---:|---:|---:|---:|---:|
| ctrl.v | 341 | 15,739,886 | 10,974,418 | 15,658,106 | 17,074,033 |
| int2float.v | 461 | 16,766,693 | 14,242,630 | 16,766,560 | 18,880,814 |
| dec.v | 576 | 6,880,271 | 6,441,978 | 6,880,271 | 9,484,429 |
| router.v | 577 | 16,461,182 | 13,361,600 | 16,464,462 | 18,929,784 |
| cavlc.v | 1,300 | 49,456,726 | 39,193,325 | 49,467,635 | 58,016,557 |
| priority.v | 2,043 | 69,396,620 | 52,597,845 | 69,396,620 | 77,015,512 |
| adder.v | 2,547 | 96,619,453 | 77,846,568 | 96,759,181 | 133,602,661 |
| i2c.v | 2,481 | 75,127,544 | 67,254,459 | 75,136,112 | 82,893,418 |
| bar.v | 5,526 | 259,663,641 | 170,503,222 | 260,675,986 | 346,748,531 |
| max.v | 6,025 | 298,198,879 | 195,360,744 | 298,204,263 | 365,421,111 |
| arbiter.v | 23,618 | 648,660,275 | 563,934,808 | 648,660,275 | 884,846,328 |

#### Geo-Mean Speedup Highlights (Baseline: Icarus = 1.00x)

- **rx-prop (Wavefront BFS):** `12.81x`
- **rx-sweep (Linear Compiled):** `10.09x`
- **rx-oop (OOP Graph):** `6.11x`
- **Pure Python Engine:** `0.19x`
- **Icarus Verilog:** `1.00x (Baseline)`
- **Verilator C++:** `116.72x`

#### Gate Evaluation Highlights

- **Reactor Sweep vs Propagate Total Evaluations Ratio:** `0.79x` (propagate performed more evaluations)

#### Cross-Engine Comparisons

- **Cython Reactor (`rx-prop`) vs Pure Python:** `67.54x` faster
- **Cython Reactor (`rx-sweep`) vs Pure Python:** `53.22x` faster
- **Reactor Sweep vs Propagate Ratio:** `0.79x` (propagate faster)

---

### 4. Hardware PMU & Cache Hierarchy Profiling (Phase 3)

| Circuit | Engine Variant | Instructions | Cycles | IPC | L1 Loads | L1 Misses | L2 Loads | L2 Misses | L3 Loads | DRAM Loads | Branches | Branch Misses |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ctrl.v | rx-prop | 524.75M | 150.67M | 3.48 | 255.47M | 887.68K | 887.68K | 15.28K | 30.69K | 12.96K | 67.79M | 1.83M |
| ctrl.v | rx-sweep (Linear) | 391.60M | 172.76M | 2.27 | 189.23M | 825.18K | 825.18K | 16.04K | 21.52K | 5.82K | 87.86M | 3.27M |
| ctrl.v | rx-oop (OOP Engine) | 622.86M | 378.65M | 1.64 | 487.04M | 5.13M | 5.13M | 17.72K | 49.68K | 14.54K | 81.00M | 4.60M |
| ctrl.v | Pure Python Engine | 405.14M | 87.13M | 4.65 | 190.66M | 1.81M | 1.81M | 1.84K | 8.82K | 590.00 | 56.13M | 149.64K |
| ctrl.v | Icarus Verilog | 5.09B | 1.44B | 3.54 | 2.42B | 42.39M | 42.39M | 1.69K | 10.96K | 684.00 | 1.02B | 10.61M |
| ctrl.v | Verilator C++ | 8.26M | 8.52M | 0.97 | 12.84M | 27.25K | 27.25K | 1.50K | 8.90K | 0.00 | 3.82M | 32.62K |
| int2float.v | rx-prop | 560.82M | 159.62M | 3.51 | 250.21M | 1.06M | 1.06M | 12.75K | 60.75K | 29.20K | 73.88M | 1.67M |
| int2float.v | rx-sweep (Linear) | 501.80M | 299.59M | 1.67 | 286.69M | 1.23M | 1.23M | 13.20K | 35.64K | 5.95K | 113.62M | 6.56M |
| int2float.v | rx-oop (OOP Engine) | 628.89M | 397.39M | 1.58 | 525.75M | 9.22M | 9.22M | 23.39K | 101.46K | 54.58K | 84.33M | 4.95M |
| int2float.v | Pure Python Engine | 473.35M | 103.92M | 4.56 | 224.96M | 1.01M | 1.01M | 4.83K | 7.54K | 604.00 | 68.17M | 170.11K |
| int2float.v | Icarus Verilog | 5.73B | 1.78B | 3.22 | 2.80B | 63.02M | 63.02M | 9.54K | 18.14K | 521.00 | 1.14B | 14.57M |
| int2float.v | Verilator C++ | 8.36M | 12.37M | 0.68 | 17.53M | 34.95K | 34.95K | 1.41K | 14.82K | 0.00 | 4.12M | 107.57K |
| dec.v | rx-prop | 173.12M | 51.64M | 3.35 | 109.65M | 740.46K | 740.46K | 3.40K | 20.33K | 8.03K | 27.38M | 280.34K |
| dec.v | rx-sweep (Linear) | 185.58M | 73.06M | 2.54 | 113.65M | 749.09K | 749.09K | 4.53K | 35.75K | 3.37K | 59.84M | 1.24M |
| dec.v | rx-oop (OOP Engine) | 193.02M | 78.20M | 2.47 | 153.20M | 1.89M | 1.89M | 17.20K | 52.75K | 7.75K | 32.73M | 345.56K |
| dec.v | Pure Python Engine | 181.82M | 38.96M | 4.67 | 114.66M | 519.64K | 519.64K | 755.00 | 7.96K | 402.00 | 29.40M | 46.35K |
| dec.v | Icarus Verilog | 2.45B | 602.70M | 4.06 | 1.07B | 24.20M | 24.20M | 604.00 | 10.47K | 425.00 | 493.84M | 3.61M |
| dec.v | Verilator C++ | 18.46M | 12.88M | 1.43 | 34.70M | 33.17K | 33.17K | 1.37K | 13.59K | 19.00 | 4.58M | 47.83K |
| router.v | rx-prop | 740.42M | 269.65M | 2.75 | 377.67M | 4.27M | 4.27M | 160.19K | 2.76M | 2.68M | 117.16M | 4.26M |
| router.v | rx-sweep (Linear) | 673.69M | 265.55M | 2.54 | 348.77M | 4.26M | 4.26M | 144.72K | 2.98M | 2.84M | 157.07M | 4.17M |
| router.v | rx-oop (OOP Engine) | 752.86M | 511.76M | 1.47 | 600.39M | 12.59M | 12.59M | 74.93K | 2.67M | 2.36M | 117.09M | 6.87M |
| router.v | Pure Python Engine | 517.54M | 109.34M | 4.73 | 257.47M | 1.37M | 1.37M | 772.00 | 32.20K | 3.80K | 72.93M | 200.12K |
| router.v | Icarus Verilog | 9.39B | 2.58B | 3.63 | 4.36B | 80.72M | 80.72M | 35.42K | 69.98K | 2.30K | 1.85B | 18.11M |
| router.v | Verilator C++ | 30.60M | 18.54M | 1.65 | 44.76M | 113.00K | 113.00K | 1.70K | 81.22K | 108.00 | 3.85M | 36.52K |
| cavlc.v | rx-prop | 1.63B | 474.03M | 3.43 | 685.44M | 21.55M | 21.55M | 17.44K | 38.31K | 18.98K | 190.54M | 4.77M |
| cavlc.v | rx-sweep (Linear) | 1.29B | 802.94M | 1.60 | 744.46M | 25.43M | 25.43M | 13.88K | 28.49K | 8.57K | 277.14M | 18.71M |
| cavlc.v | rx-oop (OOP Engine) | 1.89B | 1.25B | 1.51 | 1.51B | 52.41M | 52.41M | 51.38K | 111.41K | 68.32K | 231.50M | 14.48M |
| cavlc.v | Pure Python Engine | 1.38B | 304.60M | 4.54 | 640.64M | 3.48M | 3.48M | 96.53K | 135.90K | 2.85K | 190.11M | 593.81K |
| cavlc.v | Icarus Verilog | 15.29B | 5.00B | 3.06 | 7.77B | 306.21M | 306.21M | 122.76K | 168.40K | 17.23K | 3.08B | 37.57M |
| cavlc.v | Verilator C++ | 36.66M | 21.06M | 1.74 | 34.23M | 3.25K | 3.25K | 1.71K | 18.57K | 140.00 | 4.10M | 104.44K |
| priority.v | rx-prop | 2.86B | 921.47M | 3.11 | 1.25B | 55.84M | 55.84M | 318.34K | 6.60M | 6.24M | 398.73M | 8.01M |
| priority.v | rx-sweep (Linear) | 2.33B | 911.29M | 2.55 | 1.08B | 55.41M | 55.41M | 277.02K | 6.54M | 6.33M | 521.58M | 13.71M |
| priority.v | rx-oop (OOP Engine) | 3.12B | 1.57B | 1.99 | 2.05B | 105.68M | 105.68M | 274.12K | 6.38M | 5.89M | 419.43M | 12.53M |
| priority.v | Pure Python Engine | 2.04B | 442.35M | 4.60 | 970.77M | 4.04M | 4.04M | 502.84K | 793.96K | 22.60K | 291.93M | 802.20K |
| priority.v | Icarus Verilog | 182.31B | 48.18B | 3.78 | 86.80B | 2.38B | 2.38B | 4.51M | 7.46M | 32.65K | 36.42B | 246.11M |
| priority.v | Verilator C++ | 175.41M | 152.65M | 1.15 | 130.83M | 121.12K | 121.12K | 2.04K | 165.83K | 19.80K | 16.27M | 730.67K |
| adder.v | rx-prop | 4.29B | 1.53B | 2.80 | 1.99B | 90.56M | 90.56M | 592.75K | 13.07M | 12.34M | 633.13M | 17.75M |
| adder.v | rx-sweep (Linear) | 3.72B | 1.39B | 2.68 | 1.80B | 88.53M | 88.53M | 550.38K | 13.19M | 12.58M | 826.25M | 18.83M |
| adder.v | rx-oop (OOP Engine) | 4.52B | 3.00B | 1.51 | 3.54B | 160.19M | 160.19M | 491.51K | 12.25M | 10.82M | 648.97M | 35.10M |
| adder.v | Pure Python Engine | 3.92B | 847.59M | 4.63 | 1.83B | 7.85M | 7.85M | 1.44M | 2.67M | 74.74K | 556.57M | 1.39M |
| adder.v | Icarus Verilog | 50.66B | 13.41B | 3.78 | 23.75B | 735.99M | 735.99M | 3.06M | 4.10M | 61.93K | 9.97B | 68.41M |
| adder.v | Verilator C++ | 233.61M | 232.98M | 1.00 | 171.59M | 323.16K | 323.16K | 2.65K | 131.62K | 2.19K | 14.76M | 1.28M |
| i2c.v | rx-prop | 2.99B | 1.04B | 2.86 | 1.34B | 74.56M | 74.56M | 443.87K | 8.24M | 7.83M | 406.33M | 12.34M |
| i2c.v | rx-sweep (Linear) | 2.86B | 1.76B | 1.62 | 1.50B | 81.06M | 81.06M | 446.38K | 8.24M | 7.98M | 632.60M | 38.91M |
| i2c.v | rx-oop (OOP Engine) | 3.15B | 2.03B | 1.55 | 2.44B | 122.49M | 122.49M | 325.20K | 7.43M | 6.56M | 435.47M | 24.01M |
| i2c.v | Pure Python Engine | 2.18B | 491.71M | 4.44 | 1.04B | 5.00M | 5.00M | 882.97K | 1.46M | 63.10K | 318.09M | 739.55K |
| i2c.v | Icarus Verilog | 35.13B | 10.24B | 3.43 | 16.96B | 554.61M | 554.61M | 10.47M | 15.52M | 32.86K | 6.98B | 61.73M |
| i2c.v | Verilator C++ | 197.49M | 88.63M | 2.23 | 116.70M | 161.40K | 161.40K | 1.18K | 70.65K | 2.62K | 13.76M | 1.14M |
| bar.v | rx-prop | 8.89B | 2.21B | 4.03 | 3.59B | 249.18M | 249.18M | 85.01K | 5.58M | 5.30M | 1.03B | 4.69M |
| bar.v | rx-sweep (Linear) | 5.97B | 3.02B | 1.97 | 3.03B | 158.70M | 158.70M | 73.94K | 5.53M | 5.49M | 1.26B | 61.48M |
| bar.v | rx-oop (OOP Engine) | 9.94B | 3.81B | 2.61 | 5.82B | 427.24M | 427.24M | 915.99K | 7.80M | 5.88M | 1.24B | 7.05M |
| bar.v | Pure Python Engine | 1.75B | 391.18M | 4.46 | 788.44M | 4.66M | 4.66M | 1.88M | 2.91M | 21.32K | 243.67M | 336.70K |
| bar.v | Icarus Verilog | 93.96B | 25.52B | 3.68 | 42.84B | 2.39B | 2.39B | 419.75M | 565.01M | 47.34K | 18.85B | 64.52M |
| bar.v | Verilator C++ | 338.12M | 217.99M | 1.55 | 212.60M | 250.27K | 250.27K | 2.22K | 68.22K | 89.00 | 24.43M | 1.51M |
| max.v | rx-prop | 11.85B | 3.77B | 3.14 | 5.13B | 410.49M | 410.49M | 1.42M | 29.44M | 27.99M | 1.59B | 26.74M |
| max.v | rx-sweep (Linear) | 8.64B | 4.78B | 1.81 | 4.60B | 265.21M | 265.21M | 1.28M | 28.97M | 27.79M | 1.89B | 97.24M |
| max.v | rx-oop (OOP Engine) | 12.74B | 7.81B | 1.63 | 9.59B | 612.95M | 612.95M | 9.18M | 36.86M | 22.11M | 1.73B | 73.47M |
| max.v | Pure Python Engine | 1.90B | 430.29M | 4.42 | 893.53M | 4.71M | 4.71M | 1.76M | 2.99M | 23.24K | 267.57M | 580.28K |
| max.v | Icarus Verilog | 146.51B | 44.28B | 3.31 | 73.62B | 2.70B | 2.70B | 509.47M | 733.22M | 99.06K | 28.84B | 232.42M |
| max.v | Verilator C++ | 450.20M | 173.29M | 2.60 | 267.31M | 454.70K | 454.70K | 1.92K | 251.27K | 99.23K | 11.66M | 792.70K |
| arbiter.v | rx-prop | 21.85B | 6.59B | 3.31 | 8.81B | 620.17M | 620.17M | 14.55M | 103.30M | 12.29M | 2.50B | 21.21M |
| arbiter.v | rx-sweep (Linear) | 21.04B | 6.18B | 3.40 | 7.92B | 619.56M | 619.56M | 20.61M | 114.98M | 12.95M | 4.49B | 61.84M |
| arbiter.v | rx-oop (OOP Engine) | 24.55B | 13.49B | 1.82 | 15.28B | 1.24B | 1.24B | 461.60M | 812.68M | 11.08M | 3.03B | 37.78M |
| arbiter.v | Pure Python Engine | 1.90B | 435.91M | 4.35 | 882.03M | 6.72M | 6.72M | 3.39M | 5.49M | 311.50K | 268.89M | 210.64K |
| arbiter.v | Icarus Verilog | 205.65B | 63.25B | 3.25 | 96.56B | 5.79B | 5.79B | 2.92B | 5.45B | 339.84K | 41.14B | 94.41M |
| arbiter.v | Verilator C++ | 710.44M | 618.48M | 1.15 | 536.53M | 512.72K | 512.72K | 1.67K | 174.03K | 54.88K | 25.20M | 3.78M |

## EPFL_large

**Execution Parameters:**
- **Target Suite / Path:** `tests/EPFL_large_parsed`
- **Circuits Benchmarked:** 8
- **Simulation Vectors (Phase 3):** 500 (Warmup: 10)
- **Verification Vectors (Phase 2):** 100
- **Hardware Profiler:** Linux `perf` kernel PMU counters
- **Sections 3 and 4 re-run 2026-12-25** (one run, Verilator 5.054, Icarus 13.0) after an audit of the benchmark scripts: every simulator now gets the same values on every input in every row, the same warm-up and the same clocks (checked on all circuits). The Verilator testbench turned text into input values inside the timed loop before, which is now done before the timer starts; this changed Verilator's times very little.

---

### 1. Zero-Testbench Memory Footprint (Phase 1)

| Circuit | Gates | Cython Reactor | Pure Python | Icarus Verilog | Verilator C++ |
|:---|---:|---:|---:|---:|---:|
| sin.v | 8,947 | 8.32 MB (36.2 MB peak) | N/A | 5.40 MB (13.2 MB peak) | 0.87 MB (4.5 MB peak) |
| voter.v | 27,720 | 28.47 MB (56.2 MB peak) | N/A | 17.81 MB (25.7 MB peak) | 1.15 MB (4.9 MB peak) |
| square.v | 35,687 | 34.35 MB (62.2 MB peak) | N/A | 22.56 MB (30.4 MB peak) | 1.23 MB (4.9 MB peak) |
| sqrt.v | 41,234 | 37.52 MB (65.5 MB peak) | N/A | 27.04 MB (35.0 MB peak) | 1.08 MB (4.8 MB peak) |
| multiplier.v | 50,760 | 47.06 MB (74.9 MB peak) | N/A | 33.05 MB (40.9 MB peak) | 1.24 MB (4.9 MB peak) |
| log2.v | 54,531 | 52.49 MB (80.4 MB peak) | N/A | 35.41 MB (43.3 MB peak) | 1.06 MB (4.8 MB peak) |
| mem_ctrl.v | 84,974 | 77.56 MB (105.4 MB peak) | N/A | 55.38 MB (63.3 MB peak) | 1.55 MB (5.3 MB peak) |
| div.v | 101,859 | 95.70 MB (123.6 MB peak) | N/A | 67.35 MB (75.2 MB peak) | 1.60 MB (5.3 MB peak) |

---

### 2. Zero-Testbench Load & Compilation Times (Phase 1)

| Circuit | Gates | Cython Reactor | Pure Python | Icarus Verilog | Verilator C++ |
|:---|---:|---:|---:|---:|---:|
| sin.v | 8,947 | 6.34 ms (0.704 ms opt) | N/A | 40.05 ms | 2.89 s |
| voter.v | 27,720 | 18.95 ms (2.044 ms opt) | N/A | 133.07 ms | 4.41 s |
| square.v | 35,687 | 24.76 ms (3.924 ms opt) | N/A | 178.17 ms | 5.41 s |
| sqrt.v | 41,234 | 29.20 ms (3.710 ms opt) | N/A | 212.38 ms | 5.69 s |
| multiplier.v | 50,760 | 37.53 ms (7.194 ms opt) | N/A | 269.43 ms | 6.63 s |
| log2.v | 54,531 | 40.13 ms (8.849 ms opt) | N/A | 302.69 ms | 7.45 s |
| mem_ctrl.v | 84,974 | 66.25 ms (18.053 ms opt) | N/A | 902.39 ms | 13.02 s |
| div.v | 101,859 | 104.85 ms (15.521 ms opt) | N/A | 621.58 ms | 21.18 s |

---

### 3. High-Throughput Simulation Performance (Phase 3)

#### Simulation Wall-Clock Time (ms)

| Circuit | rx-prop (ms) | rx-sweep (ms) | rx-oop (ms) | Pure Python (ms) | Icarus (ms) | Verilator (ms) |
|:---|---:|---:|---:|---:|---:|---:|
| sin.v | 182.77 ms | 13.84 ms | 471.06 ms | N/A | 1575.06 ms | 1.33 ms |
| voter.v | 154.61 ms | 37.80 ms | 393.43 ms | N/A | 1439.47 ms | 2.87 ms |
| square.v | 132.64 ms | 55.61 ms | 322.18 ms | N/A | 1069.53 ms | 5.11 ms |
| sqrt.v | 16.32 s | 64.51 ms | 32.47 s | N/A | 129.55 s | 3.16 ms |
| multiplier.v | 1052.17 ms | 72.44 ms | 2750.93 ms | N/A | 8933.99 ms | 3.29 ms |
| log2.v | 4824.35 ms | 81.28 ms | 12.01 s | N/A | 43.03 s | 5.15 ms |
| mem_ctrl.v | 168.52 ms | 151.25 ms | 392.62 ms | N/A | 1845.09 ms | 26.00 ms |
| div.v | 323.97 ms | 107.97 ms | 593.44 ms | N/A | 2693.30 ms | 10.82 ms |

#### Speedup Analysis (vs Baseline: Icarus = 1.00x)

| Circuit | rx-prop | rx-sweep | rx-oop | Pure Python | Icarus | Verilator C++ |
|:---|---:|---:|---:|---:|---:|---:|
| sin.v | 8.62x | 113.78x | 3.34x | N/A | 1.00x | 1181.49x |
| voter.v | 9.31x | 38.08x | 3.66x | N/A | 1.00x | 501.63x |
| square.v | 8.06x | 19.23x | 3.32x | N/A | 1.00x | 209.27x |
| sqrt.v | 7.94x | 2008.26x | 3.99x | N/A | 1.00x | 41029.16x |
| multiplier.v | 8.49x | 123.33x | 3.25x | N/A | 1.00x | 2715.86x |
| log2.v | 8.92x | 529.41x | 3.58x | N/A | 1.00x | 8363.31x |
| mem_ctrl.v | 10.95x | 12.20x | 4.70x | N/A | 1.00x | 70.97x |
| div.v | 8.31x | 24.94x | 4.54x | N/A | 1.00x | 248.92x |

#### Total Gate Evaluations

| Circuit | Gates | rx-prop Evals | rx-sweep Evals | rx-oop Evals | Pure Python Evals |
|:---|---:|---:|---:|---:|---:|
| sin.v | 8,947 | 49,861,993 | 2,500,692 | 53,215,082 | N/A |
| voter.v | 27,720 | 39,634,421 | 8,096,431 | 42,507,804 | N/A |
| square.v | 35,687 | 31,161,785 | 10,001,625 | 31,956,737 | N/A |
| sqrt.v | 41,234 | 3,391,656,561 | 14,436,886 | 3,172,089,918 | N/A |
| multiplier.v | 50,760 | 241,547,037 | 16,050,498 | 254,265,116 | N/A |
| log2.v | 54,531 | 1,045,537,924 | 15,721,187 | 1,104,142,382 | N/A |
| mem_ctrl.v | 84,974 | 34,129,877 | 23,859,879 | 39,409,969 | N/A |
| div.v | 101,859 | 63,202,150 | 30,616,061 | 63,102,026 | N/A |

#### Geo-Mean Speedup Highlights (Baseline: Icarus = 1.00x)

- **rx-prop (Wavefront BFS):** `8.78x`
- **rx-sweep (Linear Compiled):** `87.14x`
- **rx-oop (OOP Graph):** `3.76x`
- **Icarus Verilog:** `1.00x (Baseline)`
- **Verilator C++:** `1093.34x`

#### Gate Evaluation Highlights

- **Reactor Sweep vs Propagate Total Evaluations Ratio:** `0.09x` (propagate performed more evaluations)

#### Cross-Engine Comparisons

- **Reactor Sweep vs Propagate Ratio:** `9.92x` (sweep faster)

---

### 4. Hardware PMU & Cache Hierarchy Profiling (Phase 3)

| Circuit | Engine Variant | Instructions | Cycles | IPC | L1 Loads | L1 Misses | L2 Loads | L2 Misses | L3 Loads | DRAM Loads | Branches | Branch Misses |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| sin.v | rx-prop | 1.64B | 654.11M | 2.51 | 698.35M | 63.36M | 63.36M | 4.43K | 8.45K | 85.00 | 184.50M | 9.81M |
| sin.v | rx-sweep (Linear) | 74.46M | 41.48M | 1.79 | 48.12M | 2.67M | 2.67M | 3.73K | 3.73K | 116.00 | 16.69M | 1.16M |
| sin.v | rx-oop (OOP Engine) | 2.02B | 1.69B | 1.20 | 1.72B | 91.90M | 91.90M | 724.80K | 1.25M | 30.43K | 242.54M | 22.88M |
| sin.v | Icarus Verilog | 14.26B | 5.62B | 2.54 | 7.92B | 340.05M | 340.05M | 45.90M | 56.34M | 6.47K | 2.86B | 45.03M |
| sin.v | Verilator C++ | 1.97M | 3.51M | 0.56 | 4.30M | 8.10K | 8.10K | 4.00 | 4.00 | 0.00 | 85.85K | 884.00 |
| voter.v | rx-prop | 1.28B | 540.81M | 2.37 | 591.30M | 56.25M | 56.25M | 3.36M | 5.76M | 213.41K | 152.02M | 8.73M |
| voter.v | rx-sweep (Linear) | 291.63M | 137.80M | 2.12 | 155.99M | 9.22M | 9.22M | 374.87K | 2.66M | 11.69K | 71.98M | 2.53M |
| voter.v | rx-oop (OOP Engine) | 1.61B | 1.40B | 1.15 | 1.40B | 72.77M | 72.77M | 10.80M | 16.38M | 76.06K | 197.87M | 17.98M |
| voter.v | Icarus Verilog | 12.21B | 5.14B | 2.37 | 7.05B | 245.50M | 245.50M | 98.39M | 135.84M | 12.65K | 2.43B | 37.87M |
| voter.v | Verilator C++ | 5.65M | 6.60M | 0.86 | 6.31M | 32.06K | 32.06K | 586.00 | 586.00 | 0.00 | 702.94K | 41.20K |
| square.v | rx-prop | 1.03B | 468.89M | 2.21 | 436.01M | 47.47M | 47.47M | 4.54M | 8.05M | 1.31K | 115.87M | 5.74M |
| square.v | rx-sweep (Linear) | 346.52M | 202.02M | 1.72 | 173.74M | 10.26M | 10.26M | 663.22K | 5.08M | 1.32K | 73.70M | 4.35M |
| square.v | rx-oop (OOP Engine) | 1.21B | 1.14B | 1.06 | 1.11B | 61.70M | 61.70M | 11.06M | 18.07M | 43.85K | 145.59M | 13.48M |
| square.v | Icarus Verilog | 8.31B | 3.81B | 2.18 | 4.99B | 211.96M | 211.96M | 95.09M | 122.73M | 10.26K | 1.66B | 25.52M |
| square.v | Verilator C++ | 10.54M | 7.75M | 1.36 | 20.90M | 33.45K | 33.45K | 589.00 | 589.00 | 52.00 | 2.93M | 104.94K |
| sqrt.v | rx-prop | 110.73B | 58.31B | 1.90 | 45.52B | 5.59B | 5.59B | 1.62B | 2.55B | 64.77K | 12.02B | 550.00M |
| sqrt.v | rx-sweep (Linear) | 469.52M | 231.30M | 2.03 | 235.16M | 11.66M | 11.66M | 1.18M | 7.38M | 5.17K | 97.21M | 4.00M |
| sqrt.v | rx-oop (OOP Engine) | 118.09B | 116.00B | 1.02 | 103.05B | 6.12B | 6.12B | 3.85B | 5.66B | 821.12K | 14.05B | 1.06B |
| sqrt.v | Icarus Verilog | 857.87B | 462.66B | 1.85 | 537.93B | 23.78B | 23.78B | 18.60B | 25.36B | 4.84M | 172.18B | 2.53B |
| sqrt.v | Verilator C++ | 4.46M | 8.86M | 0.50 | 8.23M | 14.12K | 14.12K | 466.00 | 795.00 | 0.00 | 151.10K | 9.64K |
| multiplier.v | rx-prop | 8.12B | 3.77B | 2.16 | 3.39B | 364.58M | 364.58M | 27.85M | 41.58M | 4.20K | 906.14M | 47.00M |
| multiplier.v | rx-sweep (Linear) | 514.48M | 251.33M | 2.05 | 255.06M | 15.77M | 15.77M | 2.08M | 10.85M | 6.41K | 109.85M | 4.69M |
| multiplier.v | rx-oop (OOP Engine) | 9.79B | 9.84B | 0.99 | 8.93B | 481.18M | 481.18M | 175.14M | 252.72M | 223.01K | 1.17B | 109.23M |
| multiplier.v | Icarus Verilog | 61.73B | 31.91B | 1.93 | 38.79B | 1.53B | 1.53B | 1.09B | 1.50B | 516.21K | 12.35B | 193.88M |
| multiplier.v | Verilator C++ | 3.71M | 9.72M | 0.38 | 20.66M | 27.68K | 27.68K | 465.00 | 1.01K | 0.00 | 5.37M | 25.03K |
| log2.v | rx-prop | 34.65B | 17.24B | 2.01 | 14.35B | 1.65B | 1.65B | 357.56M | 567.35M | 5.76K | 3.81B | 181.93M |
| log2.v | rx-sweep (Linear) | 513.76M | 280.07M | 1.83 | 262.24M | 14.87M | 14.87M | 1.78M | 10.90M | 1.75K | 109.24M | 5.74M |
| log2.v | rx-oop (OOP Engine) | 41.77B | 42.89B | 0.97 | 38.28B | 2.11B | 2.11B | 1.13B | 1.65B | 502.54K | 4.98B | 435.65M |
| log2.v | Icarus Verilog | 285.56B | 153.81B | 1.86 | 182.01B | 7.07B | 7.07B | 5.53B | 7.31B | 1.78M | 57.15B | 831.49M |
| log2.v | Verilator C++ | 6.24M | 8.14M | 0.77 | 20.49M | 10.92K | 10.92K | 1.52K | 1.52K | 33.00 | 98.43K | 5.78K |
| mem_ctrl.v | rx-prop | 1.13B | 601.17M | 1.88 | 494.51M | 59.42M | 59.42M | 22.56M | 41.29M | 214.86K | 133.67M | 3.79M |
| mem_ctrl.v | rx-sweep (Linear) | 822.60M | 541.05M | 1.52 | 450.54M | 28.37M | 28.37M | 6.60M | 25.35M | 198.97K | 181.06M | 11.10M |
| mem_ctrl.v | rx-oop (OOP Engine) | 1.51B | 1.40B | 1.08 | 1.29B | 79.45M | 79.45M | 47.04M | 72.13M | 155.23K | 188.48M | 11.01M |
| mem_ctrl.v | Icarus Verilog | 13.07B | 6.57B | 1.99 | 7.52B | 313.35M | 313.35M | 249.40M | 326.49M | 2.82M | 2.60B | 25.01M |
| mem_ctrl.v | Verilator C++ | 81.77M | 80.45M | 1.02 | 48.42M | 253.86K | 253.86K | 7.00M | 7.00M | 71.00 | 7.28M | 147.66K |
| div.v | rx-prop | 2.09B | 1.14B | 1.83 | 870.15M | 107.39M | 107.39M | 40.11M | 57.85M | 7.47K | 237.64M | 6.93M |
| div.v | rx-sweep (Linear) | 1.04B | 380.28M | 2.74 | 449.48M | 27.37M | 27.37M | 3.64M | 24.33M | 9.64K | 217.80M | 5.19M |
| div.v | rx-oop (OOP Engine) | 2.41B | 2.11B | 1.14 | 1.90B | 122.60M | 122.60M | 61.21M | 95.71M | 659.39K | 289.06M | 14.43M |
| div.v | Icarus Verilog | 18.93B | 9.60B | 1.97 | 10.20B | 483.24M | 483.24M | 284.31M | 380.17M | 11.96M | 3.82B | 30.31M |
| div.v | Verilator C++ | 38.14M | 38.53M | 0.99 | 36.04M | 46.59K | 46.59K | 1.43K | 1.43K | 1.16K | 284.69K | 13.69K |

## ISCAS85

**Execution Parameters:**
- **Target Suite / Path:** `tests/ISCAS85`
- **Circuits Benchmarked:** 10
- **Simulation Vectors (Phase 3):** 50,000 (Warmup: 10)
- **Verification Vectors (Phase 2):** 100
- **Hardware Profiler:** Linux `perf` kernel PMU counters
- **Sections 3 and 4 re-run 2026-12-25** (one run, Verilator 5.054, Icarus 13.0) after an audit of the benchmark scripts: every simulator now gets the same values on every input in every row, the same warm-up and the same clocks (checked on all circuits). The Verilator testbench turned text into input values inside the timed loop before, which is now done before the timer starts; this changed Verilator's times very little.

---

### 1. Zero-Testbench Memory Footprint (Phase 1)

| Circuit | Gates | Cython Reactor | Pure Python | Icarus Verilog | Verilator C++ |
|:---|---:|---:|---:|---:|---:|
| c432.v | 203 | 0.41 MB (28.3 MB peak) | 0.32 MB (33.3 MB peak) | 0.07 MB (8.0 MB peak) | 0.68 MB (4.4 MB peak) |
| c499.v | 275 | 0.51 MB (28.4 MB peak) | 0.35 MB (33.4 MB peak) | 0.16 MB (8.0 MB peak) | 0.75 MB (4.4 MB peak) |
| c880.v | 469 | 0.62 MB (28.5 MB peak) | 0.56 MB (33.6 MB peak) | 0.26 MB (8.1 MB peak) | 0.71 MB (4.4 MB peak) |
| c1355.v | 619 | 0.80 MB (28.7 MB peak) | 0.79 MB (33.8 MB peak) | 0.31 MB (8.2 MB peak) | 0.72 MB (4.4 MB peak) |
| c1908.v | 938 | 1.08 MB (29.0 MB peak) | 1.17 MB (34.1 MB peak) | 0.37 MB (8.3 MB peak) | 0.70 MB (4.4 MB peak) |
| c2670.v | 1,642 | 1.72 MB (29.6 MB peak) | 1.98 MB (35.1 MB peak) | 0.84 MB (8.7 MB peak) | 0.74 MB (4.4 MB peak) |
| c3540.v | 1,741 | 1.87 MB (29.7 MB peak) | 2.21 MB (35.2 MB peak) | 0.84 MB (8.7 MB peak) | 0.72 MB (4.4 MB peak) |
| c5315.v | 2,608 | 2.62 MB (30.6 MB peak) | 3.20 MB (36.3 MB peak) | 1.25 MB (9.2 MB peak) | 0.75 MB (4.5 MB peak) |
| c6288.v | 2,480 | 2.57 MB (30.5 MB peak) | 3.13 MB (36.2 MB peak) | 1.25 MB (9.1 MB peak) | 0.83 MB (4.5 MB peak) |
| c7552.v | 3,828 | 3.74 MB (31.6 MB peak) | 4.64 MB (37.6 MB peak) | 1.89 MB (9.8 MB peak) | 0.81 MB (4.5 MB peak) |

---

### 2. Zero-Testbench Load & Compilation Times (Phase 1)

| Circuit | Gates | Cython Reactor | Pure Python | Icarus Verilog | Verilator C++ |
|:---|---:|---:|---:|---:|---:|
| c432.v | 203 | 0.17 ms (0.017 ms opt) | 0.68 ms | 2.95 ms | 2.49 s |
| c499.v | 275 | 0.20 ms (0.019 ms opt) | 1.93 ms | 3.41 ms | 2.51 s |
| c880.v | 469 | 0.34 ms (0.039 ms opt) | 2.16 ms | 3.85 ms | 2.51 s |
| c1355.v | 619 | 0.42 ms (0.043 ms opt) | 2.33 ms | 4.36 ms | 2.49 s |
| c1908.v | 938 | 0.62 ms (0.074 ms opt) | 2.74 ms | 5.35 ms | 2.50 s |
| c2670.v | 1,642 | 1.01 ms (0.111 ms opt) | 3.41 ms | 7.95 ms | 2.52 s |
| c3540.v | 1,741 | 1.10 ms (0.133 ms opt) | 3.68 ms | 9.25 ms | 2.55 s |
| c5315.v | 2,608 | 1.63 ms (0.216 ms opt) | 4.79 ms | 12.34 ms | 2.57 s |
| c6288.v | 2,480 | 1.53 ms (0.143 ms opt) | 4.75 ms | 11.84 ms | 2.66 s |
| c7552.v | 3,828 | 2.31 ms (0.297 ms opt) | 7.73 ms | 17.44 ms | 2.84 s |

---

### 3. High-Throughput Simulation Performance (Phase 3)

#### Simulation Wall-Clock Time (ms)

| Circuit | rx-prop (ms) | rx-sweep (ms) | rx-oop (ms) | Pure Python (ms) | Icarus (ms) | Verilator (ms) |
|:---|---:|---:|---:|---:|---:|---:|
| c432.v | 36.82 ms | 49.18 ms | 64.72 ms | 2373.29 ms | 405.06 ms | 5.35 ms |
| c499.v | 42.92 ms | 49.79 ms | 70.81 ms | 9048.67 ms | 496.25 ms | 4.98 ms |
| c880.v | 72.25 ms | 93.74 ms | 168.94 ms | 4736.87 ms | 806.29 ms | 8.99 ms |
| c1355.v | 122.04 ms | 96.01 ms | 214.73 ms | 14.51 s | 1124.72 ms | 9.60 ms |
| c1908.v | 218.23 ms | 120.37 ms | 475.65 ms | 15.14 s | 1905.90 ms | 13.20 ms |
| c2670.v | 316.08 ms | 301.44 ms | 732.35 ms | 18.24 s | 3540.49 ms | 35.47 ms |
| c3540.v | 365.62 ms | 301.53 ms | 878.81 ms | 26.20 s | 3278.76 ms | 19.95 ms |
| c5315.v | 670.85 ms | 594.28 ms | 1568.26 ms | 43.77 s | 6594.64 ms | 29.02 ms |
| c6288.v | 4578.60 ms | 389.92 ms | 6996.45 ms | 474.73 s | 33.69 s | 43.67 ms |
| c7552.v | 1015.34 ms | 749.06 ms | 2322.28 ms | 70.13 s | 9715.36 ms | 47.73 ms |

#### Speedup Analysis (vs Baseline: Icarus = 1.00x)

| Circuit | rx-prop | rx-sweep | rx-oop | Pure Python | Icarus | Verilator C++ |
|:---|---:|---:|---:|---:|---:|---:|
| c432.v | 11.00x | 8.24x | 6.26x | 0.17x | 1.00x | 75.70x |
| c499.v | 11.56x | 9.97x | 7.01x | 0.05x | 1.00x | 99.69x |
| c880.v | 11.16x | 8.60x | 4.77x | 0.17x | 1.00x | 89.71x |
| c1355.v | 9.22x | 11.71x | 5.24x | 0.08x | 1.00x | 117.11x |
| c1908.v | 8.73x | 15.83x | 4.01x | 0.13x | 1.00x | 144.41x |
| c2670.v | 11.20x | 11.75x | 4.83x | 0.19x | 1.00x | 99.82x |
| c3540.v | 8.97x | 10.87x | 3.73x | 0.13x | 1.00x | 164.38x |
| c5315.v | 9.83x | 11.10x | 4.21x | 0.15x | 1.00x | 227.21x |
| c6288.v | 7.36x | 86.41x | 4.82x | 0.07x | 1.00x | 771.60x |
| c7552.v | 9.57x | 12.97x | 4.18x | 0.14x | 1.00x | 203.57x |

#### Total Gate Evaluations

| Circuit | Gates | rx-prop Evals | rx-sweep Evals | rx-oop Evals | Pure Python Evals |
|:---|---:|---:|---:|---:|---:|
| c432.v | 203 | 9,128,966 | 6,971,040 | 9,130,346 | 13,857,840 |
| c499.v | 275 | 15,063,495 | 11,407,155 | 15,094,832 | 63,115,231 |
| c880.v | 469 | 19,695,830 | 15,217,400 | 19,696,070 | 26,327,794 |
| c1355.v | 619 | 39,549,415 | 22,635,449 | 39,537,628 | 98,136,287 |
| c1908.v | 938 | 72,900,551 | 32,794,630 | 78,891,181 | 105,221,706 |
| c2670.v | 1,642 | 80,777,771 | 49,866,061 | 87,144,800 | 109,705,911 |
| c3540.v | 1,741 | 111,177,579 | 56,818,394 | 116,831,656 | 174,716,886 |
| c5315.v | 2,608 | 199,896,792 | 106,287,491 | 207,289,686 | 275,769,571 |
| c6288.v | 2,480 | 1,288,764,182 | 116,272,301 | 1,300,998,782 | 3,121,550,301 |
| c7552.v | 3,828 | 286,320,899 | 146,608,515 | 317,587,492 | 440,708,682 |

#### Geo-Mean Speedup Highlights (Baseline: Icarus = 1.00x)

- **rx-prop (Wavefront BFS):** `9.77x`
- **rx-sweep (Linear Compiled):** `13.55x`
- **rx-oop (OOP Graph):** `4.82x`
- **Pure Python Engine:** `0.12x`
- **Icarus Verilog:** `1.00x (Baseline)`
- **Verilator C++:** `152.28x`

#### Gate Evaluation Highlights

- **Reactor Sweep vs Propagate Total Evaluations Ratio:** `0.50x` (propagate performed more evaluations)

#### Cross-Engine Comparisons

- **Cython Reactor (`rx-prop`) vs Pure Python:** `82.27x` faster
- **Cython Reactor (`rx-sweep`) vs Pure Python:** `114.03x` faster
- **Reactor Sweep vs Propagate Ratio:** `1.39x` (sweep faster)

---

### 4. Hardware PMU & Cache Hierarchy Profiling (Phase 3)

| Circuit | Engine Variant | Instructions | Cycles | IPC | L1 Loads | L1 Misses | L2 Loads | L2 Misses | L3 Loads | DRAM Loads | Branches | Branch Misses |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| c432.v | rx-prop | 432.07M | 154.99M | 2.79 | 201.01M | 1.76M | 1.76M | 32.23K | 1.76M | 1.67M | 65.04M | 2.49M |
| c432.v | rx-sweep (Linear) | 346.11M | 199.38M | 1.74 | 198.80M | 2.04M | 2.04M | 41.80K | 1.57M | 1.55M | 79.02M | 4.52M |
| c432.v | rx-oop (OOP Engine) | 432.37M | 255.40M | 1.69 | 313.73M | 3.09M | 3.09M | 43.36K | 1.55M | 1.39M | 64.61M | 3.32M |
| c432.v | Pure Python Engine | 358.54M | 76.06M | 4.71 | 195.62M | 734.06K | 734.06K | 512.00 | 16.46K | 2.25K | 52.53M | 139.94K |
| c432.v | Icarus Verilog | 5.35B | 1.44B | 3.71 | 2.43B | 24.79M | 24.79M | 10.14K | 21.68K | 1.11K | 1.05B | 10.69M |
| c432.v | Verilator C++ | 12.07M | 7.84M | 1.54 | 31.40M | 90.46K | 90.46K | 4.71K | 73.12K | 6.12K | 3.22M | 96.99K |
| c499.v | rx-prop | 604.34M | 175.35M | 3.45 | 278.84M | 1.99M | 1.99M | 52.13K | 2.01M | 1.89M | 85.41M | 1.72M |
| c499.v | rx-sweep (Linear) | 490.45M | 202.50M | 2.42 | 255.84M | 2.06M | 2.06M | 45.51K | 1.92M | 1.90M | 113.47M | 3.75M |
| c499.v | rx-oop (OOP Engine) | 627.55M | 275.42M | 2.28 | 424.85M | 4.68M | 4.68M | 45.21K | 2.14M | 1.90M | 90.63M | 2.38M |
| c499.v | Pure Python Engine | 1.44B | 307.33M | 4.67 | 696.54M | 2.44M | 2.44M | 18.08K | 32.90K | 8.51K | 206.91M | 599.43K |
| c499.v | Icarus Verilog | 6.70B | 1.78B | 3.76 | 3.02B | 43.11M | 43.11M | 7.64K | 19.64K | 4.85K | 1.33B | 12.47M |
| c499.v | Verilator C++ | 9.87M | 8.29M | 1.19 | 35.56M | 103.27K | 103.27K | 2.08K | 78.17K | 77.00 | 3.78M | 20.77K |
| c880.v | rx-prop | 746.26M | 276.09M | 2.70 | 428.84M | 4.47M | 4.47M | 43.94K | 1.34M | 1.31M | 121.38M | 4.47M |
| c880.v | rx-sweep (Linear) | 703.97M | 368.59M | 1.91 | 392.67M | 3.60M | 3.60M | 60.37K | 2.28M | 2.15M | 160.75M | 7.78M |
| c880.v | rx-oop (OOP Engine) | 872.65M | 643.21M | 1.36 | 724.94M | 15.45M | 15.45M | 122.12K | 2.71M | 2.49M | 129.09M | 8.94M |
| c880.v | Pure Python Engine | 774.05M | 167.16M | 4.63 | 360.66M | 1.38M | 1.38M | 9.65K | 33.20K | 4.25K | 111.05M | 283.86K |
| c880.v | Icarus Verilog | 10.04B | 2.87B | 3.50 | 4.68B | 89.18M | 89.18M | 33.00K | 57.27K | 6.62K | 1.99B | 22.71M |
| c880.v | Verilator C++ | 70.20M | 32.21M | 2.18 | 44.77M | 54.05K | 54.05K | 105.00 | 30.96K | 183.00 | 8.01M | 211.16K |
| c1355.v | rx-prop | 1.34B | 460.05M | 2.92 | 605.92M | 3.18M | 3.18M | 50.65K | 1.75M | 1.70M | 163.19M | 7.46M |
| c1355.v | rx-sweep (Linear) | 846.80M | 364.09M | 2.33 | 431.87M | 2.77M | 2.77M | 56.06K | 2.17M | 2.14M | 183.48M | 6.67M |
| c1355.v | rx-oop (OOP Engine) | 1.47B | 792.13M | 1.86 | 1.02B | 30.16M | 30.16M | 94.87K | 2.15M | 1.92M | 189.85M | 8.80M |
| c1355.v | Pure Python Engine | 2.35B | 497.37M | 4.72 | 1.11B | 4.38M | 4.38M | 33.97K | 60.60K | 7.12K | 334.79M | 821.67K |
| c1355.v | Icarus Verilog | 14.71B | 4.02B | 3.66 | 6.68B | 130.45M | 130.45M | 53.83K | 103.19K | 15.34K | 2.94B | 28.40M |
| c1355.v | Verilator C++ | 61.63M | 35.93M | 1.72 | 42.84M | 94.39K | 94.39K | 2.57K | 19.85K | 1.00 | 8.47M | 416.15K |
| c1908.v | rx-prop | 2.40B | 805.93M | 2.98 | 1.03B | 7.28M | 7.28M | 75.81K | 1.67M | 1.62M | 275.46M | 12.57M |
| c1908.v | rx-sweep (Linear) | 1.19B | 463.03M | 2.57 | 526.53M | 6.85M | 6.85M | 123.51K | 1.74M | 1.65M | 250.63M | 7.42M |
| c1908.v | rx-oop (OOP Engine) | 2.88B | 1.70B | 1.69 | 2.16B | 52.58M | 52.58M | 69.54K | 1.64M | 1.39M | 355.71M | 19.95M |
| c1908.v | Pure Python Engine | 2.52B | 524.55M | 4.81 | 1.17B | 5.59M | 5.59M | 31.77K | 48.51K | 4.49K | 350.91M | 700.02K |
| c1908.v | Icarus Verilog | 22.71B | 6.84B | 3.32 | 11.03B | 300.69M | 300.69M | 10.15K | 33.49K | 3.91K | 4.52B | 52.43M |
| c1908.v | Verilator C++ | 42.60M | 41.33M | 1.03 | 49.27M | 82.34K | 82.34K | 1.79K | 72.30K | 29.00 | 6.49M | 300.98K |
| c2670.v | rx-prop | 3.53B | 1.31B | 2.70 | 1.64B | 52.09M | 52.09M | 514.04K | 12.00M | 11.41M | 514.23M | 20.03M |
| c2670.v | rx-sweep (Linear) | 2.59B | 1.26B | 2.06 | 1.32B | 53.88M | 53.88M | 472.22K | 11.94M | 11.37M | 581.61M | 24.63M |
| c2670.v | rx-oop (OOP Engine) | 3.88B | 2.75B | 1.41 | 3.11B | 111.63M | 111.63M | 465.03K | 11.46M | 10.40M | 561.43M | 36.76M |
| c2670.v | Pure Python Engine | 2.95B | 633.18M | 4.66 | 1.39B | 6.13M | 6.13M | 312.19K | 554.47K | 34.96K | 418.35M | 1.05M |
| c2670.v | Icarus Verilog | 45.02B | 12.71B | 3.54 | 21.56B | 493.16M | 493.16M | 408.74K | 667.54K | 55.09K | 8.86B | 85.86M |
| c2670.v | Verilator C++ | 194.20M | 118.17M | 1.64 | 105.69M | 189.21K | 189.21K | 2.13K | 163.82K | 23.91K | 12.29M | 1.59M |
| c3540.v | rx-prop | 3.75B | 1.36B | 2.77 | 1.61B | 43.26M | 43.26M | 138.53K | 2.61M | 2.56M | 430.42M | 22.13M |
| c3540.v | rx-sweep (Linear) | 2.01B | 1.12B | 1.79 | 1.01B | 46.37M | 46.37M | 126.17K | 2.25M | 2.24M | 424.66M | 24.54M |
| c3540.v | rx-oop (OOP Engine) | 4.42B | 3.17B | 1.39 | 3.54B | 99.94M | 99.94M | 167.80K | 2.33M | 2.03M | 548.44M | 42.69M |
| c3540.v | Pure Python Engine | 4.25B | 912.96M | 4.65 | 1.96B | 9.00M | 9.00M | 453.51K | 668.52K | 9.20K | 590.84M | 1.44M |
| c3540.v | Icarus Verilog | 35.08B | 11.79B | 2.98 | 17.83B | 603.88M | 603.88M | 340.02K | 497.23K | 5.53K | 7.01B | 104.05M |
| c3540.v | Verilator C++ | 104.88M | 71.90M | 1.46 | 78.76M | 94.53K | 94.53K | 2.29K | 24.12K | 11.00 | 10.28M | 292.88K |
| c5315.v | rx-prop | 6.96B | 2.53B | 2.75 | 3.08B | 120.94M | 120.94M | 354.54K | 8.85M | 8.40M | 845.03M | 39.55M |
| c5315.v | rx-sweep (Linear) | 3.92B | 2.26B | 1.73 | 2.05B | 90.30M | 90.30M | 321.97K | 8.69M | 8.28M | 823.55M | 51.31M |
| c5315.v | rx-oop (OOP Engine) | 7.96B | 5.73B | 1.39 | 6.35B | 261.21M | 261.21M | 436.95K | 8.80M | 7.61M | 1.02B | 74.61M |
| c5315.v | Pure Python Engine | 1.36B | 300.81M | 4.53 | 625.84M | 2.67M | 2.67M | 461.16K | 647.38K | 5.85K | 191.58M | 475.89K |
| c5315.v | Icarus Verilog | 73.43B | 23.64B | 3.11 | 36.11B | 1.24B | 1.24B | 10.59M | 14.18M | 49.85K | 14.65B | 189.41M |
| c5315.v | Verilator C++ | 248.46M | 106.69M | 2.33 | 133.22M | 216.02K | 216.02K | 4.17K | 94.90K | 644.00 | 15.71M | 812.98K |
| c6288.v | rx-prop | 40.43B | 16.49B | 2.45 | 16.97B | 776.89M | 776.89M | 66.69K | 1.42M | 1.38M | 4.23B | 277.25M |
| c6288.v | rx-sweep (Linear) | 3.54B | 1.42B | 2.48 | 1.65B | 76.81M | 76.81M | 65.68K | 1.69M | 1.66M | 693.81M | 21.94M |
| c6288.v | rx-oop (OOP Engine) | 46.28B | 25.11B | 1.84 | 30.64B | 1.56B | 1.56B | 324.54K | 2.23M | 1.48M | 5.49B | 283.28M |
| c6288.v | Pure Python Engine | 15.24B | 3.24B | 4.71 | 6.86B | 32.93M | 32.93M | 1.68M | 2.68M | 14.24K | 2.10B | 4.16M |
| c6288.v | Icarus Verilog | 434.55B | 121.09B | 3.59 | 192.30B | 8.40B | 8.40B | 30.96M | 47.10M | 55.04K | 86.32B | 695.34M |
| c6288.v | Verilator C++ | 236.18M | 150.02M | 1.57 | 141.28M | 108.79K | 108.79K | 1.16K | 33.83K | 117.00 | 22.62M | 2.46M |
| c7552.v | rx-prop | 9.95B | 3.81B | 2.61 | 4.32B | 264.58M | 264.58M | 615.60K | 11.53M | 10.94M | 1.18B | 57.82M |
| c7552.v | rx-sweep (Linear) | 5.39B | 2.85B | 1.89 | 2.64B | 125.57M | 125.57M | 547.02K | 11.51M | 11.00M | 1.12B | 61.49M |
| c7552.v | rx-oop (OOP Engine) | 12.18B | 8.45B | 1.44 | 9.40B | 452.24M | 452.24M | 859.58K | 10.96M | 9.02M | 1.53B | 101.80M |
| c7552.v | Pure Python Engine | 2.16B | 473.73M | 4.56 | 982.23M | 4.56M | 4.56M | 1.28M | 1.90M | 8.25K | 298.57M | 654.45K |
| c7552.v | Icarus Verilog | 102.48B | 34.75B | 2.95 | 51.74B | 1.92B | 1.92B | 201.93M | 273.57M | 66.61K | 20.41B | 269.12M |
| c7552.v | Verilator C++ | 297.28M | 172.40M | 1.72 | 164.45M | 249.74K | 249.74K | 1.40K | 103.13K | 2.02K | 20.92M | 1.69M |

## ISCAS89

**Execution Parameters:**
- **Target Suite / Path:** `tests/ISCAS89`
- **Circuits Benchmarked:** 15
- **Simulation Vectors (Phase 3):** 50,000 (Warmup: 10)
- **Verification Vectors (Phase 2):** 100
- **Hardware Profiler:** Linux `perf` kernel PMU counters
- **Sections 3 and 4 re-run 2026-12-25** (one run, Verilator 5.054, Icarus 13.0) after an audit of the benchmark scripts: every simulator now gets the same values on every input in every row, the same warm-up and the same clocks (checked on all circuits). Before, Icarus and Verilator started the timed vectors from another state than Darion. In `s27` 78% of Icarus's time is its testbench. The Pure Python times of October were scaled up twice (100 to 1,100 times too high).

---

### 1. Zero-Testbench Memory Footprint (Phase 1)

| Circuit | Gates | Cython Reactor | Pure Python | Icarus Verilog | Verilator C++ |
|:---|---:|---:|---:|---:|---:|
| s27.v | 19 | 0.32 MB (28.1 MB peak) | 0.08 MB (33.2 MB peak) | 0.09 MB (7.8 MB peak) | 0.70 MB (4.4 MB peak) |
| s420.v | 254 | 0.68 MB (28.5 MB peak) | 0.57 MB (33.6 MB peak) | 0.25 MB (8.0 MB peak) | 0.67 MB (4.4 MB peak) |
| s382.v | 189 | 0.69 MB (28.6 MB peak) | 0.63 MB (33.6 MB peak) | 0.17 MB (8.0 MB peak) | 0.66 MB (4.4 MB peak) |
| s641.v | 458 | 0.91 MB (28.8 MB peak) | 0.86 MB (33.9 MB peak) | 0.32 MB (8.2 MB peak) | 0.81 MB (4.4 MB peak) |
| s713.v | 471 | 0.92 MB (28.8 MB peak) | 0.90 MB (33.9 MB peak) | 0.28 MB (8.2 MB peak) | 0.72 MB (4.4 MB peak) |
| s1238.v | 555 | 1.03 MB (28.8 MB peak) | 0.98 MB (34.0 MB peak) | 0.36 MB (8.2 MB peak) | 0.70 MB (4.4 MB peak) |
| s1423.v | 754 | 1.89 MB (29.8 MB peak) | 2.19 MB (35.2 MB peak) | 0.73 MB (8.6 MB peak) | 0.72 MB (4.4 MB peak) |
| s1488.v | 687 | 1.02 MB (28.9 MB peak) | 0.98 MB (33.9 MB peak) | 0.39 MB (8.3 MB peak) | 0.83 MB (4.4 MB peak) |
| s5378.v | 3,043 | 5.29 MB (33.2 MB peak) | 6.59 MB (39.6 MB peak) | 2.10 MB (10.0 MB peak) | 0.72 MB (4.4 MB peak) |
| s9234.v | 5,884 | 8.94 MB (36.8 MB peak) | 11.39 MB (44.4 MB peak) | 4.45 MB (12.2 MB peak) | 0.83 MB (4.4 MB peak) |
| s13207.v | 8,804 | 19.23 MB (47.1 MB peak) | 18.56 MB (51.6 MB peak) | 7.97 MB (15.9 MB peak) | 0.77 MB (4.5 MB peak) |
| s15850.v | 10,534 | 18.54 MB (46.4 MB peak) | 18.88 MB (51.9 MB peak) | 8.54 MB (16.4 MB peak) | 0.82 MB (4.5 MB peak) |
| s35932.v | 18,149 | 37.14 MB (65.0 MB peak) | 44.72 MB (77.8 MB peak) | 18.80 MB (26.8 MB peak) | 0.89 MB (4.6 MB peak) |
| s38584.v | 21,022 | 36.27 MB (64.1 MB peak) | 43.69 MB (76.7 MB peak) | 20.12 MB (28.0 MB peak) | 0.80 MB (4.5 MB peak) |
| s38417.v | 23,950 | 41.55 MB (69.4 MB peak) | 51.87 MB (84.9 MB peak) | 22.43 MB (30.3 MB peak) | 0.91 MB (4.6 MB peak) |

---

### 2. Zero-Testbench Load & Compilation Times (Phase 1)

| Circuit | Gates | Cython Reactor | Pure Python | Icarus Verilog | Verilator C++ |
|:---|---:|---:|---:|---:|---:|
| s27.v | 19 | 0.11 ms (0.009 ms opt) | 0.55 ms | 2.43 ms | 2.47 s |
| s420.v | 254 | 0.34 ms (0.040 ms opt) | 2.23 ms | 3.34 ms | 2.47 s |
| s382.v | 189 | 0.33 ms (0.040 ms opt) | 2.22 ms | 3.19 ms | 2.48 s |
| s641.v | 458 | 0.45 ms (0.055 ms opt) | 2.59 ms | 3.91 ms | 2.49 s |
| s713.v | 471 | 0.46 ms (0.056 ms opt) | 2.48 ms | 3.95 ms | 2.48 s |
| s1238.v | 555 | 0.54 ms (0.084 ms opt) | 2.62 ms | 4.46 ms | 2.51 s |
| s1423.v | 754 | 1.03 ms (0.126 ms opt) | 3.73 ms | 5.59 ms | 2.49 s |
| s1488.v | 687 | 0.56 ms (0.081 ms opt) | 2.62 ms | 5.06 ms | 2.49 s |
| s5378.v | 3,043 | 3.08 ms (0.349 ms opt) | 9.66 ms | 18.22 ms | 2.55 s |
| s9234.v | 5,884 | 5.46 ms (0.636 ms opt) | 13.75 ms | 31.98 ms | 2.63 s |
| s13207.v | 8,804 | 10.83 ms (1.236 ms opt) | 26.49 ms | 48.13 ms | 2.75 s |
| s15850.v | 10,534 | 11.16 ms (1.366 ms opt) | 26.01 ms | 66.64 ms | 2.91 s |
| s35932.v | 18,149 | 25.73 ms (3.774 ms opt) | 75.51 ms | 103.89 ms | 3.69 s |
| s38584.v | 21,022 | 26.59 ms (4.723 ms opt) | 76.78 ms | 151.10 ms | 5.49 s |
| s38417.v | 23,950 | 29.67 ms (4.521 ms opt) | 85.76 ms | 140.16 ms | 4.43 s |

---

### 3. High-Throughput Simulation Performance (Phase 3)

#### Simulation Wall-Clock Time (ms)

| Circuit | rx-prop (ms) | rx-sweep (ms) | rx-oop (ms) | Pure Python (ms) | Icarus (ms) | Verilator (ms) |
|:---|---:|---:|---:|---:|---:|---:|
| s27.v | 10.57 ms | 9.31 ms | 15.95 ms | 592.50 ms | 96.02 ms | 3.03 ms |
| s420.v | 40.55 ms | 46.98 ms | 72.67 ms | 2614.98 ms | 332.16 ms | 8.24 ms |
| s382.v | 43.03 ms | 44.35 ms | 77.27 ms | 3167.22 ms | 178.87 ms | 3.87 ms |
| s641.v | 71.77 ms | 78.31 ms | 143.63 ms | 4348.84 ms | 634.21 ms | 8.73 ms |
| s713.v | 77.64 ms | 80.58 ms | 157.58 ms | 4457.46 ms | 667.02 ms | 8.68 ms |
| s1238.v | 108.22 ms | 175.00 ms | 269.51 ms | 6824.84 ms | 822.66 ms | 22.09 ms |
| s1423.v | 202.03 ms | 217.99 ms | 405.60 ms | 12.82 s | 822.54 ms | 16.48 ms |
| s1488.v | 46.50 ms | 62.95 ms | 115.29 ms | 3626.45 ms | 521.99 ms | 15.47 ms |
| s5378.v | 586.64 ms | 725.95 ms | 1145.97 ms | 34.87 s | 2381.78 ms | 31.07 ms |
| s9234.v | 629.52 ms | 820.30 ms | 1272.39 ms | 40.79 s | 2954.24 ms | 23.23 ms |
| s13207.v | 1567.23 ms | 2053.74 ms | 3332.40 ms | 102.47 s | 5179.84 ms | 61.86 ms |
| s15850.v | 1447.64 ms | 1804.57 ms | 3230.21 ms | 96.55 s | 6786.85 ms | 83.03 ms |
| s35932.v | 5937.75 ms | 4969.23 ms | 10.86 s | 408.23 s | 20.48 s | 193.34 ms |
| s38584.v | 5940.21 ms | 7333.75 ms | 13.33 s | 362.68 s | 23.55 s | 195.53 ms |
| s38417.v | 4276.97 ms | 5016.16 ms | 9160.80 ms | 310.06 s | 14.27 s | 173.99 ms |

#### Speedup Analysis (vs Baseline: Icarus = 1.00x)

| Circuit | rx-prop | rx-sweep | rx-oop | Pure Python | Icarus | Verilator C++ |
|:---|---:|---:|---:|---:|---:|---:|
| s27.v | 9.09x | 10.32x | 6.02x | 0.16x | 1.00x | 31.66x |
| s420.v | 8.19x | 7.07x | 4.57x | 0.13x | 1.00x | 40.29x |
| s382.v | 4.16x | 4.03x | 2.31x | 0.06x | 1.00x | 46.17x |
| s641.v | 8.84x | 8.10x | 4.42x | 0.15x | 1.00x | 72.63x |
| s713.v | 8.59x | 8.28x | 4.23x | 0.15x | 1.00x | 76.86x |
| s1238.v | 7.60x | 4.70x | 3.05x | 0.12x | 1.00x | 37.24x |
| s1423.v | 4.07x | 3.77x | 2.03x | 0.06x | 1.00x | 49.92x |
| s1488.v | 11.23x | 8.29x | 4.53x | 0.14x | 1.00x | 33.75x |
| s5378.v | 4.06x | 3.28x | 2.08x | 0.07x | 1.00x | 76.66x |
| s9234.v | 4.69x | 3.60x | 2.32x | 0.07x | 1.00x | 127.18x |
| s13207.v | 3.31x | 2.52x | 1.55x | 0.05x | 1.00x | 83.73x |
| s15850.v | 4.69x | 3.76x | 2.10x | 0.07x | 1.00x | 81.74x |
| s35932.v | 3.45x | 4.12x | 1.89x | 0.05x | 1.00x | 105.93x |
| s38584.v | 3.97x | 3.21x | 1.77x | 0.06x | 1.00x | 120.46x |
| s38417.v | 3.34x | 2.84x | 1.56x | 0.05x | 1.00x | 82.01x |

#### Total Gate Evaluations

| Circuit | Gates | rx-prop Evals | rx-sweep Evals | rx-oop Evals | Pure Python Evals |
|:---|---:|---:|---:|---:|---:|
| s27.v | 19 | 3,451,929 | 3,356,610 | 3,451,929 | 3,470,836 |
| s420.v | 254 | 17,495,742 | 16,679,599 | 17,495,742 | 17,403,355 |
| s382.v | 189 | 21,491,042 | 20,967,218 | 21,491,021 | 21,372,969 |
| s641.v | 458 | 26,641,496 | 24,788,240 | 26,641,778 | 27,241,489 |
| s713.v | 471 | 28,013,469 | 25,504,081 | 28,226,385 | 29,056,228 |
| s1238.v | 556 | 40,191,682 | 36,461,783 | 40,325,248 | 44,857,251 |
| s1423.v | 754 | 88,821,966 | 84,582,702 | 89,134,848 | 89,313,460 |
| s1488.v | 687 | 21,069,723 | 20,840,524 | 21,083,358 | 23,221,681 |
| s5378.v | 3,043 | 231,905,308 | 225,713,931 | 232,065,402 | 234,988,256 |
| s9234.v | 5,884 | 257,444,001 | 245,702,618 | 261,305,316 | 276,758,847 |
| s13207.v | 8,809 | 654,554,337 | 644,947,484 | 660,913,038 | 655,636,214 |
| s15850.v | 10,535 | 601,955,890 | 579,857,908 | 625,955,233 | 635,566,545 |
| s35932.v | 18,437 | 2,271,812,624 | 2,202,319,310 | 2,360,123,354 | 2,558,870,755 |
| s38584.v | 21,022 | 1,945,077,357 | 1,875,432,724 | 2,000,027,077 | 1,991,441,632 |
| s38417.v | 23,950 | 1,698,180,307 | 1,674,261,271 | 1,766,351,854 | 1,772,953,116 |

#### Geo-Mean Speedup Highlights (Baseline: Icarus = 1.00x)

- **rx-prop (Wavefront BFS):** `5.45x`
- **rx-sweep (Linear Compiled):** `4.70x`
- **rx-oop (OOP Graph):** `2.69x`
- **Pure Python Engine:** `0.08x`
- **Icarus Verilog:** `1.00x (Baseline)`
- **Verilator C++:** `64.65x`

#### Gate Evaluation Highlights

- **Reactor Sweep vs Propagate Total Evaluations Ratio:** `0.96x` (propagate performed more evaluations)

#### Cross-Engine Comparisons

- **Cython Reactor (`rx-prop`) vs Pure Python:** `64.76x` faster
- **Cython Reactor (`rx-sweep`) vs Pure Python:** `55.94x` faster
- **Reactor Sweep vs Propagate Ratio:** `0.86x` (propagate faster)

---

### 4. Hardware PMU & Cache Hierarchy Profiling (Phase 3)

| Circuit | Engine Variant | Instructions | Cycles | IPC | L1 Loads | L1 Misses | L2 Loads | L2 Misses | L3 Loads | DRAM Loads | Branches | Branch Misses |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| s27.v | rx-prop | 126.80M | 41.22M | 3.08 | 89.23M | 818.77K | 818.77K | 13.53K | 59.88K | 34.60K | 28.69M | 121.65K |
| s27.v | rx-sweep (Linear) | 164.26M | 41.09M | 4.00 | 78.62M | 733.14K | 733.14K | 124.13K | 617.39K | 525.67K | 30.23M | 206.71K |
| s27.v | rx-oop (OOP Engine) | 145.64M | 57.57M | 2.53 | 109.31M | 883.21K | 883.21K | 24.70K | 82.61K | 51.00K | 26.46M | 168.19K |
| s27.v | Pure Python Engine | 66.85M | 13.82M | 4.84 | 53.98M | 130.35K | 130.35K | 2.86K | 6.75K | 4.77K | 9.36M | 31.80K |
| s27.v | Icarus Verilog | 1.20B | 335.79M | 3.58 | 562.99M | 295.75K | 295.75K | 2.24K | 20.43K | 3.02K | 229.32M | 2.90M |
| s27.v | Verilator C++ | 9.19M | 7.73M | 1.19 | 25.39M | 56.66K | 56.66K | 1.73K | 38.70K | 13.47K | 8.86M | 24.66K |
| s420.v | rx-prop | 674.27M | 164.04M | 4.11 | 306.66M | 1.99M | 1.99M | 47.88K | 1.83M | 1.78M | 94.58M | 763.58K |
| s420.v | rx-sweep (Linear) | 770.50M | 201.08M | 3.83 | 298.07M | 1.85M | 1.85M | 151.62K | 2.16M | 2.06M | 174.06M | 1.77M |
| s420.v | rx-oop (OOP Engine) | 736.88M | 287.17M | 2.57 | 466.72M | 3.92M | 3.92M | 61.48K | 1.99M | 1.79M | 102.14M | 1.47M |
| s420.v | Pure Python Engine | 424.93M | 89.44M | 4.75 | 192.12M | 1.04M | 1.04M | 590.00 | 21.36K | 6.38K | 58.22M | 123.09K |
| s420.v | Icarus Verilog | 4.63B | 1.16B | 3.98 | 2.17B | 16.79M | 16.79M | 18.48K | 30.31K | 19.56K | 889.92M | 6.78M |
| s420.v | Verilator C++ | 65.75M | 24.78M | 2.65 | 38.85M | 29.01K | 29.01K | 1.37K | 106.10K | 48.12K | 9.87M | 12.71K |
| s382.v | rx-prop | 699.67M | 154.66M | 4.52 | 285.00M | 890.21K | 890.21K | 18.77K | 30.92K | 13.28K | 79.87M | 211.66K |
| s382.v | rx-sweep (Linear) | 769.56M | 169.85M | 4.53 | 282.39M | 839.55K | 839.55K | 78.00K | 295.93K | 178.50K | 164.25M | 876.25K |
| s382.v | rx-oop (OOP Engine) | 753.01M | 274.69M | 2.74 | 508.42M | 3.07M | 3.07M | 18.10K | 43.16K | 35.56K | 99.91M | 780.98K |
| s382.v | Pure Python Engine | 458.34M | 104.60M | 4.38 | 240.08M | 1.40M | 1.40M | 11.62K | 17.83K | 2.01K | 66.93M | 135.62K |
| s382.v | Icarus Verilog | 2.52B | 635.53M | 3.97 | 1.22B | 12.47M | 12.47M | 5.91K | 28.89K | 15.02K | 481.71M | 3.11M |
| s382.v | Verilator C++ | 18.60M | 10.40M | 1.79 | 30.36M | 56.51K | 56.51K | 341.00 | 52.34K | 155.00 | 9.38M | 23.72K |
| s641.v | rx-prop | 1.12B | 301.29M | 3.70 | 492.25M | 4.53M | 4.53M | 84.34K | 3.19M | 3.09M | 159.61M | 2.48M |
| s641.v | rx-sweep (Linear) | 1.22B | 334.30M | 3.65 | 480.39M | 3.79M | 3.79M | 226.57K | 3.79M | 3.69M | 277.78M | 3.23M |
| s641.v | rx-oop (OOP Engine) | 1.16B | 555.21M | 2.09 | 764.24M | 18.30M | 18.30M | 110.22K | 3.55M | 3.18M | 166.11M | 4.42M |
| s641.v | Pure Python Engine | 691.38M | 147.87M | 4.68 | 319.23M | 1.88M | 1.88M | 29.00K | 57.99K | 12.75K | 94.24M | 202.17K |
| s641.v | Icarus Verilog | 9.09B | 2.26B | 4.03 | 4.18B | 55.02M | 55.02M | 4.17K | 20.02K | 16.13K | 1.77B | 11.74M |
| s641.v | Verilator C++ | 87.69M | 30.38M | 2.89 | 50.28M | 54.44K | 54.44K | 944.00 | 62.95K | 29.05K | 12.63M | 114.62K |
| s713.v | rx-prop | 1.15B | 329.99M | 3.49 | 514.36M | 4.72M | 4.72M | 76.05K | 2.94M | 2.89M | 167.84M | 2.96M |
| s713.v | rx-sweep (Linear) | 1.24B | 341.25M | 3.63 | 477.00M | 4.14M | 4.14M | 168.12K | 3.65M | 3.57M | 278.29M | 3.29M |
| s713.v | rx-oop (OOP Engine) | 1.21B | 612.55M | 1.97 | 821.73M | 18.79M | 18.79M | 116.54K | 3.52M | 3.15M | 173.65M | 5.23M |
| s713.v | Pure Python Engine | 734.85M | 153.15M | 4.80 | 334.80M | 1.79M | 1.79M | 9.03K | 41.54K | 10.25K | 102.43M | 214.44K |
| s713.v | Icarus Verilog | 9.39B | 2.39B | 3.92 | 4.32B | 57.08M | 57.08M | 5.50K | 22.70K | 19.45K | 1.83B | 13.27M |
| s713.v | Verilator C++ | 90.92M | 29.37M | 3.10 | 45.75M | 44.46K | 44.46K | 398.00 | 77.72K | 54.26K | 11.36M | 113.19K |
| s1238.v | rx-prop | 1.34B | 407.88M | 3.28 | 561.97M | 4.20M | 4.20M | 45.20K | 1.39M | 1.32M | 151.44M | 5.42M |
| s1238.v | rx-sweep (Linear) | 1.38B | 649.19M | 2.12 | 617.23M | 5.47M | 5.47M | 129.48K | 1.96M | 1.90M | 291.11M | 13.89M |
| s1238.v | rx-oop (OOP Engine) | 1.43B | 965.78M | 1.48 | 1.13B | 34.40M | 34.40M | 98.25K | 1.36M | 1.21M | 181.95M | 11.37M |
| s1238.v | Pure Python Engine | 1.09B | 238.18M | 4.58 | 518.23M | 2.62M | 2.62M | 61.27K | 84.48K | 2.93K | 157.14M | 402.47K |
| s1238.v | Icarus Verilog | 9.19B | 2.95B | 3.12 | 4.52B | 127.12M | 127.12M | 17.61K | 49.21K | 22.78K | 1.83B | 25.47M |
| s1238.v | Verilator C++ | 95.93M | 64.77M | 1.48 | 84.65M | 43.92K | 43.92K | 1.58K | 50.31K | 234.00 | 11.22M | 333.61K |
| s1423.v | rx-prop | 2.85B | 740.37M | 3.85 | 1.17B | 44.66M | 44.66M | 87.66K | 1.80M | 1.68M | 316.81M | 3.83M |
| s1423.v | rx-sweep (Linear) | 3.11B | 817.07M | 3.81 | 1.14B | 67.49M | 67.49M | 117.72K | 1.90M | 1.87M | 637.62M | 7.77M |
| s1423.v | rx-oop (OOP Engine) | 3.24B | 1.48B | 2.20 | 2.06B | 130.36M | 130.36M | 72.92K | 2.00M | 1.83M | 396.38M | 7.96M |
| s1423.v | Pure Python Engine | 2.02B | 442.03M | 4.57 | 981.52M | 6.11M | 6.11M | 299.31K | 440.99K | 13.21K | 296.46M | 579.78K |
| s1423.v | Icarus Verilog | 11.28B | 2.94B | 3.84 | 5.46B | 135.76M | 135.76M | 51.10K | 118.62K | 16.85K | 2.19B | 14.92M |
| s1423.v | Verilator C++ | 71.48M | 47.14M | 1.52 | 86.13M | 132.14K | 132.14K | 1.14K | 83.44K | 16.57K | 9.04M | 170.97K |
| s1488.v | rx-prop | 732.05M | 176.75M | 4.14 | 305.43M | 2.36M | 2.36M | 39.39K | 596.60K | 523.87K | 85.37M | 895.68K |
| s1488.v | rx-sweep (Linear) | 942.17M | 243.17M | 3.87 | 349.09M | 2.60M | 2.60M | 81.12K | 386.12K | 312.58K | 202.18M | 1.68M |
| s1488.v | rx-oop (OOP Engine) | 790.90M | 424.63M | 1.86 | 581.75M | 13.89M | 13.89M | 64.52K | 511.60K | 477.41K | 104.44M | 3.66M |
| s1488.v | Pure Python Engine | 576.52M | 125.30M | 4.60 | 266.13M | 1.28M | 1.28M | 54.48K | 89.00K | 5.20K | 79.53M | 185.74K |
| s1488.v | Icarus Verilog | 6.30B | 1.87B | 3.37 | 2.98B | 76.75M | 76.75M | 33.41K | 83.67K | 16.02K | 1.25B | 14.07M |
| s1488.v | Verilator C++ | 82.04M | 46.20M | 1.78 | 67.27M | 37.89K | 37.89K | 997.00 | 49.91K | 3.76K | 7.52M | 74.77K |
| s5378.v | rx-prop | 7.45B | 2.15B | 3.47 | 3.06B | 176.84M | 176.84M | 161.86K | 2.96M | 2.94M | 819.23M | 17.30M |
| s5378.v | rx-sweep (Linear) | 8.62B | 2.67B | 3.23 | 3.24B | 263.97M | 263.97M | 143.50K | 3.80M | 3.71M | 1.77B | 33.69M |
| s5378.v | rx-oop (OOP Engine) | 8.42B | 4.16B | 2.03 | 5.56B | 474.01M | 474.01M | 380.30K | 3.99M | 3.28M | 1.02B | 28.97M |
| s5378.v | Pure Python Engine | 1.04B | 236.82M | 4.41 | 489.84M | 3.03M | 3.03M | 1.10M | 1.56M | 24.10K | 149.85M | 364.50K |
| s5378.v | Icarus Verilog | 29.04B | 8.51B | 3.41 | 14.50B | 435.80M | 435.80M | 14.50M | 24.25M | 62.89K | 5.64B | 47.70M |
| s5378.v | Verilator C++ | 177.23M | 111.90M | 1.58 | 129.25M | 69.14K | 69.14K | 2.14K | 34.34K | 543.00 | 10.72M | 180.28K |
| s9234.v | rx-prop | 8.37B | 2.32B | 3.60 | 3.34B | 201.81M | 201.81M | 258.52K | 4.04M | 3.76M | 919.57M | 12.55M |
| s9234.v | rx-sweep (Linear) | 10.43B | 3.01B | 3.47 | 3.63B | 363.66M | 363.66M | 302.15K | 4.07M | 3.87M | 2.31B | 31.97M |
| s9234.v | rx-oop (OOP Engine) | 9.52B | 4.59B | 2.07 | 6.28B | 562.46M | 562.46M | 1.71M | 6.30M | 3.54M | 1.16B | 28.39M |
| s9234.v | Pure Python Engine | 1.22B | 270.06M | 4.53 | 567.40M | 3.60M | 3.60M | 1.81M | 2.64M | 16.97K | 168.77M | 268.29K |
| s9234.v | Icarus Verilog | 34.46B | 10.52B | 3.28 | 17.78B | 559.41M | 559.41M | 76.35M | 116.66M | 319.18K | 6.70B | 49.40M |
| s9234.v | Verilator C++ | 139.84M | 79.60M | 1.76 | 118.96M | 188.32K | 188.32K | 2.08K | 151.95K | 129.63K | 9.96M | 401.87K |
| s13207.v | rx-prop | 20.61B | 5.71B | 3.61 | 8.24B | 602.63M | 602.63M | 627.67K | 7.29M | 6.12M | 2.20B | 25.82M |
| s13207.v | rx-sweep (Linear) | 24.57B | 7.47B | 3.29 | 9.09B | 867.42M | 867.42M | 1.27M | 8.94M | 6.48M | 5.28B | 92.15M |
| s13207.v | rx-oop (OOP Engine) | 23.53B | 11.95B | 1.97 | 15.54B | 1.54B | 1.54B | 158.72M | 297.50M | 5.48M | 2.83B | 55.91M |
| s13207.v | Pure Python Engine | 2.95B | 689.71M | 4.28 | 1.38B | 8.54M | 8.54M | 6.24M | 9.13M | 20.15K | 417.22M | 1.08M |
| s13207.v | Icarus Verilog | 59.30B | 18.50B | 3.21 | 31.18B | 971.56M | 971.56M | 259.50M | 535.58M | 88.58K | 11.31B | 64.09M |
| s13207.v | Verilator C++ | 312.60M | 216.68M | 1.44 | 284.35M | 266.08K | 266.08K | 2.66K | 78.58K | 2.68K | 15.69M | 605.58K |
| s15850.v | rx-prop | 19.24B | 5.29B | 3.64 | 7.72B | 547.26M | 547.26M | 1.61M | 10.43M | 7.56M | 2.09B | 22.77M |
| s15850.v | rx-sweep (Linear) | 23.06B | 6.58B | 3.50 | 8.09B | 819.69M | 819.69M | 4.81M | 18.58M | 8.02M | 5.10B | 70.34M |
| s15850.v | rx-oop (OOP Engine) | 22.63B | 11.60B | 1.95 | 15.18B | 1.35B | 1.35B | 128.11M | 229.44M | 6.31M | 2.74B | 59.37M |
| s15850.v | Pure Python Engine | 2.85B | 650.12M | 4.39 | 1.32B | 8.00M | 8.00M | 5.51M | 8.14M | 82.72K | 401.35M | 548.37K |
| s15850.v | Icarus Verilog | 74.82B | 24.15B | 3.10 | 39.13B | 1.29B | 1.29B | 479.40M | 779.01M | 852.33K | 14.50B | 86.42M |
| s15850.v | Verilator C++ | 400.37M | 298.54M | 1.34 | 299.48M | 370.88K | 370.88K | 2.72K | 79.96K | 9.41K | 22.95M | 1.21M |
| s35932.v | rx-prop | 70.67B | 21.23B | 3.33 | 27.92B | 2.90B | 2.90B | 263.53M | 1.37B | 3.92M | 7.34B | 11.83M |
| s35932.v | rx-sweep (Linear) | 75.40B | 17.75B | 4.25 | 26.25B | 2.92B | 2.92B | 126.71M | 1.34B | 4.11M | 15.01B | 35.66M |
| s35932.v | rx-oop (OOP Engine) | 83.73B | 38.78B | 2.16 | 50.90B | 5.62B | 5.62B | 1.42B | 4.53B | 3.14M | 9.95B | 29.36M |
| s35932.v | Pure Python Engine | 11.93B | 2.77B | 4.31 | 5.38B | 37.83M | 37.83M | 27.18M | 42.01M | 1.02M | 1.67B | 1.61M |
| s35932.v | Icarus Verilog | 289.82B | 73.06B | 3.97 | 135.01B | 7.42B | 7.42B | 2.12B | 5.67B | 497.73K | 56.88B | 51.54M |
| s35932.v | Verilator C++ | 611.37M | 688.02M | 0.89 | 620.24M | 398.87K | 398.87K | 1.32K | 137.41K | 51.98K | 9.01M | 36.27K |
| s38584.v | rx-prop | 60.14B | 21.22B | 2.83 | 24.26B | 2.28B | 2.28B | 332.11M | 816.30M | 4.12M | 6.24B | 115.16M |
| s38584.v | rx-sweep (Linear) | 67.10B | 26.24B | 2.56 | 26.59B | 2.57B | 2.57B | 207.71M | 1.13B | 4.38M | 13.46B | 375.25M |
| s38584.v | rx-oop (OOP Engine) | 70.28B | 47.53B | 1.48 | 50.70B | 4.35B | 4.35B | 1.62B | 3.43B | 4.05M | 8.36B | 251.02M |
| s38584.v | Pure Python Engine | 9.21B | 2.46B | 3.74 | 4.19B | 25.51M | 25.51M | 19.90M | 29.09M | 1.66M | 1.29B | 2.14M |
| s38584.v | Icarus Verilog | 204.40B | 84.00B | 2.43 | 114.87B | 4.85B | 4.85B | 2.47B | 3.80B | 8.11M | 39.98B | 374.57M |
| s38584.v | Verilator C++ | 880.09M | 693.36M | 1.27 | 771.09M | 434.74K | 434.74K | 2.19K | 44.84K | 16.99K | 18.60M | 743.01K |
| s38417.v | rx-prop | 52.06B | 15.28B | 3.41 | 20.67B | 1.76B | 1.76B | 205.39M | 570.76M | 1.84M | 5.35B | 37.73M |
| s38417.v | rx-sweep (Linear) | 62.96B | 17.91B | 3.52 | 21.93B | 2.52B | 2.52B | 182.22M | 1.15B | 3.03M | 13.33B | 134.30M |
| s38417.v | rx-oop (OOP Engine) | 61.81B | 32.64B | 1.89 | 39.67B | 4.00B | 4.00B | 1.19B | 3.11B | 4.03M | 7.32B | 80.26M |
| s38417.v | Pure Python Engine | 3.83B | 999.32M | 3.83 | 1.70B | 10.61M | 10.61M | 8.30M | 12.24M | 1.05M | 531.88M | 777.60K |
| s38417.v | Icarus Verilog | 168.29B | 50.85B | 3.31 | 86.85B | 3.39B | 3.39B | 1.18B | 2.30B | 2.85M | 32.47B | 116.38M |
| s38417.v | Verilator C++ | 827.51M | 621.08M | 1.33 | 620.48M | 351.14K | 351.14K | 3.32K | 61.20K | 40.41K | 10.89M | 130.70K |

## Hyp

**Execution Parameters:**
- **Target Suite / Path:** `tests/EPFL_mammoth_parsed`
- **Circuits Benchmarked:** 1
- **Simulation Vectors (Phase 3):** 110 (Warmup: 10)
- **Verification Vectors (Phase 2):** 100
- **Hardware Profiler:** Linux `perf` kernel PMU counters
- **Sections 3 and 4 re-run 2026-12-25** (one run, Verilator 5.054, Icarus 13.0) after an audit of the benchmark scripts: every simulator now gets the same values on every input in every row, the same warm-up and the same clocks (checked on all circuits). The Verilator testbench turned text into input values inside the timed loop before, which is now done before the timer starts; this changed Verilator's times very little. 100 measured vectors (490 before).

---

### 1. Zero-Testbench Memory Footprint (Phase 1)

| Circuit | Gates | Cython Reactor | Pure Python | Icarus Verilog | Verilator C++ |
|:---|---:|---:|---:|---:|---:|
| hyp.v | 420,896 | 392.25 MB (419.8 MB peak) | N/A | 280.49 MB (288.4 MB peak) | 3.54 MB (7.2 MB peak) |

---

### 2. Zero-Testbench Load & Compilation Times (Phase 1)

| Circuit | Gates | Cython Reactor | Pure Python | Icarus Verilog | Verilator C++ |
|:---|---:|---:|---:|---:|---:|
| hyp.v | 420,896 | 613.74 ms (100.939 ms opt) | N/A | 2.62 s | 116.02 s |

---

### 3. High-Throughput Simulation Performance (Phase 3)

#### Simulation Wall-Clock Time (ms)

| Circuit | rx-prop (ms) | rx-sweep (ms) | rx-oop (ms) | Pure Python (ms) | Icarus (ms) | Verilator (ms) |
|:---|---:|---:|---:|---:|---:|---:|
| hyp.v | 30.01 s | 133.58 ms | 58.02 s | N/A | 337.44 s | 49.63 ms |

#### Speedup Analysis (vs Baseline: Icarus = 1.00x)

| Circuit | rx-prop | rx-sweep | rx-oop | Pure Python | Icarus | Verilator C++ |
|:---|---:|---:|---:|---:|---:|---:|
| hyp.v | 11.24x | 2526.10x | 5.82x | N/A | 1.00x | 6799.00x |

#### Total Gate Evaluations

| Circuit | Gates | rx-prop Evals | rx-sweep Evals | rx-oop Evals | Pure Python Evals |
|:---|---:|---:|---:|---:|---:|
| hyp.v | 420,896 | 5,187,928,713 | 26,274,822 | 5,283,460,748 | N/A |

#### Geo-Mean Speedup Highlights (Baseline: Icarus = 1.00x)

- **rx-prop (Wavefront BFS):** `11.24x`
- **rx-sweep (Linear Compiled):** `2526.10x`
- **rx-oop (OOP Graph):** `5.82x`
- **Icarus Verilog:** `1.00x (Baseline)`
- **Verilator C++:** `6799.00x`

#### Gate Evaluation Highlights

- **Reactor Sweep vs Propagate Total Evaluations Ratio:** `0.01x` (propagate performed more evaluations)

#### Cross-Engine Comparisons

- **Reactor Sweep vs Propagate Ratio:** `224.67x` (sweep faster)

---

### 4. Hardware PMU & Cache Hierarchy Profiling (Phase 3)

| Circuit | Engine Variant | Instructions | Cycles | IPC | L1 Loads | L1 Misses | L2 Loads | L2 Misses | L3 Loads | DRAM Loads | Branches | Branch Misses |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| hyp.v | rx-prop | 170.27B | 107.14B | 1.59 | 69.56B | 8.80B | 8.80B | 5.52B | 8.98B | 2.94M | 18.56B | 834.18M |
| hyp.v | rx-sweep (Linear) | 899.56M | 477.13M | 1.89 | 430.47M | 24.78M | 24.78M | 5.12M | 23.88M | 318.13K | 182.80M | 8.68M |
| hyp.v | rx-oop (OOP Engine) | 198.07B | 207.06B | 0.96 | 174.10B | 10.43B | 10.43B | 8.35B | 12.57B | 42.33M | 23.59B | 1.77B |
| hyp.v | Icarus Verilog | 1377.04B | 1204.50B | 1.14 | 897.27B | 36.39B | 36.39B | 31.79B | 43.77B | 4.01B | 276.12B | 3.91B |
| hyp.v | Verilator C++ | 50.24M | 167.94M | 0.30 | 36.43M | 1.23M | 1.23M | 4.04M | 4.04M | 19.93K | 7.45M | 245.73K |
