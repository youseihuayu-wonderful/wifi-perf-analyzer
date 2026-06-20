#!/usr/bin/env python3
"""Run a full measurement session and render figures + an HTML report.

Usage:
    python scripts/generate_report.py            # anonymised SSIDs (default)
    python scripts/generate_report.py --raw      # keep real SSIDs (local only)
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from wifiperf import collect, report  # noqa: E402

RESULTS = ROOT / "results"
DATA = ROOT / "data"


def main() -> None:
    anonymize = "--raw" not in sys.argv
    print("running scan + latency session ...")
    session = collect.run_session(anonymize=anonymize)
    collect.save_session(session, DATA / "session.json")

    RESULTS.mkdir(exist_ok=True)
    figs = [
        report.plot_channel_occupancy(session, RESULTS / "channel_occupancy.png"),
        report.plot_congestion(session, RESULTS / "channel_congestion.png"),
        report.plot_band_split(session, RESULTS / "band_split.png"),
    ]
    html = report.build_html(session, figs, RESULTS / "report.html")
    print(f"wrote {html}")
    for f in figs:
        print(f"wrote {f}")
    rec = session["channel_recommendation_24"]
    print(f"\nrecommended 2.4 GHz channel: ch {rec['best_channel']}  "
          f"({rec['congestion_dbm']})")


if __name__ == "__main__":
    main()
