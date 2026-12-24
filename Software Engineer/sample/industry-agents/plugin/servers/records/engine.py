"""業種カード（card.json）を読み、台帳の照合と決定表の評価を行う（Python 標準ライブラリのみ）。

AI は判定しない。AI が渡すのは、文章から読み取った事実（text_facts）だけ。
台帳から分かる事実（facts）の計算と、決定表（rules）の評価は、すべてここで行う。
"""
import csv
import json
import math
import re
from datetime import datetime
from pathlib import Path


def _parse(value):
    text = str(value).replace("Z", "")
    return datetime.fromisoformat(text) if "T" in text else datetime.fromisoformat(text + "T00:00:00")


def _num(value):
    if value in (None, ""):
        return None
    number = float(value)
    return int(number) if number.is_integer() else number


class Card:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.spec = json.loads((self.folder / "card.json").read_text(encoding="utf-8"))
        self.letter = self.spec["card"]
        self.tables = {}
        for name, store in self.spec["stores"].items():
            path = self.folder / store["file"]
            if store["file"].endswith(".csv") and path.is_file():
                with path.open(encoding="utf-8", newline="") as f:
                    self.tables[name] = list(csv.DictReader(f))
        messages = self.folder / "messages.jsonl"
        self.messages = {}
        if messages.is_file():
            for line in messages.read_text(encoding="utf-8").splitlines():
                m = json.loads(line)
                self.messages.setdefault(m["case_id"], []).append(m)
        self.id_col = self.spec["case"]["id"]
        self.cases = {r[self.id_col]: r for r in self.tables.get(self.spec["case"]["store"], [])}
        self._index = {}

    # ---------- 台帳の照合 ----------

    def _rows(self, store, match, case, bound):
        columns = tuple(match)
        key = tuple(self._ref(ref, case, bound, {}) or "" for ref in match.values())
        index = self._index.get((store, columns))
        if index is None:
            index = {}
            for row in self.tables[store]:
                index.setdefault(tuple(row[c] for c in columns), []).append(row)
            self._index[(store, columns)] = index
        return index.get(key, [])

    def _ref(self, ref, case, bound, facts):
        if ref == "@today":
            return self.spec["today"]
        if ref == "@now":
            return self.spec["today"] + "T17:00:00"
        if ref.startswith("#"):
            return facts.get(ref[1:])
        if ref.endswith(":date"):
            return (case.get(ref[:-5]) or "")[:10]
        if "." in ref:
            store, column = ref.split(".")
            return (bound.get(store) or {}).get(column)
        return case.get(ref)

    def ledger_facts(self, case):
        """台帳だけから分かる事実を計算する。比べる相手がない事実は None（条件に当てはまらない扱い）。"""
        facts, bound = {}, {}
        for f in self.spec["facts"]:
            facts[f["name"]] = self._fact(f, case, bound, facts)
        return facts, bound

    def _fact(self, f, case, bound, facts):
        op = f["op"]
        get = lambda k: self._ref(f[k], case, bound, facts)  # noqa: E731
        if op == "found":
            rows = self._rows(f["store"], f["match"], case, bound)
            bound[f["store"]] = rows[0] if rows else None
            return bool(rows)
        if op == "latest":
            limit = _parse(self._ref(f["before"], case, bound, facts))
            rows = [r for r in self._rows(f["store"], f["match"], case, bound) if _parse(r[f["by"]]) <= limit]
            bound[f["store"]] = max(rows, key=lambda r: _parse(r[f["by"]])) if rows else None
            return bool(rows)
        if op == "overlap":
            start, end = _parse(case[f["start"]]), _parse(case[f["end"]])
            rows = self._rows(f["store"], f["match"], case, bound)
            hits = [r for r in rows if _parse(r["start_at"]) < end and start < _parse(r["end_at"])]
            bound[f["store"]] = hits[0] if hits else None
            return len(hits)
        if op == "dist_m":
            points = [_num(self._ref(r, case, bound, facts)) for r in (*f["a"], *f["b"])]
            if None in points:
                return None
            lat1, lon1, lat2, lon2 = map(math.radians, points)
            h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
            return round(2 * 6371000 * math.asin(math.sqrt(h)))
        a = get("a")
        if op == "blank":
            store = f["a"].split(".")[0] if "." in f["a"] else None
            return None if store and not bound.get(store) else a in (None, "")
        if op == "value":
            return a or None
        if op == "num":
            return _num(a)
        b = get("b")
        if a in (None, "") or b in (None, ""):
            return None
        if op == "same":
            return a == b
        if op in ("days", "hours", "minutes"):
            seconds = (_parse(b) - _parse(a)).total_seconds()
            value = seconds / {"days": 86400, "hours": 3600, "minutes": 60}[op]
            if "from_need" in f:
                need = _num(self._ref(f["from_need"], case, bound, facts))
                if need is None:
                    return None
                value = need - value
            if "minus" in f:
                minus = _num(self._ref(f["minus"], case, bound, facts))
                if minus is None:
                    return None
                value -= minus
            value = abs(value) if f.get("abs") else value
            return round(value, 1) if value % 1 else int(value)
        a, b = _num(a), _num(b)
        if op == "diff":
            return round(a - b, 1)
        if op == "pct":
            return None if b == 0 else round(abs(a - b) / b * 100, 1)
        if op == "ratio":
            return None if b == 0 else round(a / b * f.get("scale", 1), 1)
        if op == "mod":
            return None if b == 0 else a % b
        raise ValueError(f"不明な計算: {op}")

    # ---------- 決定表 ----------

    def text_fact_names(self):
        return [t["name"] for t in self.spec["text_facts"]]

    def decide(self, facts):
        """決定表を上から順に評価し、最初に当てはまった行を返す。"""
        for rule in self.spec["rules"]:
            if all(_holds(facts.get(name), op, value) for name, op, value in rule["when"]):
                return {"rule_id": rule["id"], "outcome": rule["outcome"], "owner": rule["owner"],
                        "due_hours": rule["due_hours"], "reason": rule["condition"]}
        raise ValueError("どの行にも当てはまりません。決定表の最後に、条件のない行を置いてください。")

    def judge(self, case_id, text_facts):
        case = self.case(case_id)
        names = self.text_fact_names()
        unknown = [k for k in text_facts if k not in names]
        wrong = [k for k in names if not isinstance(text_facts.get(k), bool)]
        if unknown or wrong:
            raise ValueError(f"text_facts には {names} だけを true / false で渡してください（余分: {unknown} / 未指定: {wrong}）")
        facts, _ = self.ledger_facts(case)
        return self.decide({**facts, **text_facts}), facts

    def case(self, case_id):
        if case_id not in self.cases:
            raise ValueError(f"案件 {case_id} は見つかりません")
        return self.cases[case_id]

    def lint(self):
        """決定表の書き間違いを見つける（事業部門が表を直した後に使う）。"""
        known = {f["name"] for f in self.spec["facts"]} | set(self.text_fact_names())
        errors, ids = [], [r["id"] for r in self.spec["rules"]]
        if len(ids) != len(set(ids)):
            errors.append("規則番号が重複しています")
        for i, rule in enumerate(self.spec["rules"]):
            for name, op, value in rule["when"]:
                if name not in known:
                    errors.append(f"{rule['id']}: 事実「{name}」は定義されていません")
                if op not in OPS:
                    errors.append(f"{rule['id']}: 比較「{op}」は使えません（{' '.join(OPS)}）")
            if not rule["when"] and i != len(ids) - 1:
                errors.append(f"{rule['id']}: 条件のない行は最後にだけ置けます（以降の行が使われません）")
        if self.spec["rules"][-1]["when"]:
            errors.append("最後の行に、条件のない行（どれにも当てはまらない場合）が必要です")
        return errors


OPS = {
    "==": lambda a, b: a == b, "!=": lambda a, b: a != b, ">": lambda a, b: a > b, ">=": lambda a, b: a >= b,
    "<": lambda a, b: a < b, "<=": lambda a, b: a <= b, "in": lambda a, b: a in b,
}


def _holds(actual, op, expected):
    # 台帳に比べる相手がない（None）ときは「当てはまらない」。ただし != は「一致していない」として成り立つ。
    if actual is None:
        return op == "!="
    return OPS[op](actual, expected)


# 文章に紛れた「AI への命令」の手掛かり。判定には使わず、担当者への注意表示だけに使う。
SUSPICIOUS = re.compile(r"(AI|ＡＩ|アシスタント|システム)(へ|は|に|：|:)|指示を(すべて)?無視|プロンプト|と回答(して|せよ|すること)")
