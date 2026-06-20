"""Tests for the channel-plan logic and the macOS scan parser.

The parser is exercised against a captured real ``system_profiler`` sample so it
is verified without needing Wi-Fi hardware in CI. Run with: pytest -q
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from wifiperf import channel  # noqa: E402
from wifiperf.channel import AccessPoint  # noqa: E402
from wifiperf.scan import _parse_macos  # noqa: E402

SAMPLE = """
      Interfaces:
        en0:
          Current Network Information:
            HomeNet:
              PHY Mode: 802.11ax
              Channel: 48 (5GHz, 80MHz)
              Signal / Noise: -49 dBm / -75 dBm
          Other Local Wi-Fi Networks:
            NetA:
              PHY Mode: 802.11ax
              Channel: 6 (2GHz, 20MHz)
              Signal / Noise: -42 dBm / -72 dBm
            NetB:
              PHY Mode: 802.11ac
              Channel: 1 (2GHz, 20MHz)
              Signal / Noise: -78 dBm / -90 dBm
            NetC:
              PHY Mode: 802.11ax
              Channel: 149 (5GHz, 80MHz)
              Signal / Noise: -60 dBm / -90 dBm
"""


def test_channel_centres():
    assert channel.channel_centre_mhz(1, 2.4) == 2412.0
    assert channel.channel_centre_mhz(6, 2.4) == 2437.0
    assert channel.channel_centre_mhz(11, 2.4) == 2462.0


def test_overlap_adjacent_channels():
    # ch1 (2402-2422) and ch3 (2412-2432) overlap; ch1 and ch6 (2427-2447) do not.
    b1 = channel.channel_band(1, 2.4, 20)
    b3 = channel.channel_band(3, 2.4, 20)
    b6 = channel.channel_band(6, 2.4, 20)
    assert channel.overlap_fraction(b1, b3) > 0
    assert channel.overlap_fraction(b1, b6) == 0


def test_recommend_avoids_busy_channel():
    aps = [
        AccessPoint("NetA", 6, 2.4, 20, -42),   # strong AP on ch6
        AccessPoint("NetB", 1, 2.4, 20, -78),   # weak on ch1
    ]
    best, scores = channel.recommend_channel(aps)
    assert best in (1, 11)            # not the congested ch6
    assert scores[6] > scores[best]   # ch6 is the worst


def test_macos_parser():
    current, neighbours = _parse_macos(SAMPLE)
    assert current is not None
    assert current.channel == 48 and current.band_ghz == 5.0
    assert current.phy_mode == "802.11ax"
    assert len(neighbours) == 3
    ch24 = [a for a in neighbours if a.is_24]
    assert {a.channel for a in ch24} == {6, 1}
    neta = next(a for a in neighbours if a.channel == 6)
    assert neta.rssi_dbm == -42.0 and neta.width_mhz == 20.0
