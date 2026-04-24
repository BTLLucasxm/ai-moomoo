from __future__ import annotations

from typing import Any

import pandas as pd

from market_data import normalize_quote_fields
from sector_config import AI_RELATED_SECTORS, sector_description_map, sector_driver_map, sector_map


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        if pd.isna(value):
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _clip_score(value: float) -> int:
    return int(max(0, min(100, round(value))))


def analyze_sector_heat(quotes_df: pd.DataFrame) -> list[dict[str, Any]]:
    if quotes_df is None or quotes_df.empty:
        return []

    quotes_df = normalize_quote_fields(quotes_df)
    rows = []
    for _, row in quotes_df.iterrows():
        code = str(row.get("code", "")).strip()
        sector = sector_map.get(code, "未分类")
        if sector == "未分类":
            continue
        rows.append(
            {
                "code": code,
                "sector": sector,
                "change_rate": _safe_float(row.get("change_rate")),
                "turnover": max(0.0, _safe_float(row.get("turnover"))),
            }
        )

    if not rows:
        return []

    normalized_df = pd.DataFrame(rows)
    max_turnover = max(float(normalized_df["turnover"].max()), 1.0)
    sector_results: list[dict[str, Any]] = []

    for sector, group in normalized_df.groupby("sector"):
        avg_change_rate = float(group["change_rate"].mean())
        avg_turnover = float(group["turnover"].mean())
        rising_ratio = float((group["change_rate"] > 0).mean())
        turnover_score = min(25.0, (avg_turnover / max_turnover) * 25.0)
        change_score = max(0.0, min(35.0, (avg_change_rate + 2.0) * 7.0))
        breadth_score = rising_ratio * 25.0
        theme_bonus = 12.0 if sector in AI_RELATED_SECTORS else 4.0
        hot_score = _clip_score(change_score + turnover_score + breadth_score + theme_bonus)
        description = sector_description_map.get(sector, {})

        sector_results.append(
            {
                "sector": sector,
                "tickers": group["code"].tolist(),
                "avg_change_rate": round(avg_change_rate, 2),
                "avg_turnover": round(avg_turnover, 2),
                "hot_score": hot_score,
                "drivers": sector_driver_map.get(sector, []),
                "why_hot": description.get("why_hot", "当前板块热度主要来自报价强度、成交额和板块内上涨家数。"),
                "risk": description.get("risk", "短线热度可能快速变化，需要控制追高和消息面不确定性风险。"),
            }
        )

    return sorted(sector_results, key=lambda item: item["hot_score"], reverse=True)
