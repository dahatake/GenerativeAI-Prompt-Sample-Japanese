"""Web IQ の API キーを置く・確かめる（Python 標準ライブラリのみ）。

  python webiq.py set-key [--data-dir DIR]   # 本人のターミナルで実行。キーは画面に出さずに入力する
  python webiq.py check   [--data-dir DIR]   # 固定の検索語で 1 回だけ呼び、件数と出典ドメインを表示する

キーの置き場所は、苦情対応プラグインの MCP サーバーが読む場所と同じ:
  1. 環境変数 WEBIQ_API_KEY
  2. <data-dir>/webiq-api-key（data-dir の既定は環境変数 PLUGIN_DATA、なければ ~/.retail-claim-assistant）
キーはリポジトリや mcp.json に書かない（Agent Plugins 仕様: env はパッケージの公開データ）。
"""
import argparse
import getpass
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ENDPOINT = "https://api.microsoft.ai/v3/search/web"
SITES = ["caa.go.jp", "nite.go.jp", "mhlw.go.jp", "pmda.go.jp", "meti.go.jp", "maff.go.jp", "kokusen.go.jp"]
CHECK_QUERY = "モバイルバッテリー リコール 回収 事故 注意喚起"


def key_file(data_dir):
    return Path(data_dir or os.environ.get("PLUGIN_DATA") or Path.home() / ".retail-claim-assistant") / "webiq-api-key"


def load_key(data_dir):
    if os.environ.get("WEBIQ_API_KEY"):
        return os.environ["WEBIQ_API_KEY"].strip(), "環境変数 WEBIQ_API_KEY"
    f = key_file(data_dir)
    return (f.read_text(encoding="utf-8").strip(), str(f)) if f.is_file() else (None, str(f))


def set_key(args):
    key = getpass.getpass("Web IQ の API キー（入力は表示されません）: ").strip()
    if not key:
        sys.exit("キーが空です。")
    f = key_file(args.data_dir)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(key, encoding="utf-8")
    if os.name != "nt":
        f.chmod(0o600)
    print(f"保存しました: {f}")
    print("MCP サーバーが PLUGIN_DATA を別の場所にしている場合は、同じ内容を環境変数 WEBIQ_API_KEY に設定してください。")


def check(args):
    key, where = load_key(args.data_dir)
    if not key:
        sys.exit(f"キーが見つかりません（{where}）。先に set-key を実行してください。")
    body = {"query": CHECK_QUERY, "maxResults": 10, "language": "ja", "region": "JP",
            "contentFormat": "passage", "maxLength": 300, "includeSites": SITES}
    req = urllib.request.Request(ENDPOINT, data=json.dumps(body, ensure_ascii=False).encode("utf-8"), method="POST",
                                 headers={"x-apikey": key, "content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as res:
            data = json.loads(res.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        hint = {401: "キーが正しくない", 403: "AppID に権限がない／機能が有効でない", 429: "レート制限"}.get(e.code, "")
        sys.exit(f"NG: HTTP {e.code} {hint}（キーの場所: {where}）")
    hosts = [urllib.parse.urlsplit(r.get("url", "")).hostname for r in data.get("webResults", [])]
    print(f"OK: {len(hosts)} 件（キーの場所: {where}）")
    for h in sorted(set(hosts)):
        print(f"  - {h}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("set-key", set_key), ("check", check)):
        p = sub.add_parser(name)
        p.add_argument("--data-dir")
        p.set_defaults(fn=fn)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
