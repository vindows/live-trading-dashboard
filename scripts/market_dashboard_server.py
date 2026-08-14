#!/usr/bin/env python3
"""Serve a small real-time market dashboard backed by Yahoo Finance data."""

from __future__ import annotations

import argparse
from functools import partial
import json
import math
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pandas as pd
import yfinance as yf


ROOT = Path(__file__).resolve().parents[1]
FALLBACK_RAW_CSV = ROOT / "market-overlay-output" / "intraday_raw.csv"

TICKERS = {
    "QQQ": {"symbol": "QQQ", "market": "US", "color": "#2563eb"},
    "Nikkei 225": {"symbol": "^N225", "market": "Japan", "color": "#16a34a"},
    "Hang Seng": {"symbol": "^HSI", "market": "Hong Kong", "color": "#dc2626"},
    "DAX": {"symbol": "^GDAXI", "market": "Europe", "color": "#0891b2"},
    "FTSE 100": {"symbol": "^FTSE", "market": "Europe", "color": "#8b5cf6"},
    "ASX 200": {"symbol": "^AXJO", "market": "Australia", "color": "#db2777"},
}

OPTIONAL_TICKERS = {
    "CSI 300": {"symbol": "000300.SS", "market": "China", "color": "#d97706"},
    "Nifty 50": {"symbol": "^NSEI", "market": "India", "color": "#7c3aed"},
}

INTERVALS = {
    "5m": {"fetch": "5m", "label": "5-minute"},
    "15m": {"fetch": "15m", "label": "15-minute"},
    "30m": {"fetch": "30m", "label": "30-minute"},
    "60m": {"fetch": "60m", "label": "1-hour"},
    "1h": {"fetch": "60m", "label": "1-hour"},
    "2h": {"fetch": "60m", "label": "2-hour"},
}


def require_packages():
    for name, alias in [("pandas", "pd"), ("yfinance", "yf")]:
        if alias not in globals() or globals()[alias] is None:
            raise RuntimeError(
                f"Missing Python package: {name}. Install with "
                "python3 -m pip install -r scripts/market_overlay_requirements.txt"
            )


def finite(value):
    if value is None:
        return None
    try:
        as_float = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(as_float) or math.isinf(as_float):
        return None
    return as_float


def extract_ohlcv(downloaded, label):
    if downloaded.empty:
        raise RuntimeError(f"No data returned for {label}.")
    data = downloaded.copy()
    fields = [col[0] for col in data.columns]
    data.columns = pd.MultiIndex.from_tuples([(label, f) for f in fields])
    return data


def normalize(values):
    valid = [value for value in values if value is not None]
    if not valid:
        return [None for _ in values]
    base = valid[0]
    return [None if value is None else value / base * 100 for value in values]


def pct_change(first, last):
    first = finite(first)
    last = finite(last)
    if first in (None, 0) or last is None:
        return None
    return (last / first - 1) * 100


def cumulative_vwap(highs, lows, closes, volumes):
    results = []
    cum_pv = 0.0
    cum_vol = 0.0
    for high, low, close, volume in zip(highs, lows, closes, volumes):
        if high is None or low is None or close is None or volume is None or volume <= 0:
            results.append(None)
            continue
        typical = (high + low + close) / 3
        cum_pv += typical * volume
        cum_vol += volume
        results.append(cum_pv / cum_vol if cum_vol > 0 else None)
    return results


def resolve_interval(interval):
    return INTERVALS.get(interval, INTERVALS["30m"])


def resample_for_display(raw, interval):
    if interval != "2h":
        return raw
    tickers = raw.columns.get_level_values(0).unique()
    frames = []
    for ticker in tickers:
        td = raw[ticker]
        resampled = pd.DataFrame({
            "Open": td["Open"].resample("2h").first(),
            "High": td["High"].resample("2h").max(),
            "Low": td["Low"].resample("2h").min(),
            "Close": td["Close"].resample("2h").last(),
            "Volume": td["Volume"].resample("2h").sum(),
        })
        resampled.columns = pd.MultiIndex.from_product([[ticker], resampled.columns])
        frames.append(resampled)
    result = pd.concat(frames, axis=1)
    return result


def load_market_data(period, interval, include):
    require_packages()
    interval_config = resolve_interval(interval)
    fetch_interval = interval_config["fetch"]
    display_interval = interval if interval in INTERVALS else "30m"
    tickers = dict(TICKERS)
    for name in include:
        if name in OPTIONAL_TICKERS:
            tickers[name] = OPTIONAL_TICKERS[name]

    frames = []
    source = "Yahoo Finance"
    try:
        for label, config in tickers.items():
            downloaded = yf.download(
                config["symbol"],
                period=period,
                interval=fetch_interval,
                auto_adjust=True,
                progress=False,
                threads=False,
            )
            frames.append(extract_ohlcv(downloaded, label))
        raw = pd.concat(frames, axis=1, join="outer", sort=True).sort_index()
    except Exception:
        if not FALLBACK_RAW_CSV.exists():
            raise
        csv_raw = pd.read_csv(FALLBACK_RAW_CSV, index_col=0, parse_dates=True)
        available = [col for col in csv_raw.columns if col in tickers]
        if not available:
            raise RuntimeError("No matching tickers in fallback CSV")
        raw = csv_raw[available].copy()
        raw.columns = pd.MultiIndex.from_tuples([(col, "Close") for col in available])
        for label in available:
            for field in ["Open", "High", "Low"]:
                raw[label, field] = raw[label, "Close"]
            raw[label, "Volume"] = 0
        raw = raw.sort_index(axis=1)
        source = "CSV fallback"

    raw = resample_for_display(raw, display_interval)
    raw = raw.dropna(how="all")
    raw = raw.tail(900)

    timestamps = [idx.isoformat() for idx in raw.index]
    series = []
    cards = []
    for label, config in tickers.items():
        if label not in raw.columns.get_level_values(0):
            continue
        td = raw[label]
        opens = [finite(value) for value in td["Open"].tolist()]
        highs = [finite(value) for value in td["High"].tolist()]
        lows = [finite(value) for value in td["Low"].tolist()]
        closes = [finite(value) for value in td["Close"].tolist()]
        volumes = [finite(value) for value in td["Volume"].tolist()]
        vwaps = cumulative_vwap(highs, lows, closes, volumes)
        normalized = normalize(closes)
        non_null = [(i, value) for i, value in enumerate(closes) if value is not None]
        first = non_null[0][1] if non_null else None
        last_index, last = non_null[-1] if non_null else (None, None)
        previous = non_null[-2][1] if len(non_null) > 1 else first

        day_returns = []
        close_s = td["Close"].dropna()
        for day, group in close_s.groupby(close_s.index.date):
            day_returns.append(
                {
                    "date": str(day),
                    "returnPct": finite(pct_change(group.iloc[0], group.iloc[-1])),
                }
            )

        series.append(
            {
                "label": label,
                "market": config["market"],
                "color": config["color"],
                "symbol": config["symbol"],
                "points": [
                    {
                        "t": timestamps[i],
                        "open": opens[i],
                        "high": highs[i],
                        "low": lows[i],
                        "close": closes[i],
                        "volume": volumes[i],
                        "norm": finite(normalized[i]),
                        "vwap": finite(vwaps[i]),
                    }
                    for i in range(len(timestamps))
                    if closes[i] is not None
                ],
            }
        )
        cards.append(
            {
                "label": label,
                "market": config["market"],
                "symbol": config["symbol"],
                "color": config["color"],
                "last": finite(last),
                "changePct": finite(pct_change(first, last)),
                "lastBarPct": finite(pct_change(previous, last)),
                "lastTimestamp": timestamps[last_index] if last_index is not None else None,
                "dailyReturns": day_returns[-5:],
            }
        )

    close_raw = raw.xs("Close", axis=1, level=1)
    returns = close_raw.resample("1D").agg(["first", "last"])
    daily_returns = pd.DataFrame(index=returns.index)
    for col in close_raw.columns:
        first = returns[(col, "first")]
        last = returns[(col, "last")]
        daily_returns[col] = (last / first - 1).multiply(100)

    correlations = []
    corr = daily_returns.corr()
    for left in corr.columns:
        for right in corr.columns:
            if left < right:
                correlations.append(
                    {"pair": f"{left} / {right}", "value": finite(corr.loc[left, right])}
                )

    return {
        "source": source,
        "period": period,
        "interval": display_interval,
        "intervalLabel": interval_config["label"],
        "fetchedInterval": fetch_interval,
        "updatedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "series": series,
        "cards": cards,
        "correlations": correlations,
    }


class DashboardHandler(SimpleHTTPRequestHandler):
    cache = {}
    period = "5d"
    interval = "30m"
    include = []
    refresh_seconds = 60

    def route_dashboard(self):
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self.path = "/handoff/market-dashboard.html"
        return parsed

    def do_GET(self):
        parsed = self.route_dashboard()
        if parsed.path == "/api/markets":
            return self.send_market_data()
        return super().do_GET()

    def do_HEAD(self):
        parsed = self.route_dashboard()
        if parsed.path == "/api/markets":
            return self.send_error(405, "HEAD is not supported for this endpoint")
        return super().do_HEAD()

    def send_market_data(self):
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)
        period = params.get("period", [self.period])[0]
        interval = params.get("interval", [self.interval])[0]
        if interval not in INTERVALS:
            interval = self.interval
        cache_key = (period, interval, tuple(self.include))
        now = time.time()
        cached = self.cache.get(cache_key)
        if not cached or now >= cached["until"]:
            cached = {"until": now + self.refresh_seconds, "payload": None, "error": None}
            try:
                cached["payload"] = load_market_data(period, interval, self.include)
            except Exception as exc:
                cached["error"] = str(exc)
            self.cache[cache_key] = cached

        if cached["error"]:
            payload = {"error": cached["error"]}
            status = 502
        else:
            payload = cached["payload"]
            status = 200

        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    parser = argparse.ArgumentParser(description="Run the market dashboard server.")
    parser.add_argument("--port", type=int, default=8787)
    parser.add_argument("--period", default="5d")
    parser.add_argument("--interval", default="30m")
    parser.add_argument("--refresh-seconds", type=int, default=60)
    parser.add_argument("--include", nargs="*", default=[], choices=sorted(OPTIONAL_TICKERS))
    args = parser.parse_args()

    DashboardHandler.period = args.period
    DashboardHandler.interval = args.interval
    DashboardHandler.include = args.include
    DashboardHandler.refresh_seconds = max(15, args.refresh_seconds)

    handler = partial(DashboardHandler, directory=str(ROOT))
    server = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    print(f"Market dashboard: http://127.0.0.1:{args.port}")
    print("Press Ctrl+C to stop.")
    server.serve_forever()


if __name__ == "__main__":
    main()
