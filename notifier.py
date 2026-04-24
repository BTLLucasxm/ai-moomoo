from __future__ import annotations

from typing import Any


def print_sector_report(sector_heat_list: list[dict[str, Any]]) -> None:
    print("\n【一、短线热门板块】")
    if not sector_heat_list:
        print("暂无可用板块热度结果。请检查行情数据是否正常。")
        return

    for index, item in enumerate(sector_heat_list, start=1):
        print(f"\n{index}. {item['sector']} | 热度评分：{item['hot_score']}")
        print(f"   股票：{', '.join(item.get('tickers', []))}")
        print(f"   平均涨跌幅：{item.get('avg_change_rate', 0)}% | 平均成交额：{item.get('avg_turnover', 0)}")
        print(f"   驱动类型：{'、'.join(item.get('drivers', []))}")
        print(f"   为什么热：{item.get('why_hot', '暂无说明')}")
        print(f"   主要风险：{item.get('risk', '需注意短线波动风险')}")


def print_candidates(candidates: list[dict[str, Any]]) -> None:
    print("\n【二、短线候选股票】")
    if not candidates:
        print("暂无候选股票。请检查行情数据或降低筛选门槛。")
        return

    for index, item in enumerate(candidates, start=1):
        print(f"\n{index}. {item['ticker']} | {item['sector']} | 评分：{item['score']} | 类型：{item['setup_type']}")
        print(f"   价格：{item['price']} | 涨跌幅：{item['change_rate']}% | 成交额：{item['turnover']}")
        print(f"   看多逻辑：{item['bullish_logic']}")
        print(f"   近端催化：{item['near_term_catalyst']}")
        print(f"   优势：{'；'.join(item.get('advantages', []))}")
        print(f"   劣势：{'；'.join(item.get('disadvantages', []))}")
        print(f"   最佳观察方式：{item['best_short_term_setup']}")
        print(f"   主要风险：{'；'.join(item.get('main_risks', []))}")

    print("\n【三、最终观察名单】")
    for index, item in enumerate(candidates[:5], start=1):
        print(f"{index}. {item['ticker']} - {item['sector']} - 评分 {item['score']} - {item['setup_type']}")

    print("\n【四、风险提醒】")
    print("这是短线候选分析，不是买入建议；当前版本未接入实时新闻和财报数据库。")
    print("追高股必须等回踩或确认；最终交易需要结合另一个技术策略程序进一步判断。")


def print_ai_report(ai_text: str | None) -> None:
    if not ai_text:
        print("\n【AI分析】未生成AI报告，以上为规则筛选结果。")
        return
    print("\n【AI分析报告】")
    print(ai_text)
