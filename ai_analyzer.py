from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv


DEFAULT_OPENAI_MODEL = "gpt-5.4"
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"
DEFAULT_AI_PROVIDER = "gemini"
_ENV_LOADED = False


def load_ai_environment() -> None:
    global _ENV_LOADED
    if _ENV_LOADED:
        return

    local_env = Path(__file__).resolve().with_name(".env")
    if local_env.exists():
        load_dotenv(dotenv_path=local_env, override=False)
    load_dotenv(override=False)
    _ENV_LOADED = True


def get_ai_provider() -> str:
    load_ai_environment()
    return os.getenv("AI_PROVIDER", DEFAULT_AI_PROVIDER).strip().lower() or DEFAULT_AI_PROVIDER


def _fallback_message(provider: str, reason: str) -> str:
    return f"AI分析跳过：{provider} {reason}。以下为规则筛选结果。"


def _compact_sector(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "sector": item.get("sector"),
        "hot_score": item.get("hot_score"),
        "tickers": item.get("tickers", []),
        "avg_change_rate": item.get("avg_change_rate"),
        "avg_turnover": item.get("avg_turnover"),
        "drivers": item.get("drivers", []),
        "why_hot": item.get("why_hot"),
        "risk": item.get("risk"),
    }


def _compact_candidate(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "ticker": item.get("ticker"),
        "sector": item.get("sector"),
        "score": item.get("score"),
        "setup_type": item.get("setup_type"),
        "price": item.get("price"),
        "change_rate": item.get("change_rate"),
        "turnover": item.get("turnover"),
        "bullish_logic": item.get("bullish_logic"),
        "near_term_catalyst": item.get("near_term_catalyst"),
        "advantages": item.get("advantages", []),
        "disadvantages": item.get("disadvantages", []),
        "best_short_term_setup": item.get("best_short_term_setup"),
        "main_risks": item.get("main_risks", []),
    }


def _summarize_for_ai(
    sector_heat_list: list[dict[str, Any]],
    candidates: list[dict[str, Any]],
) -> dict[str, Any]:
    return {
        "top_sectors": [_compact_sector(item) for item in sector_heat_list[:10]],
        "top_candidates": [_compact_candidate(item) for item in candidates[:10]],
        "notes": [
            "数据来自规则筛选后的板块热度和股票候选结果。",
            "当前版本未接入实时新闻和财报数据库。",
            "AI只能基于这些摘要做中文分析，不得编造外部事实。",
        ],
    }


def _build_prompt(summary: dict[str, Any]) -> str:
    return f"""
你是短线交易辅助分析器，只能基于用户提供的结构化行情热度、板块映射和规则筛选摘要做中文分析。
禁止编造实时新闻、财报日期、订单、评级、资金流或内幕信息。
必须明确写出：当前版本未接入实时新闻和财报数据库，催化因素基于行情热度、板块映射和主题逻辑推断。
不要给出精确买入价、卖出价、仓位建议或盈利承诺。
最终输出必须全部使用中文。

请严格使用以下中文结构输出：

【短线热门板块 / 股票候选分析】
一、当前热门板块排序
每个板块包含：
- 板块名称
- 热度评分
- 市场关注点
- 为什么热
- 主要驱动类型
- 主要风险

二、短线候选股票
每只股票使用以下结构：
* 股票 / Ticker
* 热门板块
* 看多逻辑
* 近端催化
* 优势
* 劣势
* 最佳短线观察方式
* 主要风险

三、最终观察名单
按优先级输出 3-5 只股票：
1.
2.
3.

四、使用提醒
必须包含：
- 这是短线候选分析，不是买入建议；
- 没有接入新闻/财报前，不要把催化因素当作已验证事实；
- 追高股必须等回踩或确认；
- 最终交易需要结合另一个技术策略程序进一步判断。

规则筛选摘要：
{json.dumps(summary, ensure_ascii=False, indent=2)}
""".strip()


def _generate_openai_report(prompt: str, model: str) -> str:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return _fallback_message("OpenAI", "未配置 OPENAI_API_KEY")

    try:
        from openai import OpenAI

        client = OpenAI(api_key=api_key)
        response = client.responses.create(
            model=model,
            input=prompt,
        )
        text = getattr(response, "output_text", None)
        if text:
            return text.strip()
        return _fallback_message("OpenAI", "返回为空")
    except Exception as exc:
        return _fallback_message("OpenAI", f"调用失败：{exc}")


def _generate_gemini_report(prompt: str, model: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return _fallback_message("Gemini", "未配置 GEMINI_API_KEY")

    try:
        import google.generativeai as genai
    except ImportError:
        return _fallback_message("Gemini", "缺少 google-generativeai SDK，请先安装后再使用 Gemini")

    try:
        genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
        model_client = genai.GenerativeModel(model)
        response = model_client.generate_content(prompt)
        text = getattr(response, "text", None)
        if text:
            return text.strip()
        return _fallback_message("Gemini", "返回为空")
    except Exception as exc:
        return _fallback_message("Gemini", f"调用失败，可能是 API Key 无效、限流或额度不足：{exc}")


def generate_ai_report(
    sector_heat_list: list[dict[str, Any]],
    candidates: list[dict[str, Any]],
    model: str = DEFAULT_OPENAI_MODEL,
) -> str:
    provider = get_ai_provider()
    summary = _summarize_for_ai(sector_heat_list, candidates)
    prompt = _build_prompt(summary)

    if provider == "gemini":
        gemini_model = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL
        return _generate_gemini_report(prompt, gemini_model)

    if provider == "openai":
        return _generate_openai_report(prompt, model)

    return _fallback_message(provider or "AI", "AI_PROVIDER 仅支持 openai 或 gemini")
