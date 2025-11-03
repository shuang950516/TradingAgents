"""BTC-focused extensions for the TradingAgents framework.

This package provides convenience helpers and configurations to run the
multi-agent trading stack against Bitcoin (`BTC-USD`). It exposes a
ready-to-use pipeline that wires the core `TradingAgentsGraph` with a
crypto-friendly configuration and opinionated defaults for analyst
selection and data vendors.
"""

from .config import get_btc_config, BTC_DEFAULT_ANALYSTS
from .pipeline import BTCTradingPipeline

__all__ = [
    "get_btc_config",
    "BTC_DEFAULT_ANALYSTS",
    "BTCTradingPipeline",
]
