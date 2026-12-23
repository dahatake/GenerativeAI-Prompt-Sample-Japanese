"""苦情対応エージェントに必要なロール割り当てを「計画 → 確認」する。

  python roles.py plan   --rg <RG> --account <Foundry> --project <プロジェクト> --search <AI Search> [--business <オブジェクトID>]
  python roles.py verify (plan と同じ引数)

plan は「誰に・どのロールを・どの範囲に・なぜ」の表と、実行する az コマンドを出力するだけで、何も変更しない。
コマンドは AI（または人）が1行ずつ実行する。1行ずつにするのは、iq-access-admin のフック（guard-rbac）が
各コマンドを検査できるようにするため。verify は実際の割り当てを読み取り、計画との差分を出す。
必要なもの: Azure CLI（az login 済み）
"""
import argparse
import json
import subprocess
import sys

# 名前は改称されることがある（Azure AI User → Foundry User など）ため、ID で指定する
ROLES = {
    "Foundry User": "53ca6127-db72-4b80-b1b0-d745d6d5456d",
    "Foundry Project Manager": "eadc314b-1a2d-4efa-be10-5d325db5065e",
    "Search Index Data Reader": "1407120a-92aa-4202-b7e9-c0e197c71c8f",
    "Search Index Data Contributor": "8ebe5a00-799e-43f5-93ac-243d3dce84a7",
    "Search Service Contributor": "7ca78c08-252a-4471-8644-bb5ff32d4ba0",
}


def az(*args):
    out = subprocess.run(["az", *args, "-o", "json"], capture_output=True, text=True, encoding="utf-8", shell=sys.platform == "win32")
    if out.returncode != 0:
        sys.exit(f"az {' '.join(args)} が失敗しました:\n{out.stderr.strip()}")
    return json.loads(out.stdout or "null")


def build_plan(a):
    account_id = az("cognitiveservices", "account", "show", "-n", a.account, "-g", a.rg, "--query", "id")
    project = az("cognitiveservices", "account", "project", "show", "-n", a.account, "-g", a.rg, "--project-name", a.project,
                 "--query", "{id:id, principal:identity.principalId}")
    search_id = az("search", "service", "show", "-n", a.search, "-g", a.rg, "--query", "id")
    me = az("ad", "signed-in-user", "show", "--query", "id")
    if not project["principal"]:
        sys.exit("Foundry プロジェクトにシステム割り当てマネージド ID がありません。先に有効にしてください。")

    plan = [
        ("あなた（構築担当）", me, "User", "Search Service Contributor", search_id, "Foundry IQ のインデックス・ナレッジソース・ナレッジベースを作る"),
        ("あなた（構築担当）", me, "User", "Search Index Data Contributor", search_id, "規程と過去事例をインデックスに登録する"),
        ("あなた（構築担当）", me, "User", "Foundry Project Manager", account_id, "Foundry IQ への接続（プロジェクト接続）を作る"),
        ("Foundry プロジェクト（エージェント実行時）", project["principal"], "ServicePrincipal", "Search Index Data Reader", search_id,
         "エージェントがナレッジベースを読む（読み取りのみ）"),
    ]
    if a.business:
        plan.append(("事業部門の利用者（グループ推奨）", a.business, a.business_type, "Foundry User", project["id"],
                     "Foundry ポータルでエージェントを試す・評価する（プロジェクト内だけ）"))
    return plan


def command(row):
    _, pid, ptype, role, scope, _ = row
    return (f'az role assignment create --assignee-object-id {pid} --assignee-principal-type {ptype} '
            f'--role {ROLES[role]} --scope "{scope}"')


def short(scope):
    return "/".join(scope.split("/")[-2:]) if "/projects/" not in scope else "/".join(scope.split("/")[-4:])


def cmd_plan(a):
    plan = build_plan(a)
    print("| # | 誰に | ロール | 範囲 | なぜ |\n|---|---|---|---|---|")
    for i, (who, _, _, role, scope, why) in enumerate(plan, 1):
        print(f"| {i} | {who} | {role} | {short(scope)} | {why} |")
    print("\n実行するコマンド（確認後に1行ずつ実行）:")
    for row in plan:
        print(command(row))


def cmd_verify(a):
    plan = build_plan(a)
    missing = 0
    print("| 誰に | ロール | 範囲 | 状態 |\n|---|---|---|---|")
    for who, pid, _, role, scope, _ in plan:
        found = az("role", "assignment", "list", "--assignee", pid, "--scope", scope, "--include-inherited",
                   "--query", f"[?roleDefinitionId!=null && ends_with(roleDefinitionId, '{ROLES[role]}')].scope")
        ok = bool(found)
        missing += not ok
        print(f"| {who} | {role} | {short(scope)} | {'付与済み' if ok else '未付与'} |")
    # 計画にない強いロールが範囲内に付いていないかも確認する
    extra = az("role", "assignment", "list", "--resource-group", a.rg, "--query",
               "[?roleDefinitionName=='Owner' || roleDefinitionName=='User Access Administrator'].{who:principalName, role:roleDefinitionName, scope:scope}")
    if extra:
        print("\n注意: このリソースグループに次の強いロールがあります（継承を含まない直接割り当て）。必要か確認してください。")
        for e in extra:
            print(f"- {e['who']}: {e['role']} ({short(e['scope'])})")
    print("\nOK" if missing == 0 else f"\n未付与 {missing} 件")
    sys.exit(0 if missing == 0 else 1)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=["plan", "verify"])
    p.add_argument("--rg", required=True)
    p.add_argument("--account", required=True, help="Foundry リソース名")
    p.add_argument("--project", required=True, help="Foundry プロジェクト名")
    p.add_argument("--search", required=True, help="AI Search（Foundry IQ）サービス名")
    p.add_argument("--business", help="事業部門の利用者またはグループのオブジェクトID")
    p.add_argument("--business-type", default="Group", choices=["Group", "User"])
    a = p.parse_args()
    cmd_plan(a) if a.action == "plan" else cmd_verify(a)


if __name__ == "__main__":
    main()
