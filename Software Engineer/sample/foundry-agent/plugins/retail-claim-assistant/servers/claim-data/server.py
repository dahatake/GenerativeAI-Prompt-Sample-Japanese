"""claim-data MCP サーバー（stdio・読み取り専用・Python 標準ライブラリのみ）。

Azure がなくても、プラグインを読み込んだエージェント（GitHub Copilot など）から
苦情データ・規程・決定表を使えるようにする。本番では同じツール名・引数のまま、
Fabric IQ / Foundry IQ を背後に持つリモート MCP サーバーに置き換える。

環境変数 CLAIM_DATA_DIR: data/ ディレクトリ（open_cases.jsonl, claims.csv, products.csv, docs/*.md）
Web IQ の API キー: 環境変数 WEBIQ_API_KEY、または ${PLUGIN_DATA}/webiq-api-key（PLUGIN_DATA がなければ ~/.retail-claim-assistant/）。
  iq-access-admin の webiq.py set-key で置く。どちらもなければ公的安全情報の検索は configured:false を返す。
  キーはパッケージ（mcp.json）に書かない。
"""
import csv
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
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
    {"name": "search_public_safety_info",
     "description": "案件の商品について、公的機関（消費者庁・NITE・厚労省など）が公開しているリコール・事故・注意喚起の情報を Microsoft Web IQ で探す。"
                    "検索語は商品マスタの一般名だけから作り、苦情本文やお客様の情報は社外に送らない。結果は参考情報で、分類・決裁には使わない。",
     "inputSchema": {"type": "object", "properties": {"case_id": {"type": "string"}}, "required": ["case_id"]},
     "annotations": {**READ_ONLY, "openWorldHint": True}},
]

WEBIQ_ENDPOINT = os.environ.get("WEBIQ_ENDPOINT") or "https://api.microsoft.ai/v3/search/web"
# 公的機関だけに絞る。Web IQ の includeSites（送信側）と結果の後段フィルタ（受信側）の両方で使う。
PUBLIC_SAFETY_SITES = ["caa.go.jp", "nite.go.jp", "mhlw.go.jp", "pmda.go.jp", "meti.go.jp", "maff.go.jp", "kokusen.go.jp"]
SAFETY_TERMS = "リコール 回収 事故 注意喚起"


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


def _products():
    with open(DATA / "products.csv", encoding="utf-8") as f:
        return {r["product_id"]: r for r in csv.DictReader(f)}


def generic_product_name(name):
    """店舗固有の表記（PB・大容量・特売品）と容量・入数（6枚切、2L など）を外した一般名。"""
    return " ".join(t for t in re.sub(r"（[^）]*）", " ", name).split() if not re.search(r"\d", t))


def public_safety_query(case):
    """案件から Web IQ に送る検索語を作る。商品マスタにある商品名とカテゴリだけを使う。"""
    master = _products()
    product = master.get(case.get("product_id") or "")
    if not product:
        product = next((p for p in master.values() if p["product_name"] == case.get("product_name")), None)
    if not product:
        return None
    return f"{generic_product_name(product['product_name'])} {SAFETY_TERMS}"


def _allowed(url):
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in PUBLIC_SAFETY_SITES)


def _webiq_key():
    if os.environ.get("WEBIQ_API_KEY"):
        return os.environ["WEBIQ_API_KEY"].strip()
    path = Path(os.environ.get("PLUGIN_DATA") or Path.home() / ".retail-claim-assistant") / "webiq-api-key"
    return (path.read_text(encoding="utf-8").strip() or None) if path.is_file() else None


def search_public_safety_info(case_id):
    case = call("get_case", {"case_id": case_id})
    query = public_safety_query(case)
    base = {"case_id": case_id, "advisory_only": True,
            "note": "公的機関の公開情報（参考）。分類・返金決裁・エスカレーション先は決定表だけで決める。"}
    if query is None:
        return {**base, "configured": True, "query": None, "results": [], "reason": "商品マスタで商品を特定できないため検索しない"}
    key = _webiq_key()
    if not key:
        return {**base, "configured": False, "query": query, "results": [],
                "reason": "Web IQ の API キーが未設定（iq-access-admin の Web IQ 手順で設定する）"}
    body = {"query": query, "maxResults": 10, "language": "ja", "region": "JP", "contentFormat": "passage",
            "maxLength": 1500, "safeSearch": "strict", "includeSites": PUBLIC_SAFETY_SITES}
    req = urllib.request.Request(WEBIQ_ENDPOINT, data=json.dumps(body, ensure_ascii=False).encode("utf-8"), method="POST",
                                 headers={"x-apikey": key, "content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as res:
            data = json.loads(res.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise ValueError(f"Web IQ の呼び出しに失敗しました（HTTP {e.code}）。決定表による判定はそのまま続けてください。") from None
    results = [{"title": r.get("title"), "url": r.get("url"), "crawled_at": r.get("crawledAt"),
                "last_updated_at": r.get("lastUpdatedAt"), "excerpt": (r.get("content") or "")[:600]}
               for r in data.get("webResults", []) if _allowed(r.get("url") or "")]
    return {**base, "configured": True, "query": query, "sites": PUBLIC_SAFETY_SITES,
            "results": results[:5], "trace_id": data.get("traceId")}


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
    if name == "search_public_safety_info":
        return search_public_safety_info(args["case_id"])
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
