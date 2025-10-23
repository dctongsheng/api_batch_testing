# text_plan_api.py 使用指引

本指引基于 `text_plan_api.py` 的功能，说明如何读取 `xtoken`、`query.txt` 与 `data.py`，批量或按数量进行接口测试，并将请求与返回保存到 `result.json`。

## 概述
- 从文件读取 `xtoken`（令牌）
- 从 `query.txt` 读取多条问题进行批量测试
- 从 `data.py` 读取数据源，支持选择 `data` 与 `records` 的索引
- 发起 POST 请求到指定 URL，并记录请求与返回
- 将结果保存为结构化的 `result.json`

## 环境准备
- Python：建议 `3.9+`
- 依赖：可选安装 `requests`（无则自动回退到 `urllib`）
- 网络：能够访问接口 `http://10.224.28.80:10103/api/v1/multi_chat/multi_chat_agent_prd`
- 目录准备：
  - `xtoken`：令牌文件，一行内容
  - `query.txt`：每行一个问题，空行自动忽略
  - `data.py`：包含变量 `data`，其结构中含有 `records` 字段（示例同项目内）

## 快速开始
在项目目录下直接运行（已设置默认路径）：

```
python text_plan_api.py
```

常用示例：

- 指定 `records` 第 0 项，批量跑全部 `query.txt`：
```
python text_plan_api.py --data-idx 0 --record-idx 0
```

- 仅测试前 5 条问题：
```
python text_plan_api.py --limit 5
```

- 指定自定义输出文件：
```
python text_plan_api.py --out-path /Users/bws/code25/manim_learn/1022_test_all_plan/result.json
```

- 覆盖接口地址（可选）：
```
python text_plan_api.py --url http://10.224.28.80:10103/api/v1/multi_chat/multi_chat_agent_prd
```

## 参数说明
- `--url` 接口地址，默认：`http://10.224.28.80:10103/api/v1/multi_chat/multi_chat_agent_prd`
- `--xtoken-path` 令牌文件路径，默认：`/Users/bws/code25/manim_learn/1022_test_all_plan/xtoken`
- `--queries-path` 问题列表路径，默认：`/Users/bws/code25/manim_learn/1022_test_all_plan/query.txt`
- `--data-path` 数据文件路径，默认：`/Users/bws/code25/manim_learn/1022_test_all_plan/data.py`
- `--out-path` 输出结果路径，默认：`/Users/bws/code25/manim_learn/1022_test_all_plan/result.json`
- `--data-idx` 选择 `data` 的索引（默认 0）
- `--record-idx` 选择 `records` 的索引（默认 0）
- `--limit` 仅测试前 N 条问题（默认全部）

## 批量与单次控制
- 批量：使用 `query.txt` 中的所有非空行（或用 `--limit` 限定前 N 条）
- 单次：如需单次测试，建议在 `query.txt` 中仅保留一行或使用 `--limit 1`

如需更灵活的单次请求前端交互，可使用 `main_api.py` 启动本地服务并访问 `http://localhost:8000/`。

## 输出结果
输出文件 `result.json` 的结构示例（简化）：

```json
{
  "url": "http://10.224.28.80:10103/api/v1/multi_chat/multi_chat_agent_prd",
  "created_at": "2025-10-23 12:34:56",
  "xtoken_file": "/Users/bws/code25/manim_learn/1022_test_all_plan/xtoken",
  "queries_file": "/Users/bws/code25/manim_learn/1022_test_all_plan/query.txt",
  "data_file": "/Users/bws/code25/manim_learn/1022_test_all_plan/data.py",
  "data_index": 0,
  "record_index": 0,
  "count": 3,
  "results": [
    {
      "query": "帮我进行富集分析",
      "request": { "data_choose": { "records": [/*...*/] }, "query_template": "帮我进行富集分析", "xtoken": "***", "state": 1 },
      "response": { "status_code": 200, "body": {/* 返回体 */}, "elapsed_ms": 123.45 }
    }
  ]
}
```

- `results[*].request` 为本次请求的完整载荷（含 `data_choose`、`query_template`、`xtoken`、`state`）
- `results[*].response` 为返回的状态码、返回体与耗时（毫秒）

## 常见问题
- 找不到文件：请确认 `xtoken`、`query.txt`、`data.py` 路径与内容存在；可通过参数覆盖默认路径。
- `data.py` 结构错误：需确保存在 `data` 变量，且 `data[idx]['records']` 为非空列表。
- 令牌过期/无效：更新 `xtoken` 文件内容为新的令牌字符串。
- 请求失败（超时/网络）：检查网络连通性与接口地址；必要时增大脚本内部 `timeout（默认 60s）`
- 未安装 `requests`：脚本会自动回退到 `urllib`；如需更友好的报错与功能，建议 `pip install requests`

## 附：一键示例（全部默认路径）
```
python /Users/bws/code25/manim_learn/1022_test_all_plan/text_plan_api.py
```

执行后可在 `result.json` 查看汇总结果与每条请求的请求体与返回体。