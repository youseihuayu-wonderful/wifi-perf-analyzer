#!/usr/bin/env python3
"""Measure latency / jitter / loss to the gateway and a public host."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from wifiperf import latency  # noqa: E402


def main() -> None:
    targets = []
    gw = latency.gateway()
    if gw:
        targets.append((gw, "gateway (LAN/Wi-Fi link)"))
    targets.append(("1.1.1.1", "internet"))

    for host, label in targets:
        r = latency.measure(host, count=20)
        print(f"{label:28s} {host:15s}  avg {r.rtt_avg_ms:6.1f} ms  "
              f"jitter {r.rtt_jitter_ms:5.1f} ms  loss {r.loss_pct:.0f}%")


if __name__ == "__main__":
    main()
