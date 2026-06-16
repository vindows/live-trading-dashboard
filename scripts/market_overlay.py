#!/usr/bin/env python3
"""Fetch and plot normalized intraday market data for QQQ and Asian indices."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


DEFAULT_TICKERS = {
    "QQQ": "QQQ",
    "Nikkei 225": "^N225",
    "Hang Seng": "^HSI",
}

OPTIONAL_TICKERS = {
    "CSI 300": "000300.SS",
    "Nifty 50": "^NSEI",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Pull intraday data from Yahoo Finance, normalize the series, "
            "and write CSV plus an interactive HTML overlay chart."
        )
    )
    parser.add_argument(
        "--period",
        default="5d",
        help="Yahoo Finance period to request. Use 5d to cover roughly 4 trading days.",
    )
    parser.add_argument(
        "--interval",
        default="30m",
        help="Intraday bar interval, for example 5m, 15m, 30m, or 60m.",
    )
    parser.add_argument(
        "--out-dir",
        default="market-overlay-output",
        help="Directory for generated CSV and HTML files.",
    )
    parser.add_argument(
        "--include",
        nargs="*",
        choices=sorted(OPTIONAL_TICKERS),
        default=[],
        help="Optional extra indices to include.",
    )
    return parser.parse_args()


def require_packages():
    try:
        import pandas as pd
        import plotly.graph_objects as go
        import yfinance as yf
    except ModuleNotFoundError as exc:
        missing = exc.name or "a required package"
        print(
            f"Missing Python package: {missing}\n"
            "Install dependencies with:\n"
            "  python3 -m pip install -r scripts/market_overlay_requirements.txt",
            file=sys.stderr,
        )
        raise SystemExit(1) from exc

    return pd, go, yf


def close_frame(downloaded, label: str):
    """Return a single-column close-price frame from yfinance output."""
    if downloaded.empty:
        raise RuntimeError(f"No data returned for {label}.")

    if getattr(downloaded.columns, "nlevels", 1) > 1:
        close = downloaded["Close"]
        if hasattr(close, "columns"):
            close = close.iloc[:, 0]
    else:
        close = downloaded["Close"]

    return close.rename(label).to_frame()


def normalize_to_first_valid(df):
    base = df.apply(lambda col: col.dropna().iloc[0] if col.notna().any() else None)
    return df.divide(base).multiply(100)


def normalize_by_day(df, pd):
    pieces = []
    for _, group in df.groupby(df.index.date):
        pieces.append(normalize_to_first_valid(group))
    if not pieces:
        return df.copy()
    return pd.concat(pieces).sort_index()


def main() -> int:
    args = parse_args()
    pd, go, yf = require_packages()

    tickers = dict(DEFAULT_TICKERS)
    for name in args.include:
        tickers[name] = OPTIONAL_TICKERS[name]

    frames = []
    for label, symbol in tickers.items():
        downloaded = yf.download(
            symbol,
            period=args.period,
            interval=args.interval,
            auto_adjust=True,
            progress=False,
            threads=False,
        )
        frames.append(close_frame(downloaded, label))

    raw = pd.concat(frames, axis=1, join="outer", sort=True).sort_index()
    raw = raw.dropna(how="all")

    window_norm = normalize_to_first_valid(raw)
    daily_norm = normalize_by_day(raw, pd)

    returns = raw.resample("1D").agg(["first", "last"])
    daily_returns = pd.DataFrame(index=returns.index)
    for col in raw.columns:
        first = returns[(col, "first")]
        last = returns[(col, "last")]
        daily_returns[col] = (last / first - 1).multiply(100)
    daily_correlation = daily_returns.corr()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    raw_path = out_dir / "intraday_raw.csv"
    window_path = out_dir / "intraday_normalized_window.csv"
    daily_path = out_dir / "intraday_normalized_by_day.csv"
    returns_path = out_dir / "daily_session_returns_pct.csv"
    corr_path = out_dir / "daily_session_return_correlation.csv"
    html_path = out_dir / "qqq_asia_overlay.html"

    raw.to_csv(raw_path)
    window_norm.to_csv(window_path)
    daily_norm.to_csv(daily_path)
    daily_returns.to_csv(returns_path)
    daily_correlation.to_csv(corr_path)

    fig = go.Figure()
    for col in window_norm.columns:
        fig.add_trace(
            go.Scatter(
                x=window_norm.index,
                y=window_norm[col],
                mode="lines",
                name=col,
                connectgaps=False,
            )
        )

    fig.update_layout(
        title=f"QQQ vs Asian Indices, normalized to first available bar ({args.period}, {args.interval})",
        xaxis_title="Exchange timestamp",
        yaxis_title="Index level (first available bar = 100)",
        hovermode="x unified",
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "right", "x": 1},
        template="plotly_white",
    )
    fig.write_html(html_path, include_plotlyjs="cdn")

    print("Wrote:")
    for path in [raw_path, window_path, daily_path, returns_path, corr_path, html_path]:
        print(f"  {path}")

    print("\nDaily session return correlation:")
    print(daily_correlation.round(3).to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
