"""Render a measurement session into figures and a self-contained HTML report."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .channel import NON_OVERLAPPING_24, WIFI_24_CHANNELS  # noqa: E402


def plot_channel_occupancy(session: dict, path: str | Path) -> Path:
    """2.4 GHz: each neighbouring AP as (channel, RSSI); congestion overlay."""
    aps = [a for a in session["neighbours"]
           if a["band_ghz"] < 3 and a.get("rssi_dbm") is not None]
    fig, ax = plt.subplots(figsize=(10, 5.5))

    if aps:
        chans = [a["channel"] for a in aps]
        rssis = [a["rssi_dbm"] for a in aps]
        widths = [a["width_mhz"] for a in aps]
        sc = ax.scatter(chans, rssis, s=[w * 4 for w in widths], alpha=0.6,
                        c=rssis, cmap="RdYlGn_r", edgecolors="k", linewidths=0.5)
        for a in aps:
            ax.annotate(a["ssid"], (a["channel"], a["rssi_dbm"]),
                        fontsize=7, xytext=(3, 3), textcoords="offset points")
        fig.colorbar(sc, ax=ax, label="RSSI (dBm)")

    for ch in NON_OVERLAPPING_24:
        ax.axvline(ch, color="#1f77b4", ls="--", alpha=0.5)
    ax.text(0.99, 0.02, "dashed = non-overlapping ch 1/6/11",
            transform=ax.transAxes, ha="right", fontsize=8, color="#1f77b4")

    ax.set_xlim(0, 14)
    ax.set_xticks(range(1, 14))
    ax.set_xlabel("2.4 GHz Wi-Fi channel")
    ax.set_ylabel("RSSI (dBm)  — higher is stronger")
    ax.set_title("Neighbouring 2.4 GHz access points (marker size = channel width)")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    out = Path(path)
    fig.savefig(out, dpi=130)
    plt.close(fig)
    return out


def plot_congestion(session: dict, path: str | Path) -> Path:
    rec = session["channel_recommendation_24"]
    scores = rec["congestion_dbm"]
    best = rec["best_channel"]
    chans = list(scores.keys())
    vals = [scores[c] for c in chans]
    colors = ["#2ca02c" if int(c) == best else "#d62728" for c in chans]

    fig, ax = plt.subplots(figsize=(7, 5))
    bars = ax.bar([f"ch {c}" for c in chans], vals, color=colors, alpha=0.8)
    ax.bar_label(bars, fmt="%.1f")
    ax.set_ylabel("Congestion (dBm-equivalent, higher = worse)")
    ax.set_title(f"2.4 GHz channel congestion — recommended: ch {best} (green)")
    ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    out = Path(path)
    fig.savefig(out, dpi=130)
    plt.close(fig)
    return out


def plot_band_split(session: dict, path: str | Path) -> Path:
    bc = session["band_counts"]
    fig, ax = plt.subplots(figsize=(5.5, 5))
    ax.pie([bc["2.4GHz"], bc["5GHz"]], labels=["2.4 GHz", "5 GHz"],
           autopct=lambda p: f"{p:.0f}%\n({int(round(p/100*sum(bc.values())))})",
           colors=["#ff7f0e", "#1f77b4"], startangle=90)
    ax.set_title(f"Visible APs by band (total {sum(bc.values())})")
    fig.tight_layout()
    out = Path(path)
    fig.savefig(out, dpi=130)
    plt.close(fig)
    return out


def build_html(session: dict, figures: list[Path], path: str | Path) -> Path:
    cur = session["current_link"]
    lat = session["latency"]
    if cur:
        rssi = cur.get("rssi_dbm")
        rssi_str = f"RSSI {rssi:.0f} dBm" if rssi is not None else "RSSI n/a"
        cur_html = (f"ch {cur['channel']} ({cur['band_ghz']:.0f} GHz, "
                    f"{cur['width_mhz']:.0f} MHz), {cur['phy_mode']}, {rssi_str}")
    else:
        cur_html = "n/a"
    imgs = "\n".join(
        f'<figure><img src="{p.name}" style="max-width:100%"></figure>' for p in figures
    )
    html = f"""<!doctype html><html><head><meta charset="utf-8">
<title>Wi-Fi Performance Report</title>
<style>
 body{{font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif;margin:2rem;color:#222}}
 h1{{margin-bottom:.2rem}} .meta{{color:#666}}
 table{{border-collapse:collapse;margin:1rem 0}} td,th{{border:1px solid #ccc;padding:.4rem .8rem}}
 figure{{margin:1.5rem 0}}
</style></head><body>
<h1>Wi-Fi Performance &amp; Environment Report</h1>
<p class="meta">Generated from a live scan (802.11ac/ax). SSIDs anonymised.</p>
<h2>Summary</h2>
<table>
<tr><th>Current link</th><td>{cur_html}</td></tr>
<tr><th>Visible APs</th><td>{session['neighbour_count']}
    (2.4 GHz: {session['band_counts']['2.4GHz']}, 5 GHz: {session['band_counts']['5GHz']})</td></tr>
<tr><th>Recommended 2.4 GHz channel</th><td>ch {session['channel_recommendation_24']['best_channel']}</td></tr>
<tr><th>Latency to {lat['target']}</th>
    <td>avg {lat['rtt_avg_ms']:.1f} ms, jitter {lat['rtt_jitter_ms']:.1f} ms,
        loss {lat['loss_pct']:.0f}%</td></tr>
</table>
<h2>Figures</h2>
{imgs}
</body></html>"""
    out = Path(path)
    out.write_text(html)
    return out
