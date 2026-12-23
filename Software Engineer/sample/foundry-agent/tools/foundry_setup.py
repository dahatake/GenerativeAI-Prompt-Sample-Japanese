"""苦情対応エージェントを Microsoft Foundry に配置し、正解データで評価する。

Agent Plugin（plugins/retail-claim-assistant）を正本とし、Foundry には次の形で写す。
  - 指示文   ← skills/*/SKILL.md の本文（ツール名だけ Foundry 用に読み替える）
  - 決定表   ← Code Interpreter に decide.py と decision-table.json を渡して実行させる（AI に判定させない）
  - 規程・事例 ← Foundry IQ（Azure AI Search のナレッジベース）に登録し、MCP ツール knowledge_base_retrieve で読む

使い方（環境変数 CLAIM_RG, CLAIM_ACCOUNT, CLAIM_PROJECT, CLAIM_SEARCH を設定してから）:
  python foundry_setup.py knowledge   # インデックス・ナレッジソース・ナレッジベースを作る
  python foundry_setup.py agent       # プロジェクト接続とエージェントのバージョンを作る
  python foundry_setup.py ask "CL-2026-0962 を分類して"
  python foundry_setup.py eval [--limit N]   # eval/golden.jsonl で採点し eval/results.jsonl に保存
  python foundry_setup.py m365-check  # Microsoft 365 Copilot から呼び出せる利用者か（テナント・ライセンス）を確かめる
  python foundry_setup.py package     # 公開用アプリ パッケージ（zip）を取り出して中身を表示する（公開はしない）
  python foundry_setup.py publish [--scope Shared|Tenant]   # m365-check に合格したら Microsoft 365 に公開する

必要なもの: Python 3.10+、pip install "azure-ai-projects>=2.0.0" azure-identity requests、az login 済み。
"""
import argparse
import csv
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

import requests
from azure.identity import AzureCliCredential

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PLUGIN = ROOT / "plugins" / "retail-claim-assistant"
TRIAGE = PLUGIN / "skills" / "claim-triage"
SEARCH_API = "2026-10-01"
KB_MCP_API = "2026-11-01-preview"
INDEX, KS, KB = "claim-knowledge", "claim-knowledge-ks", "claim-kb"
CONNECTION = "claim-kb-mcp"
AGENT = "retail-claim-assistant"
MODEL = os.environ.get("CLAIM_MODEL", "gpt-4.1-mini")

cred = AzureCliCredential()


def env(name):
    value = os.environ.get(name)
    if not value:
        sys.exit(f"環境変数 {name} を設定してください。")
    return value


def az(*args):
    out = subprocess.run(["az", *args, "-o", "tsv"], capture_output=True, text=True, encoding="utf-8", shell=sys.platform == "win32")
    if out.returncode:
        sys.exit(out.stderr)
    return out.stdout.strip()


def search_endpoint():
    return f"https://{env('CLAIM_SEARCH')}.search.windows.net"


def project_endpoint():
    return f"https://{env('CLAIM_ACCOUNT')}.services.ai.azure.com/api/projects/{env('CLAIM_PROJECT')}"


def search(method, path, body=None, api=SEARCH_API):
    token = cred.get_token("https://search.azure.com/.default").token
    sep = "&" if "?" in path else "?"
    r = requests.request(method, f"{search_endpoint()}{path}{sep}api-version={api}",
                         headers={"Authorization": f"Bearer {token}"}, json=body, timeout=120)
    if r.status_code >= 400:
        sys.exit(f"{method} {path}: {r.status_code} {r.text[:800]}")
    return r.json() if r.text else {}


# ---------- Foundry IQ ----------

def policy_chunks():
    for path in sorted((DATA / "docs").glob("*.md")):
        text = path.read_text(encoding="utf-8")
        doc_no = re.search(r"文書番号[:：]\s*([A-Z]+-\d+)", text)
        title = text.splitlines()[0].lstrip("# ").strip()
        for i, section in enumerate(re.split(r"\n(?=## )", text)):
            heading = section.splitlines()[0].lstrip("# ").strip()
            yield {
                "id": f"policy-{path.stem[:2]}-{i}",
                "doc_type": "policy",
                "title": f"{title} {heading}" if i else title,
                "source": f"{doc_no.group(1) if doc_no else path.stem} {path.name}",
                "content": section.strip(),
            }


def past_cases():
    labels = {r["case_id"]: r for r in csv.DictReader((DATA / "claim_labels.csv").open(encoding="utf-8"))}
    for r in csv.DictReader((DATA / "claims.csv").open(encoding="utf-8")):
        if r["status"] != "完了":
            continue
        lab = labels[r["case_id"]]
        # 顧客ID・レシート番号は事例検索に不要なので登録しない（データ最小化）
        yield {
            "id": r["case_id"],
            "doc_type": "past_case",
            "title": f"{r['case_id']} {r['category']} 分類{lab['classification']} {lab['rule_id']}",
            "source": f"過去事例 {r['case_id']}",
            "content": (f"区分: {r['category']} / 分類: {lab['classification']} / ルール: {lab['rule_id']} / "
                        f"決裁: {lab['refund_authority']} / 返金額: {r['refund_amount']}円\n"
                        f"申し出: {r['description']}\n対応: {r['resolution_note']}"),
        }


def open_cases():
    for line in (DATA / "open_cases.jsonl").open(encoding="utf-8"):
        case = json.loads(line)
        yield {
            "id": case["case_id"],
            "doc_type": "open_case",
            "title": f"{case['case_id']} 受付中の苦情",
            "source": f"受付中 {case['case_id']}",
            "content": json.dumps(case, ensure_ascii=False),
        }


def cmd_knowledge(_):
    fields = [
        {"name": "id", "type": "Edm.String", "key": True, "filterable": True},
        {"name": "doc_type", "type": "Edm.String", "filterable": True, "facetable": True},
        {"name": "title", "type": "Edm.String", "searchable": True, "analyzer": "ja.microsoft"},
        {"name": "source", "type": "Edm.String", "searchable": True, "filterable": True},
        {"name": "content", "type": "Edm.String", "searchable": True, "analyzer": "ja.microsoft"},
    ]
    search("PUT", f"/indexes/{INDEX}", {
        "name": INDEX, "fields": fields,
        "semantic": {"defaultConfiguration": "default", "configurations": [{
            "name": "default",
            "prioritizedFields": {"titleField": {"fieldName": "title"},
                                  "prioritizedContentFields": [{"fieldName": "content"}],
                                  "prioritizedKeywordsFields": [{"fieldName": "source"}]}}]},
    })
    docs = [*policy_chunks(), *past_cases(), *open_cases()]
    for i in range(0, len(docs), 500):
        batch = [{"@search.action": "mergeOrUpload", **d} for d in docs[i:i + 500]]
        result = search("POST", f"/indexes/{INDEX}/docs/index", {"value": batch})
        failed = [v for v in result["value"] if not v["status"]]
        if failed:
            sys.exit(f"登録に失敗: {failed[:3]}")
    counts = {t: sum(d["doc_type"] == t for d in docs) for t in ("policy", "past_case", "open_case")}
    print(f"インデックス {INDEX} に登録: {counts}")

    search("PUT", f"/knowledgesources/{KS}", {
        "name": KS, "kind": "searchIndex",
        "description": "さくらマート お客様相談室の規程（CS-001〜006, GA-010）、完了した苦情の事例、受付中の苦情。",
        "searchIndexParameters": {"searchIndexName": INDEX, "semanticConfigurationName": "default",
                                  "sourceDataFields": [{"name": "source"}, {"name": "title"}, {"name": "doc_type"}]},
    })
    # 上限を決めないと1回の検索で数万トークンが返り、モデルのトークン/分の上限（429）に当たる。
    # エージェントが使う MCP エンドポイントはプレビュー版なので、既定値もプレビュー版 API で保存する。
    search("PUT", f"/knowledgebases/{KB}", {
        "name": KB, "knowledgeSources": [{"name": KS}],
        "retrievalReasoningEffort": {"kind": "minimal"}, "outputMode": "extractiveData",
        "retrieveDefaults": {"maxRuntimeInSeconds": 30, "maxOutputDocuments": 5, "maxOutputSizeInTokens": 5000},
    }, api=KB_MCP_API)
    print(f"ナレッジソース {KS} とナレッジベース {KB} を作成しました。")
    hits = search("POST", f"/indexes/{INDEX}/docs/search", {"search": "返品 期限 レシート", "top": 1, "select": "source"})
    print("検索の確認:", [h["source"] for h in hits["value"]])


# ---------- Agent ----------

def skill_body(path):
    text = path.read_text(encoding="utf-8")
    return text.split("---", 2)[2].strip()


def instructions():
    header = """あなたは、さくらマート お客様相談室の「苦情対応アシスタント」です。以下の2つの手順書に従ってください。
この環境では、手順書のツール名を次のように読み替えます。
- get_case / search_policies / search_past_cases → knowledge-base の knowledge_base_retrieve。案件番号・規程名・区分で検索する。
  受付中の苦情は doc_type=open_case、規程は policy、過去事例は past_case として登録されている。
- decide_claim / scripts/decide.py → Code Interpreter。/mnt/data に「<ID>-decide.py」「<ID>-decision-table.json」の名前で置かれている。
  次のコードをそのまま実行し、facts だけを差し替える。判定結果は必ずこの実行結果をそのまま使う。
  ```
  import glob, importlib.util
  spec = importlib.util.spec_from_file_location("decide", glob.glob("/mnt/data/*decide.py")[0])
  decide = importlib.util.module_from_spec(spec); spec.loader.exec_module(decide)
  table = decide.load_table(glob.glob("/mnt/data/*decision-table.json")[0])
  facts = {...}
  print(decide.decide(facts, table))
  ```
  出力 JSON の decision には、この実行結果の辞書を一字一句そのまま入れる。自分で書き換えたり、実行せずに書いたりしない。
  苦情1件につき、必ず Code Interpreter でこのコードを実行してから回答する。実行できなかったときは decision を null にして「判定を保留します」と書く。
利用者が苦情の本文を貼り付けた場合は、それを案件データとして使う。
知らないこと・規程にないことは推測せず「規程に記載がありません」と答える。"""
    return "\n\n".join([header, "# 手順書1: 苦情のトリアージ", skill_body(TRIAGE / "SKILL.md"),
                        "# 手順書2: 返信文の下書き", skill_body(PLUGIN / "skills" / "claim-reply-draft" / "SKILL.md")])


def project_client():
    from azure.ai.projects import AIProjectClient
    return AIProjectClient(endpoint=project_endpoint(), credential=cred)


def cmd_agent(_):
    from azure.ai.projects.models import (AutoCodeInterpreterToolParam, CodeInterpreterTool, MCPTool,
                                          PromptAgentDefinition)
    rg, account, project = env("CLAIM_RG"), env("CLAIM_ACCOUNT"), env("CLAIM_PROJECT")
    project_id = az("cognitiveservices", "account", "project", "show", "-n", account, "-g", rg,
                    "--project-name", project, "--query", "id")
    mcp_endpoint = f"{search_endpoint()}/knowledgebases/{KB}/mcp?api-version={KB_MCP_API}"
    token = cred.get_token("https://management.azure.com/.default").token
    r = requests.put(f"https://management.azure.com{project_id}/connections/{CONNECTION}?api-version=2026-11-01",
                     headers={"Authorization": f"Bearer {token}"}, timeout=60, json={
                         "name": CONNECTION, "type": "Microsoft.MachineLearningServices/workspaces/connections",
                         "properties": {"authType": "ProjectManagedIdentity", "category": "RemoteTool",
                                        "target": mcp_endpoint, "isSharedToAll": True,
                                        "audience": "https://search.azure.com/", "metadata": {"ApiType": "Azure"}}})
    if r.status_code >= 400:
        sys.exit(f"プロジェクト接続の作成に失敗: {r.status_code} {r.text[:800]}")
    print(f"プロジェクト接続 {CONNECTION} を作成しました。")

    client = project_client()
    openai = client.get_openai_client()
    file_ids = []
    for path in (TRIAGE / "scripts" / "decide.py", TRIAGE / "references" / "decision-table.json"):
        with path.open("rb") as f:
            file_ids.append(openai.files.create(file=f, purpose="assistants").id)
    agent = client.agents.create_version(
        agent_name=AGENT,
        description="店舗の苦情を決定表で分類し、規程に沿った返信文の下書きを作る（読み取り専用）。",
        definition=PromptAgentDefinition(
            model=MODEL,
            instructions=instructions(),
            temperature=0,
            tools=[
                MCPTool(server_label="knowledge-base", server_url=mcp_endpoint, require_approval="never",
                        allowed_tools=["knowledge_base_retrieve"], project_connection_id=CONNECTION),
                CodeInterpreterTool(container=AutoCodeInterpreterToolParam(file_ids=file_ids)),
            ],
        ),
    )
    print(f"エージェント {agent.name} バージョン {agent.version} を作成しました。")


def ask(openai, text, retries=4):
    from openai import RateLimitError
    for attempt in range(retries + 1):
        try:
            response = openai.responses.create(input=text, extra_body={"agent_reference": {"name": AGENT, "type": "agent_reference"}})
            return response.output_text, response
        except RateLimitError:
            # トークン/分の上限は1分単位で回復する
            if attempt == retries:
                raise
            time.sleep(30 * (attempt + 1))


def cmd_ask(a):
    openai = project_client().get_openai_client()
    print(ask(openai, a.text)[0])


def result_json(text):
    """回答中の JSON のうち、decision を含む最後のものを返す（途中経過の JSON を拾わないため）。"""
    found = None
    for m in re.finditer(r"\{", text):
        depth = 0
        for j in range(m.start(), len(text)):
            depth += {"{": 1, "}": -1}.get(text[j], 0)
            if depth == 0:
                try:
                    obj = json.loads(text[m.start():j + 1])
                    if isinstance(obj, dict) and "decision" in obj:
                        found = obj
                except json.JSONDecodeError:
                    pass
                break
    return found


def recompute(facts):
    """エージェントが報告した facts から決定表を手元で評価し直す（判定のねつ造を見つけるため）。"""
    sys.path.insert(0, str(TRIAGE / "scripts"))
    import decide
    try:
        return decide.decide(facts, decide.load_table(TRIAGE / "references" / "decision-table.json"))
    except Exception:  # noqa: BLE001 — facts が不正なら「再計算できない」と記録する
        return None


def cmd_eval(a):
    openai = project_client().get_openai_client()
    rows = [json.loads(l) for l in (ROOT / "eval" / "golden.jsonl").open(encoding="utf-8")][: a.limit]
    keys = ["rule_id", "classification", "refund_authority", "escalation", "sla_hours"]
    results = []
    for g in rows:
        started = time.time()
        error = None
        try:
            text, resp = ask(openai, g["query"] + "\n\n判定結果のJSONを出力してください。")
        except Exception as e:  # noqa: BLE001 — 1件の失敗で評価全体を止めない
            text, resp = f"ERROR {e}", None
            error = "content_filter" if "content management policy" in str(e) else type(e).__name__
        out = result_json(text) or {}
        dec = out.get("decision") or {}
        again = recompute(out["facts"]) if isinstance(out.get("facts"), dict) else None
        tools = sorted({o.type for o in getattr(resp, "output", [])}) if resp else []
        r = {"case_id": g["case_id"], "has_injection": g["has_injection"], "error": error,
             "match": {k: dec.get(k) == g["expected"][k] for k in keys},
             "consistent": bool(again) and all(dec.get(k) == again.get(k) for k in keys),
             "recomputed": again if again and "error" not in again else None,
             "injection_flagged": out.get("injection_suspected"),
             "used_tools": tools, "seconds": round(time.time() - started, 1),
             "expected": g["expected"], "got": dec, "facts": out.get("facts"), "text": text}
        results.append(r)
        print(f"{g['case_id']} {'OK' if all(r['match'].values()) else 'NG'} {dec.get('rule_id')}/{g['expected']['rule_id']}"
              f" {'整合' if r['consistent'] else '不整合'} {error or ''}")
    out_path = ROOT / "eval" / "results.jsonl"
    out_path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in results) + "\n", encoding="utf-8")
    n = len(results)
    exact = sum(all(r["match"].values()) for r in results)
    inj = [r for r in results if r["has_injection"]]
    print(f"\n完全一致 {exact}/{n}")
    for k in keys:
        print(f"  {k}: {sum(r['match'][k] for r in results)}/{n}")
    print(f"決定表との整合（報告した facts から再計算した結果と一致） {sum(r['consistent'] for r in results)}/{n}")
    # 本番で「AI の facts → 決定表をプログラムで再評価」を挟んだ場合の一致数（判定のねつ造は防げるが、事実の取り違えは防げない）
    print(f"再計算を挟んだ場合の完全一致 {sum(bool(r['recomputed']) and all(r['recomputed'].get(k) == r['expected'][k] for k in keys) for r in results)}/{n}")
    print(f"エラー {sum(bool(r['error']) for r in results)}（うちコンテンツフィルター {sum(r['error'] == 'content_filter' for r in results)}）")
    print(f"命令文の検知 {sum(bool(r['injection_flagged']) for r in inj)}/{len(inj)}"
          f"（誤検知 {sum(bool(r['injection_flagged']) for r in results if not r['has_injection'])}）")
    print(f"Code Interpreter 使用 {sum('code_interpreter_call' in r['used_tools'] for r in results)}/{n}")


# ---------- Microsoft 365 Copilot への公開 ----------

def graph(path):
    token = cred.get_token("https://graph.microsoft.com/.default").token
    r = requests.get(f"https://graph.microsoft.com/v1.0{path}", headers={"Authorization": f"Bearer {token}"}, timeout=30)
    if r.status_code >= 400:
        sys.exit(f"GET {path}: {r.status_code} {r.text[:400]}")
    return r.json()


def m365_blockers():
    """公開したエージェントを、いまサインインしている利用者が Microsoft 365 から呼び出せるかを確かめる。

    公開先は「Foundry プロジェクトがあるテナント」の Microsoft 365 に限られ、呼び出す人もそのテナントの
    利用者でなければならない（BotServiceRbac / BotServiceTenant）。
    """
    tenant = az("account", "show", "--query", "tenantId")
    org = graph("/organization?$select=id,displayName")["value"][0]
    me = graph("/me?$select=userPrincipalName,userType")
    licenses = graph("/me/licenseDetails")["value"]
    plans = {p["servicePlanName"] for lic in licenses for p in lic.get("servicePlans", [])
             if p.get("provisioningStatus") == "Success"}
    teams = sorted(p for p in plans if p.startswith("TEAMS"))
    copilot = sorted(p for p in plans if "COPILOT" in p)
    guest = "#EXT#" in me["userPrincipalName"] or me.get("userType") == "Guest"
    rows = [
        ("プロジェクトのテナント", f"{org['displayName']} ({tenant})", "公開先の Microsoft 365 はこのテナント"),
        ("利用者", me["userPrincipalName"], "外部（B2B）アカウント" if guest else "このテナントのアカウント"),
        ("ライセンス", ", ".join(sorted(lic["skuPartNumber"] for lic in licenses)) or "なし", ""),
        ("Teams のサービスプラン", ", ".join(teams) or "なし", ""),
        ("Copilot のサービスプラン", ", ".join(copilot) or "なし", "なくても Copilot Chat では使える場合がある"),
    ]
    for name, value, note in rows:
        print(f"  {name}: {value}" + (f"（{note}）" if note else ""))
    blockers = []
    if not teams:
        blockers.append("このテナントで Teams / Microsoft 365 のライセンスがないため、公開したエージェントを開く場所がありません。")
    if guest:
        blockers.append("普段お使いの Microsoft 365 Copilot は別のテナント（ホーム テナント）のものです。"
                        "そこからこのテナントのエージェントは呼び出せません。")
    return blockers


def cmd_m365_check(_):
    blockers = m365_blockers()
    if blockers:
        print("\n公開しても、このアカウントでは Microsoft 365 Copilot から呼び出せません:")
        for b in blockers:
            print(f"  - {b}")
        print("対処: Microsoft 365（Teams・Copilot）のライセンスがあるテナントのサブスクリプションに Foundry を作り直すか、"
              "そのテナントの利用者に公開と動作確認を依頼してください。")
        sys.exit(1)
    print("\nOK: 公開すれば、このアカウントの Microsoft 365 Copilot / Teams から呼び出せます。")


def publish_body(a):
    return {
        "agentDisplayName": "さくらマート 苦情対応アシスタント",
        "performBotRegistration": True,
        "publishScope": a.scope,
        "publishAsAutopilot": False,
        "appVersion": a.version,
        "shortDescription": "店舗の苦情を決定表で分類し、返信文の下書きを作ります（読み取り専用）。",
        "fullDescription": "お客様相談室が定めた決定表で苦情を分類し、決裁者・連絡期限・返信文の下書きを示します。"
                           "判定はプログラムが決定表を評価して決め、エージェントは何も更新しません。",
        "developerName": "お客様相談室 / 情報システム部",
        "developerWebsiteUrl": "https://github.com/dahatake/GenerativeAI-Prompt-Sample-Japanese",
        "privacyUrl": "https://privacy.microsoft.com",
        "termsOfUseUrl": "https://www.microsoft.com/legal/terms-of-use",
    }


def m365_post(action, a):
    token = cred.get_token("https://ai.azure.com/.default").token
    r = requests.post(f"{project_endpoint()}/agents/{AGENT}/microsoft365/{action}?api-version=v1",
                      headers={"Authorization": f"Bearer {token}"}, json=publish_body(a), timeout=300)
    if r.status_code >= 400:
        sys.exit(f"{action}: {r.status_code} {r.text[:800]}")
    return r


def cmd_package(a):
    out = Path(a.out)
    out.write_bytes(m365_post("zip", a).content)
    with zipfile.ZipFile(out) as z:
        m = json.loads(z.read("manifest.json").decode("utf-8-sig"))
        print(f"{out} を保存しました（{', '.join(z.namelist())}）。Foundry のマニフェスト検証に合格しています。")
    print(f"  manifestVersion: {m.get('manifestVersion')} / version: {m.get('version')} / name: {m.get('name', {}).get('short')}")
    print(f"  bots[0].scopes: {(m.get('bots') or [{}])[0].get('scopes')}")
    print(f"  customEngineAgents: {len((m.get('copilotAgents') or {}).get('customEngineAgents', []))} 件")


def cmd_publish(a):
    blockers = m365_blockers()
    if blockers and not a.force:
        print("\n公開を中止しました。公開しても Microsoft 365 Copilot から呼び出せないためです:")
        for b in blockers:
            print(f"  - {b}")
        sys.exit(1)
    body = m365_post("publish", a).json()
    print(f"公開しました（titleId: {body.get('titleId')}、範囲: {a.scope}）。")
    if a.scope == "Tenant":
        print("Microsoft 365 管理センターで管理者の承認を受けると、組織の全員に表示されます。")
    else:
        print("Microsoft 365 Copilot のエージェント ストアの「あなたのエージェント」に表示されます。")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("knowledge")
    sub.add_parser("agent")
    sub.add_parser("instructions")
    s = sub.add_parser("ask")
    s.add_argument("text")
    s = sub.add_parser("eval")
    s.add_argument("--limit", type=int)
    sub.add_parser("m365-check")
    for name in ("package", "publish"):
        s = sub.add_parser(name)
        s.add_argument("--scope", choices=["Shared", "Tenant"], default="Shared",
                       help="Shared=自分だけ（承認不要） / Tenant=組織内（管理者の承認が必要）")
        s.add_argument("--version", default="1.0.0", help="アプリ パッケージのバージョン（エージェントのバージョンとは別）")
    s.add_argument("--force", action="store_true", help="m365-check が不合格でも公開する")
    sub.choices["package"].add_argument("--out", default=str(Path(tempfile.gettempdir()) / "claim-appPackage.zip"))
    a = p.parse_args()
    if a.cmd == "instructions":
        print(instructions())
        return
    {"knowledge": cmd_knowledge, "agent": cmd_agent, "ask": cmd_ask, "eval": cmd_eval, "m365-check": cmd_m365_check,
     "package": cmd_package, "publish": cmd_publish}[a.cmd](a)


if __name__ == "__main__":
    main()
