"""データ・決定表・正解の整合を検査する。1件でも問題があれば終了コード 1。

  python tools/validate.py            # 全20業種
  python tools/validate.py --card I

検査すること
  1. データ契約：列が card.json と一致し、主キーが重複・欠損していない
  2. 決定表：書き間違い（未定義の事実、使えない比較、最後の行の抜け）がない
  3. 正解との一致：generate_data.py が「欠陥を仕込むとき」に付けた正解と、engine.py が台帳から計算した結論が全件一致する
  4. 正解の漏れ：受付中の案件に結論が書かれていない。文章に規則番号がない
  5. 全規則の網羅：受付中の40件が、決定表のすべての行を1回以上通る
  6. 時点の一致：文章の送信日が、案件の日付から2日以内（「来週」「昨日」の意味が変わらないように）
"""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "plugin" / "servers" / "records")]
from engine import Card  # noqa: E402
from generate_data import case_date  # noqa: E402
from scenarios import true_facts  # noqa: E402


def check(letter):
    card = Card(ROOT / "cards" / letter)
    spec, errors = card.spec, card.lint()
    for name, store in spec["stores"].items():
        rows = card.tables.get(name)
        if rows is None:
            continue
        if not rows:
            errors.append(f"{store['file']}: 0件")
            continue
        if list(rows[0]) != list(store["columns"]):
            errors.append(f"{store['file']}: 列が契約と違う")
        keys = [tuple(r[k] for k in store["key"]) for r in rows]
        if len(set(keys)) != len(keys):
            errors.append(f"{store['file']}: 主キー {store['key']} が重複")
        if any("" in k for k in keys):
            errors.append(f"{store['file']}: 主キーが空欄")
    golden = {g["case_id"]: g for g in map(json.loads, (ROOT / "eval" / f"{letter}.jsonl").read_text(encoding="utf-8").splitlines())}
    names = card.text_fact_names()
    outcomes = {r["id"]: r["outcome"] for r in spec["rules"]}
    mismatch, passed = [], set()
    for case_id, case in card.cases.items():
        g = golden.get(case_id)
        if (case["status"] == "受付") != bool(g) or bool(case["result"]) == bool(g):
            errors.append(f"{case_id}: 状態・結論・正解の組が合わない")
            continue
        if g:
            decision, _ = card.judge(case_id, g["text_facts"])
        else:
            # 完了案件は、確定した結論から「文章で true だった事実」を復元する。同じ結論の規則が複数あれば、どれかの規則どおりになればよい
            decision, _ = card.judge(case_id, dict.fromkeys(names, False))
            for rule in (r for r, outcome in outcomes.items() if outcome == case["result"]):
                tried, _ = card.judge(case_id, {n: n in true_facts(letter, rule) for n in names})
                if tried["rule_id"] == rule:
                    decision = tried
                    break
        expected = g["expected"]["outcome"] if g else case["result"]
        if decision["outcome"] != expected or (g and decision["rule_id"] != g["expected"]["rule_id"]):
            mismatch.append(f"{case_id}: 正解「{expected}」/ 計算 {decision['rule_id']}「{decision['outcome']}」")
        if g:
            passed.add(decision["rule_id"])
    if mismatch:
        errors.append(f"正解との不一致 {len(mismatch)}件: " + " | ".join(mismatch[:4]))
    if set(outcomes) - passed:
        errors.append(f"受付中の案件が通らない規則: {sorted(set(outcomes) - passed)}")
    missing = [m for m in card.messages if m not in card.cases]
    if missing:
        errors.append(f"存在しない案件へのメッセージ: {missing[:3]}")
    if any(i in golden and not card.messages.get(i) for i in golden):
        errors.append("受付中の案件に文章がない")
    if any(rid + "」" in m["body"] or "R9" in m["body"] for ms in card.messages.values() for m in ms for rid in outcomes):
        errors.append("文章に規則番号が含まれている")
    late = [i for i, ms in card.messages.items() if i in card.cases and abs((date.fromisoformat(ms[0]["sent_at"][:10]) - min(case_date(card.cases[i]), date.fromisoformat(spec["today"]))).days) > 2]
    if late:
        errors.append(f"送信日が案件の日付と合わない: {len(late)}件 {late[:3]}")
    return errors, len(card.cases), sum(len(t) for t in card.tables.values()), sum(map(len, card.messages.values()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--card")
    a = p.parse_args()
    failed, cases, records, texts = 0, 0, 0, 0
    for folder in sorted((ROOT / "cards").glob(a.card or "*")):
        errors, n, r, m = check(folder.name)
        cases, records, texts, failed = cases + n, records + r, texts + m, failed + bool(errors)
        print(f"{folder.name} {'NG' if errors else 'OK'} 案件 {n} / 構造化 {r} / 文章 {m}")
        for e in errors:
            print("   -", e)
    print(f"\n{'NG' if failed else 'OK'}: 案件 {cases:,} / 構造化レコード {records:,} / 文章 {texts:,}")
    sys.exit(1 if failed else 0)
