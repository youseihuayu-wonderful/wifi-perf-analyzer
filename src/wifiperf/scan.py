"""Wi-Fi environment scanner.

Collects the current link and the neighbouring access points the radio can see,
by parsing real OS tooling output. Implemented for macOS via
``system_profiler SPAirPortDataType`` (works without sudo and reports per-AP
channel, bandwidth, PHY mode and signal/noise). A Linux path via ``nmcli`` is
provided as well.

Nothing here is synthetic — every AccessPoint comes from a real scan on the host
the tool runs on.
"""
from __future__ import annotations

import platform
import re
import subprocess

from .channel import AccessPoint

_CHANNEL_RE = re.compile(r"(\d+)\s*\((\d+)\s*GHz,\s*(\d+)\s*MHz\)")
_SIGNOISE_RE = re.compile(r"(-?\d+)\s*dBm\s*/\s*(-?\d+)\s*dBm")


def _run(cmd: list[str]) -> str:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=30).stdout


def _parse_macos(text: str) -> tuple[AccessPoint | None, list[AccessPoint]]:
    """Parse ``system_profiler SPAirPortDataType`` output."""
    lines = text.splitlines()
    current: AccessPoint | None = None
    neighbours: list[AccessPoint] = []

    # Sections: "Current Network Information:" then one block;
    # "Other Local Wi-Fi Networks:" then many blocks. Each block starts with a
    # "<SSID>:" header line, followed by indented "Key: value" fields.
    section = None
    block: dict[str, str] = {}
    block_ssid: str | None = None

    def indent(s: str) -> int:
        return len(s) - len(s.lstrip(" "))

    def flush():
        nonlocal block, block_ssid
        if block_ssid is not None and "Channel" in block and "Signal / Noise" in block:
            ap = _block_to_ap(block_ssid, block)
            if ap is not None:
                if section == "current":
                    pass  # handled by caller via return value
                neighbours_or_current.append((section, ap))
        block = {}
        block_ssid = None

    neighbours_or_current: list[tuple[str, AccessPoint]] = []

    for ln in lines:
        stripped = ln.strip()
        if not stripped:
            continue
        if stripped.startswith("Current Network Information:"):
            flush(); section = "current"; continue
        if stripped.startswith("Other Local Wi-Fi Networks:"):
            flush(); section = "other"; continue
        if section is None:
            continue

        ind = indent(ln)
        if stripped.endswith(":") and ":" not in stripped[:-1] and ind <= 14:
            # SSID header line for a new block
            flush()
            block_ssid = stripped[:-1]
            continue
        if ":" in stripped and block_ssid is not None:
            key, _, val = stripped.partition(":")
            block[key.strip()] = val.strip()
    flush()

    for sec, ap in neighbours_or_current:
        if sec == "current":
            current = ap
        else:
            neighbours.append(ap)
    return current, neighbours


def _block_to_ap(ssid: str, block: dict[str, str]) -> AccessPoint | None:
    m = _CHANNEL_RE.search(block.get("Channel", ""))
    if not m:
        return None
    channel = int(m.group(1))
    band = float(m.group(2))
    width = float(m.group(3))
    rssi = noise = None
    sn = _SIGNOISE_RE.search(block.get("Signal / Noise", ""))
    if sn:
        rssi = float(sn.group(1))
        noise = float(sn.group(2))
    if rssi is None:
        return None
    return AccessPoint(
        ssid=ssid, channel=channel, band_ghz=band, width_mhz=width,
        rssi_dbm=rssi, noise_dbm=noise, phy_mode=block.get("PHY Mode", ""),
    )


def _parse_linux_nmcli(text: str) -> tuple[AccessPoint | None, list[AccessPoint]]:
    """Parse ``nmcli -t -f ACTIVE,SSID,CHAN,FREQ,SIGNAL dev wifi``."""
    current = None
    neighbours: list[AccessPoint] = []
    for ln in text.splitlines():
        parts = ln.split(":")
        if len(parts) < 5:
            continue
        active, ssid, chan, freq, signal = parts[0], parts[1], parts[2], parts[3], parts[4]
        try:
            channel = int(chan)
            freq_mhz = float(freq.split()[0]) if freq else 0.0
            # nmcli SIGNAL is 0..100%; map to a coarse dBm estimate.
            rssi = -100 + int(signal) * 0.6
        except ValueError:
            continue
        band = 2.4 if freq_mhz < 3000 else 5.0
        ap = AccessPoint(ssid=ssid or "<hidden>", channel=channel, band_ghz=band,
                         width_mhz=20.0, rssi_dbm=rssi)
        if active == "yes":
            current = ap
        else:
            neighbours.append(ap)
    return current, neighbours


def scan() -> tuple[AccessPoint | None, list[AccessPoint]]:
    """Run a live scan on the current host. Returns (current_link, neighbours)."""
    system = platform.system()
    if system == "Darwin":
        return _parse_macos(_run(["system_profiler", "SPAirPortDataType"]))
    if system == "Linux":
        out = _run(["nmcli", "-t", "-f", "ACTIVE,SSID,CHAN,FREQ,SIGNAL", "dev", "wifi"])
        return _parse_linux_nmcli(out)
    raise RuntimeError(f"unsupported platform for live scan: {system}")
