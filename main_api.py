#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FastAPI + 简单前端页面：支持单次与批量请求
- 复用 text_plan_api.py 中的模块函数
- 单次请求：输入一个 query，返回请求与响应，并追加写入 result.json
- 批量请求：调用 run_batch，批量执行 query.txt，写入并返回 summary
"""

from pathlib import Path
import json
import time
from typing import Optional

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel

from text_plan_api import (
    DEFAULT_URL,
    DEFAULT_BASE,
    load_xtoken,
    load_queries,
    load_data_choose,
    build_payload,
    post_json,
    run_batch,
)

app = FastAPI(title="接口测试前端")

DEFAULT_XTOKEN_PATH = f"{DEFAULT_BASE}/xtoken"
DEFAULT_QUERIES_PATH = f"{DEFAULT_BASE}/query.txt"
DEFAULT_DATA_PATH = f"{DEFAULT_BASE}/data.py"
DEFAULT_OUT_PATH = f"{DEFAULT_BASE}/result.json"
INDEX_HTML_PATH = f"{DEFAULT_BASE}/index.html"

# 为前端提供默认展示值（可失败降级）
try:
    _DEFAULT_XTOKEN_VALUE = load_xtoken(DEFAULT_XTOKEN_PATH)
except Exception:
    _DEFAULT_XTOKEN_VALUE = ""
try:
    _DEFAULT_DATA_CHOOSE = load_data_choose(DEFAULT_DATA_PATH, 0, 0)
    _DEFAULT_DATA_JSON = json.dumps(_DEFAULT_DATA_CHOOSE, ensure_ascii=False, indent=2)
except Exception:
    _DEFAULT_DATA_JSON = '{\n  "records": []\n}'


class SingleRequest(BaseModel):
    query: str
    url: Optional[str] = None
    xtoken_path: Optional[str] = None
    data_path: Optional[str] = None
    data_idx: int = 0
    record_idx: int = 0
    out_path: Optional[str] = None
    # 新增：表单直填值（优先使用）
    xtoken: Optional[str] = None
    data_choose: Optional[dict] = None


class BatchRequest(BaseModel):
    url: Optional[str] = None
    xtoken_path: Optional[str] = None
    queries_path: Optional[str] = None
    data_path: Optional[str] = None
    data_idx: int = 0
    record_idx: int = 0
    out_path: Optional[str] = None
    limit: Optional[int] = None
    # 新增：表单直填值（优先使用）
    xtoken: Optional[str] = None
    data_choose: Optional[dict] = None
    queries_text: Optional[str] = None


def render_index_html() -> str:
    p = Path(INDEX_HTML_PATH)
    content = p.read_text(encoding="utf-8")
    return (
        content
        .replace("__DEFAULT_URL__", DEFAULT_URL)
        .replace("__DEFAULT_XTOKEN_PATH__", DEFAULT_XTOKEN_PATH)
        .replace("__DEFAULT_QUERIES_PATH__", DEFAULT_QUERIES_PATH)
        .replace("__DEFAULT_DATA_PATH__", DEFAULT_DATA_PATH)
        .replace("__DEFAULT_OUT_PATH__", DEFAULT_OUT_PATH)
        .replace("__DEFAULT_XTOKEN_VALUE__", _DEFAULT_XTOKEN_VALUE)
        .replace("__DEFAULT_DATA_JSON__", _DEFAULT_DATA_JSON)
    )


@app.get("/", response_class=HTMLResponse)
async def index():
    return HTMLResponse(content=render_index_html())


# 将单次请求结果追加写入 out_path（result.json）
def write_single_out(out_path: str, ctx: dict, entry: dict):
    p = Path(out_path)
    base_summary = {
        "mode": "single",
        "url": ctx.get("url"),
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "xtoken_file": ctx.get("xtoken_path"),
        "queries_file": None,
        "data_file": ctx.get("data_path"),
        "data_index": ctx.get("data_idx"),
        "record_index": ctx.get("record_idx"),
        "count": 0,
        "results": [],
    }
    if p.exists():
        try:
            summary = json.loads(p.read_text(encoding="utf-8"))
            if not isinstance(summary.get("results"), list):
                summary["results"] = []
        except Exception:
            summary = base_summary
    else:
        summary = base_summary

    summary["results"].append(entry)
    summary["count"] = len(summary["results"])
    p.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")


@app.post("/api/run_single")
async def api_run_single(payload: SingleRequest):
    url = payload.url or DEFAULT_URL
    xtoken_path = payload.xtoken_path or DEFAULT_XTOKEN_PATH
    data_path = payload.data_path or DEFAULT_DATA_PATH
    out_path = payload.out_path or DEFAULT_OUT_PATH

    try:
        xtoken = payload.xtoken or load_xtoken(xtoken_path)
        if payload.data_choose and isinstance(payload.data_choose, dict):
            data_choose = payload.data_choose
        else:
            data_choose = load_data_choose(data_path, payload.data_idx, payload.record_idx)
        req_body = build_payload(data_choose, payload.query, xtoken)
        status, body, elapsed_ms = post_json(url, req_body)
        entry = {
            "query": payload.query,
            "request": req_body,
            "response": {
                "status_code": status,
                "body": body,
                "elapsed_ms": round(elapsed_ms, 2),
            }
        }
        write_single_out(out_path, {
            "url": url,
            "xtoken_path": xtoken_path,
            "data_path": data_path,
            "data_idx": payload.data_idx,
            "record_idx": payload.record_idx,
        }, entry)
        return JSONResponse(content={"ok": True, "result": entry, "out_path": out_path})
    except Exception as e:
        return JSONResponse(status_code=500, content={"ok": False, "error": str(e)})


@app.post("/api/run_batch")
async def api_run_batch(payload: BatchRequest):
    url = payload.url or DEFAULT_URL
    xtoken_path = payload.xtoken_path or DEFAULT_XTOKEN_PATH
    queries_path = payload.queries_path or DEFAULT_QUERIES_PATH
    data_path = payload.data_path or DEFAULT_DATA_PATH
    out_path = payload.out_path or DEFAULT_OUT_PATH

    try:
        # 构造 queries 列表：优先使用表单文本
        if payload.queries_text and payload.queries_text.strip():
            raw_lines = payload.queries_text.splitlines()
            queries = [l.strip() for l in raw_lines if l.strip()]
        else:
            queries = load_queries(queries_path, payload.limit)
        if payload.limit is not None:
            queries = queries[:payload.limit]

        # 构造 xtoken 与 data_choose：优先使用表单值
        xtoken = payload.xtoken or load_xtoken(xtoken_path)
        if payload.data_choose and isinstance(payload.data_choose, dict):
            data_choose = payload.data_choose
        else:
            data_choose = load_data_choose(data_path, payload.data_idx, payload.record_idx)

        # 执行批量请求
        results = []
        for q in queries:
            req_body = build_payload(data_choose, q, xtoken)
            status, body, elapsed_ms = post_json(url, req_body)
            results.append({
                "query": q,
                "request": req_body,
                "response": {
                    "status_code": status,
                    "body": body,
                    "elapsed_ms": round(elapsed_ms, 2),
                }
            })

        summary = {
            "url": url,
            "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "xtoken_file": xtoken_path,
            "queries_file": queries_path,
            "data_file": data_path,
            "data_index": payload.data_idx,
            "record_index": payload.record_idx,
            "count": len(results),
            "results": results,
        }
        Path(out_path).write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        return JSONResponse(content={"ok": True, "summary": summary, "out_path": out_path})
    except Exception as e:
        return JSONResponse(status_code=500, content={"ok": False, "error": str(e)})