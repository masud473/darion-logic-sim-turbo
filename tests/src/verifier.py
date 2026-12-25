"""
verifier.py
===========
Checks the primary outputs of every engine against Icarus Verilog and Verilator, vector by vector.

One script for all suites; the suite is found from the netlist (or given with --suite):
  combinational  ISCAS85, EPFL   random vectors
  iscas89        ISCAS89         50 warm-up vectors, then clock low / clock high for each random vector
  iwls           IWLS2005        the same, with reset asserted for the first 10 warm-up vectors and held off after
                                 (polarity from reset_hold.py)

Engines: Icarus (reference), Verilator, the Python engine, and the reactor in propagate, sweep and OOP form.
An unknown bit in the Icarus output matches anything on IWLS circuits (a latch before its first write); on the
other suites the comparison is exact. An engine that was asked for and crashes makes the circuit FAIL.
The OOP engine is skipped when it has not been built (scripts/build.sh --reactor-oop).

For the state of every flip-flop, not only the outputs, use tests/verify_state.py.
"""

import argparse
import datetime
import glob
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile

_SCRIPT_DIR   = os.path.dirname(os.path.abspath(__file__))
_TESTS_DIR    = os.path.dirname(_SCRIPT_DIR)
_PROJECT_ROOT = os.path.dirname(_TESTS_DIR)
for _p in (_SCRIPT_DIR, _TESTS_DIR, _PROJECT_ROOT):
    sys.path.insert(0, _p)

from common import classify_circuit, gate_flops_on, get_v_files, with_gate_flops
from iwls_sequential_harness import (cpp_ident, find_gsclib_path, parse_iwls_ports, verilator_gsclib,
                                     verilator_make_jobs)
from reset_hold import assert_reset, hold, reset_holds

SUITES = ("combinational", "iscas89", "iwls")
WARMUP = 50          # vectors applied before the compared ones (sequential suites)
RESET_VECTORS = 10   # of those, how many hold reset asserted (iwls)

# (key in the report, name on screen)
BACKENDS = (("icarus", "Icarus"), ("verilator", "Verilator"), ("engine", "Engine"),
            ("rx_prop", "Rx-Prop"), ("rx_sweep", "Rx-Sweep"), ("rx_oop", "Rx-OOP"))
WORKERS = {"engine": "engine", "rx_prop": "reactor_prop", "rx_sweep": "reactor_sweep", "rx_oop": "reactor_oop"}

DFF_MODELS = "".join(
    f"module {name} (input CK, output reg Q, input D);\n"
    "    initial Q = 0;\n"
    "    always @(posedge CK) Q <= D;\n"
    "endmodule\n" for name in ("DFF", "dff"))


# ===========================================================================
# 1. TESTBENCHES
# ===========================================================================

def generate_icarus_tb(v_file: str, tb_file: str, vector_file: str, output_file: str, vectors_count: int):
    """Testbench that applies each vector, waits 1 ns and writes the outputs as one line of bits."""
    module_name, port_decls, flat_inputs, flat_outputs, _, _ = parse_iwls_ports(v_file)

    tb = ["`timescale 1ns/1ps\n", f"module tb_verif_{module_name};\n"]
    for kind, decls in (("reg", port_decls['inputs']), ("wire", port_decls['outputs'])):
        for name, msb, lsb in decls:
            width = f" [{msb}:{lsb}]" if msb is not None and lsb is not None else ""
            tb.append(f"    {kind}{width} {name};\n")

    tb.append(f"    reg [{len(flat_inputs)-1}:0] test_vectors [0:{vectors_count-1}];\n")
    tb.append("    integer i, outfile;\n\n")

    conn = [f"        .{p[0]}({p[0]})" for p in port_decls['inputs'] + port_decls['outputs']]
    tb.append(f"    {module_name} uut (\n" + ",\n".join(conn) + "\n    );\n\n")

    v_path_str   = str(vector_file).replace("\\", "/")
    out_path_str = str(output_file).replace("\\", "/")
    tb.append("    initial begin\n")
    tb.append(f'        $readmemb("{v_path_str}", test_vectors);\n')
    tb.append(f'        outfile = $fopen("{out_path_str}", "w");\n')
    tb.append(f"        for (i = 0; i < {vectors_count}; i = i + 1) begin\n")
    for idx, bit_name in enumerate(flat_inputs):
        tb.append(f"            {bit_name} = test_vectors[i][{idx}];\n")
    tb.append("            #1;\n")
    tb.append(f'            $fdisplay(outfile, "{"%b" * len(flat_outputs)}", {", ".join(flat_outputs)});\n')
    tb.append("        end\n")
    tb.append("        $fclose(outfile);\n")
    tb.append("        $finish;\n")
    tb.append("    end\n")
    tb.append("endmodule\n")

    with open(tb_file, 'w', encoding='utf-8') as f:
        f.write("".join(tb))


VERILATOR_HELPERS = '''
template <typename T>
inline void vl_clear(T& val) { val = 0; }
template <std::size_t N>
inline void vl_clear(VlWide<N>& val) { for (size_t i = 0; i < N; ++i) val[i] = 0; }

template <typename T>
inline void vl_set_bit(T& val, size_t bit) { val |= static_cast<T>(static_cast<uint64_t>(1) << bit); }
template <std::size_t N>
inline void vl_set_bit(VlWide<N>& val, size_t bit) { val[bit / 32] |= (1U << (bit % 32)); }

template <typename T>
inline int vl_get_bit(const T& val, size_t bit) { return static_cast<int>((val >> bit) & 1); }
template <std::size_t N>
inline int vl_get_bit(const VlWide<N>& val, size_t bit) { return static_cast<int>((val[bit / 32] >> (bit % 32)) & 1); }
'''


def generate_verilator_tb(v_file: str, tb_file: str):
    """C++ main that evaluates one vector per input line and writes the outputs as one line of bits."""
    module_name, port_decls, _, _, _, _ = parse_iwls_ports(v_file)

    def bits(msb, lsb):   # bit offsets in declaration order
        step = 1 if msb <= lsb else -1
        return [bit - min(msb, lsb) for bit in range(msb, lsb + step, step)]

    tb = [
        f'#include "V{module_name}.h"',
        '#include "verilated.h"',
        '#include <cstdint>',
        '#include <fstream>',
        '#include <string>',
        VERILATOR_HELPERS,
        'int main(int argc, char** argv) {',
        '    Verilated::commandArgs(argc, argv);',
        f'    V{module_name}* top = new V{module_name};',
        '    std::ifstream infile(argv[1]);',
        '    std::ofstream outfile(argv[2]);',
        '    std::string line;',
        '    while (std::getline(infile, line)) {',
        "        while (!line.empty() && (line.back() == '\\r' || line.back() == ' ')) line.pop_back();",
        '        if (line.empty()) continue;',
    ]
    flat_idx = 0
    for name, msb, lsb in port_decls['inputs']:
        c_name = cpp_ident(name)
        if msb is not None and lsb is not None:
            tb.append(f'        vl_clear(top->{c_name});')
            for offset in bits(msb, lsb):
                tb.append(f"        if (line[{flat_idx}] == '1') vl_set_bit(top->{c_name}, {offset});")
                flat_idx += 1
        else:
            tb.append(f"        top->{c_name} = line[{flat_idx}] - '0';")
            flat_idx += 1
    tb.append('        top->eval();')
    for name, msb, lsb in port_decls['outputs']:
        c_name = cpp_ident(name)
        if msb is not None and lsb is not None:
            for offset in bits(msb, lsb):
                tb.append(f'        outfile << vl_get_bit(top->{c_name}, {offset});')
        else:
            tb.append(f'        outfile << (int)(top->{c_name} & 1);')
    tb += ['        outfile << "\\n";', '    }', '    delete top;', '    return 0;', '}']

    with open(tb_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(tb) + '\n')


# ===========================================================================
# 2. REFERENCE SIMULATORS
# ===========================================================================

def _run(cmd: list, what: str):
    if not shutil.which(cmd[0]):
        raise RuntimeError(f"{cmd[0]} not found in system PATH")
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"{what} failed: {res.stderr.strip()}")


def _write_vectors(path: str, vectors: list, lsb_right: bool):
    with open(path, 'w', encoding='utf-8') as f:
        for vec in vectors:
            f.write("".join(str(v) for v in (reversed(vec) if lsb_right else vec)) + "\n")


def _read_states(path: str) -> list:
    """0 -> 0, 1 -> 1, x/z -> 2 (Const.UNKNOWN)."""
    with open(path, 'r', encoding='utf-8') as f:
        return [[0 if b == '0' else 1 if b == '1' else 2 for b in line.strip()] for line in f if line.strip()]


def _gsclib(v_file: str) -> str:
    path = find_gsclib_path(v_file)
    if not path:
        raise RuntimeError("GSCLib_3.0.v library file not found")
    return path


def _dff_models(content: str, tmp: str) -> list:
    """ISCAS89 netlists use a DFF cell; the file defining it, if the netlist does not."""
    if re.search(r'\bmodule\s+dff\b', content, re.IGNORECASE):
        return []
    path = os.path.join(tmp, "dff_models.v")
    with open(path, 'w', encoding='utf-8') as f:
        f.write(DFF_MODELS)
    return [path]


def run_icarus(v_file: str, vectors: list, suite: str) -> list:
    with tempfile.TemporaryDirectory(prefix="darion_verif_") as tmp:
        tb, vvp, vec, out = (os.path.join(tmp, n) for n in ("tb.v", "sim.vvp", "in.txt", "out.txt"))
        _write_vectors(vec, vectors, lsb_right=True)   # $readmemb: index 0 is the rightmost bit
        generate_icarus_tb(v_file, tb, vec, out, len(vectors))

        sources = [v_file]
        if suite == "iwls":
            sources = [_gsclib(v_file), v_file]
        elif suite == "iscas89":
            with open(v_file, 'r', encoding='utf-8') as f:
                content = with_gate_flops(f.read())
            if not re.search(r'\binitial\s+Q\s*=\s*0\b', content):   # the netlist's own DFF must power up at 0
                content = re.sub(r'(\bmodule\s+dff\b.*?)\balways\b', r'\1initial Q = 0;\n    always', content,
                                 flags=re.DOTALL | re.IGNORECASE)
            netlist = os.path.join(tmp, "netlist.v")
            with open(netlist, 'w', encoding='utf-8') as f:
                f.write(content)
            sources = [netlist] + _dff_models(content, tmp)

        _run(["iverilog", "-o", vvp] + sources + [tb], "Icarus compile")
        _run(["vvp", vvp], "Icarus run")
        return _read_states(out)


def run_verilator(v_file: str, vectors: list, suite: str) -> list:
    with tempfile.TemporaryDirectory(prefix="darion_verif_") as tmp:
        tb, vec, out, obj_dir = (os.path.join(tmp, n) for n in ("tb.cpp", "in.txt", "out.txt", "obj"))
        module_name = parse_iwls_ports(v_file)[0]
        _write_vectors(vec, vectors, lsb_right=False)
        generate_verilator_tb(v_file, tb)

        flags, sources = [], [v_file]
        if suite == "iwls":
            flags = ["--default-language", "1364-2001"]
            sources = [verilator_gsclib(_gsclib(v_file), os.path.join(tmp, "gsclib.v")), v_file]
        elif suite == "iscas89":
            with open(v_file, 'r', encoding='utf-8') as f:
                content = f.read()
            sources = [v_file] + _dff_models(content, tmp)
            if gate_flops_on():
                sources = [os.path.join(tmp, "netlist.v")]
                with open(sources[0], 'w', encoding='utf-8') as f:
                    f.write(with_gate_flops(content))

        _run(["verilator", "-O3", "-Wno-fatal"] + flags + ["--cc"] + sources +
             ["--exe", tb, "--top-module", module_name, "--Mdir", obj_dir], "Verilator compile")
        _run(["make", "-j", str(verilator_make_jobs(obj_dir)), "-C", obj_dir,
              "-f", f"V{module_name}.mk", f"V{module_name}"], "Verilator build")
        _run([os.path.join(obj_dir, f"V{module_name}"), vec, out], "Verilator run")
        return _read_states(out)


# ===========================================================================
# 3. ENGINE WORKERS (one process each, on the benchmark's own netlist runner)
# ===========================================================================

def run_worker_process(v_file: str, exec_mode: str, vectors: list, suite: str, optimize: bool = True) -> list:
    with tempfile.TemporaryDirectory(prefix="darion_verif_") as tmp:
        in_file, out_file = os.path.join(tmp, "in.json"), os.path.join(tmp, "out.json")
        with open(in_file, 'w', encoding='utf-8') as f:
            json.dump(vectors, f)
        cmd = [sys.executable, os.path.abspath(__file__), v_file, "--internal-worker", "--suite", suite,
               "--exec-mode", exec_mode, "--in-file", in_file, "--out-file", out_file]
        if not optimize:
            cmd.append("--raw")
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"worker exited with {res.returncode}:\n{res.stderr}{res.stdout}")
        with open(out_file, 'r', encoding='utf-8') as f:
            return json.load(f)


def internal_worker_main(v_file: str, exec_mode: str, suite: str, in_file: str, out_file: str, optimize: bool):
    is_oop     = (exec_mode == 'reactor_oop')
    is_reactor = 'reactor' in exec_mode
    pkg_dir    = 'reactor_oop' if is_oop else 'reactor' if is_reactor else 'engine'
    sys.path.insert(0, os.path.join(_PROJECT_ROOT, pkg_dir))

    import Circuit
    import Const
    if suite == "iwls":
        from benchmark_iwls import IWLSVerilogRunner as Runner
    elif suite == "iscas89":
        from benchmark_89 import SequentialVerilogRunner as Runner
    else:
        from benchmark import VerilogRunner as Runner

    with open(in_file, 'r', encoding='utf-8') as f:
        vectors = json.load(f)
    runner = Runner(v_file, Circuit.Circuit, Const, is_reactor=is_reactor, is_oop=is_oop,
                    use_optimize=optimize, mode=pkg_dir)
    results = runner.run_vectors(vectors, target_mode=Const.COMPILE if 'sweep' in exec_mode else Const.SIMULATE)
    with open(out_file, 'w', encoding='utf-8') as f:
        json.dump(results, f)


def oop_engine_built() -> bool:
    return bool(glob.glob(os.path.join(_PROJECT_ROOT, "reactor_oop", "Circuit*.so")) or
                glob.glob(os.path.join(_PROJECT_ROOT, "reactor_oop", "Circuit*.pyd")))


# ===========================================================================
# 4. VECTORS AND COMPARISON
# ===========================================================================

def make_vectors(v_file: str, suite: str, inputs: list, clock_idx: int, count: int, seed: int) -> tuple:
    """(vectors, how many of them are warm-up)"""
    rng = random.Random(seed)
    if suite == "combinational":
        return [[rng.randint(0, 1) for _ in inputs] for _ in range(count)], 0

    holds = reset_holds(v_file, inputs) if suite == "iwls" else {}   # {input index: deasserted value}
    vectors = []
    for i in range(WARMUP):
        vec = [0] * len(inputs)
        if suite == "iwls":
            if i < RESET_VECTORS:
                assert_reset(vec, holds)
            else:
                hold(vec, holds)
                if clock_idx != -1:
                    vec[clock_idx] = (i - RESET_VECTORS) % 2
        elif inputs:
            vec[max(clock_idx, 0)] = i % 2
        vectors.append(vec)

    for _ in range(count):
        base = hold([rng.randint(0, 1) for _ in inputs], holds)
        if clock_idx == -1:
            vectors.append(base)
            continue
        for level in (0, 1):   # inputs settle with the clock low, then the clock rises
            vec = list(base)
            vec[clock_idx] = level
            vectors.append(vec)
    return vectors, WARMUP


def states_match(actual, ref, x_matches: bool) -> bool:
    if not x_matches:
        return actual == ref
    return (actual is not None and ref is not None and len(actual) == len(ref) and
            all(r == 2 or a == r for a, r in zip(actual, ref)))


def verify_circuit(v_file: str, vector_count: int = 1000, seed: int = 42,
                   use_icarus: bool = True, use_verilator: bool = True,
                   use_engine: bool = True, use_rx_prop: bool = True,
                   use_rx_sweep: bool = True, use_rx_oop: bool = True,
                   vectors: list = None, warmup_count: int = 0,
                   optimize: bool = True, suite: str = None) -> dict:
    """Run every requested engine on the same vectors and compare. `vectors` replaces the generated ones; its first
    `warmup_count` are applied but not compared."""
    suite = suite or classify_circuit(v_file)
    _, _, inputs, outputs, clock_idx, _ = parse_iwls_ports(v_file)
    if suite == "combinational":
        clock_idx = -1
    if vectors is None:
        vectors, warmup_count = make_vectors(v_file, suite, inputs, clock_idx, vector_count, seed)
    warmup_count = min(warmup_count, len(vectors))

    wanted = {"icarus": use_icarus, "verilator": use_verilator, "engine": use_engine, "rx_prop": use_rx_prop,
              "rx_sweep": use_rx_sweep, "rx_oop": use_rx_oop and oop_engine_built()}
    states, errors = {}, {}
    for key, _ in BACKENDS:
        if not wanted[key]:
            continue
        try:
            if key == "icarus":
                result = run_icarus(v_file, vectors, suite)
            elif key == "verilator":
                result = run_verilator(v_file, vectors, suite)
            else:
                result = run_worker_process(v_file, WORKERS[key], vectors, suite, optimize=optimize)
            if len(result) != len(vectors):
                raise RuntimeError(f"{len(result)} output rows for {len(vectors)} vectors")
            states[key] = result
        except Exception as exc:
            errors[key] = str(exc)

    # The first engine in BACKENDS order that ran is the reference.
    ref_key  = next((key for key, _ in BACKENDS if key in states), None)
    ref_name = dict(BACKENDS).get(ref_key)
    if ref_key is None:
        errors.setdefault("reference", "no engine ran")

    # Bits Icarus does not know are not compared: IWLS, and ISCAS89 with gate-level flops (they have no reset).
    skip_x = suite == "iwls" or (suite == "iscas89" and gate_flops_on())
    skipped_x = 0
    mismatches, vector_logs = [], []
    if ref_key is not None:
        # On IWLS a Verilator difference is reported but only Darion's decide the result.
        judged = [k for k in states if k in WORKERS] if suite == "iwls" else []
        judged = judged or list(states)
        for i in range(warmup_count, len(vectors)):
            ref = states[ref_key][i]
            ok = {k: states_match(s[i], ref, skip_x) for k, s in states.items()}
            passed = all(ok[k] for k in judged)
            skipped_x += ref.count(2) if skip_x else 0
            entry = {"vector_id": i - warmup_count, "inputs": vectors[i], "expected": ref, "ref_source": ref_name}
            vector_logs.append({**entry, **{k: states[k][i] if k in states else "SKIPPED" for k, _ in BACKENDS},
                                "pass": passed})
            if not passed:
                mismatches.append({**entry, **{f"{k}_actual": "SKIPPED" if k not in states else
                                               "MATCH" if ok[k] else states[k][i] for k, _ in BACKENDS}})

    per_vector = 2 if clock_idx != -1 else 1   # clock low and clock high count as one vector
    compared = len(vectors) - warmup_count
    report = {
        "circuit": os.path.basename(v_file),
        "inputs_count": len(inputs),
        "outputs_count": len(outputs),
        "total_vectors": compared // per_vector,
        "pass_count": (len(vector_logs) - len(mismatches)) // per_vector,
        "fail_count": len(mismatches),
        "status": "FAIL" if mismatches or errors else "PASS",
        "x_bits_not_compared": skipped_x,
        "mismatches": mismatches,
        "vector_logs": vector_logs,
    }
    if errors:
        report["errors"] = errors
    return report


# ===========================================================================
# 5. REPORT AND COMMAND LINE
# ===========================================================================

TABLE_HEADER = (
    f"| {'Circuit':<18} | {'Inputs':<8} | {'Outputs':<8} | {'Vectors':<10} | {'Passed':<10} | {'Failed':<8} | {'Status':<8} |",
    f"|{'-'*20}|{'-'*10}|{'-'*10}|{'-'*12}|{'-'*12}|{'-'*10}|{'-'*10}|",
)


def print_header(details: str, use_rx_oop: bool = True):
    print("=" * 105)
    print("  OUTPUT VERIFICATION AGAINST ICARUS VERILOG AND VERILATOR")
    print(f"  {details}")
    if use_rx_oop and not oop_engine_built():
        print("  Rx-OOP skipped: reactor_oop is not built")
    print("=" * 105)
    print("\n".join(TABLE_HEADER), flush=True)


def report_row(res: dict, color: bool = True) -> str:
    status = f"{res['status']:<8}"
    if color:
        status = f"\033[{92 if res['status'] == 'PASS' else 91}m{status}\033[0m"
    return (f"| {res['circuit']:<18} | {res['inputs_count']:<8} | {res['outputs_count']:<8} | "
            f"{res['total_vectors']:<10,} | {res['pass_count']:<10,} | {res['fail_count']:<8} | {status} |")


def print_report(res: dict):
    """The circuit's table row, then any crashed engine and the first mismatch."""
    print(report_row(res))
    names = dict(BACKENDS)
    for key, message in res.get("errors", {}).items():
        print(f"  └─> {names.get(key, key)} did not run: {message}")
    if res["x_bits_not_compared"]:
        bits = res["outputs_count"] * len(res["vector_logs"])
        print(f"  └─> not compared: {res['x_bits_not_compared']:,} of {bits:,} output bits, X in Icarus")
    if res["mismatches"]:
        mm = res["mismatches"][0]
        print(f"  └─> First mismatch at vector #{mm['vector_id']}:")
        print(f"      Inputs applied: {mm['inputs']}")
        print(f"      Expected ({mm['ref_source']}): {mm['expected']}")
        for key, name in BACKENDS:
            if mm[f"{key}_actual"] != "SKIPPED":
                print(f"      {name:<11}: {mm[f'{key}_actual']}")
    sys.stdout.flush()


def verify_before_benchmark(v_files: list, args, optimize: bool = True):
    """The --verify pass of the benchmark scripts: check every circuit, and exit if one fails."""
    count = args.verify_vectors if args.verify_vectors is not None else min(max(args.vectors - args.warmup, 1), 1000)
    if not args.json:
        print_header(f"Vectors/Circuit : {count:,} | Seed: 42", args.rx_oop)
    failed = []
    for v_file in v_files:
        res = verify_circuit(v_file, vector_count=count, use_icarus=args.icarus, use_verilator=args.verilator,
                             use_engine=args.engine, use_rx_prop=args.rx_prop, use_rx_sweep=args.rx_sweep,
                             use_rx_oop=args.rx_oop, optimize=optimize)
        if not args.json:
            print_report(res)
        if res["status"] != "PASS":
            failed.append(res["circuit"])
    if failed:
        print(f"[-] Verification failed for {', '.join(failed)}. No benchmark was run.", file=sys.stderr)
        sys.exit(1)
    if not args.json:
        print()


def main():
    parser = argparse.ArgumentParser(description="Check every engine's outputs against Icarus Verilog and Verilator")
    parser.add_argument('target', nargs='+', help="Netlist (.v) files or folders")
    parser.add_argument('--suite', choices=SUITES, default=None, help="Default: found from the netlist")
    parser.add_argument('--vectors', type=int, default=None,
                        help="Vectors per circuit (default: 1000, or 100 for IWLS circuits)")
    parser.add_argument('--seed', type=int, default=42, help="PRNG seed")
    parser.add_argument('--json', action='store_true', help="Print the full reports as JSON instead of the table")
    parser.add_argument('--output', type=str, default=None, help="Also write the full reports to this JSON file")
    parser.add_argument('--dump', action='store_true', help="Also write the table to tests/test_result/verifier/")
    for flags, dest in ((['--no-icarus'], 'icarus'), (['--no-verilator'], 'verilator'), (['--no-engine'], 'engine'),
                        (['--no-rx-prop'], 'rx_prop'), (['--no-rx-sweep'], 'rx_sweep'),
                        (['--no-rx-oop', '--no-reactor-oop'], 'rx_oop')):
        parser.add_argument(*flags, dest=dest, action='store_false', help=f"Skip {dict(BACKENDS)[dest]}")
    parser.add_argument('--optimize', action='store_true', default=True, help="Use the optimized gate order (default)")
    parser.add_argument('--raw', '--no-optimize', dest='optimize', action='store_false', help="Use the raw netlist order")
    for hidden in ('--exec-mode', '--in-file', '--out-file'):
        parser.add_argument(hidden, help=argparse.SUPPRESS)
    parser.add_argument('--internal-worker', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()

    if args.internal_worker:
        internal_worker_main(args.target[0], args.exec_mode, args.suite, args.in_file, args.out_file, args.optimize)
        return

    v_files = [f for f in get_v_files(args.target) if f.endswith('.v')]
    if not v_files:
        sys.exit("[-] Error: No .v files found.")

    if not args.json:
        print_header(f"Vectors/Circuit : {args.vectors or '1000 (IWLS: 100)'} | Seed: {args.seed}",
                     args.rx_oop)

    reports = []
    for v_file in v_files:
        suite = args.suite or classify_circuit(v_file)
        res = verify_circuit(v_file, vector_count=args.vectors or (100 if suite == "iwls" else 1000), seed=args.seed,
                             use_icarus=args.icarus, use_verilator=args.verilator, use_engine=args.engine,
                             use_rx_prop=args.rx_prop, use_rx_sweep=args.rx_sweep, use_rx_oop=args.rx_oop,
                             optimize=args.optimize, suite=suite)
        reports.append(res)
        if not args.json:
            print_report(res)

    if args.json:
        print(json.dumps(reports, indent=2))
    if args.output:
        path = args.output if args.output.endswith('.json') else args.output + '.json'
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(reports, f, indent=2)
        print(f"[+] JSON report -> {path}", file=sys.stderr)
    if args.dump:
        folder = os.path.join(_TESTS_DIR, 'test_result', 'verifier')
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, f"verifier_{datetime.datetime.now():%Y%m%d_%H%M%S}.md")
        with open(path, 'w', encoding='utf-8') as f:
            f.write("\n".join(["# Output verification", "", f"- **Seed**: {args.seed}", "", *TABLE_HEADER,
                               *(report_row(r, color=False) for r in reports)]) + "\n")
        print(f"[+] Table -> {path}", file=sys.stderr)

    sys.exit(0 if all(r["status"] == "PASS" for r in reports) else 1)


if __name__ == "__main__":
    main()
