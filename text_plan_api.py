#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
接口测试脚本（模块化）：
- 从文件读取 xtoken（xtoken）
- 从文本读取查询模板列表（query.txt），批量测试
- 从 data.py 读取数据，支持选择 data 与 records 索引
- 发送 POST 请求到指定 URL
- 将请求与返回保存到 result.json
使用示例：
python text_plan_api.py \
  --url http://10.224.28.80:10103/api/v1/multi_chat/multi_chat_agent_prd \
  --xtoken-path /Users/bws/code25/manim_learn/1022_test_all_plan/xtoken \
  --queries-path /Users/bws/code25/manim_learn/1022_test_all_plan/query.txt \
  --data-path /Users/bws/code25/manim_learn/1022_test_all_plan/data.py \
  --data-idx 0 --record-idx 0 \
  --out-path /Users/bws/code25/manim_learn/1022_test_all_plan/result.json
"""

import argparse
import json
import time
from pathlib import Path
import runpy

try:
    import requests  # 更易用
except Exception:  # 回退到 urllib
    requests = None
    import urllib.request
    import urllib.error

DEFAULT_URL = "http://10.224.28.80:10103/api/v1/multi_chat/multi_chat_agent_prd"
DEFAULT_BASE = "/Users/bws/code25/manim_learn/1022_test_all_plan"


def load_xtoken(path: str) -> str:
    p = Path(path)
    return p.read_text(encoding="utf-8").strip()


def load_queries(path: str, limit: int | None = None) -> list[str]:
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    queries = [l.strip() for l in lines if l.strip()]
    return queries[:limit] if limit else queries


def load_data_choose(path: str, data_idx: int = 0, record_idx: int = 0) -> dict:
    ns = runpy.run_path(path)
    data = ns.get("data")
    if not isinstance(data, list) or not data:
        raise ValueError("data.py 中的变量 data 格式不正确或为空")
    chosen = data[data_idx]
    records = chosen.get("records")
    if not isinstance(records, list) or not records:
        raise ValueError("data[data_idx]['records'] 格式不正确或为空")
    one = records[record_idx]
    return {"records": [one]}


def build_payload(data_choose: dict, query_template: str, xtoken: str,
                  conversation_id: str = "", state: int = 1) -> dict:
    return {
        "data_choose": data_choose,
        "query_template": query_template,
        "conversation_id": conversation_id,
        "xtoken": xtoken,
        "state": state,
    }


def post_json(url: str, payload: dict, timeout: int = 60) -> tuple[int, dict | str, float]:
    start = time.time()
    headers = {"accept": "application/json", "Content-Type": "application/json"}
    try:
        if requests:
            resp = requests.post(url, headers=headers, json=payload, timeout=timeout)
            elapsed = (time.time() - start) * 1000
            try:
                body = resp.json()
            except Exception:
                body = resp.text
            return resp.status_code, body, elapsed
        else:
            req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                elapsed = (time.time() - start) * 1000
                text = resp.read().decode("utf-8")
                try:
                    body = json.loads(text)
                except Exception:
                    body = text
                status = getattr(resp, 'status', 200)
                return status, body, elapsed
    except Exception as e:
        elapsed = (time.time() - start) * 1000
        return 0, f"ERROR: {e}", elapsed


def run_batch(url: str, xtoken_path: str, queries_path: str, data_path: str,
              data_idx: int, record_idx: int, out_path: str, limit: int | None = None) -> dict:
    xtoken = load_xtoken(xtoken_path)
    queries = load_queries(queries_path, limit)
    data_choose = load_data_choose(data_path, data_idx, record_idx)

    results = []
    for q in queries:
        payload = build_payload(data_choose, q, xtoken)
        status, body, elapsed_ms = post_json(url, payload)
        results.append({
            "query": q,
            "request": payload,
            "response": {
                "status_code": status,
                "body": body,
                "elapsed_ms": round(elapsed_ms, 2),
            }
        })

    summary = {
        "url": url,
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "xtoken_file": str(xtoken_path),
        "queries_file": str(queries_path),
        "data_file": str(data_path),
        "data_index": data_idx,
        "record_index": record_idx,
        "count": len(results),
        "results": results,
    }

    Path(out_path).write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


def parse_args():
    ap = argparse.ArgumentParser(description="批量接口测试脚本")
    ap.add_argument("--url", default=DEFAULT_URL)
    ap.add_argument("--xtoken-path", default=f"{DEFAULT_BASE}/xtoken")
    ap.add_argument("--queries-path", default=f"{DEFAULT_BASE}/query.txt")
    ap.add_argument("--data-path", default=f"{DEFAULT_BASE}/data.py")
    ap.add_argument("--out-path", default=f"{DEFAULT_BASE}/result.json")
    ap.add_argument("--data-idx", type=int, default=0, help="选择 data 的索引")
    ap.add_argument("--record-idx", type=int, default=0, help="选择 records 的索引")
    ap.add_argument("--limit", type=int, default=None, help="仅测试前 N 条 query")
    return ap.parse_args()


def main():
    args = parse_args()
    summary = run_batch(
        url=args.url,
        xtoken_path=args.xtoken_path,
        queries_path=args.queries_path,
        data_path=args.data_path,
        data_idx=args.data_idx,
        record_idx=args.record_idx,
        out_path=args.out_path,
        limit=args.limit,
    )
    print(f"已保存结果到: {args.out_path}")
    print(f"共测试 {summary['count']} 条 query")


if __name__ == "__main__":
    main()