#!/usr/bin/env python3
"""
The regular checks in one command: run it after every change to the engine.

    python tests/run_checks.py            everything (needs Icarus Verilog for tv80 and some timing cases)
    python tests/run_checks.py tv80 riscv only these

Prints one line per check, and the end of its output if it fails. The checks run at the same time, so read no speeds here.
Set REACTOR_DIR to check another engine build. KNOWN lists the cases that may differ: they do not fail the run,
but a new one does, and so does a known one that has gone (take it off the list then). Case B8 (two changes in the same tick) is a
property of the delay model and counts as a limit, see "Known deviations and limits" in research/Timing_Report.md.
"""
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
KNOWN = set()

CHECKS = {   # name: (arguments, what it covers)
    "integrity": (["integrity_test.py"], "functions, editing, undo"),
    "topologies": (["test_timing.py", "--suite", "topologies"], "timed mode, 22 circuits"),
    "extended": (["test_timing.py", "--suite", "extended"], "timed mode, clocks, Icarus"),
    "riscv": (["riscv_test.py"], "36 program runs on 3 RISC-V cores, propagate and sweep"),
    "tv80": (["verify_state.py", "--workload", "tv80"], "Z80 program against Icarus"),
}


def judge(name, code, out):
    """(passed, short result)"""
    if code and name != "extended":   # the extended suite may exit with an error for a known defect
        return False, f"exit code {code}"
    if name == "integrity":
        m = re.search(r"MASTER SUMMARY: (\d+) PASSED \| (\d+) FAILED", out)
        return bool(m) and m[2] == "0", f"{m[1]} passed, {m[2]} failed" if m else "no summary"
    if name == "topologies":
        m = re.search(r"Engine Defects Detected.*: (\d+)", out)
        return bool(m) and m[1] == "0", f"{m[1]} defects" if m else "no summary"
    if name == "extended":
        m = re.search(r"SUMMARY .*", out)
        if not m:
            return False, "no summary"
        bad = {case for state, case in re.findall(r"^\[(\w+)\s*\]\s+(\w+)", out, re.M) if state not in ("PASS", "LIMIT", "SKIP")}
        return bad == KNOWN, m[0].split("  ", 1)[1] + f"  (not passing: {', '.join(sorted(bad)) or 'none'}; known: {', '.join(sorted(KNOWN))})"
    last = [line.strip() for line in out.splitlines() if line.strip()]
    if name == "tv80":
        last = [line for line in last if "mismatches" in line]
    return bool(last), last[-1] if last else "no output"


def run(name):
    t0 = time.time()
    args = CHECKS[name][0]
    r = subprocess.run([sys.executable, os.path.join(HERE, args[0])] + args[1:], capture_output=True, text=True, cwd=os.path.dirname(HERE))
    ok, text = judge(name, r.returncode, r.stdout)
    return name, ok, text, r.stdout + r.stderr, time.time() - t0


def main():
    names = sys.argv[1:] or list(CHECKS)
    if any(n not in CHECKS for n in names):
        print(__doc__)
        for n, (_, what) in CHECKS.items():
            print(f"    {n:11} {what}")
        return 2
    failed = []
    with ThreadPoolExecutor(3) as pool:
        for job in as_completed([pool.submit(run, n) for n in names]):
            name, ok, text, out, seconds = job.result()
            print(f"{'PASS' if ok else 'FAIL'}  {name:11} {seconds:5.1f} s  {text}", flush=True)
            if not ok:
                failed.append(name)
                print("\n".join("      " + line for line in out.splitlines()[-25:]))
    print(f"{len(names) - len(failed)} of {len(names)} checks passed" + (f"; failed: {', '.join(failed)}" if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
