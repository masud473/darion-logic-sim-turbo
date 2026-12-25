"""What benchmark_89.py and benchmark_iwls.py share: turning vectors into clocked batches and timing them.

A subclass builds self.circuit, self.input_vars and self.output_objects from its netlist format and finds the clock
(_find_clock_var, and _clock_vars when it can have several). Everything measured happens here, so both suites are timed the same way."""
import asyncio
import gc
import os
import random
import shutil

from common import RESET_CYCLES, warmup_vectors
from perf_control import send_perf_ctrl, start_perf, write_report
from reset_hold import hold


class SequentialRunner:
    def _drive_constants(self):
        """Set the nodes that stand for 1'b1 and 1'b0 in the netlist."""
        for node, value in ((self.const_1_node, self.const.HIGH), (self.const_0_node, self.const.LOW)):
            if node is not None:
                node.value = value
                if hasattr(self.circuit, 'toggle'):
                    self.circuit.toggle(node if (self.is_oop or not self.is_reactor) else node.location, value)

    def _clock_vars(self) -> list:
        """Every input that is a clock, the main one first; empty without a clock."""
        main = self._find_clock_var()
        return [] if main is None else [main]

    def _reset_holds(self) -> dict:
        """{index into input_vars: deasserted value} for every reset input; none unless a suite says so."""
        return {}

    def _extra_args(self) -> dict:
        """Constructor arguments of the subclass that the second (sweep) runner needs too."""
        return {}

    def flatten_batches(self, batches):
        return [item for sublist in batches for item in sublist]

    def build_batches(self, raw_logical_vectors):
        """Logical vectors -> (pin, value) batches, using where each input sits after optimize(). With a clock, each
        vector gives two batches: all clocks low, then all clocks high."""
        batches = []
        clocks = self._clock_vars()
        is_oop = self.is_oop or (self.mode == "reactor_oop")
        has_c1 = getattr(self, 'const_1_node', None) is not None
        has_c0 = getattr(self, 'const_0_node', None) is not None

        for vec in raw_logical_vectors:
            base = []
            for var_node, bit_val in zip(self.input_vars, vec):
                val = self.const.HIGH if bit_val else self.const.LOW
                base.append((var_node if is_oop else var_node.location, val))

            if clocks:
                clk_targets = {id(c) if is_oop else c.location for c in clocks}
                is_clock = (lambda item: id(item) in clk_targets) if is_oop else clk_targets.__contains__
                setup = [(item, self.const.LOW if is_clock(item) else val) for item, val in base]
                if has_c1:
                    setup.append((self.const_1_node if is_oop else self.const_1_node.location, self.const.HIGH))
                if has_c0:
                    setup.append((self.const_0_node if is_oop else self.const_0_node.location, self.const.LOW))
                batches.append(setup)

                trigger = [(item, self.const.HIGH if is_clock(item) else val) for item, val in base]
                if has_c1:
                    trigger.append((self.const_1_node if is_oop else self.const_1_node.location, self.const.HIGH))
                if has_c0:
                    trigger.append((self.const_0_node if is_oop else self.const_0_node.location, self.const.LOW))
                batches.append(trigger)
            else:
                batch = list(base)
                if has_c1:
                    batch.append((self.const_1_node if is_oop else self.const_1_node.location, self.const.HIGH))
                if has_c0:
                    batch.append((self.const_0_node if is_oop else self.const_0_node.location, self.const.LOW))
                batches.append(batch)

        return batches

    def build_reset_batches(self, count=2 * RESET_CYCLES):
        """count half cycles with reset asserted, after one step with reset off (see generate_icarus_tb_iwls)."""
        batches = []
        clocks = self._clock_vars()
        is_oop = self.is_oop or (self.mode == "reactor_oop")
        has_c1 = getattr(self, 'const_1_node', None) is not None
        has_c0 = getattr(self, 'const_0_node', None) is not None

        holds = self._reset_holds()
        for i in range(-1 if holds else 0, count):
            batch = []
            for k, var_node in enumerate(self.input_vars):
                if any(var_node is c for c in clocks):
                    val = self.const.HIGH if (i > 0 and i % 2 == 1) else self.const.LOW
                elif k in holds:
                    val = self.const.HIGH if bool(holds[k]) == (i < 0) else self.const.LOW
                else:
                    val = self.const.LOW
                batch.append((var_node if is_oop else var_node.location, val))
            if has_c1:
                batch.append((self.const_1_node if is_oop else self.const_1_node.location, self.const.HIGH))
            if has_c0:
                batch.append((self.const_0_node if is_oop else self.const_0_node.location, self.const.LOW))
            batches.append(batch)
        return batches

    def build_physical_batches(self, raw_physical_vectors):
        batches = []
        is_oop = self.is_oop or (self.mode == "reactor_oop")
        has_c1 = getattr(self, 'const_1_node', None) is not None
        has_c0 = getattr(self, 'const_0_node', None) is not None

        for vec in raw_physical_vectors:
            batch = []
            for var_node, bit_val in zip(self.input_vars, vec):
                val = self.const.HIGH if bit_val else self.const.LOW
                batch.append((var_node if is_oop else var_node.location, val))
            if has_c1:
                batch.append((self.const_1_node if is_oop else self.const_1_node.location, self.const.HIGH))
            if has_c0:
                batch.append((self.const_0_node if is_oop else self.const_0_node.location, self.const.LOW))
            batches.append(batch)
        return batches

    async def _run_benchmark_async(self, vectors: int, warmup: int,
                                   use_optimize: bool, rx_prop: bool = True, rx_sweep: bool = True,
                                   use_perf: bool = False, perf_events: str = "", perf_tag: str = ""):
        logical_count = max(vectors - warmup, 1)

        _rng = random.Random(42)
        holds = self._reset_holds()   # reset is held deasserted, never randomized
        measured_raw = [
            hold([_rng.randint(0, 1) for _ in range(len(self.input_vars))], holds)
            for _ in range(logical_count)
        ]

        warmup_raw = []
        if warmup > 0:
            warmup_raw = [hold(vec, holds) for vec in warmup_vectors(len(self.input_vars), warmup)]

        batch_size = (
            len(self.input_vars)
            + (1 if getattr(self, 'const_1_node', None) else 0)
            + (1 if getattr(self, 'const_0_node', None) else 0)
        )

        flat_warmup_batches   = self.flatten_batches(self.build_batches(warmup_raw))
        flat_measured_batches = self.flatten_batches(self.build_batches(measured_raw))

        total_physical_measured = logical_count * (2 if self._find_clock_var() is not None else 1)
        result = {
            "engine": self.mode,
            "nodes": len(self.nodes),
            "circuit": os.path.basename(self.filepath),
            "vectors": vectors,
            "warmup": warmup,
            "logical_count": logical_count,
            "logical_vectors": logical_count,
            "physical_vectors": total_physical_measured,
            "measured_vectors": logical_count,
            "eval_count": 0,
            "time_ms": 0.0,
            "propagate_ms": 0.0,
            "sweep_ms": 0.0,
            "meps": 0.0
        }

        # ------------------------------------------------------------------
        # PASS 1: propagate (SIMULATE / BFS wavefront)
        # ------------------------------------------------------------------
        if rx_prop:
            self._drive_constants()

            self.circuit.simulate(self.const.SIMULATE)
            self.const.set_MODE(self.const.SIMULATE)

            reset_batches = self.build_reset_batches()
            if reset_batches:
                flat_reset_batches = self.flatten_batches(reset_batches)
                if flat_reset_batches:
                    self.circuit.batch_toggle(flat_reset_batches, batch_size)

            if flat_warmup_batches:
                self.circuit.batch_toggle(flat_warmup_batches, batch_size)

            gc.collect()
            self.circuit.eval_count = 0
            gc.disable()

            perf_proc = None
            tag_suffix = f"_{perf_tag}" if perf_tag else ""
            c_base = os.path.basename(self.filepath)
            perf_data = f"perf_{self.mode}_prop{tag_suffix}_{c_base}.data"
            perf_txt  = f"perf_{self.mode}_prop{tag_suffix}_{c_base}.txt"
            if use_perf:
                perf_proc = start_perf(perf_data, perf_events)

            send_perf_ctrl("enable", perf_proc)
            propagate_ms = self.circuit.batch_toggle(flat_measured_batches, batch_size, use_perf) if flat_measured_batches else 0.0
            send_perf_ctrl("disable", perf_proc)

            if use_perf and perf_proc:
                perf_proc.terminate()
                perf_proc.wait()
                write_report(perf_data, perf_txt)
                if perf_tag == "opt":
                    compat_txt = f"perf_{self.mode}_prop_{c_base}.txt"
                    try:
                        shutil.copyfile(perf_txt, compat_txt)
                    except Exception:
                        pass
                for p in (perf_data, perf_data + ".old"):
                    if os.path.exists(p):
                        try: os.remove(p)
                        except Exception: pass

            gc.enable()

            evals = getattr(self.circuit, 'eval_count', 0)
            meps  = (evals / (propagate_ms / 1000.0)) / 1_000_000.0 if propagate_ms > 0 else 0.0

            result["time_ms"]      = propagate_ms
            result["propagate_ms"] = propagate_ms
            result["total_evals"]  = evals
            result["meps"]         = meps

        # ── PASS 2: Sweep (COMPILE / Topological Sweep) ───────────────────────
        has_sweep = (
            self.mode == 'reactor' and
            not self.is_oop and
            hasattr(self.circuit, 'simulate') and
            hasattr(self.const, 'COMPILE')
        )
        if has_sweep and rx_sweep:
            try:
                self.const.set_MODE(self.const.DESIGN)
                sweep_runner = type(self)(
                    self.filepath, self.circuit_cls, self.const,
                    is_reactor=self.is_reactor, is_oop=self.is_oop,
                    mode=self.mode, use_optimize=use_optimize,
                    sim_mode="compile", **self._extra_args()
                )

                reset_batches = sweep_runner.build_reset_batches()
                sweep_warmup_batches = sweep_runner.build_batches(warmup_raw)
                sweep_measured_batches = sweep_runner.build_batches(measured_raw)

                flat_reset_batches = sweep_runner.flatten_batches(reset_batches)
                flat_warmup_batches = sweep_runner.flatten_batches(sweep_warmup_batches)
                flat_measured_batches = sweep_runner.flatten_batches(sweep_measured_batches)

                if flat_reset_batches:
                    sweep_runner.circuit.batch_toggle(flat_reset_batches, batch_size)

                if flat_warmup_batches:
                    sweep_runner.circuit.batch_toggle(flat_warmup_batches, batch_size)

                gc.collect()
                sweep_runner.circuit.eval_count = 0
                gc.disable()

                perf_proc = None
                if use_perf:
                    perf_data = f"perf_{self.mode}_sweep_{os.path.basename(self.filepath)}.data"
                    perf_txt  = f"perf_{self.mode}_sweep_{os.path.basename(self.filepath)}.txt"
                    perf_proc = start_perf(perf_data, perf_events)

                send_perf_ctrl("enable", perf_proc)
                sweep_ms = sweep_runner.circuit.batch_toggle(flat_measured_batches, batch_size) if flat_measured_batches else 0.0
                send_perf_ctrl("disable", perf_proc)

                if use_perf and perf_proc:
                    perf_proc.terminate()
                    perf_proc.wait()
                    write_report(perf_data, perf_txt)
                    for p in (perf_data, perf_data + ".old"):
                        if os.path.exists(p):
                            try: os.remove(p)
                            except Exception: pass

                gc.enable()

                sweep_evals = getattr(sweep_runner.circuit, 'eval_count',
                                      len(flat_measured_batches) // batch_size * len(sweep_runner.nodes))
                sweep_meps  = (sweep_evals / (sweep_ms / 1000.0)) / 1_000_000.0 if sweep_ms > 0 else 0.0
                result["sweep_ms"]    = sweep_ms
                result["sweep_evals"] = sweep_evals
                result["sweep_meps"]  = sweep_meps
                del sweep_runner
                gc.collect()
            except Exception as exc:
                result["sweep_error"] = str(exc)

        return result

    def run_benchmark(self, vectors: int = 10000, warmup: int = 5000,
                      use_optimize: bool = True, rx_prop: bool = True, rx_sweep: bool = True,
                      use_perf: bool = False, perf_events: str = "", perf_tag: str = "") -> dict:
        return asyncio.run(
            self._run_benchmark_async(vectors, warmup, use_optimize, rx_prop, rx_sweep, use_perf, perf_events, perf_tag)
        )

    async def _run_vectors_async(self, raw_vectors: list, target_mode: int) -> list:
        if hasattr(self.circuit, 'optimize') and self.use_optimize:
            self.circuit.optimize()

        self._drive_constants()

        self.circuit.simulate(target_mode)
        if getattr(self.circuit, 'runner', None) is not None:
            await self.circuit.runner
        self.const.set_MODE(target_mode)

        batches = self.build_physical_batches(raw_vectors)
        batch_size = (
            len(self.input_vars)
            + (1 if getattr(self, 'const_1_node', None) else 0)
            + (1 if getattr(self, 'const_0_node', None) else 0)
        )

        results = []
        for b in batches:
            self.circuit.batch_toggle(b, batch_size)
            results.append([int(g.output) for g in self.output_objects])

        self.const.set_MODE(self.const.SIMULATE)
        return results

    def run_vectors(self, raw_vectors: list, target_mode: int = None) -> list:
        if target_mode is None:
            target_mode = self.const.SIMULATE
        return asyncio.run(self._run_vectors_async(raw_vectors, target_mode))
