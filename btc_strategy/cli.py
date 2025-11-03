"""Command line utilities for the BTC trading agent."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, Optional

from .backtest import persist_backtest, run_backtest
from .pipeline import BTCTradingPipeline


def _load_overrides(path: Optional[str]) -> Optional[Dict[str, Any]]:
    if not path:
        return None
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Configuration override file must contain a JSON object")
    return data


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="BTC agent CLI")
    parser.add_argument("--symbol", default="BTC-USD", help="Trading symbol (default: BTC-USD)")
    parser.add_argument("--asset-name", default="Bitcoin", help="Friendly asset name")
    parser.add_argument("--config", help="Path to JSON file with config overrides", default=None)
    parser.add_argument("--debug", action="store_true", help="Enable verbose graph debugging")

    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="Run agent for a single trading session")
    run_parser.add_argument("--date", required=True, help="Trading date (YYYY-mm-dd)")
    run_parser.add_argument(
        "--no-persist",
        action="store_true",
        help="Do not write decision/state artefacts to disk",
    )

    backtest_parser = subparsers.add_parser("backtest", help="Run a sequential backtest")
    backtest_parser.add_argument("--start", required=True, help="Start date (YYYY-mm-dd)")
    backtest_parser.add_argument("--end", required=True, help="End date (YYYY-mm-dd)")
    backtest_parser.add_argument(
        "--capital",
        type=float,
        default=10_000.0,
        help="Initial capital used for performance metrics (default: 10,000)",
    )
    backtest_parser.add_argument(
        "--slippage-bps",
        type=float,
        default=5.0,
        help="Round-trip transaction cost in basis points (default: 5)",
    )
    backtest_parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Ignore cached decisions and force agent re-evaluation",
    )
    backtest_parser.add_argument(
        "--no-persist",
        action="store_true",
        help="Do not persist per-date decisions or backtest summaries",
    )

    return parser


def _instantiate_pipeline(args: argparse.Namespace) -> BTCTradingPipeline:
    overrides = _load_overrides(args.config)
    pipeline = BTCTradingPipeline(
        symbol=args.symbol,
        asset_name=args.asset_name,
        config_overrides=overrides,
        debug=args.debug,
    )
    return pipeline


def main(argv: Optional[list[str]] = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    pipeline = _instantiate_pipeline(args)

    if args.command == "run":
        result = pipeline.run(args.date, persist=not args.no_persist)
        summary = {
            "trade_date": result["trade_date"],
            "decision": result["decision"],
            "risk_outcome": result.get("risk_outcome"),
            "investment_plan": result.get("investment_plan"),
            "results_dir": str(pipeline.results_dir),
        }
        print(json.dumps(summary, indent=2, ensure_ascii=False))
        return

    if args.command == "backtest":
        backtest_result = run_backtest(
            pipeline,
            start_date=args.start,
            end_date=args.end,
            initial_capital=args.capital,
            slippage_bps=args.slippage_bps,
            reuse_cache=not args.no_cache,
            persist=not args.no_persist,
        )

        if not args.no_persist:
            output_path = persist_backtest(
                backtest_result,
                pipeline,
                label=f"{args.start}_{args.end}",
            )
        else:
            output_path = None

        payload = backtest_result.to_json_dict()
        if output_path:
            payload["summary_path"] = str(output_path)

        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return

    parser.error(f"Unknown command {args.command}")


if __name__ == "__main__":  # pragma: no cover
    main()
