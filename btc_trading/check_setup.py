"""
BTC????????????
"""
import os
import sys

def check_requirements():
    """??????"""
    print("??????...")
    
    # ??Python??
    if sys.version_info < (3, 10):
        print("? Python????3.10???")
        return False
    print(f"? Python??: {sys.version}")
    
    # ??????
    required_packages = [
        "langchain_openai",
        "langgraph",
        "yfinance",
        "pandas",
        "stockstats",
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            __import__(package.replace("-", "_"))
            print(f"? {package} ???")
        except ImportError:
            print(f"? {package} ???")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\n???????: pip install {' '.join(missing_packages)}")
        return False
    
    # ??API??
    openai_key = os.getenv("OPENAI_API_KEY")
    if not openai_key:
        print("??  ???OPENAI_API_KEY????")
        print("   ???: export OPENAI_API_KEY=your_key")
        print("   ???.env?????: OPENAI_API_KEY=your_key")
        return False
    print("? OPENAI_API_KEY ???")
    
    return True


def create_env_file():
    """??.env????"""
    env_content = """# BTC??????????

# OpenAI API Key (??)
OPENAI_API_KEY=your_openai_api_key_here

# Anthropic API Key (???????Anthropic??)
# ANTHROPIC_API_KEY=your_anthropic_api_key_here

# LLM?? (??)
# LLM_PROVIDER=openai
# LLM_MODEL=gpt-4o-mini
"""
    
    if os.path.exists(".env"):
        print(".env?????")
        return
    
    with open(".env", "w") as f:
        f.write(env_content)
    print("? ???.env????")
    print("   ???.env???????API??")


def main():
    """???"""
    print("=" * 70)
    print("BTC?????? - ????")
    print("=" * 70)
    print()
    
    # ??.env????
    create_env_file()
    print()
    
    # ????
    if check_requirements():
        print("\n" + "=" * 70)
        print("? ?????????????BTC??????")
        print("=" * 70)
        print("\n????:")
        print("  python -m btc_trading.main")
        print("\n?:")
        print("  from btc_trading.btc_trading_system import BTCTradingSystem")
        print("  system = BTCTradingSystem()")
        print("  result = system.analyze_and_trade()")
        return 0
    else:
        print("\n" + "=" * 70)
        print("? ????????")
        print("=" * 70)
        return 1


if __name__ == "__main__":
    sys.exit(main())
