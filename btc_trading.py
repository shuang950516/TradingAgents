"""Command line runner for the BTC-focused TradingAgents workflow.

Usage
-----
python btc_trading.py --date 2024-09-01

The script wires the core multi-agent pipeline to ingest BTC market data,
aggregate the analyst outputs, and persist daily summaries under the configured
``results_dir``.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Iterable, Iterator

from dotenv import load_dotenv

from tradingagents.graph.trading_graph import TradingAgentsGraph
from tradingagents.btc_config import (
    DEFAULT_BTC_SYMBOL,
    build_btc_config,
    describe_default_analysts,
    list_default_analysts,
)


DATE_FMT = "%Y-%m-%d"


@dataclass(slots=True)
class RunResult:
    """Structured response returned after each trading run."""

    ticker: str
    trade_date: str
    signal: str
    final_trade_decision: str | None
    trader_plan: str | None
    research_summary: str | None
    risk_summary: str | None
    market_report: str | None
    sentiment_report: str | None
    news_report: str | None
    results_dir: Path

    def dump(self) -> None:
        """Persist a JSON + Markdown summary under ``results_dir``."""

        output_dir = self.results_dir / self.ticker / self.trade_date
        output_dir.mkdir(parents=True, exist_ok=True)

        summary = {
            "ticker": self.ticker,
            "trade_date": self.trade_date,
            "signal": self.signal,
            "final_trade_decision": self.final_trade_decision,
            "trader_plan": self.trader_plan,
            "research_summary": self.research_summary,
            "risk_summary": self.risk_summary,
        }

        (output_dir / "summary.json").write_text(
            json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        if self.final_trade_decision:
            (output_dir / "final_trade_decision.md").write_text(
                self.final_trade_decision, encoding="utf-8"
            )

        if self.trader_plan:
            (output_dir / "trader_plan.md").write_text(
                self.trader_plan, encoding="utf-8"
            )

        analyst_sections = []
        if self.market_report:
            analyst_sections.append(("market_report.md", self.market_report))
        if self.sentiment_report:
            analyst_sections.append(("sentiment_report.md", self.sentiment_report))
        if self.news_report:
            analyst_sections.append(("news_report.md", self.news_report))

        for filename, content in analyst_sections:
            (output_dir / filename).write_text(content, encoding="utf-8")


def _parse_date(label: str) -> str:
    try:
        return datetime.strptime(label, DATE_FMT).strftime(DATE_FMT)
    except ValueError as exc:  # pragma: no cover - defensive, CLI only
        raise argparse.ArgumentTypeError(
            f"Dates must follow YYYY-MM-DD format, received: {label}"
        ) from exc


def _date_range(start: str, end: str) -> Iterator[str]:
    cursor = datetime.strptime(start, DATE_FMT).date()
    terminal = datetime.strptime(end, DATE_FMT).date()
    if cursor > terminal:
        raise argparse.ArgumentTypeError("Start date must not be after end date.")

    while cursor <= terminal:
        yield cursor.strftime(DATE_FMT)
        cursor += timedelta(days=1)


def _print_banner(symbol: str, analysts: Iterable[str]) -> None:
    analysts_text = ", ".join(analysts)
    print("=" * 72)
    print(f"TradingAgents BTC Agent | symbol: {symbol} | analysts: {analysts_text}")
    print(describe_default_analysts())
    print("=" * 72)


def _summarise_run(
    ticker: str,
    trade_date: str,
    decision: str,
    final_state: dict,
    results_dir: Path,
) -> RunResult:
    investment_state = final_state.get("investment_debate_state", {}) or {}
    risk_state = final_state.get("risk_debate_state", {}) or {}

    return RunResult(
        ticker=ticker,
        trade_date=trade_date,
        signal=decision,
        final_trade_decision=final_state.get("final_trade_decision"),
        trader_plan=final_state.get("trader_investment_plan"),
        research_summary=investment_state.get("judge_decision"),
        risk_summary=risk_state.get("judge_decision"),
        market_report=final_state.get("market_report"),
        sentiment_report=final_state.get("sentiment_report"),
        news_report=final_state.get("news_report"),
        results_dir=results_dir,
    )


def _dispatch_dates(args: argparse.Namespace) -> list[str]:
    if args.date:
        return [_parse_date(args.date)]

    if args.start_date and args.end_date:
        start = _parse_date(args.start_date)
        end = _parse_date(args.end_date)
        return list(_date_range(start, end))

    # Default to today's date minus one day to ensure data availability.
    today = date.today() - timedelta(days=1)
    return [today.strftime(DATE_FMT)]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the agent-based BTC quantitative trading workflow.",
    )
    parser.add_argument(
        "--ticker",
        default=DEFAULT_BTC_SYMBOL,
        help="Target symbol (default BTC-USD)",
    )
    parser.add_argument(
        "--date",
        help="Single analysis date (YYYY-MM-DD); mutually exclusive with range flags",
    )
    parser.add_argument("--start-date", help="Inclusive start date (YYYY-MM-DD)")
    parser.add_argument("--end-date", help="Inclusive end date (YYYY-MM-DD)")
    parser.add_argument(
        "--analysts",
        nargs="+",
        choices=["market", "social", "news", "fundamentals"],
        default=list(list_default_analysts()),
        help="Analyst roster (default: market social news)",
    )
    parser.add_argument("--llm-provider", help="Custom LLM provider override")
    parser.add_argument("--deep-model", help="Deep-thinking model identifier")
    parser.add_argument("--quick-model", help="Quick-thinking model identifier")
    parser.add_argument(
        "--debate-rounds",
        type=int,
        help="Investment debate rounds (>=1)",
    )
    parser.add_argument(
        "--risk-rounds",
        type=int,
        help="Risk discussion rounds (>=1)",
    )
    parser.add_argument("--results-dir", help="Override results output directory")
    parser.add_argument("--cache-dir", help="Override price/indicator cache directory")
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable LangGraph streaming traces",
    )

    return parser.parse_args()


def main() -> None:
    load_dotenv()
    args = parse_args()

    if args.date and (args.start_date or args.end_date):
        raise SystemExit("Use either --date or --start-date/--end-date, not both.")

    if bool(args.start_date) ^ bool(args.end_date):
        raise SystemExit("Both --start-date and --end-date must be provided together.")

    config = build_btc_config(
        llm_provider=args.llm_provider,
        deep_model=args.deep_model,
        quick_model=args.quick_model,
        debate_rounds=args.debate_rounds,
        risk_rounds=args.risk_rounds,
        results_dir=args.results_dir,
        data_cache_dir=args.cache_dir,
    )

    dates = _dispatch_dates(args)
    _print_banner(args.ticker, args.analysts)

    graph = TradingAgentsGraph(
        selected_analysts=args.analysts,
        debug=args.debug,
        config=config,
    )

    for trade_date in dates:
        print(f"Running analysis for {trade_date} ...")
        final_state, signal = graph.propagate(args.ticker, trade_date)
        result = _summarise_run(
            ticker=args.ticker,
            trade_date=trade_date,
            decision=signal,
            final_state=final_state,
            results_dir=Path(config["results_dir"]),
        )
        result.dump()

        print(f"? {trade_date} | recommended action: {signal}")
        if result.final_trade_decision:
            print(f"  Portfolio decision: {result.final_trade_decision.splitlines()[0]}")
        if result.trader_plan:
            print(f"  Trader plan: {result.trader_plan.splitlines()[0]}")
        print(f"  Outputs written to: {result.results_dir / args.ticker / trade_date}")
        print("-" * 72)


if __name__ == "__main__":  # pragma: no cover - CLI entry point
    main()

