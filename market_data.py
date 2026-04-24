from __future__ import annotations

from typing import Any, Iterable

import pandas as pd


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        if pd.isna(value):
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _calc_change_rate(row: pd.Series) -> tuple[float, str | None]:
    last_price = _safe_float(row.get("last_price"))
    prev_close = _safe_float(row.get("prev_close"))
    open_price = _safe_float(row.get("open_price"))

    if last_price > 0 and prev_close > 0:
        return (last_price - prev_close) / prev_close * 100, None
    if last_price > 0 and open_price > 0:
        return (
            (last_price - open_price) / open_price * 100,
            "未返回 change_rate 和 prev_close，已用 last_price 与 open_price 近似计算涨跌幅。",
        )
    return 0.0, "无法计算 change_rate：缺少 change_rate、prev_close 或有效 open_price，已填 0。"


def normalize_quote_fields(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize moomoo quote fields and keep warnings in Chinese."""
    if df is None or df.empty:
        return pd.DataFrame()

    normalized = df.copy()
    warnings: list[str] = []

    base_columns = ["code", "last_price", "open_price", "high_price", "low_price", "volume", "turnover"]
    for column in base_columns:
        if column not in normalized.columns:
            normalized[column] = 0 if column != "code" else ""
            warnings.append(f"moomoo 返回结果缺少 {column} 字段，已填默认值。")

    if "turnover" not in df.columns:
        normalized["turnover"] = 0
        warnings.append("moomoo 返回结果缺少 turnover 字段，已填 0。")

    if "change_rate" not in normalized.columns:
        calculated_rates = []
        row_warnings: set[str] = set()
        for _, row in normalized.iterrows():
            value, warning = _calc_change_rate(row)
            calculated_rates.append(value)
            if warning:
                row_warnings.add(warning)
        normalized["change_rate"] = calculated_rates
        if "prev_close" in normalized.columns:
            warnings.append("moomoo 返回结果缺少 change_rate 字段，已优先用 last_price 和 prev_close 计算。")
        warnings.extend(sorted(row_warnings))
    else:
        normalized["change_rate"] = normalized["change_rate"].apply(_safe_float)

    numeric_columns = ["last_price", "open_price", "high_price", "low_price", "volume", "turnover", "change_rate"]
    for column in numeric_columns:
        normalized[column] = normalized[column].apply(_safe_float)

    normalized.attrs["warnings"] = list(dict.fromkeys(warnings))
    return normalized


class MoomooMarketData:
    """Read-only quote client for moomoo OpenD."""

    def __init__(self, host: str, port: int):
        self.host = host
        self.port = int(port)
        self.quote_ctx = None
        try:
            from moomoo import OpenQuoteContext

            self.quote_ctx = OpenQuoteContext(host=self.host, port=self.port)
        except Exception as exc:
            raise RuntimeError(
                "连接 moomoo OpenD 失败：请确认 OpenD 已启动、端口正确，且本机允许连接。"
                f"原始错误：{exc}"
            ) from exc

    def get_quotes(self, symbols: Iterable[str]) -> pd.DataFrame:
        symbols = [symbol.strip() for symbol in symbols if str(symbol).strip()]
        if not symbols:
            raise RuntimeError("股票列表为空：请在 config.yaml 中配置 symbols。")

        try:
            from moomoo import RET_OK, SubType
        except Exception as exc:
            raise RuntimeError(f"导入 moomoo-api 失败：请确认已安装 moomoo-api。原始错误：{exc}") from exc

        try:
            ret, data = self.quote_ctx.subscribe(symbols, [SubType.QUOTE], subscribe_push=False)
            if ret != RET_OK:
                raise RuntimeError(
                    "订阅行情失败：可能原因包括市场数据权限不足、股票代码格式错误、OpenD连接异常，"
                    f"或 moomoo-api 参数兼容问题。返回信息：{data}"
                )

            ret, quote_df = self.quote_ctx.get_stock_quote(symbols)
            if ret != RET_OK:
                raise RuntimeError(
                    "获取报价失败：可能原因包括行情权限不足、代码无效、订阅未生效或 OpenD 异常。"
                    f"返回信息：{quote_df}"
                )

            if quote_df is None or quote_df.empty:
                raise RuntimeError("获取报价成功但无数据：请检查代码格式、行情权限和当前市场状态。")

            return normalize_quote_fields(quote_df)
        except RuntimeError:
            raise
        except Exception as exc:
            message = str(exc)
            if "CallClose" in message:
                raise RuntimeError("OpenD 连接已正常关闭。如发生在程序退出阶段，可忽略该日志。") from exc
            raise RuntimeError(
                "读取行情时发生异常：请确认 OpenD 正在运行、端口正确、行情权限有效，"
                f"并检查 moomoo-api 版本兼容性。原始错误：{exc}"
            ) from exc

    def close(self) -> None:
        if self.quote_ctx is not None:
            try:
                self.quote_ctx.close()
            except Exception as exc:
                if "CallClose" not in str(exc):
                    pass
