"""Reset inputs of the IWLS2005 circuits and the value that holds each one deasserted.

Random stimulus must not drive a reset like a data pin: a circuit then sits in reset for about half
of the vectors and does little, which distorts timing and hides state bugs. Every generator holds
reset deasserted during the measured vectors and asserts it (the opposite value) during warm-up.

Polarity comes from _TABLE below (kept in this file: the repository ignores *.json).
It was traced from the netlists (asynchronous resets followed through inverters to the flops' RN/SN
pins; synchronous resets by holding each value under two input seeds and checking which one lets the
flops agree), because port names mislead: aes_core `rst`, ac97_ctrl `rst_i` and vga_lcd `rst_i` are
active-low. Circuits not in the table fall back to the port-name rule below, with a warning.
"""
import os
import re
import sys

_TABLE = {   # "<suite>/<circuit>": {reset input: deasserted value}; {} = no reset input
    'faraday/DMA': {'HRSTn': 1},
    'itc99/b01': {'reset': 0},
    'itc99/b02': {'reset': 0},
    'itc99/b03': {'reset': 0},
    'itc99/b04': {'RESET': 0},
    'itc99/b05': {'RESET': 0},
    'itc99/b06': {'reset': 0},
    'itc99/b07': {'reset': 0},
    'itc99/b08': {'RESET': 0},
    'itc99/b09': {'reset': 0},
    'itc99/b10': {'reset': 0},
    'itc99/b11': {'reset': 0},
    'itc99/b12': {'reset': 0},
    'itc99/b13': {'reset': 0},
    'itc99/b14': {'reset': 0},
    'itc99/b15': {'RESET': 0},
    'itc99/b17': {'reset': 0},
    'itc99/b18': {'reset': 0},
    'itc99/b19': {'reset': 0},
    'itc99/b20': {'reset': 0},
    'itc99/b21': {'reset': 0},
    'itc99/b22': {'reset': 0},
    'opencores/ac97_ctrl': {'rst_i': 1},
    'opencores/aes_core': {'rst': 1},
    'opencores/des_area': {},
    'opencores/des_perf': {},
    'opencores/i2c': {'arst_i': 1, 'wb_rst_i': 0},
    'opencores/mem_ctrl': {'rst_i': 0},
    'opencores/pci_conf_cyc_addr_dec': {},
    'opencores/pci_spoci_ctrl': {'reset_i': 0},
    'opencores/sasc': {'rst': 1},
    'opencores/simple_spi': {'rst_i': 1},
    'opencores/spi': {'wb_rst_i': 0},
    'opencores/ss_pcm': {'rst': 1},
    'opencores/steppermotordrive': {},
    'opencores/systemcaes': {'reset': 1},
    'opencores/systemcdes': {'reset': 1},
    'opencores/tv80': {'reset_n': 1},
    'opencores/usb_funct': {'rst_i': 1},
    'opencores/usb_phy': {'rst': 1},
    'opencores/vga_lcd': {'rst_i': 1, 'wb_rst_i': 0},
    'opencores/wb_conmax': {'rst_i': 0},
    'opencores/wb_dma': {'rst_i': 0},
}
_ANSI = re.compile(r"\x1b\[[0-9;]*m")


def _base(name) -> str:
    if isinstance(name, bytes):
        name = name.decode("utf-8", errors="ignore")
    return _ANSI.sub("", str(name)).strip().lstrip("\\").split("[")[0].strip()


def circuit_key(v_file: str) -> str:
    path = os.path.abspath(v_file)
    return f"{os.path.basename(os.path.dirname(path))}/{os.path.splitext(os.path.basename(path))[0]}"


def _by_name(bases):
    """Port-name rule (the old find_reset_port): first exact reset name, else first name containing reset/rst."""
    exact = ("reset", "rst", "reset_n", "rst_n", "rn", "rstb", "clear", "clr")
    for pick in (lambda b: b.lower() in exact, lambda b: "reset" in b.lower() or "rst" in b.lower()):
        for i, b in enumerate(bases):
            if pick(b):
                low = b.lower()
                return {i: 1 if (low.endswith("_n") or low.endswith("b") or low == "rn") else 0}
    return {}


def reset_holds(v_file: str, names, key: str = None) -> dict:
    """{index into names: deasserted value} for every reset input of the circuit.

    names: the input names in stimulus order (flat Verilog inputs, or Darion input nodes; an "IN_"
    prefix is ignored). key: "<suite>/<circuit>" when v_file is a copy outside tests/IWLS2005."""
    key = key or circuit_key(v_file)
    bases = [b[3:] if b.startswith("IN_") else b for b in map(_base, names)]
    if key in _TABLE:
        tab = _TABLE[key]
        holds = {i: tab[b] for i, b in enumerate(bases) if b in tab}
        missing = set(tab) - {bases[i] for i in holds}
        if missing:
            raise ValueError(f"{key}: reset input(s) {sorted(missing)} from reset_hold._TABLE are not inputs of the circuit")
        return holds
    holds = _by_name(bases)
    if holds:
        print(f"[reset_hold] {key} not in reset_hold._TABLE; guessed {bases[next(iter(holds))]} "
              f"held at {next(iter(holds.values()))} from its name", file=sys.stderr)
    return holds


def hold(vec, holds):
    """Set every reset input of vec to its deasserted value (in place) and return vec."""
    for i, v in holds.items():
        vec[i] = v
    return vec


def assert_reset(vec, holds):
    """Set every reset input of vec to its asserted value (in place) and return vec."""
    for i, v in holds.items():
        vec[i] = 1 - v
    return vec
