"""業種カードから、そのまま配れる Agent Plugin（1業務 = 1パッケージ）を作る。

  python tools/build_plugin.py --card I              # dist/reorder-check/ と dist/reorder-check.zip
  python tools/build_plugin.py --card I --out <DIR>

パッケージの中身（Agent Plugins 1.1.0）
  plugin.json / mcp.json / hooks.json / skills/check-record/SKILL.md
  servers/records/{server,engine}.py と servers/records/card/（決定表・サンプルデータ）
正解データ（eval/）は入れない。
"""
import argparse
import json
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT_FILES = ["plugin.json", "skills/check-record/SKILL.md"]


def build(letter, out):
    card = ROOT / "cards" / letter
    spec = json.loads((card / "card.json").read_text(encoding="utf-8"))
    target = Path(out) / spec["plugin_name"]
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(ROOT / "plugin", target, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(card, target / "servers" / "records" / "card")
    web_step = ("" if not spec["web_iq"] else
                f"\n5. 判定が {'・'.join(spec['web_iq']['when_rules'])} のときだけ `public_info` を呼び、公的機関の公表情報を参考として添える。結論は変えない。"
                "`used` が false なら、その理由を1行で書く。")
    values = {"plugin_name": spec["plugin_name"], "industry": spec["industry"], "title": spec["title"], "question": spec["question"],
              "case_label": spec["case"]["label"], "card": letter, "out_of_scope": "、".join(spec["out_of_scope"]), "web_step": web_step}
    for name in TEXT_FILES:
        path = target / name
        text = path.read_text(encoding="utf-8")
        for key, value in values.items():
            text = text.replace("{{" + key + "}}", value)
        path.write_text(text, encoding="utf-8", newline="\n")
    archive = target.with_suffix(".zip")
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(p for p in target.rglob("*") if p.is_file()):
            z.write(f, f.relative_to(target.parent).as_posix())
    return target


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--card", required=True, choices=[c.name for c in sorted((ROOT / "cards").iterdir())])
    p.add_argument("--out", default=ROOT / "dist")
    a = p.parse_args()
    folder = build(a.card, a.out)
    print(f"作成: {folder}\n配布用: {folder.with_suffix('.zip')}")
    print(f'試す: copilot --plugin-dir "{folder.resolve()}"')
