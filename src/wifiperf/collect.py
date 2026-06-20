"""Orchestrate a measurement session and persist it as JSON.

A session bundles: the current link, the neighbouring APs, the 2.4 GHz channel
recommendation, and a latency sample. SSIDs can be anonymised (stable hash) so
a captured session can be shared publicly without leaking network names.
"""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from . import channel, latency, scan


def run_session(anonymize: bool = True, ping_target: str | None = None) -> dict:
    current, neighbours = scan.scan()

    target = ping_target or latency.gateway() or "1.1.1.1"
    lat = latency.measure(target, count=20)

    best, scores = channel.recommend_channel(neighbours)

    # Anonymise by stable per-session index so figures stay readable and no
    # network name is ever leaked. Use --raw / anonymize=False to keep SSIDs.
    label_for = {}
    if anonymize:
        for i, ap in enumerate(neighbours, 1):
            label_for[id(ap)] = f"AP-{i:02d}"

    def ap_dict(ap, current=False):
        d = asdict(ap)
        if anonymize:
            d["ssid"] = "this device" if current else label_for[id(ap)]
        # macOS sometimes reports the *current* link signal as 0 dBm (unavailable)
        if d.get("rssi_dbm") == 0:
            d["rssi_dbm"] = None
        return d

    return {
        "current_link": ap_dict(current, current=True) if current else None,
        "neighbours": [ap_dict(a) for a in neighbours],
        "neighbour_count": len(neighbours),
        "band_counts": {
            "2.4GHz": sum(1 for a in neighbours if a.is_24),
            "5GHz": sum(1 for a in neighbours if not a.is_24),
        },
        "channel_recommendation_24": {
            "best_channel": best,
            "congestion_dbm": {str(k): round(v, 2) for k, v in scores.items()},
        },
        "latency": asdict(lat),
    }


def save_session(session: dict, path: str | Path) -> Path:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(session, indent=2))
    return out
