# oriz-screen-watch

[![test](https://github.com/chirag127/oriz-screen-watch/actions/workflows/test.yml/badge.svg)](https://github.com/chirag127/oriz-screen-watch/actions/workflows/test.yml)
[![scrape](https://github.com/chirag127/oriz-screen-watch/actions/workflows/scrape.yml/badge.svg)](https://github.com/chirag127/oriz-screen-watch/actions/workflows/scrape.yml)
[![deploy](https://github.com/chirag127/oriz-screen-watch/actions/workflows/deploy.yml/badge.svg)](https://github.com/chirag127/oriz-screen-watch/actions/workflows/deploy.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-14b8a6.svg)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB.svg)](pyproject.toml)

**A [screener.in](https://www.screener.in) fundamentals + value-score tracker for a watchlist of Indian value stocks.** Scrapes the company ratio block for each tracked NSE ticker, computes a cross-sectional multi-factor **value score** (NSE Nifty500 Value 50 methodology), ranks the universe cheapest-first, and alerts on Telegram when a stock **newly enters the top-N** ("newly cheap"). State lives as JSON in git (git-as-DB); a static dashboard renders the ranked table.

> **Dashboard route:** https://oriz.in/apps/screen-watch/ (deployment not verified here). This is the legacy checkout; the former subdomain is not a new deployment target.

## Data flow

```mermaid
flowchart LR
  A[screener.in company pages<br/>SSR HTML, no auth] -->|httpx + selectolax| B[parse #top-ratios<br/>PE · BV · DivYld · ROCE · ROE ...]
  B --> C[value scorer<br/>z-score E/P·B/P·S/P·DivYld]
  C --> D[rank cheapest-first<br/>+ alt 3-factor rank]
  D --> E[git-as-DB<br/>data/stocks.json<br/>data/history/&lt;date&gt;.json]
  D --> F{newly in top-N?}
  F -->|yes| G[Telegram alert]
  F -->|no| H[stay silent · dedup]
  E --> I[Cloudflare Workers dashboard]
```

## Features

- **Real screener.in fundamentals** — Market Cap, Current Price, Stock P/E, Book Value, Dividend Yield, ROCE, ROE, High/Low, Face Value (and Sales when the page exposes it). P/B derived from price / book value. Missing ratio = `null`, never fabricated.
- **Value score (Nifty500 Value 50 replica)** — factors E/P (1/PE), B/P (1/PB), S/P (sales/price), Dividend Yield → cross-sectional z-score each → equal-weight mean → `(1+z)` if z>0 else `1/(1−z)`. Higher = cheaper. Plus a **BSE-Enhanced-Value 3-factor** alternate ranking (drops dividend yield).
- **git-as-DB** — `data/stocks.json` (latest) + `data/history/<date>.json` (daily snapshot) committed each run; dedup so alerts fire only on change.
- **Telegram alerts (optional)** — pings when a stock crosses into the top-N value rank. Degrades gracefully without credentials.
- **Static dashboard** — sortable table (ticker, price, P/E, P/B, div yield, ROCE, ROE, value score, rank), primary + alternate ranking toggle, dark/light theme. Built with Astro.
- **Resilient** — one failed stock fetch is logged and skipped, never fatal; polite throttle + jitter between requests.

## Tech stack

| Layer      | Choice |
|------------|--------|
| Scrape     | `httpx` (keyless GET, browser-parity UA) |
| Parse      | `selectolax` (fast HTML) |
| Scoring    | pure Python (deterministic z-score math) |
| Storage    | git-as-DB (JSON committed each run) |
| Notify     | Telegram Bot API |
| Dashboard  | Astro 7 static site, @chirag127/oriz-design + oriz-shell, Cloudflare Workers static assets |
| CI/cron    | GitHub Actions (`test.yml`, `scrape.yml`, `deploy.yml`) |
| Tests      | `pytest` (HTTP fully mocked — golden fixture) |

## Configure

Everything lives in `src/screen_watch/config.py`. Common overrides:

| What | How |
|------|-----|
| Tracked tickers | edit `data/watchlist.json`, or env `SCREEN_WATCH_TICKERS="TCS,ITC,..."` |
| Top-N alert gate | env / repo var `NOTIFY_TOP_N` (default 10) |
| Telegram | repo secrets `TELEGRAM_BOT_TOKEN` + `TELEGRAM_CHAT_ID` |
| Request politeness | env `THROTTLE_SECONDS`, `JITTER_SECONDS`, `REQUEST_TIMEOUT` |

Seeded universe (15 liquid PSU/value names): `TCS ITC COALINDIA ONGC POWERGRID NTPC BPCL HINDPETRO GAIL SAIL NMDC IOC OIL RECLTD PFC`.

## Run locally

```bash
pip install -e ".[dev]"
python -m pytest -q                 # tests (offline, mocked)
python -m screen_watch -v           # live scrape + score + write data/
python -m screen_watch --no-notify  # skip Telegram
```

Build and preview the dashboard from `site` (needs `../oriz-misc/subs/oriz-kit` built, linked with `file:`):

```bash
cd site
pnpm install
pnpm run test
pnpm run build
pnpm run preview   # http://127.0.0.1:4321/
```

An empty fetch or a refresh with no usable value factors exits unsuccessfully and retains the previous snapshot and its timestamp; retained data is not a fresh refresh. Local JSON files are replaced atomically one file at a time. Overlapping local refreshes are rejected; this is not a transaction across snapshot, history, notification delivery, Git, or remote services.

The dashboard data export allowlist contains only `stocks.json`. Notification state, watchlists, lock files and local settings are not copied into `dist/data`. Git ignores, dashboard exports, userscript-manager sync and filesystem/cloud backup are separate boundaries; no Git rule disables another sync mechanism.

## Telegram setup

Alerts are optional. To enable, create a bot with [@BotFather](https://t.me/BotFather) and set repo **secrets** `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`. Without them the scraper runs fine and simply skips notifications.

Notification state version 2 separates the observed `topIds` from each channel's `acknowledgedIds`. Only confirmed delivery acknowledges a channel. Failed or unconfigured channels remain pending while the stock remains in the top set, and are retried on a later run; successful channels are not resent. `--no-notify` updates observations but does not acknowledge delivery. A stock leaving the top set ends its delivery episode, so re-entry can alert again.

On the first usable refresh, legacy state is retained under `legacyState`, and its original fields are preserved. Legacy observations cannot prove delivery, so channel acknowledgments start empty. The first enabled run may therefore repeat an old alert. An uncertain transport failure, process interruption after a send, or acknowledgment-write failure can also produce duplicate delivery on retry. This is retry-unacknowledged behavior, not exactly-once delivery.

## ⭐ Star this repo

If this is useful, a star helps — it is the only metric that matters here.

---

Part of the **oriz** family — small, sharp, self-hosted tools. See [oriz.in](https://oriz.in).

## Disclaimer

For **general information only — not investment advice.** Value scores are a quantitative screen, not a recommendation; a low valuation can signal a value trap. Data is scraped from screener.in and may be stale or wrong. Do your own research and consult a registered adviser before investing.
