"""2.4 / 5 GHz Wi-Fi channel plan, spectral overlap and congestion scoring.

The 2.4 GHz band is the interesting one for congestion: channels are spaced
5 MHz but a 20 MHz channel is four channels wide, so neighbouring channels
overlap heavily and only 1 / 6 / 11 are mutually non-overlapping. This module
scores how congested each candidate channel is, given the access points seen in
a scan, and recommends the least-congested non-overlapping channel.

Channel centre frequencies follow IEEE 802.11:
  2.4 GHz: centre = 2407 + 5 * n MHz (n = 1..13), channel 14 = 2484 MHz.
  5 GHz:   centre = 5000 + 5 * n MHz.
"""
from __future__ import annotations

from dataclasses import dataclass

WIFI_24_CHANNELS = {n: 2407.0 + 5.0 * n for n in range(1, 14)}
WIFI_24_CHANNELS[14] = 2484.0
NON_OVERLAPPING_24 = (1, 6, 11)


def channel_centre_mhz(channel: int, band_ghz: float) -> float:
    if band_ghz < 3:
        return WIFI_24_CHANNELS.get(channel, 2407.0 + 5.0 * channel)
    return 5000.0 + 5.0 * channel


def channel_band(channel: int, band_ghz: float, width_mhz: float) -> tuple[float, float]:
    c = channel_centre_mhz(channel, band_ghz)
    half = width_mhz / 2.0
    return c - half, c + half


def overlap_fraction(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Fraction of band ``a`` covered by band ``b`` (0..1)."""
    width = a[1] - a[0]
    if width <= 0:
        return 0.0
    lo = max(a[0], b[0])
    hi = min(a[1], b[1])
    return max(0.0, hi - lo) / width


def _rssi_to_mw(rssi_dbm: float) -> float:
    return 10.0 ** (rssi_dbm / 10.0)


@dataclass
class AccessPoint:
    ssid: str
    channel: int
    band_ghz: float           # 2.4 or 5
    width_mhz: float          # 20 / 40 / 80 / 160
    rssi_dbm: float
    noise_dbm: float | None = None
    phy_mode: str = ""

    @property
    def is_24(self) -> bool:
        return self.band_ghz < 3


def congestion_score(candidate_channel: int, aps: list[AccessPoint],
                     candidate_width_mhz: float = 20.0) -> float:
    """Interference score for a candidate 2.4 GHz channel.

    Each overlapping AP contributes its received power (linear mW) weighted by
    how much of the candidate channel it covers. Higher = more congested. The
    score is reported in dBm-equivalent (10*log10 of the summed mW) so it is
    comparable to RSSI levels.
    """
    import math

    cand = channel_band(candidate_channel, 2.4, candidate_width_mhz)
    total_mw = 0.0
    for ap in aps:
        if not ap.is_24:
            continue
        frac = overlap_fraction(cand, channel_band(ap.channel, 2.4, ap.width_mhz))
        if frac > 0:
            total_mw += _rssi_to_mw(ap.rssi_dbm) * frac
    if total_mw <= 0:
        return -float("inf")
    return 10.0 * math.log10(total_mw)


def recommend_channel(aps: list[AccessPoint]) -> tuple[int, dict[int, float]]:
    """Recommend the least-congested channel among 1 / 6 / 11.

    Returns (best_channel, {channel: score}).
    """
    scores = {ch: congestion_score(ch, aps) for ch in NON_OVERLAPPING_24}
    best = min(scores, key=lambda c: scores[c])
    return best, scores
