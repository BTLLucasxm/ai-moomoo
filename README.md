# 短线热门板块 / 股票候选分析器

`sector-stock-screener` 是 “Short-term Lobster Pro” 的第一个模块，用于分析当前热门板块和短线候选股票。

它只做候选筛选和分析，不自动交易，不下单，不调用 moomoo 交易 API，不提供精确买入/卖出点。

## 功能范围

- 分析哪些板块当前较热。
- 筛选适合短线观察的股票。
- 评估未来几天到 1-2 周的短线动量候选。
- 输出每只候选股票的看多逻辑、潜在催化、优势、劣势、最佳观察方式和风险。
- 如配置 `OPENAI_API_KEY`，生成中文 AI 分析报告。
- 如未配置 `OPENAI_API_KEY`，程序不会崩溃，仍会输出规则筛选结果。

## 不做什么

- 不自动交易。
- 不调用任何 moomoo 交易 API。
- 不下单。
- 不提供精确买入价、卖出价或仓位建议。
- 不包含 5 分钟 K 线交易策略。
- 不包含 EMA / MACD / KDJ 入场策略。
- 不承诺盈利。
- 不作为长期投资工具。

## Windows + PyCharm 运行方式

1. 用 PyCharm 打开 `sector-stock-screener` 文件夹。

2. 创建虚拟环境，建议 Python 3.10 或 3.11。

3. 安装依赖：

```bash
pip install -r requirements.txt
```

4. 启动 moomoo OpenD。

5. 确认 OpenD 地址和端口：

```text
host: 127.0.0.1
port: 11111
```

6. 先测试行情连接：

```bash
python quote_test.py
```

7. 如果 `quote_test.py` 成功，再运行主程序：

```bash
python main.py --once
```

## 配置 OPENAI_API_KEY

方式一：系统环境变量中配置：

```text
OPENAI_API_KEY=你的 key
```

方式二：复制 `.env.example` 为 `.env`，然后填写：

```text
OPENAI_API_KEY=your_openai_api_key_here
```

如果没有配置 `OPENAI_API_KEY`，程序会显示：

```text
AI分析跳过：未配置 OPENAI_API_KEY。以下为规则筛选结果。
```

这不是错误，规则筛选仍会继续输出。

## 常见错误

### OpenD 未运行

现象：连接失败、无法获取报价。

处理：先启动 moomoo OpenD，再运行：

```bash
python quote_test.py
```

### 端口错误

现象：连接 `127.0.0.1:11111` 失败。

处理：检查 OpenD 配置端口是否为 `11111`，或修改 `config.yaml` 中的端口。

### 市场数据权限不足

现象：订阅成功但无报价，或 `get_stock_quote` 返回权限相关错误。

处理：确认 moomoo 账号已订阅对应市场的实时行情权限。

### 股票代码格式错误

现象：订阅失败或无数据。

处理：美股代码应使用类似 `US.AMD`、`US.NVDA` 的格式。

### 缺少 OPENAI_API_KEY

现象：AI 报告跳过。

处理：如需要 AI 中文报告，请配置 `.env` 或系统环境变量。若只需要规则筛选，可以忽略。

### get_stock_quote 返回 no data

可能原因：

- OpenD 未完全连接成功。
- 行情权限不足。
- 股票代码无效。
- 当前市场状态导致报价字段为空。
- 订阅未成功。
- moomoo-api 版本和参数存在兼容差异。

建议先运行：

```bash
python quote_test.py
```

并把完整中文错误信息发回来排查。

## 输出说明

主程序会输出：

- 热门板块分析。
- 短线候选股票分析。
- 最终观察名单。
- 风险提醒。
- 可选的 AI 中文分析报告。

## 重要声明

本项目只分析短线热门板块和股票候选，不提供精确入场/出场点。

精确入场/出场策略将由另一个独立的 “reusable strategy framework” 项目处理。

当前版本未接入实时新闻和财报数据库，催化因素基于行情热度、板块映射和主题逻辑推断，不能当作已验证事实。
