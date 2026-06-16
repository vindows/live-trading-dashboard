
  # Design Tellius Kaiya Home Page

  This is a code bundle for Design Tellius Kaiya Home Page. The original project is available at https://www.figma.com/design/R6M7ZhYjRqx18umY1mDIki/Design-Tellius-Kaiya-Home-Page.

  ## Running the code

  Run `npm i` to install the dependencies.

  Run `npm run dev` to start the development server.

  ## Market overlay utility

  To compare QQQ with Nikkei 225 and Hang Seng intraday moves:

  ```bash
  python3 -m pip install -r scripts/market_overlay_requirements.txt
  python3 scripts/market_overlay.py
  ```

  The script writes CSV files and an interactive Plotly chart to `market-overlay-output/`.
  Add CSI 300 or Nifty 50 with:

  ```bash
  python3 scripts/market_overlay.py --include "CSI 300" "Nifty 50"
  ```

  To open the live HTML dashboard:

  ```bash
  python3 scripts/market_dashboard_server.py
  ```

  Then visit `http://127.0.0.1:8787`. The dashboard refreshes from Yahoo Finance through the local server and falls back to the latest generated CSV if the live request fails.

  Direct interval links:

  - `http://127.0.0.1:8787/?interval=5m`
  - `http://127.0.0.1:8787/?interval=15m`
  - `http://127.0.0.1:8787/?interval=30m`
  - `http://127.0.0.1:8787/?interval=60m`
  - `http://127.0.0.1:8787/?interval=2h`

  On the normalized overlay chart, scroll over the chart to zoom the x-axis down to a minimum 2-hour visible window, drag to pan left/right, or use the `Last 2h`, `Last 4h`, and `Full` buttons.
  Use `Rebased 100` to compare cross-market shapes on one normalized y-axis, or `Raw levels` to show actual QQQ/index prices on the y-axis.
  
