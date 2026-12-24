"""claim-data MCP サーバー（stdio・読み取り専用・Python 標準ライブラリのみ）。

Azure がなくても、プラグインを読み込んだエージェント（GitHub Copilot など）から
苦情データ・規程・決定表を使えるようにする。本番では同じツール名・引数のまま、
Fabric IQ / Foundry IQ を背後に持つリモート MCP サーバーに置き換える。

環境変数 CLAIM_DATA_DIR: data/ ディレクトリ（open_cases.jsonl, claims.csv, docs/*.md）
"""
import csv
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLUGIN_ROOT = HERE.parent.parent
sys.path.insert(0, str(PLUGIN_ROOT / "skills" / "claim-triage" / "scripts"))
from decide import decide, load_table  # noqa: E402

DATA = Path(os.environ.get("CLAIM_DATA_DIR") or PLUGIN_ROOT.parent.parent / "data").resolve()
TABLE = load_table()


def _fact_schema(spec):
    if spec["type"] == "string[]":
        s = {"type": "array", "items": {"type": "string", "enum": spec["allowed"]}}
    elif spec["type"] == "string":
        s = {"type": "string", "enum": spec["allowed"]}
    elif "null" in spec["type"]:
        s = {"type": ["integer", "null"]}
    else:
        s = {"type": spec["type"]}
    return {**s, "description": spec["description"]}


FACT_SCHEMA = {
    "type": "object",
    "properties": {i["name"]: _fact_schema(i) for i in TABLE["inputs"]},
    "required": [i["name"] for i in TABLE["inputs"]],
}
READ_ONLY = {"readOnlyHint": True}
TOOLS = [
    {"name": "list_open_cases", "description": "未対応（受付）の苦情の一覧を返す。store_id で絞り込める。",
     "inputSchema": {"type": "object", "properties": {"store_id": {"type": "string"}}}, "annotations": READ_ONLY},
    {"name": "get_case", "description": "案件番号（CL-YYYY-NNNN）で苦情1件を返す。未対応案件は購入日・商品・返品期間を結合した連携ビュー。",
     "inputSchema": {"type": "object", "properties": {"case_id": {"type": "string"}}, "required": ["case_id"]}, "annotations": READ_ONLY},
    {"name": "decide_claim", "description": f"苦情の事実7項目を決定表 v{TABLE['version']} で評価し、分類・返金決裁者・エスカレーション先・期限を返す。",
     "inputSchema": FACT_SCHEMA, "annotations": READ_ONLY},
    {"name": "search_policies", "description": "社内規程（返品・返金、苦情対応、カスハラ、個人情報、FAQ、連絡体制）をキーワードで検索し、該当箇所を返す。",
     "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}, "top": {"type": "integer"}}, "required": ["query"]},
     "annotations": READ_ONLY},
    {"name": "search_past_cases", "description": "対応が完了した過去の苦情を、区分・分類・キーワードで検索する。",
     "inputSchema": {"type": "object", "properties": {"category": {"type": "string"}, "classification": {"type": "string", "enum": ["A", "B", "C"]},
                                                       "keyword": {"type": "string"}, "top": {"type": "integer"}}},
     "annotations": READ_ONLY},
]


def _open_cases():
    return [json.loads(l) for l in (DATA / "open_cases.jsonl").read_text(encoding="utf-8").splitlines() if l]


def _closed_cases():
    with open(DATA / "claims.csv", encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if r["status"] == "完了"]


def _sections():
    for path in sorted((DATA / "docs").glob("*.md")):
        chunks, buf = [], []
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("#") and buf:
                chunks.append("\n".join(buf))
                buf = []
            buf.append(line)
        chunks.append("\n".join(buf))
        for c in chunks:
            yield path.stem, c.strip()


def call(name, args):
    if name == "list_open_cases":
        rows = [o for o in _open_cases() if not args.get("store_id") or o["store_id"] == args["store_id"]]
        return [{k: o[k] for k in ("case_id", "received_at", "store_id", "category", "refund_requested")} for o in rows]
    if name == "get_case":
        for o in _open_cases():
            if o["case_id"] == args["case_id"]:
                return o
        for c in _closed_cases():
            if c["case_id"] == args["case_id"]:
                return c
        raise ValueError(f"案件 {args['case_id']} は見つかりません")
    if name == "decide_claim":
        result = decide(args, TABLE)
        if "error" in result:
            raise ValueError("; ".join(result["error"]))
        return result
    if name == "search_policies":
        terms = [t for t in re.split(r"[\s、。,]+", args["query"]) if t]
        scored = sorted(((sum(c.count(t) for t in terms), doc, c) for doc, c in _sections()), key=lambda x: -x[0])
        return [{"document": d, "text": c} for s, d, c in scored[: int(args.get("top") or 3)] if s > 0]
    if name == "search_past_cases":
        hits = [c for c in _closed_cases()
                if (not args.get("category") or c["category"] == args["category"])
                and (not args.get("classification") or c["classification"] == args["classification"])
                and (not args.get("keyword") or args["keyword"] in c["description"])]
        keep = ("case_id", "category", "classification", "description", "resolution_note")
        return [{k: c[k] for k in keep} for c in hits[: int(args.get("top") or 3)]]
    raise ValueError(f"不明なツール: {name}")


def handle(msg):
    method, mid = msg.get("method"), msg.get("id")
    if mid is None:
        return None
    if method == "initialize":
        result = {"protocolVersion": msg.get("params", {}).get("protocolVersion", "2025-06-18"),
                  "capabilities": {"tools": {}}, "serverInfo": {"name": "claim-data", "version": "1.0.0"}}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        try:
            data = call(msg["params"]["name"], msg["params"].get("arguments") or {})
            result = {"content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False)}], "isError": False}
        except Exception as e:  # ツールの失敗は JSON-RPC エラーではなく isError で返す（MCP の約束）
            result = {"content": [{"type": "text", "text": str(e)}], "isError": True}
    elif method == "ping":
        result = {}
    else:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"Method not found: {method}"}}
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def main():
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    for line in sys.stdin:
        if line.strip():
            reply = handle(json.loads(line))
            if reply is not None:
                sys.stdout.write(json.dumps(reply, ensure_ascii=False) + "\n")
                sys.stdout.flush()


if __name__ == "__main__":
    main()
