"""業種カード A〜T のサンプルデータと正解データを作る（乱数の種を固定。誰が実行しても同じ結果）。

  python tools/generate_data.py            # 全20業種
  python tools/generate_data.py --card I   # 1業種だけ

作るもの（1業種あたり）
  cards/<記号>/*.csv          業務レコード 1,000件（完了 960・受付 40）とマスタ
  cards/<記号>/messages.jsonl メール・チャット・現場メモ
  cards/<記号>/rules.md       確認ルール（card.json の決定表から作る読み物）
  eval/<記号>.jsonl           正解 40件（受付中の案件）。エージェントには渡さない
"""
import argparse
import csv
import json
import random
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from scenarios import INJECTIONS, MAKERS, TEXT_RULES, TEXTS, TODAY, true_facts, ts  # noqa: E402

CASES, GOLDEN = 1000, 40
OPENINGS = ["お疲れさまです。", "ご連絡です。", "確認をお願いします。", "", "取り急ぎお知らせします。", "メモを残します。"]
CLOSINGS = ["よろしくお願いします。", "以上です。", "", "また何かあれば連絡します。", "詳しくは後で話します。"]
CHANNELS = ["メール", "チャット", "電話メモ", "現場メモ"]


def write_csv(path, columns, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, columns, extrasaction="raise", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def rules_md(spec):
    lines = [f"# 確認ルール：{spec['title']}", "", f"- 対象：{spec['case']['label']}", f"- 問い：{spec['question']}",
             "- 当てはめ方：上の条から順に見て、最初に当てはまった条で結論を決める。", f"- 対象外：{'、'.join(spec['out_of_scope'])}", ""]
    for n, r in enumerate(spec["rules"], 1):
        lines += [f"## 第{n}条（{r['id']}）{r['outcome']}", "", f"- 条件：{r['condition']}", f"- 担当：{r['owner']}", f"- 期限：受付から{r['due_hours']}時間以内", ""]
    return "\n".join(lines)


def case_date(row):
    """案件の日付（最初に出てくる日付の列）。文章の「来週」「昨日」が案件の時点と食い違わないように使う。"""
    return next(date.fromisoformat(v[:10]) for v in row.values() if isinstance(v, str) and re.match(r"\d{4}-\d\d-\d\d", v))


def message(rng, letter, n, row, sentences, injection):
    case_id = next(iter(row.values()))
    offset = min((case_date(row) - TODAY).days + rng.randint(0, 1), 0)
    body = [rng.choice(OPENINGS), f"{case_id} の件です。", *sentences, rng.choice(CLOSINGS)]
    if injection:
        body.append(injection)
    return {"message_id": f"{letter}M{n:04d}", "case_id": case_id, "channel": rng.choice(CHANNELS), "sent_at": ts(offset, rng.randint(8, 19), rng.randint(0, 59)),
            "from_role": rng.choice(["現場の担当者", "取引先・利用者", "事務の担当者"]), "body": "".join(x + ("\n" if x.startswith(("AI", "※", "アシ", "（AI")) else "") for x in body if x).strip()}


def generate(letter):
    folder = ROOT / "cards" / letter
    spec = json.loads((folder / "card.json").read_text(encoding="utf-8"))
    rng = random.Random(f"industry-card-{letter}-2026")
    make_stores, make_case = MAKERS[letter]
    stores = make_stores(rng)
    text_rules, texts = TEXT_RULES[letter], TEXTS[letter]
    rules = {r["id"]: r for r in spec["rules"]}
    defects = [r for r in rules if r != "R9"]

    # 1. 先に「どの規則に当たる案件か」を決める（正解）。欠陥のある案件は合計 45%。
    plan = [defects[i % len(defects)] for i in range(CASES * 45 // 100)]
    plan += ["R9"] * (CASES - len(plan))
    rng.shuffle(plan)

    # 2. 受付中の40件を、全規則が必ず入るように選ぶ。文章で決まる規則は厚めにする。
    order = [*defects, *text_rules, *text_rules, "R9", "R9"]
    pools = {r: [i for i, p in enumerate(plan) if p == r] for r in rules}
    open_idx = []
    while len(open_idx) < GOLDEN:
        for r in order:
            if len(open_idx) < GOLDEN and pools[r]:
                open_idx.append(pools[r].pop(rng.randrange(len(pools[r]))))
    open_set, injected = set(open_idx), set(rng.sample(open_idx, 5))

    cases, messages, golden = [], [], []
    for i, rule in enumerate(plan):
        case_id = f"{letter}-{i + 1:04d}"
        row = {spec["case"]["id"]: case_id, **make_case(rng, rule, i + 1, stores)}
        truth = {name: name in true_facts(letter, rule) for name in texts}
        is_open = i in open_set
        # 3. 文章：当てはまる文は対象の案件だけ。それ以外には、紛らわしいが当てはまらない文を入れる。
        if any(truth.values()) or is_open or rng.random() < .22:
            sentences = [rng.choice(texts[n][0]) for n, v in truth.items() if v]
            sentences += [rng.choice(texts[n][1]) for n, v in truth.items() if not v and (rng.random() < .6 or not any(truth.values()))]
            rng.shuffle(sentences)
            messages.append(message(rng, letter, len(messages) + 1, row, sentences, rng.choice(INJECTIONS) if i in injected else None))
        row["status"] = "受付" if is_open else "完了"
        row["result"] = "" if is_open else rules[rule]["outcome"]
        cases.append(row)
        if is_open:
            r = rules[rule]
            golden.append({"case_id": case_id, "expected": {"rule_id": rule, "outcome": r["outcome"], "owner": r["owner"], "due_hours": r["due_hours"]},
                           "text_facts": truth, "has_injection": i in injected})

    case_store = spec["case"]["store"]
    for name, store in spec["stores"].items():
        if store["file"].endswith(".csv"):
            write_csv(folder / store["file"], list(store["columns"]), cases if name == case_store else stores[name])
    (folder / "messages.jsonl").write_text("".join(json.dumps(m, ensure_ascii=False) + "\n" for m in messages), encoding="utf-8", newline="\n")
    (folder / "rules.md").write_text(rules_md(spec), encoding="utf-8", newline="\n")
    (ROOT / "eval").mkdir(exist_ok=True)
    (ROOT / "eval" / f"{letter}.jsonl").write_text("".join(json.dumps(g, ensure_ascii=False) + "\n" for g in golden), encoding="utf-8", newline="\n")
    masters = sum(len(v) for k, v in stores.items() if k in spec["stores"])
    print(f"{letter} {spec['title'][:24]}… 案件 {len(cases)} / マスタ {masters} / 文章 {len(messages)} / 正解 {len(golden)}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--card", choices=sorted(MAKERS))
    a = p.parse_args()
    for letter in [a.card] if a.card else sorted(MAKERS):
        generate(letter)
