# Live Trading Dashboard

Real-time market dashboard overlaying US, European, and Asia-Pacific indices with OHLCV candlestick charts and volume.

## Quick Start

```bash
# Create virtual environment and install deps
python3 -m venv .venv
.venv/bin/pip install -r scripts/market_overlay_requirements.txt

# Run the live dashboard server
.venv/bin/python scripts/market_dashboard_server.py
```

Open http://127.0.0.1:8787

## Features

- **6 global indices**: QQQ (US), Nikkei 225 (Japan), Hang Seng (Hong Kong), DAX (Germany), FTSE 100 (UK), ASX 200 (Australia)
- **Dual chart modes**:
  - **Overlay**: Normalized multi-index comparison (rebased to 100)
  - **Candlestick**: OHLC candles + volume sub-chart for any single symbol
- **Intervals**: 5m, 15m, 30m, 1h, 2h bars
- **Time range presets**: 2h, 4h, 8h, Full
- **Pan/zoom**: Scroll to zoom, drag to pan
- **Auto-refresh**: Configurable (1m, 5m, manual)
- **Data source**: Yahoo Finance via `yfinance` (free, no API key)
- **Fallback**: Uses cached CSV if live fetch fails

## Chart Controls

| Control | Action |
|---------|--------|
| Overlay / Candlestick | Toggle chart mode |
| Rebased 100 / Raw levels | Y-axis mode (overlay only) |
| Symbol dropdown | Pick ticker for candlestick view |
| 2h / 4h / 8h / Full | Quick time-range presets |
| Scroll on chart | Zoom in/out |
| Drag on chart | Pan left/right |

## Project Structure

```
Live-trading-dashboard/
├── handoff/market-dashboard.html   # Frontend (vanilla JS, Canvas 2D)
├── scripts/
│   ├── market_dashboard_server.py  # HTTP server + Yahoo Finance API
│   ├── market_overlay.py           # One-shot data dump + Plotly chart
│   └── market_overlay_requirements.txt
├── market-overlay-output/          # Generated CSVs + Plotly HTML
└── .venv/                          # Virtual environment (create locally)
```

## Direct Interval Links

- `http://127.0.0.1:8787/?interval=5m`
- `http://127.0.0.1:8787/?interval=15m`
- `http://127.0.0.1:8787/?interval=30m`
- `http://127.0.0.1:8787/?interval=60m`
- `http://127.0.0.1:8787/?interval=2h`

## One-Shot Overlay Generator

```bash
.venv/bin/python scripts/market_overlay.py
# Optional: add CSI 300 or Nifty 50
.venv/bin/python scripts/market_overlay.py --include "CSI 300" "Nifty 50"
```

Outputs CSVs and interactive Plotly chart to `market-overlay-output/`.