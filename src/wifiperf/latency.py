"""Latency / packet-loss measurement via the system ``ping``.

Runs a real ping to a target (default the LAN gateway or a public host) and
parses round-trip statistics: min/avg/max/stddev (jitter) and packet loss.
"""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass

_LOSS_RE = re.compile(r"([\d.]+)%\s*packet loss")
# macOS/BSD: round-trip min/avg/max/stddev = 1.2/3.4/5.6/0.7 ms
# Linux:     rtt min/avg/max/mdev = 1.2/3.4/5.6/0.7 ms
_RTT_RE = re.compile(r"=\s*([\d.]+)/([\d.]+)/([\d.]+)/([\d.]+)\s*ms")


@dataclass
class LatencyResult:
    target: str
    count: int
    loss_pct: float
    rtt_min_ms: float
    rtt_avg_ms: float
    rtt_max_ms: float
    rtt_jitter_ms: float  # stddev / mdev


def measure(target: str = "1.1.1.1", count: int = 20,
            interval_s: float = 0.2) -> LatencyResult:
    cmd = ["ping", "-c", str(count), "-i", str(interval_s), target]
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=60).stdout

    loss_m = _LOSS_RE.search(out)
    rtt_m = _RTT_RE.search(out)
    loss = float(loss_m.group(1)) if loss_m else 100.0
    if rtt_m:
        mn, avg, mx, jit = (float(rtt_m.group(i)) for i in range(1, 5))
    else:
        mn = avg = mx = jit = float("nan")
    return LatencyResult(target, count, loss, mn, avg, mx, jit)


def gateway() -> str | None:
    """Best-effort default-gateway lookup (for LAN latency tests)."""
    import platform
    try:
        if platform.system() == "Darwin":
            out = subprocess.run(["route", "-n", "get", "default"],
                                 capture_output=True, text=True, timeout=10).stdout
            m = re.search(r"gateway:\s*([\d.]+)", out)
            return m.group(1) if m else None
        out = subprocess.run(["ip", "route", "show", "default"],
                             capture_output=True, text=True, timeout=10).stdout
        m = re.search(r"default via\s*([\d.]+)", out)
        return m.group(1) if m else None
    except Exception:
        return None
