from __future__ import annotations

import yaml

from market_data import normalize_quote_fields


def _load_config() -> dict:
    with open("config.yaml", "r", encoding="utf-8") as file:
        return yaml.safe_load(file) or {}


def _print_value(row, field: str, label: str, suffix: str = "") -> None:
    value = row.get(field, "字段不存在")
    print(f"{label}：{value}{suffix}")


def main() -> None:
    print("【moomoo 行情连接测试】")
    try:
        from moomoo import OpenQuoteContext, RET_OK, SubType
    except Exception as exc:
        print(f"导入 moomoo-api 失败：{exc}")
        print("可能原因：未安装 moomoo-api。请先执行：pip install -r requirements.txt")
        return

    config = _load_config()
    symbols = config.get("symbols", [])
    host = config.get("moomoo", {}).get("host", "127.0.0.1")
    port = int(config.get("moomoo", {}).get("port", 11111))

    quote_ctx = None
    try:
        print(f"正在连接 OpenD：{host}:{port}")
        quote_ctx = OpenQuoteContext(host=host, port=port)
        print(f"准备订阅股票：{', '.join(symbols)}")

        ret, data = quote_ctx.subscribe(symbols, [SubType.QUOTE], subscribe_push=False)
        if ret != RET_OK:
            print(f"订阅行情失败：{data}")
            print("可能原因：OpenD未运行、端口错误、行情权限不足、股票代码格式错误、订阅参数兼容问题。")
            return

        ret, quote_df = quote_ctx.get_stock_quote(symbols)
        if ret != RET_OK:
            print(f"获取报价失败：{quote_df}")
            print("可能原因：订阅未成功、行情权限不足、股票代码无效、OpenD连接异常、moomoo-api参数兼容问题。")
            return

        if quote_df is None or quote_df.empty:
            print("获取报价成功但返回空数据。")
            print("可能原因：市场数据权限不足、股票代码格式错误、当前市场无报价或OpenD状态异常。")
            return

        original_columns = set(quote_df.columns)
        quote_df = normalize_quote_fields(quote_df)

        print("\n【字段兼容提示】")
        warnings = quote_df.attrs.get("warnings", [])
        if warnings:
            for warning in warnings:
                print(f"- {warning}")
        else:
            print("字段完整，未发现需要兼容处理的问题。")

        print("\n【报价结果】")
        for _, row in quote_df.iterrows():
            print("\n------------------------------")
            _print_value(row, "code", "代码")
            _print_value(row, "last_price", "最新价")
            _print_value(row, "open_price", "开盘价")
            _print_value(row, "high_price", "最高价")
            _print_value(row, "low_price", "最低价")
            _print_value(row, "volume", "成交量")
            _print_value(row, "turnover", "成交额")
            _print_value(row, "change_rate", "涨跌幅", "%")

        expected_fields = [
            "code",
            "last_price",
            "open_price",
            "high_price",
            "low_price",
            "volume",
            "turnover",
            "change_rate",
        ]
        missing = [field for field in expected_fields if field not in original_columns]
        if missing:
            print(f"\n提示：moomoo 原始返回结果缺少字段：{', '.join(missing)}")
            print("程序已做兼容处理，不会因为这些字段缺失而中断。")
    except Exception as exc:
        message = str(exc)
        if "CallClose" in message:
            print("OpenD 连接已正常关闭：on_disconnect reason=CallClose 可忽略。")
            return
        print(f"行情测试失败：{exc}")
        print("请检查：OpenD是否运行、端口是否为11111、市场数据权限是否有效、股票代码格式是否正确。")
    finally:
        if quote_ctx is not None:
            try:
                quote_ctx.close()
            except Exception as exc:
                if "CallClose" not in str(exc):
                    print(f"关闭 OpenD 连接时出现非致命提示：{exc}")


if __name__ == "__main__":
    main()
