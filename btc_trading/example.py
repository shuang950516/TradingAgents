"""
BTC??????????
"""
from btc_trading.btc_trading_system import BTCTradingSystem
from datetime import datetime, timedelta


def example_basic_usage():
    """??????"""
    print("=" * 60)
    print("??1: ????")
    print("=" * 60)
    
    # ??????
    system = BTCTradingSystem(
        llm_provider="openai",
        model="gpt-4o-mini",
        debug=True,
    )
    
    # ?????????????
    result = system.analyze_and_trade()
    
    # ????
    print(system.get_trading_summary(result))
    
    return result


def example_custom_date():
    """??????"""
    print("\n" + "=" * 60)
    print("??2: ??????")
    print("=" * 60)
    
    # ??????
    system = BTCTradingSystem(
        llm_provider="openai",
        model="gpt-4o-mini",
        debug=False,
    )
    
    # ???????
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    result = system.analyze_and_trade(trade_date=yesterday)
    
    print(f"\n????: {yesterday}")
    print(f"????: {result.get('final_decision', 'N/A')}")
    
    return result


def example_batch_analysis():
    """??????"""
    print("\n" + "=" * 60)
    print("??3: ??????7?")
    print("=" * 60)
    
    system = BTCTradingSystem(
        llm_provider="openai",
        model="gpt-4o-mini",
        debug=False,
    )
    
    results = []
    for i in range(7):
        date = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
        print(f"\n????: {date}")
        try:
            result = system.analyze_and_trade(trade_date=date)
            results.append({
                "date": date,
                "decision": result.get("final_decision", "N/A"),
            })
        except Exception as e:
            print(f"????: {e}")
            results.append({
                "date": date,
                "decision": "??",
            })
    
    # ????
    print("\n" + "=" * 60)
    print("????????")
    print("=" * 60)
    for r in results:
        print(f"{r['date']}: {r['decision']}")
    
    return results


if __name__ == "__main__":
    # ????
    print("BTC?????? - ????\n")
    
    try:
        # ??1: ????
        example_basic_usage()
        
        # ??2: ???????????API???
        # example_custom_date()
        
        # ??3: ???????????API???
        # example_batch_analysis()
        
    except Exception as e:
        print(f"\n??: {e}")
        print("\n???:")
        print("1. ???OPENAI_API_KEY????")
        print("2. ????????")
        print("3. ??????")
