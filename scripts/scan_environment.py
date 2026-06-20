#!/usr/bin/env python3
"""Run a live Wi-Fi scan and print the environment + channel recommendation."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from wifiperf import channel, scan  # noqa: E402


def main() -> None:
    current, neighbours = scan.scan()
    if current:
        print(f"Connected: ch{current.channel} ({current.band_ghz:.0f} GHz, "
              f"{current.width_mhz:.0f} MHz) {current.phy_mode} "
              f"RSSI {current.rssi_dbm:.0f} dBm")
    print(f"Visible APs: {len(neighbours)} "
          f"(2.4 GHz: {sum(a.is_24 for a in neighbours)}, "
          f"5 GHz: {sum(not a.is_24 for a in neighbours)})\n")

    best, scores = channel.recommend_channel(neighbours)
    print("2.4 GHz channel congestion (dBm-equivalent, lower is better):")
    for ch in sorted(scores):
        mark = "  <- recommended" if ch == best else ""
        print(f"  ch {ch:>2}: {scores[ch]:6.1f} dBm{mark}")


if __name__ == "__main__":
    main()
