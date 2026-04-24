from __future__ import annotations

from typing import Any

import pandas as pd

from market_data import normalize_quote_fields
from sector_config import AI_RELATED_SECTORS, sector_driver_map, sector_map


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        if pd.isna(value):
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _clip_score(value: float) -> int:
    return int(max(0, min(100, round(value))))


def _setup_type(change_rate: float, sector_score: int, has_data: bool) -> str:
    if not has_data:
        return "仅观察"
    if change_rate >= 8:
        return "等回踩"
    if sector_score >= 70 and 1.0 <= change_rate < 8:
        return "追强"
    if -1.0 <= change_rate < 1.0 and sector_score >= 60:
        return "财报前观察"
    return "仅观察"


def screen_candidates(
    quotes_df: pd.DataFrame,
    sector_heat_list: list[dict[str, Any]],
    max_candidates: int = 5,
) -> list[dict[str, Any]]:
    if quotes_df is None or quotes_df.empty:
        return []

    quotes_df = normalize_quote_fields(quotes_df)
    sector_scores = {item["sector"]: int(item.get("hot_score", 0)) for item in sector_heat_list}
    max_turnover = max(_safe_float(quotes_df.get("turnover", pd.Series([0])).max()), 1.0)
    candidates: list[dict[str, Any]] = []

    for _, row in quotes_df.iterrows():
        ticker = str(row.get("code", "")).strip()
        sector = sector_map.get(ticker)
        if not ticker or sector is None:
            continue

        price = _safe_float(row.get("last_price"))
        change_rate = _safe_float(row.get("change_rate"))
        turnover = max(0.0, _safe_float(row.get("turnover")))
        has_data = price > 0
        sector_score = sector_scores.get(sector, 0)

        score = sector_score * 0.45
        score += max(0.0, min(22.0, (change_rate + 1.0) * 4.0))
        score += min(18.0, turnover / max_turnover * 18.0)
        if sector in AI_RELATED_SECTORS:
            score += 8.0
        if ticker == "US.TSLA":
            score -= 8.0
        if change_rate >= 8.0:
            score -= 8.0
        if not has_data:
            score -= 20.0

        setup = _setup_type(change_rate, sector_score, has_data)
        drivers = sector_driver_map.get(sector, [])
        chase_warning = (
            "涨幅偏大，短线不宜把单日强势直接当作低风险机会。"
            if change_rate >= 8
            else "涨幅未明显过热，仍需等待价格确认和市场环境配合。"
        )

        candidates.append(
            {
                "ticker": ticker,
                "sector": sector,
                "price": round(price, 2),
                "change_rate": round(change_rate, 2),
                "turnover": round(turnover, 2),
                "score": _clip_score(score),
                "setup_type": setup,
                "bullish_logic": f"{ticker} 属于{sector}，当前候选逻辑来自板块热度、个股涨跌幅和成交活跃度共振。",
                "near_term_catalyst": "、".join(drivers) if drivers else "当前版本未接入实时新闻和财报数据库，仅基于行情热度和板块主题推断。",
                "advantages": [
                    f"所在板块热度评分为 {sector_score}",
                    "成交额相对活跃" if turnover > 0 else "成交额数据不足，需人工复核",
                    "具备AI主题加分" if sector in AI_RELATED_SECTORS else "具备高beta弹性，但需要控制波动",
                ],
                "disadvantages": [
                    chase_warning,
                    "当前版本无法验证实时新闻、财报日期和机构资金流",
                    "若大盘风险偏好下降，短线热度可能失效",
                ],
                "best_short_term_setup": (
                    "适合观察强势延续，但不提供具体买卖点；若已明显拉升，应等待回踩或确认。"
                    if setup in {"追强", "等回踩"}
                    else "适合放入观察名单，等待板块热度、财报信息或价格行为进一步确认。"
                ),
                "main_risks": [
                    "追高回撤风险",
                    "催化因素未经实时新闻或财报数据库验证",
                    "市场风险偏好变化导致板块轮动",
                    "单只股票数据缺失或延迟可能影响评分",
                ],
            }
        )

    candidates.sort(key=lambda item: item["score"], reverse=True)
    return candidates[:max_candidates]
