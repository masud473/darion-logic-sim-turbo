"""Small helpers shared by the scripts in tests/src/: finding netlists, telling the suites apart, the Icarus timer."""
import os
import random
import re
import shutil
import subprocess

SRC_DIR      = os.path.dirname(os.path.abspath(__file__))
TESTS_DIR    = os.path.dirname(SRC_DIR)
PROJECT_ROOT = os.path.dirname(TESTS_DIR)

VPI_DIR       = os.path.join(PROJECT_ROOT, 'harness_build')
VPI_TIMER_C   = os.path.join(VPI_DIR, 'vpi_timer.c')
VPI_TIMER_VPI = os.path.join(VPI_DIR, 'vpi_timer.vpi')

_GSCLIB_CELL = r'\b(AND2X1|INVX1|BUFX1|DFFSRX1|DFFX1|NOR2X1|NAND2X1|AOI21X1|OAI21X1|MX2X1|XOR2X1|TLATX1)\b'

# The network of tests/src/DFF_gate.json, which Darion uses for ISCAS89.
_GATE_DFF = """module {name} (CK, Q, D);
   input CK, D; output Q; wire nck, nd, m1, m2, m3, m4, s1, s2, qn;
   not (nck, CK); not (nd, D);
   nand (m1, D, nck); nand (m2, nd, nck); nand (m3, m1, m4); nand (m4, m2, m3);
   nand (s1, m3, CK); nand (s2, m4, CK); nand (Q, s1, qn); nand (qn, s2, Q);
endmodule"""


def gate_flops_on() -> bool:
    """DARION_GLS_FLOPS=1 (--gls-flops): Icarus and Verilator get the same gate-level flops as Darion."""
    return bool(os.environ.get("DARION_GLS_FLOPS"))


def with_gate_flops(netlist: str) -> str:
    """With gate_flops_on(), an ISCAS89 netlist with its behavioural dff written as gates. Otherwise unchanged."""
    if not gate_flops_on():
        return netlist
    netlist, replaced = re.subn(r'\bmodule\s+(dff)\b.*?\bendmodule\b', lambda m: _GATE_DFF.format(name=m[1]),
                                netlist, flags=re.DOTALL | re.IGNORECASE)
    if not replaced:   # the netlist uses the cell without defining it
        for name in sorted(set(re.findall(r'^\s*(dff)\s', netlist, re.MULTILINE | re.IGNORECASE))):
            netlist += "\n" + _GATE_DFF.format(name=name) + "\n"
    return netlist


RESET_CYCLES = 50   # clocked suites: cycles with reset active before anything else, in every simulator


def warmup_vectors(inputs: int, count: int) -> list:
    """The untimed vectors every simulator gets before the timed ones, so that all start from the same state."""
    rng = random.Random(1337)
    return [[rng.randint(0, 1) for _ in range(inputs)] for _ in range(count)]


def resolve_path(target: str) -> str:
    """The path as given, or the same path below tests/ or the repository root."""
    if not os.path.exists(target):
        for base in (TESTS_DIR, PROJECT_ROOT):
            if os.path.exists(os.path.join(base, target)):
                return os.path.join(base, target)
    return target


def get_v_files(targets) -> list:
    """Netlists named by files or folders, smallest first. Generated testbenches and the cell library are left out."""
    found = set()
    for target in [targets] if isinstance(targets, str) else targets:
        target = resolve_path(target)
        if os.path.isfile(target):
            if target.endswith(('.v', '.json')):
                found.add(target)
            continue
        for root, _, files in os.walk(target):
            for f in files:
                if f.endswith('.v') and not f.endswith(('_tb.v', '_helper.v')) and not f.startswith('GSCLib'):
                    found.add(os.path.join(root, f))
    return sorted(found, key=lambda p: (os.path.getsize(p), p))


def classify_circuit(path: str) -> str:
    """'iwls', 'iscas89' or 'combinational': from the folder name, else from the cells used."""
    p_lower = path.lower()
    if any(s in p_lower for s in ("iwls", "gsclib", "/itc99", "/opencores", "/faraday")):
        return "iwls"
    if "iscas89" in p_lower or re.search(r'/s\d+\.v$', path):
        return "iscas89"
    if os.path.isfile(path):
        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read(8192)
        if re.search(_GSCLIB_CELL, content):
            return "iwls"
        if re.search(r'\b(dff|DFF)\b', content):
            return "iscas89"
    return "combinational"


def build_vpi_timer() -> bool:
    """Compile vpi_timer.c -> vpi_timer.vpi using iverilog-vpi if not already built."""
    if os.path.exists(VPI_TIMER_VPI):
        return True
    if not os.path.exists(VPI_TIMER_C) or not shutil.which("iverilog-vpi"):
        return False
    res = subprocess.run(["iverilog-vpi", "vpi_timer.c"], cwd=VPI_DIR, capture_output=True, text=True)
    return res.returncode == 0 and os.path.exists(VPI_TIMER_VPI)
