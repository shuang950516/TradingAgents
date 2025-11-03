#!/usr/bin/env python3
"""
BTC???????????
???????????
"""
import sys
import os
from datetime import datetime

# ?????????
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from btc_trading.btc_trading_system import BTCTradingSystem


def main():
    """???"""
    print("=" * 70)
    print("BTC?????? - ???Agent??")
    print("=" * 70)
    print("\n??: ??????OPENAI_API_KEY????")
    print("???.env?????: OPENAI_API_KEY=your_key\n")
    
    try:
        # ??????
        print("???????...")
        system = BTCTradingSystem(
            llm_provider="openai",
            model="gpt-4o-mini",
            debug=True,
            use_memory=False,
        )
        
        # ????
        print("\n????BTC??...")
        result = system.analyze_and_trade(
            trade_date=None,  # ????
            symbol="BTC-USD",
        )
        
        # ????
        print("\n" + system.get_trading_summary(result))
        
        print("\n" + "=" * 70)
        print("??????????? btc_trading/results/ ??")
        print("=" * 70)
        
    except Exception as e:
        print(f"\n??: {e}")
        print("\n???:")
        print("1. ?????OPENAI_API_KEY????")
        print("2. ?????????: pip install -r requirements.txt")
        print("3. ????????")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
