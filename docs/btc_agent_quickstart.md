# BTC Agent Quickstart for Bitcoin Trading

This guide explains how to run the agent-based Bitcoin (BTC) quantitative trading workflow that ships with this repository, covering environment setup, configuration, execution, and extensibility.

## 1. Environment Setup

- Python ? 3.10 recommended
- Install dependencies:
  ```bash
  pip install -r requirements.txt
  ```
- Required API keys:
  - `OPENAI_API_KEY` to power the analyst agents and signal extraction
  - `ALPHA_VANTAGE_API_KEY` for crypto news and supplemental market data

Populate them through a `.env` in the project root (see `.env.example`) or export via shell:

```bash
export OPENAI_API_KEY=your_key
export ALPHA_VANTAGE_API_KEY=your_key
```

## 2. Core Components

### 2.1 BTC-Specific Configuration

`tradingagents/btc_config.py` exposes `build_btc_config()` which adapts the default settings for BTC:

- Defaults the symbol to `BTC-USD`
- Enables `market`, `social`, and `news` analyst teams
- Uses `yfinance` for price and technical indicators
- Disables corporate fundamental tools that are irrelevant to crypto assets
- Ensures result/cache directories are created automatically

You can override models or vendors when calling `build_btc_config`:

```python
config = build_btc_config(
    llm_provider="openai",
    deep_model="o4-mini",
    quick_model="gpt-4o-mini",
    debate_rounds=2,
    risk_rounds=2,
)
```

### 2.2 Execution Script

Run the end-to-end workflow through `btc_trading.py`:

```bash
python btc_trading.py --date 2024-09-01
```

The script will:

- Load environment variables from `.env`
- Instantiate `TradingAgentsGraph` with the BTC config
- Persist each day's output to `results/<ticker>/<date>/`:
  - `summary.json` for signals and headline rationale
  - `final_trade_decision.md` with the portfolio committee verdict
  - `trader_plan.md` capturing execution notes
  - Individual Markdown reports from analyst agents
- Additionally, the core framework keeps granular state logs under `eval_results/<ticker>/TradingAgentsStrategy_logs/`

## 3. Frequently Used CLI Flags

- `--ticker` target asset symbol (default `BTC-USD`)
- `--date` single analysis date; mutually exclusive with the range options
- `--start-date/--end-date` inclusive backtest range
- `--analysts` choose specific analyst roles (e.g. add `fundamentals` if desired)
- `--debate-rounds`, `--risk-rounds` set research and risk discussion depth
- `--results-dir` / `--cache-dir` override output locations
- `--debug` enables LangGraph streaming traces for debugging

Example:

```bash
python btc_trading.py \
  --start-date 2024-08-01 --end-date 2024-08-05 \
  --debate-rounds 2 --risk-rounds 2 \
  --results-dir ./btc_runs
```

## 4. Tuning & Extensions

- **Model cost control**: start with `o4-mini` + `gpt-4o-mini`, swap in higher-tier models when needed
- **Sentiment/news coverage**: default Alpha Vantage can be swapped via `data_vendor_overrides` for OpenAI or Google-based sources
- **Risk management**: increase `max_risk_discuss_rounds` or extend agents under `tradingagents/agents/risk_mgmt/`
- **Backtesting integration**: the script emits per-day signals, ready to feed into Backtrader, Zipline, or custom execution engines

## 5. Troubleshooting

- `ValueError: Unsupported LLM provider` &rarr; use a provider/model pair supported by `TradingAgentsGraph`
- Alpha Vantage rate limits &rarr; request higher quotas, or override `news_data` to `openai` and supply a custom fetcher
- Missing fundamentals report &rarr; expected for crypto assets; add bespoke on-chain data tools if needed

## 6. Next Steps

- Extend the script to support multiple tickers or crypto pairs
- Pipe output signals into an execution simulator to generate position series
- Schedule CI jobs to run the workflow and deliver summaries via Slack/DingTalk

Following these steps you will have a production-ready, agent-driven BTC quantitative analysis pipeline with room for continuous enhancement.

