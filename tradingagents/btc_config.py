"""Utility helpers for configuring TradingAgents to trade BTC."""

from __future__ import annotations

import os
from copy import deepcopy
from datetime import date
from pathlib import Path
from typing import Iterable, Mapping

from tradingagents.default_config import DEFAULT_CONFIG


DEFAULT_BTC_SYMBOL = "BTC-USD"
DEFAULT_ANALYSTS: tuple[str, ...] = ("market", "social", "news")


def _ensure_results_dir(path: str | os.PathLike[str]) -> str:
    """Ensure the results directory exists and return it as a string path."""

    target = Path(path).expanduser().resolve()
    target.mkdir(parents=True, exist_ok=True)
    return str(target)


def build_btc_config(
    *,
    llm_provider: str | None = None,
    deep_model: str | None = None,
    quick_model: str | None = None,
    debate_rounds: int | None = None,
    risk_rounds: int | None = None,
    data_vendor_overrides: Mapping[str, str] | None = None,
    results_dir: str | os.PathLike[str] | None = None,
    data_cache_dir: str | os.PathLike[str] | None = None,
) -> dict:
    """Return a config dict tailored for BTC trading.

    Parameters
    ----------
    llm_provider:
        Optional override for the LLM provider (defaults to the base config).
    deep_model / quick_model:
        Optional overrides for the deep-thinking and quick-thinking models.
    debate_rounds / risk_rounds:
        Optional overrides for investment debate and risk discussion rounds.
    data_vendor_overrides:
        Optional mapping to override a subset of ``data_vendors`` entries.
    results_dir:
        Optional directory for saving run outputs. Ensured to exist when set.
    data_cache_dir:
        Optional cache directory for downloaded market data.

    Returns
    -------
    dict
        A deep-copied TradingAgents configuration dictionary with BTC defaults.
    """

    config = deepcopy(DEFAULT_CONFIG)

    if llm_provider:
        config["llm_provider"] = llm_provider

    if deep_model:
        config["deep_think_llm"] = deep_model

    if quick_model:
        config["quick_think_llm"] = quick_model

    if debate_rounds is not None:
        config["max_debate_rounds"] = debate_rounds

    if risk_rounds is not None:
        config["max_risk_discuss_rounds"] = risk_rounds

    # Ensure directories default to the local project if not already accessible.
    if results_dir:
        config["results_dir"] = _ensure_results_dir(results_dir)
    else:
        config["results_dir"] = _ensure_results_dir(config.get("results_dir", "./results"))

    cache_dir = data_cache_dir or config.get("data_cache_dir")
    if cache_dir:
        config["data_cache_dir"] = _ensure_results_dir(cache_dir)

    project_dir = Path(config.get("project_dir", ".")).resolve()
    default_data_dir = project_dir / "data"
    config["data_dir"] = _ensure_results_dir(config.get("data_dir", default_data_dir))

    # Guarantee data vendors is a mutable copy before applying overrides.
    config["data_vendors"] = dict(config.get("data_vendors", {}))

    default_overrides: dict[str, str] = {
        # yfinance covers daily candles and technical indicators for BTC-USD.
        "core_stock_apis": "yfinance",
        "technical_indicators": "yfinance",
        # Alpha Vantage exposes digital asset news feeds; keep as default unless overridden.
        "news_data": config["data_vendors"].get("news_data", "alpha_vantage"),
    }

    if data_vendor_overrides:
        default_overrides.update(data_vendor_overrides)

    config["data_vendors"].update(default_overrides)

    # BTC does not have corporate financial statements -> disable fundamentals by default.
    config.setdefault("tool_vendors", {})
    config["tool_vendors"]["get_fundamentals"] = "local"
    config["tool_vendors"]["get_balance_sheet"] = "local"
    config["tool_vendors"]["get_cashflow"] = "local"
    config["tool_vendors"]["get_income_statement"] = "local"

    # Convenience metadata for downstream scripts.
    config["default_symbol"] = DEFAULT_BTC_SYMBOL
    config["default_analysts"] = list(DEFAULT_ANALYSTS)
    config.setdefault("metadata", {})
    config["metadata"].update({
        "asset_class": "crypto",
        "base_symbol": DEFAULT_BTC_SYMBOL,
        "generated_on": date.today().isoformat(),
    })

    return config


def describe_default_analysts() -> str:
    """Return a human-readable description of the BTC-focused analyst roster."""

    return (
        "Market analysis covers price and indicators, social analysis aggregates sentiment, "
        "and news analysis tracks macro catalysts. Fundamentals are disabled by default "
        "because BTC lacks traditional financial statements."
    )


def list_default_analysts() -> Iterable[str]:
    """Expose the tuple of analyst identifiers used for BTC trading."""

    return DEFAULT_ANALYSTS

