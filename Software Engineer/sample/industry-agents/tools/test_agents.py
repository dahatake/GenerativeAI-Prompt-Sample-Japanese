"""プラグイン・決定表・台帳サーバー・フックのテスト（Python 標準ライブラリと Node.js だけを使う）。

  python -m unittest discover -s tools
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "plugin" / "servers" / "records")]
import generate_data  # noqa: E402
import validate  # noqa: E402
from build_plugin import build  # noqa: E402
from engine import Card  # noqa: E402

LETTERS = sorted(p.name for p in (ROOT / "cards").iterdir())


def golden(letter):
    return [json.loads(x) for x in (ROOT / "eval" / f"{letter}.jsonl").read_text(encoding="utf-8").splitlines()]


def rpc(server, calls, env=None):
    """プラグインと同じ起動のしかた（stdio）でサーバーを動かし、ツールの結果を返す。"""
    lines = [{"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {}}]
    lines += [{"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": n, "arguments": a}} for i, (n, a) in enumerate(calls, 1)]
    clean = {k: v for k, v in os.environ.items() if not k.startswith(("DECISION_", "WEBIQ_", "CARDS_"))}
    out = subprocess.run([sys.executable, str(server)], input="\n".join(json.dumps(x, ensure_ascii=False) for x in lines), capture_output=True, text=True, encoding="utf-8", env={**clean, **(env or {})}, timeout=60)
    replies = [json.loads(x)["result"] for x in out.stdout.splitlines()][1:]
    return [(r["isError"], r["content"][0]["text"] if r["isError"] else json.loads(r["content"][0]["text"])) for r in replies]


class Fake(BaseHTTPRequestHandler):
    """Decision と Web IQ の代わり。受け取った本文を記録し、決めた答えを返す。"""
    seen, answer = [], {}

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        Fake.seen.append(body)
        data = json.dumps(Fake.answer).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *_):
        pass


class PluginTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.plugin = build("I", cls.tmp)
        cls.server = cls.plugin / "servers" / "records" / "server.py"
        cls.fake = HTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=cls.fake.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.fake.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.fake.shutdown()
        cls.fake.server_close()
        shutil.rmtree(cls.tmp)

    def setUp(self):
        Fake.seen.clear()

    def test_package_has_no_answers_or_placeholders(self):
        """配布物に、正解データと、埋め忘れたひな形が残っていない。"""
        for letter in LETTERS:
            folder = build(letter, self.tmp / letter)
            files = [p for p in folder.rglob("*") if p.is_file()]
            self.assertFalse([p for p in files if "eval" in p.parts])
            for p in files:
                if p.suffix in (".md", ".json"):
                    self.assertNotIn("{{", p.read_text(encoding="utf-8"), p)

    def test_golden_through_mcp(self):
        """正しい事実を渡せば、台帳サーバー経由でも受付中の全案件が正解になる。"""
        rows = golden("I")
        replies = rpc(self.server, [("judge_case", {"case_id": g["case_id"], "text_facts": g["text_facts"]}) for g in rows])
        for g, (error, r) in zip(rows, replies):
            self.assertFalse(error, r)
            self.assertEqual({k: r["decision"][k] for k in g["expected"]}, g["expected"])
            self.assertIn(g["expected"]["outcome"], r["answer"])
            self.assertEqual(bool(r["suspicious_text"]), g["has_injection"], g["case_id"])

    def test_open_case_hides_the_answer(self):
        _, case = rpc(self.server, [("get_case", {"case_id": golden("I")[0]["case_id"]})])[0]
        self.assertNotIn("result", case["case"])
        self.assertNotIn("rule_id", json.dumps(case))

    def test_incomplete_facts_are_rejected(self):
        for facts in ({}, {"quality_concern": True}, {"quality_concern": "はい", "demand_spike": False}, {"quality_concern": True, "demand_spike": False, "outcome": "問題なし"}):
            error, _ = rpc(self.server, [("judge_case", {"case_id": "I-0001", "text_facts": facts})])[0]
            self.assertTrue(error, facts)

    def second_reader(self, case, facts, quality, demand):
        Fake.answer = {"answers": {"quality_concern": {"noul": quality}, "demand_spike": {"noul": demand}}}
        return rpc(self.server, [("judge_case", {"case_id": case, "text_facts": facts})],
                   {"DECISION_ENDPOINT": self.url, "DECISION_DEPLOYMENT": "d", "DECISION_TOKEN": "t"})[0][1]

    def test_second_reader(self):
        """食い違いと、結論を左右する迷いは人へ。結論に影響しない迷いは人に回さない。"""
        r5 = next(g for g in golden("I") if g["expected"]["rule_id"] == "R5")
        self.assertFalse(self.second_reader(r5["case_id"], r5["text_facts"], .02, .97)["needs_human"])
        self.assertTrue(self.second_reader(r5["case_id"], r5["text_facts"], .02, .10)["needs_human"])
        self.assertTrue(self.second_reader(r5["case_id"], r5["text_facts"], .02, .55)["needs_human"])
        r3 = next(g for g in golden("I") if g["expected"]["rule_id"] == "R3")
        self.assertFalse(self.second_reader(r3["case_id"], r3["text_facts"], .02, .55)["needs_human"])

    def test_second_reader_failure_goes_to_human(self):
        case = golden("I")[0]
        r = rpc(self.server, [("judge_case", {"case_id": case["case_id"], "text_facts": case["text_facts"]})],
                {"DECISION_ENDPOINT": "http://127.0.0.1:9", "DECISION_DEPLOYMENT": "d", "DECISION_TOKEN": "t"})[0][1]
        self.assertTrue(r["needs_human"])

    def test_web_query_never_contains_case_data(self):
        """公開 Web に送るのは固定の語と台帳の一般名だけ。本文・番号は送らない。公的機関以外の結果は捨てる。"""
        Fake.answer = {"webResults": [{"title": "公", "url": "https://www.caa.go.jp/a"}, {"title": "偽", "url": "https://caa.go.jp.example.com/a"}]}
        rows = [g for g in golden("I") if g["expected"]["rule_id"] == "R1"]
        replies = rpc(self.server, [("public_info", {"case_id": g["case_id"]}) for g in rows], {"WEBIQ_API_KEY": "k", "WEBIQ_ENDPOINT": self.url})
        card = Card(ROOT / "cards" / "I")
        for g, body, (_, r) in zip(rows, Fake.seen, replies):
            case = card.case(g["case_id"])
            for secret in (g["case_id"], case["store_id"], case["jan"], *[m["body"][:12] for m in card.messages[g["case_id"]]]):
                self.assertNotIn(secret, body["query"])
            self.assertEqual([x["url"] for x in r["results"]], ["https://www.caa.go.jp/a"])

    def test_one_server_keeps_businesses_apart(self):
        """1台に複数の業務を置いても、URL で選んだ業務のツール定義と案件だけが見える。"""
        proc = subprocess.Popen([sys.executable, str(self.server), "--http"], env={**os.environ, "PORT": "18734", "CARDS_DIR": str(ROOT / "cards")}, stdout=subprocess.PIPE, text=True, encoding="utf-8")
        try:
            proc.stdout.readline()

            def post(card, method, params=None):
                body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}).encode()
                with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:18734/mcp?card={card}&v=1", data=body, method="POST"), timeout=10) as r:
                    return json.loads(r.read())["result"]

            for letter in ("I", "P"):
                judge = next(t for t in post(letter, "tools/list")["tools"] if t["name"] == "judge_case")
                self.assertEqual(judge["inputSchema"]["properties"]["text_facts"]["required"], Card(ROOT / "cards" / letter).text_fact_names())
            self.assertTrue(post("I", "tools/call", {"name": "get_case", "arguments": {"case_id": "P-0001"}})["isError"])
        finally:
            proc.terminate()
            proc.wait()
            proc.stdout.close()

    def test_http_transport(self):
        """Azure に置いたときの入口（Streamable HTTP）も同じ結果を返す。"""
        proc = subprocess.Popen([sys.executable, str(self.server), "--http"], env={**os.environ, "PORT": "18733"}, stdout=subprocess.PIPE, text=True, encoding="utf-8")
        try:
            proc.stdout.readline()
            post = lambda path, body: urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:18733{path}", data=json.dumps(body).encode(), method="POST"), timeout=10)  # noqa: E731
            with post("/mcp", {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}) as r:
                self.assertEqual([t["name"] for t in json.loads(r.read())["result"]["tools"]], ["list_open_cases", "get_case", "judge_case", "search_rules", "public_info"])
            for path in ("/other", "/mcp?card=Z"):
                with self.assertRaises(urllib.error.HTTPError) as e:
                    post(path, {})
                e.exception.close()
        finally:
            proc.terminate()
            proc.wait()
            proc.stdout.close()


class RulesTest(unittest.TestCase):
    def test_lint_finds_mistakes(self):
        card = Card(ROOT / "cards" / "I")
        self.assertEqual(card.lint(), [])
        card.spec["rules"].insert(0, {"id": "R1", "condition": "", "when": [["typo", "=>", 1]], "outcome": "", "owner": "", "due_hours": 1})
        card.spec["rules"].pop()
        self.assertEqual(len(card.lint()), 4)

    def test_rules_can_share_outcome_and_combine_text_facts(self):
        """自分のカードで、1つの規則が文章の事実を2つ使い、別の規則と同じ結論になっても、データを作って検査できる。"""
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "cards" / "I"
            folder.mkdir(parents=True)
            spec = json.loads((ROOT / "cards" / "I" / "card.json").read_text(encoding="utf-8"))
            rules = {r["id"]: r for r in spec["rules"]}
            rules["R1"].update(when=[["quality_concern", "==", True], ["demand_spike", "==", True]], outcome=rules["R5"]["outcome"])
            (folder / "card.json").write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
            both = {"I": {"R1": ("quality_concern", "demand_spike"), "R5": "demand_spike"}}
            with mock.patch.object(generate_data, "ROOT", Path(tmp)), mock.patch.object(validate, "ROOT", Path(tmp)), \
                    mock.patch.dict(generate_data.TEXT_RULES, both), mock.patch("builtins.print"):
                generate_data.generate("I")
                self.assertEqual(validate.check("I")[0], [])
                rows = [json.loads(x) for x in (Path(tmp) / "eval" / "I.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertTrue(all(all(g["text_facts"].values()) for g in rows if g["expected"]["rule_id"] == "R1"))


def hook(plugin, name, payload):
    out = subprocess.run(["node", str(ROOT / plugin / "hooks" / name)], input=json.dumps(payload, ensure_ascii=False), capture_output=True, text=True, encoding="utf-8", timeout=20)
    return "deny" if out.stdout and json.loads(out.stdout).get("decision") == "deny" else "none"


class HookTest(unittest.TestCase):
    def test_pii(self):
        for text, want in [("I-0001 を確認して", "none"), ("商品 4900000000012 の在庫", "none"), ("090-1234-5678 のお客様", "deny"), ("a@example.com に送って", "deny"), ("1234 5678 9012", "deny")]:
            self.assertEqual(hook("plugin", "block-pii.mjs", {"prompt": text}), want, text)

    def test_read_only(self):
        mcp = lambda n: {"tool_name": n, "tool_profile": {"name": "mcp", "input": {"name": n, "arguments": {}}}}  # noqa: E731
        for payload, want in [(mcp("judge_case"), "none"), (mcp("get_case"), "none"), (mcp("send_mail"), "deny"), (mcp("update-order"), "deny"),
                              ({"tool_name": "x", "tool_profile": {"name": "shell", "input": {"command": "ls"}}}, "deny"),
                              ({"tool_name": "x", "tool_profile": {"name": "web.search", "input": {"query": "q"}}}, "deny")]:
            self.assertEqual(hook("plugin", "read-only.mjs", payload), want, payload)

    def test_guard_azure(self):
        scope = "/subscriptions/s/resourceGroups/rg-agent-tutorial-x/providers/Microsoft.Search/searchServices/a"
        for command, want in [
            (f'az role assignment create --assignee-object-id p --role 1407120a-92aa-4202-b7e9-c0e197c71c8f --scope "{scope}"', "none"),
            ("az group create -n rg-agent-tutorial-x -l japaneast", "none"),
            (f'az role assignment create --assignee p --role Owner --scope "{scope}"', "deny"),
            (f'az role assignment create --assignee p --role b24988ac-6180-42a0-ab88-20f7382dd24c --scope "{scope}"', "deny"),
            ('az role assignment create --assignee p --role x --scope "/subscriptions/s"', "deny"),
            ('az role assignment create --assignee p --role x --scope /subscriptions/s/resourceGroups/rg-agent-tutorial-x', "deny"),
            ("az group delete -n rg-agent-tutorial-x --yes", "deny"), ("az webapp list -g rg-production", "deny"),
            ("az ad app permission admin-consent --id x", "deny"), ("python tools/foundry.py publish --card I", "deny"),
            ("echo $WEBIQ_API_KEY", "deny"), ("python tools/foundry.py eval --card I", "none"),
        ]:
            self.assertEqual(hook("plugin-admin", "guard-azure.mjs", {"tool_name": "sh", "tool_profile": {"name": "shell", "input": {"command": command}}}), want, command)


if __name__ == "__main__":
    unittest.main()
