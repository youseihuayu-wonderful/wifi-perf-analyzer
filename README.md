# Wi-Fi Performance & Environment Analyzer (802.11ac/ax)

A measurement toolkit that profiles the **real Wi-Fi environment** around a host
and turns it into actionable output: it scans the neighbouring access points,
scores 2.4 GHz channel congestion, **recommends the least-congested channel**,
measures latency/jitter/loss, and renders an HTML report with figures.

Unlike a simulator, every number here comes from a **live scan on the machine it
runs on** — parsed from real OS tooling (`system_profiler` on macOS, `nmcli` on
Linux), real `ping`, and optional `iperf3` throughput.

> Built as a wireless-systems portfolio project, extending hands-on Wi-Fi
> (802.11ac/ax) / CPE test experience into an automated, data-driven analysis
> tool — the kind of "scan → measure → report" pipeline used to optimise device
> Wi-Fi performance.

## Features

- **Environment scan** — current link (channel/band/width/PHY/RSSI) and every
  visible AP, by band.
- **2.4 GHz congestion scoring & channel recommendation** — each AP contributes
  its received power weighted by spectral overlap with the candidate channel;
  recommends the best of ch 1 / 6 / 11.
- **Latency / jitter / loss** — real `ping` to the gateway and a public host.
- **Throughput** *(optional)* — TCP/UDP via `iperf3` if installed.
- **HTML report** — summary table + figures, with SSIDs anonymised by default so
  a report can be shared publicly.

## Example output (generated from a live scan)

The figures below were produced by `scripts/generate_report.py` on a real
802.11ax laptop. SSIDs are anonymised (`AP-01`, `AP-02`, …); channels and signal
levels are the real measured values.

### Neighbouring 2.4 GHz APs
![occupancy](results/channel_occupancy.png)

### Channel congestion & recommendation
![congestion](results/channel_congestion.png)

A strong neighbour on ch 6 makes it the worst choice; the tool recommends the
least-congested non-overlapping channel.

### APs by band
![band](results/band_split.png)

A full rendered report (table + figures) is at `results/report.html`, and the
raw captured session at [`data/session.json`](data/session.json).

## Quick start

```bash
pip install -r requirements.txt

# print the environment + channel recommendation
python scripts/scan_environment.py

# latency / jitter / loss to gateway and internet
python scripts/measure_latency.py

# full session -> figures + results/report.html  (SSIDs anonymised)
python scripts/generate_report.py
python scripts/generate_report.py --raw      # keep real SSIDs (local use)
```

Optional throughput (needs an iperf3 server reachable on your LAN):

```bash
brew install iperf3            # macOS  (Linux: apt install iperf3)
iperf3 -s                      # on another host
python -c "import sys; sys.path.insert(0,'src'); \
           from wifiperf import throughput as t; print(t.measure('SERVER_IP'))"
```

## Project layout

```
src/wifiperf/
  channel.py     2.4/5 GHz channel plan, spectral overlap, congestion scoring
  scan.py        live scan parser (macOS system_profiler / Linux nmcli)
  latency.py     ping-based RTT / jitter / loss
  throughput.py  iperf3 client wrapper (optional)
  collect.py     orchestrate a session, anonymise, persist JSON
  report.py      matplotlib figures + HTML report
scripts/         scan_environment / measure_latency / generate_report
tests/           pytest: channel logic + scan parser (against a captured sample)
```

## Tests

```bash
pytest -q     # channel centres, overlap geometry, recommendation logic,
              # and the macOS scan parser (run against a captured sample,
              # so CI needs no Wi-Fi hardware)
```

## Platform notes & limitations

- **macOS**: uses `system_profiler SPAirPortDataType` (no sudo needed). The
  *current* link RSSI is occasionally reported as `0 dBm` by macOS and is shown
  as `n/a`; neighbour RSSI values are always real.
- **Linux**: uses `nmcli`; signal is reported as a 0–100 % quality and mapped to
  an approximate dBm (coarser than the macOS path).
- Congestion scoring is a received-power + spectral-overlap heuristic, not a
  full airtime/MAC occupancy measurement (that would need monitor-mode capture).
- 5 GHz congestion is reported by count; the channel recommendation focuses on
  2.4 GHz, where channel overlap actually dominates.

## License
MIT — see [LICENSE](LICENSE).
