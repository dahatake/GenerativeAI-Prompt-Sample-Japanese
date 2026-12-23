"""決定表 (decision-table.json) を評価する決定論的なスクリプト。

使い方:
  python decide.py '{"safety_issue": false, "abusive_signals": [], "category": "接客", ...}'
  echo '{...}' | python decide.py -
入力は decision-table.json の inputs、出力は一致したルールの then と rule_id。
"""
import json
import sys
from pathlib import Path

TABLE_PATH = Path(__file__).resolve().parent.parent / "references" / "decision-table.json"


def load_table(path=TABLE_PATH):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _match(cond, value, facts):
    for op, expected in cond.items():
        if op == "eq" and value != expected:
            return False
        if op == "gt" and not (value is not None and value > expected):
            return False
        if op == "gt_field":
            other = facts.get(expected)
            if value is None or other is None or not value > other:
                return False
        if op == "contains_any" and not set(value or []) & set(expected):
            return False
        if op == "count_gte" and len(value or []) < expected:
            return False
    return True


def validate(facts, table):
    errors = []
    for spec in table["inputs"]:
        name = spec["name"]
        if name not in facts:
            errors.append(f"入力 {name} がありません")
            continue
        allowed = spec.get("allowed")
        value = facts[name]
        if allowed and spec["type"] == "string" and value not in allowed:
            errors.append(f"{name}={value!r} は許可された値ではありません")
        if allowed and spec["type"] == "string[]":
            bad = [v for v in value if v not in allowed]
            if bad:
                errors.append(f"{name} に許可されていない値があります: {bad}")
    return errors


def decide(facts, table=None):
    table = table or load_table()
    errors = validate(facts, table)
    if errors:
        return {"error": errors}
    for rule in table["rules"]:
        if all(_match(cond, facts.get(field), facts) for field, cond in rule["when"].items()):
            return {"rule_id": rule["id"], "table_version": table["version"], **rule["then"]}
    return {"error": ["一致するルールがありません"]}


if __name__ == "__main__":
    raw = sys.stdin.read() if len(sys.argv) < 2 or sys.argv[1] == "-" else sys.argv[1]
    result = decide(json.loads(raw))
    print(json.dumps(result, ensure_ascii=False))
    sys.exit(1 if "error" in result else 0)
