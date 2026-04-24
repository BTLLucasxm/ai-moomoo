from __future__ import annotations

import argparse

import yaml

from ai_analyzer import generate_ai_report, get_ai_provider
from market_data import MoomooMarketData
from notifier import print_ai_report, print_candidates, print_sector_report
from sector_heat import analyze_sector_heat
from stock_screener import screen_candidates


def load_config(path: str = "config.yaml") -> dict:
    with open(path, "r", encoding="utf-8") as file:
        return yaml.safe_load(file) or {}


def run_once() -> None:
    config = load_config()
    symbols = config.get("symbols", [])
    moomoo_config = config.get("moomoo", {})
    openai_config = config.get("openai", {})
    analysis_config = config.get("analysis", {})
    max_candidates = int(analysis_config.get("max_candidates", 5))
    max_candidates = max(5, min(10, max_candidates))

    market_data = None
    try:
        print("【短线热门板块 / 股票候选分析器】")
        print("正在读取行情数据，仅进行候选分析，不包含自动交易。")
        print(f"当前AI提供方：{get_ai_provider()}")
        market_data = MoomooMarketData(
            host=moomoo_config.get("host", "127.0.0.1"),
            port=int(moomoo_config.get("port", 11111)),
        )
        quotes_df = market_data.get_quotes(symbols)
    except RuntimeError as exc:
        print(f"程序停止：{exc}")
        print("请先确认 moomoo OpenD 已启动，端口为 11111，并运行 python quote_test.py 做连接测试。")
        return
    finally:
        if market_data is not None:
            market_data.close()

    sector_heat_list = analyze_sector_heat(quotes_df)
    candidates = screen_candidates(
        quotes_df,
        sector_heat_list,
        max_candidates=max_candidates,
    )
    ai_text = generate_ai_report(
        sector_heat_list,
        candidates,
        model=openai_config.get("model", "gpt-5.4"),
    )

    print_sector_report(sector_heat_list)
    print_candidates(candidates)
    print_ai_report(ai_text)


def main() -> None:
    parser = argparse.ArgumentParser(description="短线热门板块 / 股票候选分析器")
    parser.add_argument("--once", action="store_true", help="运行一次扫描后退出")
    args = parser.parse_args()

    if not args.once:
        print("当前版本只支持单次运行。请使用：python main.py --once")
        return

    run_once()


if __name__ == "__main__":
    main()
