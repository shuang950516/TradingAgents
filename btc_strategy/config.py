"""Configuration helpers for running TradingAgents against Bitcoin.

This module produces an opinionated configuration dictionary tailored for
crypto trading. It keeps the flexibility of the base framework while
setting defaults that work well for BTC-USD analysis out of the box.
"""

from __future__ import annotations

import copy
import os
from pathlib import Path
from typing import Any, Dict, Mapping, Optional

from tradingagents.default_config import DEFAULT_CONFIG

# Analysts that provide the most relevant signals for BTC. We exclude
# the fundamentals analyst because on-chain/crypto assets do not expose
# traditional balance sheet style fundamentals via the default vendor
# integrations.
BTC_DEFAULT_ANALYSTS = ["market", "news", "social"]


def _resolve_results_dir(base_config: Dict[str, Any]) -> str:
    """Resolve an absolute path for storing BTC agent outputs.

    Preference order:
    1. `TRADINGAGENTS_RESULTS_DIR` environment variable (same as base config)
    2. `<repo-root>/results`
    3. Fallback to `<project_dir>/results`
    In all cases we append a dedicated `btc` namespace so stock and crypto
    runs can co-exist without overwriting each other.
    """

    env_override = os.getenv("TRADINGAGENTS_RESULTS_DIR")
    if env_override:
        return str(Path(env_override).expanduser().resolve() / "btc")

    project_dir = Path(base_config.get("project_dir", Path(__file__).resolve().parents[1]))
    repo_root = project_dir.parent

    if repo_root.exists():
        return str((repo_root / "results" / "btc").resolve())

    return str((project_dir / "results" / "btc").resolve())


def get_btc_config(
    *,
    base_config: Optional[Mapping[str, Any]] = None,
    symbol: str = "BTC-USD",
    asset_name: str = "Bitcoin",
    overrides: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """Return a deep-copied TradingAgents configuration tuned for BTC.

    Parameters
    ----------
    base_config:
        Optional mapping to start from. Defaults to the project wide
        ``DEFAULT_CONFIG``.
    symbol:
        Trading symbol for the BTC instrument. Defaults to Yahoo Finance's
        spot ticker ``BTC-USD``.
    asset_name:
        Friendly name used in downstream prompts and logging.
    overrides:
        Arbitrary mapping of configuration keys to override the derived
        configuration. Nested dictionaries are merged shallowly.

    Returns
    -------
    dict
        A configuration dictionary compatible with ``TradingAgentsGraph``.
    """

    config = copy.deepcopy(dict(base_config) if base_config else DEFAULT_CONFIG)

    # Ensure we have deterministic directories for results and cache.
    config["results_dir"] = _resolve_results_dir(config)
    Path(config["results_dir"]).mkdir(parents=True, exist_ok=True)

    cache_dir = Path(config.get("data_cache_dir", Path(config["project_dir"]) / "dataflows" / "data_cache"))
    cache_dir.mkdir(parents=True, exist_ok=True)
    config["data_cache_dir"] = str(cache_dir.resolve())

    # Update vendor defaults to better suit crypto assets.
    data_vendors = dict(config.get("data_vendors", {}))
    data_vendors.setdefault("core_stock_apis", "yfinance")
    data_vendors.setdefault("technical_indicators", "yfinance")
    # Keep fundamentals vendor defined, but crypto pipeline won't request it.
    data_vendors.setdefault("fundamental_data", "openai")
    data_vendors.setdefault("news_data", "google")
    config["data_vendors"] = data_vendors

    # Provide dedicated metadata for downstream consumers.
    config["asset"] = {
        "symbol": symbol,
        "name": asset_name,
        "quote_currency": "USD" if symbol.endswith("-USD") else None,
    }

    # Shallow merge overrides, if any
    if overrides:
        for key, value in overrides.items():
            if isinstance(value, Mapping) and isinstance(config.get(key), Mapping):
                merged = dict(config[key])
                merged.update(value)
                config[key] = merged
            else:
                config[key] = value

    return config


__all__ = ["BTC_DEFAULT_ANALYSTS", "get_btc_config"]
