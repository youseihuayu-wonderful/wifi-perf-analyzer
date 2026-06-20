"""TCP/UDP throughput measurement via ``iperf3`` (optional dependency).

iperf3 needs a reachable server (``iperf3 -s`` on another host, or a public
server). This module shells out to the real ``iperf3`` client and parses its
JSON output; if iperf3 is not installed it raises a clear error rather than
fabricating a number.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass


@dataclass
class ThroughputResult:
    server: str
    protocol: str
    duration_s: float
    sent_mbps: float
    received_mbps: float
    retransmits: int | None


def available() -> bool:
    return shutil.which("iperf3") is not None


def measure(server: str, duration_s: int = 10, udp: bool = False,
            reverse: bool = False) -> ThroughputResult:
    if not available():
        raise RuntimeError(
            "iperf3 not found. Install it (macOS: `brew install iperf3`, "
            "Linux: `apt install iperf3`) and run a server with `iperf3 -s`."
        )
    cmd = ["iperf3", "-c", server, "-t", str(duration_s), "-J"]
    if udp:
        cmd.append("-u")
    if reverse:
        cmd.append("-R")
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=duration_s + 30).stdout
    data = json.loads(out)
    end = data["end"]
    proto = "UDP" if udp else "TCP"
    if udp:
        s = end["sum"]
        sent = recv = s["bits_per_second"] / 1e6
        retr = None
    else:
        sent = end["sum_sent"]["bits_per_second"] / 1e6
        recv = end["sum_received"]["bits_per_second"] / 1e6
        retr = end["sum_sent"].get("retransmits")
    return ThroughputResult(server, proto, float(duration_s), sent, recv, retr)
