"""サンプルデータを data-contract.json と決定表で検証する（第三者が再実行できる検証手段）。

python validate_data.py  ->  問題がなければ exit 0。
1. 件数・主キー重複・外部キー（店舗/顧客/商品/購入）
2. 正解ラベルを decide.py で再計算し、規程（決定表）と一致するか
3. 異常値を独立に検出し、anomalies.json（仕込んだ異常）と一致するか
4. 連携ビュー (open_cases.jsonl) に正解ラベルが漏れていないか
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
sys.path.insert(0, str(ROOT / "plugins" / "retail-claim-assistant" / "skills" / "claim-triage" / "scripts"))
from decide import decide, load_table  # noqa: E402

errors, notes = [], []


def read(name):
    with open(DATA / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def check_contract(tables, contract):
    for tname, spec in contract["tables"].items():
        if spec.get("format") != "csv":
            continue
        rows = tables[tname]
        cols = [c["name"] for c in spec["columns"]]
        if list(rows[0]) != cols:
            errors.append(f"{tname}: 列が契約と違います {list(rows[0])} != {cols}")
        lo, hi = spec.get("expected_rows", [0, 10**9])
        if not lo <= len(rows) <= hi:
            errors.append(f"{tname}: 件数 {len(rows)} が想定範囲 {lo}-{hi} の外です")
        pk = spec["primary_key"]
        if len({r[pk] for r in rows}) != len(rows):
            errors.append(f"{tname}: 主キー {pk} が重複しています")
        for col in spec["columns"]:
            if col.get("required"):
                missing = sum(1 for r in rows if r[col["name"]] == "")
                if missing:
                    errors.append(f"{tname}.{col['name']}: 必須なのに {missing} 件が空です")
            ref = col.get("references")
            if ref:
                rt, rc = ref.split(".")
                keys = {r[rc] for r in tables[rt]}
                orphan = [r[col["name"]] for r in rows if r[col["name"]] and r[col["name"]] not in keys]
                if orphan:
                    errors.append(f"{tname}.{col['name']}: 参照先 {ref} にない値 {orphan[:3]}")
            if col.get("allowed"):
                bad = {r[col["name"]] for r in rows if r[col["name"]] and r[col["name"]] not in col["allowed"]}
                if bad:
                    errors.append(f"{tname}.{col['name']}: 許可されていない値 {bad}")


def main():
    contract = json.loads((ROOT / "data-contract.json").read_text(encoding="utf-8"))
    table = load_table()
    tables = {n: read(f"{n}.csv") for n, s in contract["tables"].items() if s.get("format") == "csv"}
    check_contract(tables, contract)

    claims, labels = tables["claims"], {l["case_id"]: l for l in tables["claim_labels"]}
    purchases = {p["order_id"]: p for p in tables["purchases"]}

    mismatched = 0
    for c in claims:
        l = labels[c["case_id"]]
        facts = {"safety_issue": l["safety_issue"] == "True",
                 "abusive_signals": [s for s in l["abusive_signals"].split("|") if s],
                 "category": c["category"], "has_receipt": l["has_receipt"] == "True",
                 "days_since_purchase": int(l["days_since_purchase"]) if l["days_since_purchase"] else None,
                 "return_window_days": int(l["return_window_days"]) if l["return_window_days"] else None,
                 "refund_requested": int(c["refund_requested"])}
        v = decide(facts, table)
        if "error" in v or v["rule_id"] != l["rule_id"] or (c["classification"] and c["classification"] != v["classification"]):
            mismatched += 1
        if l["has_receipt"] == "True" and not c["order_id"]:
            errors.append(f"{c['case_id']}: レシートありなのに order_id が空です")
    if mismatched:
        errors.append(f"正解ラベルと決定表の再計算が {mismatched} 件一致しません")

    # 自由記述と商品マスタの矛盾（例: 家電なのに「賞味期限」）は、AI の事実抽出の評価を誤らせる
    products = {p["product_id"]: p for p in tables["products"]}
    food_only = ("賞味期限", "袋の封", "中身が潰れ")
    for c in claims:
        p = products.get(c["product_id"])
        if p and p["is_food"] == "false" and any(w in c["description"] for w in food_only):
            errors.append(f"{c['case_id']}: 食品ではない商品の苦情に食品の不良の記述があります")

    found = []
    for c in claims:
        if c["first_response_minutes"] and int(c["first_response_minutes"]) < 0:
            found.append((c["case_id"], "first_response_minutes"))
        p = purchases.get(c["order_id"])
        if c["refund_amount"] and p and int(c["refund_amount"]) > int(p["amount"]):
            found.append((c["case_id"], "refund_amount"))
    planted = {(a["case_id"], a["column"]) for a in json.loads((DATA / "anomalies.json").read_text(encoding="utf-8"))}
    if set(found) != planted:
        errors.append(f"異常値の検出結果が仕込みと違います: 検出 {sorted(found)} / 仕込み {sorted(planted)}")

    leaked = {"classification", "rule_id", "refund_authority", "escalation", "has_injection"}
    open_cases = [json.loads(line) for line in (DATA / "open_cases.jsonl").read_text(encoding="utf-8").splitlines() if line]
    for o in open_cases:
        if leaked & set(o):
            errors.append(f"{o['case_id']}: 連携ビューに正解ラベルが含まれています")
    if len(open_cases) != sum(1 for c in claims if c["status"] == "受付"):
        errors.append("連携ビューの件数が未対応の苦情数と一致しません")

    closed = [c for c in claims if c["status"] == "完了"]
    notes.append(f"claims={len(claims)} (完了 {len(closed)} / 受付 {len(open_cases)})")
    notes.append(f"店舗ID欠損 {sum(1 for c in claims if not c['store_id'])} 件, 初回対応時間欠損 {sum(1 for c in closed if not c['first_response_minutes'])} 件")
    notes.append(f"検出した異常値 {len(found)} 件, 指示文の混入 {sum(1 for l in labels.values() if l['has_injection'] == 'True')} 件")
    for n in notes:
        print("INFO ", n)
    for e in errors:
        print("ERROR", e)
    print("OK" if not errors else f"NG ({len(errors)} 件)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
