"""Backtesting utilities for the BTC trading agent."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
import yfinance as yf

from .pipeline import BTCTradingPipeline, _normalise_trade_date


@dataclass
class BacktestMetrics:
    start_date: str
    end_date: str
    trading_days: int
    initial_capital: float
    final_equity: float
    total_return: float
    annual_return: float
    sharpe_ratio: float
    max_drawdown: float
    win_rate: float
    average_trade_return: float
    trades_executed: int


@dataclass
class BacktestResult:
    metrics: BacktestMetrics
    equity_curve: pd.DataFrame
    decisions: List[Dict[str, Any]]

    def to_json_dict(self) -> Dict[str, Any]:
        """Convert result into a JSON serialisable structure."""

        data = {
            "metrics": asdict(self.metrics),
            "equity_curve": [
                {"date": idx.strftime("%Y-%m-%d"), "equity": float(value)}
                for idx, value in self.equity_curve["equity"].items()
            ],
            "decisions": [
                {
                    "trade_date": d["trade_date"],
                    "decision": d["decision"],
                    "risk_outcome": d.get("risk_outcome"),
                    "investment_plan": d.get("investment_plan"),
                }
                for d in self.decisions
            ],
        }
        return data


def _fetch_price_history(symbol: str, start: str, end: str) -> pd.DataFrame:
    """Fetch OHLCV data from Yahoo Finance with a one-day forward buffer."""

    start_dt = datetime.fromisoformat(start)
    end_dt = datetime.fromisoformat(end) + timedelta(days=1)

    data = yf.download(
        symbol,
        start=start_dt.strftime("%Y-%m-%d"),
        end=end_dt.strftime("%Y-%m-%d"),
        auto_adjust=True,
        progress=False,
    )

    if data.empty:
        raise RuntimeError(f"No price data returned for {symbol} between {start} and {end}")

    data.index = pd.to_datetime(data.index).tz_localize(None)
    data = data.rename_axis("date").sort_index()
    return data


def _decision_to_position(decision: str) -> int:
    decision = (decision or "").strip().upper()
    if decision == "BUY":
        return 1
    if decision == "SELL":
        return -1
    return 0


def _load_cached_summary(results_dir: Path, trade_date: str) -> Optional[Dict[str, Any]]:
    summary_path = results_dir / f"btc_decision_{trade_date}.json"
    if not summary_path.exists():
        return None

    with summary_path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def run_backtest(
    pipeline: BTCTradingPipeline,
    start_date: str | datetime,
    end_date: str | datetime,
    *,
    initial_capital: float = 10_000.0,
    slippage_bps: float = 5.0,
    reuse_cache: bool = True,
    persist: bool = True,
) -> BacktestResult:
    """Run the BTC agent in sequence and evaluate a naive daily strategy.

    The strategy assumes the agent's decision for a given session is executed
    at the next day's open (close-to-close returns with a one day lag in
    exposure). Both long (BUY) and short (SELL) positions are supported.
    """

    start_str = _normalise_trade_date(start_date)
    end_str = _normalise_trade_date(end_date)

    price_frame = _fetch_price_history(pipeline.config["asset"]["symbol"], start_str, end_str)
    price_frame["return"] = price_frame["Close"].pct_change().fillna(0.0)

    date_index = price_frame.index.strftime("%Y-%m-%d")
    decisions: List[Dict[str, Any]] = []

    for trade_date in date_index.tolist():
        if trade_date > end_str:
            break

        summary = None
        if reuse_cache:
            summary = _load_cached_summary(pipeline.results_dir, trade_date)

        if summary is None:
            payload = pipeline.run(trade_date, persist=persist)
            summary = {
                "trade_date": payload["trade_date"],
                "decision": payload["decision"],
                "risk_outcome": payload.get("risk_outcome"),
                "investment_plan": payload.get("investment_plan"),
            }
        decisions.append(summary)

    if not decisions:
        raise RuntimeError("Backtest produced no decisions; check date range inputs")

    decisions_frame = pd.DataFrame(decisions).set_index("trade_date")

    # Align decisions with price data; exposure is shifted one day forward to
    # avoid look-ahead bias (decision made on day t applies to return on t+1).
    positions = decisions_frame["decision"].map(_decision_to_position).reindex(date_index)
    positions = positions.fillna(method="ffill").fillna(0).shift(1).fillna(0)
    price_frame = price_frame.loc[positions.index]
    price_frame["position"] = positions

    gross_returns = price_frame["return"] * price_frame["position"]

    if slippage_bps > 0:
        transaction_cost = (abs(price_frame["position"].diff().fillna(0)) * slippage_bps) / 10_000
        strategy_returns = gross_returns - transaction_cost
    else:
        strategy_returns = gross_returns

    price_frame["strategy_return"] = strategy_returns
    equity_curve = (1 + strategy_returns).cumprod() * initial_capital
    price_frame["equity"] = equity_curve

    final_equity = float(equity_curve.iloc[-1])
    total_return = (final_equity / initial_capital) - 1

    trading_days = len(price_frame)
    daily_mean = float(strategy_returns.mean())
    daily_std = float(strategy_returns.std(ddof=0))
    annual_factor = math.sqrt(365)

    sharpe_ratio = (daily_mean / daily_std * annual_factor) if daily_std > 0 else 0.0

    annual_return = (1 + daily_mean) ** 365 - 1

    rolling_max = equity_curve.cummax()
    max_drawdown = float(((equity_curve - rolling_max) / rolling_max).min()) if not rolling_max.empty else 0.0

    trade_mask = price_frame["position"].diff().fillna(0) != 0
    trades_executed = int(trade_mask.sum())
    non_zero_returns = strategy_returns[price_frame["position"].shift(1).fillna(0) != 0]
    win_rate = float((non_zero_returns > 0).mean()) if not non_zero_returns.empty else 0.0
    avg_trade_return = float(non_zero_returns.mean()) if not non_zero_returns.empty else 0.0

    metrics = BacktestMetrics(
        start_date=start_str,
        end_date=end_str,
        trading_days=trading_days,
        initial_capital=initial_capital,
        final_equity=final_equity,
        total_return=total_return,
        annual_return=annual_return,
        sharpe_ratio=sharpe_ratio,
        max_drawdown=max_drawdown,
        win_rate=win_rate,
        average_trade_return=avg_trade_return,
        trades_executed=trades_executed,
    )

    return BacktestResult(metrics=metrics, equity_curve=price_frame[["equity"]], decisions=decisions)


def persist_backtest(result: BacktestResult, pipeline: BTCTradingPipeline, label: Optional[str] = None) -> Path:
    """Persist backtest outputs under the pipeline results directory."""

    suffix = label or f"{result.metrics.start_date}_{result.metrics.end_date}"
    target_dir = pipeline.results_dir / "backtests"
    target_dir.mkdir(parents=True, exist_ok=True)

    json_path = target_dir / f"backtest_{suffix}.json"
    equity_path = target_dir / f"backtest_{suffix}_equity.csv"

    json_path.write_text(json.dumps(result.to_json_dict(), indent=2, ensure_ascii=False))
    result.equity_curve.to_csv(equity_path, index=True)

    return json_path


__all__ = ["BacktestResult", "BacktestMetrics", "run_backtest", "persist_backtest"]
