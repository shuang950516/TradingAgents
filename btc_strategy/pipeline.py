"""High-level orchestration for running the BTC trading agent."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from tradingagents.graph.trading_graph import TradingAgentsGraph

from .config import BTC_DEFAULT_ANALYSTS, get_btc_config


def _normalise_trade_date(trade_date: str | datetime) -> str:
    """Normalise input into the YYYY-mm-dd format expected by the graph."""

    if isinstance(trade_date, datetime):
        return trade_date.strftime("%Y-%m-%d")

    # Accept common separators and trim whitespace
    candidate = str(trade_date).strip()
    try:
        parsed = datetime.fromisoformat(candidate.replace("/", "-")[:10])
        return parsed.strftime("%Y-%m-%d")
    except ValueError as exc:  # pragma: no cover - defensive, simple conversion
        raise ValueError(
            f"Unsupported trade_date format '{trade_date}'. Expected YYYY-mm-dd."
        ) from exc


@dataclass
class BTCTradingPipeline:
    """Thin wrapper around ``TradingAgentsGraph`` specialised for Bitcoin."""

    config_overrides: Optional[Dict[str, Any]] = None
    analysts: Optional[List[str]] = None
    debug: bool = False
    symbol: Optional[str] = None
    asset_name: Optional[str] = None

    config: Dict[str, Any] = field(init=False)
    graph: TradingAgentsGraph = field(init=False)
    results_dir: Path = field(init=False)

    def __post_init__(self) -> None:
        self.config = get_btc_config(
            symbol=self.symbol or "BTC-USD",
            asset_name=self.asset_name or "Bitcoin",
            overrides=self.config_overrides,
        )

        selected_analysts = self.analysts or BTC_DEFAULT_ANALYSTS
        self.results_dir = Path(self.config["results_dir"])
        self.results_dir.mkdir(parents=True, exist_ok=True)

        self.graph = TradingAgentsGraph(
            selected_analysts=selected_analysts,
            debug=self.debug,
            config=self.config,
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def run(self, trade_date: str | datetime, *, persist: bool = True) -> Dict[str, Any]:
        """Run the agent for the requested date.

        Parameters
        ----------
        trade_date:
            Date to evaluate. Accepted formats include ``YYYY-mm-dd`` strings
            or ``datetime`` objects.
        persist:
            When ``True`` (default) the full agent state is persisted to
            ``results_dir`` for later inspection.
        """

        trade_date_str = _normalise_trade_date(trade_date)
        symbol = self.config["asset"]["symbol"]

        final_state, decision_text = self.graph.propagate(symbol, trade_date_str)
        decision = decision_text.strip().upper()

        payload: Dict[str, Any] = {
            "trade_date": trade_date_str,
            "symbol": symbol,
            "asset": self.config["asset"],
            "decision": decision,
            "decision_text": decision_text,
            "investment_plan": final_state.get("investment_plan"),
            "trader_plan": final_state.get("trader_investment_plan"),
            "risk_outcome": final_state.get("risk_debate_state", {}).get("judge_decision"),
            "raw_state": final_state,
        }

        if persist:
            self._persist_result(payload)

        return payload

    def run_many(
        self,
        trade_dates: Iterable[str | datetime],
        *,
        persist_each: bool = True,
    ) -> List[Dict[str, Any]]:
        """Execute the agent sequentially for multiple trade dates."""

        results: List[Dict[str, Any]] = []
        for trade_date in trade_dates:
            results.append(self.run(trade_date, persist=persist_each))
        return results

    # ------------------------------------------------------------------
    # Persistence helpers
    # ------------------------------------------------------------------
    def _persist_result(self, payload: Dict[str, Any]) -> None:
        """Persist the agent output to disk as JSON files."""

        trade_date = payload["trade_date"]
        result_path = self.results_dir / f"btc_decision_{trade_date}.json"
        log_path = self.results_dir / f"btc_state_{trade_date}.json"

        summary = {
            "trade_date": payload["trade_date"],
            "symbol": payload["symbol"],
            "decision": payload["decision"],
            "risk_outcome": payload.get("risk_outcome"),
            "investment_plan": payload.get("investment_plan"),
        }

        result_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False))
        log_path.write_text(json.dumps(payload["raw_state"], indent=2, ensure_ascii=False))


__all__ = ["BTCTradingPipeline"]
