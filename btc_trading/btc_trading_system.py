"""
BTC?????????
???Agent???BTC??????
"""
import os
import json
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from pathlib import Path
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langgraph.graph import StateGraph, END, MessagesState
from typing import TypedDict, Annotated
from langgraph.checkpoint.memory import MemorySaver

import sys
import os

# ??????????
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)

from btc_trading.agents.btc_technical_analyst import create_btc_technical_analyst
from btc_trading.agents.btc_trader import create_btc_trader
from btc_trading.agents.btc_risk_manager import create_btc_risk_manager
from btc_trading.dataflows.btc_data import get_current_btc_price


# ??????
load_dotenv()


class BTCState:
    """BTC????"""
    def __init__(self):
        self.messages = []
        self.symbol = "BTC-USD"
        self.trade_date = None
        self.technical_report = ""
        self.trader_decision = ""
        self.risk_assessment = ""
        self.final_decision = ""
        self.current_price_info = ""


class BTCTradingSystem:
    """BTC??????"""
    
    def __init__(
        self,
        llm_provider: str = "openai",
        model: str = "gpt-4o-mini",
        debug: bool = False,
        use_memory: bool = False,
    ):
        """
        ???BTC????
        
        Args:
            llm_provider: LLM??? ("openai" ? "anthropic")
            model: ????
            debug: ????????
            use_memory: ????????
        """
        self.debug = debug
        self.use_memory = use_memory
        
        # ???LLM
        if llm_provider.lower() == "openai":
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise ValueError("???OPENAI_API_KEY????")
            self.llm = ChatOpenAI(model=model, temperature=0.7)
        elif llm_provider.lower() == "anthropic":
            api_key = os.getenv("ANTHROPIC_API_KEY")
            if not api_key:
                raise ValueError("???ANTHROPIC_API_KEY????")
            self.llm = ChatAnthropic(model=model, temperature=0.7)
        else:
            raise ValueError(f"????LLM???: {llm_provider}")
        
        # ???????????
        self.memory = None
        if use_memory:
            try:
                from btc_trading.agents.utils.memory import FinancialSituationMemory
                config = {"project_dir": os.path.abspath("btc_trading")}
                self.memory = FinancialSituationMemory("btc_trading_memory", config)
            except ImportError:
                print("??: ?????????????????")
                self.memory = None
        
        # ??agents
        self.technical_analyst = create_btc_technical_analyst(self.llm)
        self.trader = create_btc_trader(self.llm, self.memory)
        self.risk_manager = create_btc_risk_manager(self.llm, self.memory)
        
        # ?????
        self.graph = self._build_trading_graph()
        
        # ??????
        self.results_dir = Path("btc_trading/results")
        self.results_dir.mkdir(parents=True, exist_ok=True)
    
    def _build_trading_graph(self) -> StateGraph:
        """???????"""
        
        def state_schema(state: Dict[str, Any]) -> Dict[str, Any]:
            """????"""
            return {
                "messages": state.get("messages", []),
                "symbol": state.get("symbol", "BTC-USD"),
                "trade_date": state.get("trade_date", ""),
                "technical_report": state.get("technical_report", ""),
                "current_price_info": state.get("current_price_info", ""),
                "trader_decision": state.get("trader_decision", ""),
                "risk_assessment": state.get("risk_assessment", ""),
                "final_decision": state.get("final_decision", ""),
            }
        
        # ???
        workflow = StateGraph(state_schema)
        
        # ????
        workflow.add_node("technical_analyst", self.technical_analyst)
        workflow.add_node("trader", self.trader)
        workflow.add_node("risk_manager", self.risk_manager)
        
        # ?????
        workflow.set_entry_point("technical_analyst")
        
        # ???
        workflow.add_edge("technical_analyst", "trader")
        workflow.add_edge("trader", "risk_manager")
        workflow.add_edge("risk_manager", END)
        
        # ???
        if self.use_memory:
            memory = MemorySaver()
            return workflow.compile(checkpointer=memory)
        else:
            return workflow.compile()
    
    def analyze_and_trade(
        self,
        trade_date: Optional[str] = None,
        symbol: str = "BTC-USD",
    ) -> Dict[str, Any]:
        """
        ??BTC???????
        
        Args:
            trade_date: ???? (YYYY-MM-DD)????None?????
            symbol: BTC?????BTC-USD
            
        Returns:
            ???????????
        """
        if trade_date is None:
            trade_date = datetime.now().strftime("%Y-%m-%d")
        
        # ????????
        current_price_info = get_current_btc_price()
        
        # ?????
        initial_state = {
            "messages": [],
            "symbol": symbol,
            "trade_date": trade_date,
            "technical_report": "",
            "current_price_info": current_price_info,
            "trader_decision": "",
            "risk_assessment": "",
            "final_decision": "",
        }
        
        if self.debug:
            print(f"\n{'='*60}")
            print(f"BTC?????? - ????")
            print(f"{'='*60}")
            print(f"????: {trade_date}")
            print(f"???: {symbol}")
            print(f"????: {current_price_info}")
            print(f"{'='*60}\n")
        
        # ?????
        if self.debug:
            # ?????????
            final_state = None
            for chunk in self.graph.stream(initial_state):
                if chunk:
                    for node_name, node_state in chunk.items():
                        if self.debug:
                            print(f"\n[??: {node_name}]")
                            if "messages" in node_state and node_state["messages"]:
                                last_msg = node_state["messages"][-1]
                                if hasattr(last_msg, "content"):
                                    print(last_msg.content[:500] + "..." if len(last_msg.content) > 500 else last_msg.content)
                        final_state = node_state
        else:
            # ????
            final_state = self.graph.invoke(initial_state)
        
        # ??????
        final_decision = self._extract_final_decision(final_state)
        final_state["final_decision"] = final_decision
        
        # ????
        self._save_results(trade_date, symbol, final_state)
        
        return final_state
    
    def _extract_final_decision(self, state: Dict[str, Any]) -> str:
        """??????????"""
        risk_assessment = state.get("risk_assessment", "")
        trader_decision = state.get("trader_decision", "")
        
        # ??????????????
        if "?????????**??**" in risk_assessment or "?????????**??**" in risk_assessment:
            # ?????????????
            if "???????**??**" in trader_decision:
                return "??"
            elif "???????**??**" in trader_decision:
                return "??"
            elif "???????**??**" in trader_decision:
                return "??"
        
        if "?????????**??**" in risk_assessment:
            return "????"
        
        if "?????????**??**" in risk_assessment:
            return "????????"
        
        return "??"
    
    def _save_results(self, trade_date: str, symbol: str, state: Dict[str, Any]):
        """??????"""
        result_file = self.results_dir / f"{symbol}_{trade_date}_analysis.json"
        
        result_data = {
            "trade_date": trade_date,
            "symbol": symbol,
            "technical_report": state.get("technical_report", ""),
            "trader_decision": state.get("trader_decision", ""),
            "risk_assessment": state.get("risk_assessment", ""),
            "final_decision": state.get("final_decision", ""),
            "current_price_info": state.get("current_price_info", ""),
            "timestamp": datetime.now().isoformat(),
        }
        
        with open(result_file, "w", encoding="utf-8") as f:
            json.dump(result_data, f, ensure_ascii=False, indent=2)
        
        if self.debug:
            print(f"\n??????: {result_file}")
    
    def get_trading_summary(self, state: Dict[str, Any]) -> str:
        """??????"""
        summary = f"""
{'='*60}
BTC??????
{'='*60}
???: {state.get('symbol', 'BTC-USD')}
????: {state.get('trade_date', 'N/A')}

??????:
{state.get('current_price_info', 'N/A')}

????: {state.get('final_decision', '??')}

{'='*60}
??????:
{'='*60}
{state.get('technical_report', 'N/A')[:500]}...

{'='*60}
?????:
{'='*60}
{state.get('trader_decision', 'N/A')[:500]}...

{'='*60}
????:
{'='*60}
{state.get('risk_assessment', 'N/A')[:500]}...
{'='*60}
"""
        return summary


def main():
    """???"""
    import argparse
    
    parser = argparse.ArgumentParser(description="BTC??????")
    parser.add_argument(
        "--date",
        type=str,
        default=None,
        help="???? (YYYY-MM-DD)???????",
    )
    parser.add_argument(
        "--symbol",
        type=str,
        default="BTC-USD",
        help="????????BTC-USD",
    )
    parser.add_argument(
        "--provider",
        type=str,
        default="openai",
        choices=["openai", "anthropic"],
        help="LLM???",
    )
    parser.add_argument(
        "--model",
        type=str,
        default="gpt-4o-mini",
        help="????",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="??????",
    )
    parser.add_argument(
        "--memory",
        action="store_true",
        help="??????",
    )
    
    args = parser.parse_args()
    
    # ??????
    system = BTCTradingSystem(
        llm_provider=args.provider,
        model=args.model,
        debug=args.debug,
        use_memory=args.memory,
    )
    
    # ????
    result = system.analyze_and_trade(
        trade_date=args.date,
        symbol=args.symbol,
    )
    
    # ????
    print(system.get_trading_summary(result))
    
    return result


if __name__ == "__main__":
    main()
