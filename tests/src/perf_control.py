"""Starts `perf record` and switches it on and off around a measured region. Used by the benchmark*.py runners.

perf needs a moment before it listens, longer on a busy machine. An "enable" sent too early used to get lost, and the report was then
an empty table. Now "enable" waits until perf confirms it, and a report without samples says so."""
import os
import select
import subprocess
import sys
import time

CTL, ACK = "/tmp/rx_perf_ctrl", "/tmp/rx_perf_ack"
WAIT = 10.0   # seconds perf may take to confirm


def start_perf(perf_data, events=""):
    """Start `perf record` on this process, switched off."""
    for path in (CTL, ACK):
        if not os.path.exists(path):
            os.mkfifo(path)
    cmd = ["perf", "record", "-D", "-1", "-m", "32", f"--control=fifo:{CTL},{ACK}", "-p", str(os.getpid()), "-o", perf_data]
    if events:
        cmd += ["-e", events]
    return subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def send_perf_ctrl(command, proc=None):
    """Send "enable" or "disable". With the process from start_perf(), wait until perf confirms it. True if it was delivered."""
    end = time.monotonic() + (WAIT if proc else 0)
    try:
        ack = os.open(ACK, os.O_RDWR | os.O_NONBLOCK) if proc else None
        try:
            while ack is not None and select.select([ack], [], [], 0)[0]:
                os.read(ack, 4096)   # confirmations of earlier commands
            while True:
                try:
                    fd = os.open(CTL, os.O_WRONLY | os.O_NONBLOCK)   # fails until perf has opened its end
                    break
                except OSError:
                    if time.monotonic() >= end or proc.poll() is not None:
                        raise
                    time.sleep(0.005)
            os.write(fd, (command + "\n").encode())
            os.close(fd)
            if ack is None or select.select([ack], [], [], max(0.0, end - time.monotonic()))[0]:
                return True
        finally:
            if ack is not None:
                os.close(ack)
    except OSError:
        pass
    if proc:
        print(f"[perf] '{command}' was not confirmed" + (", perf has stopped" if proc.poll() is not None else ""), file=sys.stderr)
    return False


def write_report(perf_data, perf_txt):
    """Write the `perf report` text. True if it has samples; otherwise the file and stderr say why the table is empty."""
    run = subprocess.run(["perf", "report", "--stdio", "-i", perf_data], capture_output=True, text=True)
    ok = any(line.strip() and not line.startswith("#") for line in run.stdout.splitlines())
    with open(perf_txt, "w", encoding="utf-8") as f:
        f.write(run.stdout)
        if not ok:
            f.write("# NO SAMPLES: perf recorded nothing, so this run has no counters. Run it again.\n")
    if not ok:
        print(f"[perf] no samples for {perf_txt}: {run.stderr.strip()[-300:] or 'perf recorded nothing'}", file=sys.stderr)
    return ok
