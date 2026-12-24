"""エージェントに必要なロールを「計画 → 確認」する。このスクリプト自身は何も変更しない。

  python roles.py plan   --rg <RG> --suffix <接尾辞> [--business <グループのオブジェクトID>]
  python roles.py verify （plan と同じ引数）

plan は「誰に・どのロールを・どの範囲に・なぜ・いつ外すか」の表と、実行する az コマンドを出す。
承認の後で1行ずつ実行すると、フック（guard-azure）が各行を検査できる。verify は実際の割り当てと計画の差を出す。
"""
import argparse
import json
import subprocess
import sys

# ロールの表示名は改称されることがあるため、ID で指定する
ROLES = {
    "Foundry User": "53ca6127-db72-4b80-b1b0-d745d6d5456d",
    "Foundry Project Manager": "eadc314b-1a2d-4efa-be10-5d325db5065e",
    "Search Index Data Reader": "1407120a-92aa-4202-b7e9-c0e197c71c8f",
    "Search Index Data Contributor": "8ebe5a00-799e-43f5-93ac-243d3dce84a7",
    "Search Service Contributor": "7ca78c08-252a-4471-8644-bb5ff32d4ba0",
    "Cognitive Services User": "a97b65f3-24c7-4388-baec-2e87135dc908",
}


def az(*args):
    out = subprocess.run(["az", *args, "-o", "json"], capture_output=True, text=True, encoding="utf-8", shell=sys.platform == "win32")
    if out.returncode:
        sys.exit(f"az {' '.join(args[:4])} が失敗しました:\n{out.stderr.strip()}")
    return json.loads(out.stdout or "null")


def build_plan(a):
    foundry = az("cognitiveservices", "account", "show", "-n", f"aif-{a.suffix}", "-g", a.rg, "--query", "id")
    project = az("cognitiveservices", "account", "project", "show", "-n", f"aif-{a.suffix}", "-g", a.rg, "--project-name", "proj-agent",
                 "--query", "{id:id, principal:identity.principalId}")
    search = az("search", "service", "show", "-n", f"srch-{a.suffix}", "-g", a.rg, "--query", "id")
    web = az("webapp", "identity", "show", "-n", f"records-{a.suffix}", "-g", a.rg, "--query", "principalId")
    me = az("ad", "signed-in-user", "show", "--query", "id")
    done, end = "構築が終わったら", "エージェントを廃止するとき"
    plan = [
        ("構築担当（あなた）", me, "User", "Search Service Contributor", search, "ナレッジベースを作る", done),
        ("構築担当（あなた）", me, "User", "Search Index Data Contributor", search, "規程と完了案件を登録する", done),
        ("構築担当（あなた）", me, "User", "Foundry Project Manager", foundry, "エージェントと接続を作る", done),
        ("エージェント（プロジェクトの ID）", project["principal"], "ServicePrincipal", "Search Index Data Reader", search, "Foundry IQ を読む（読み取りだけ）", end),
        ("台帳サーバー（records の ID）", web, "ServicePrincipal", "Cognitive Services User", foundry, "Microsoft-Decision を呼ぶ", end),
    ]
    if a.business:
        plan.append(("事業部門（グループ）", a.business, "Group", "Foundry User", project["id"], "エージェントを試す・使う", "異動・退職のとき（グループで管理）"))
    return plan


def short(scope):
    return "/".join(scope.split("/")[-2:])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=["plan", "verify"])
    p.add_argument("--rg", required=True)
    p.add_argument("--suffix", required=True)
    p.add_argument("--business", help="事業部門のグループのオブジェクトID")
    a = p.parse_args()
    plan = build_plan(a)
    if a.action == "plan":
        print("| # | 誰に | ロール | 範囲 | なぜ | 外す時期 |\n|---|---|---|---|---|---|")
        for i, (who, _, _, role, scope, why, until) in enumerate(plan, 1):
            print(f"| {i} | {who} | {role} | {short(scope)} | {why} | {until} |")
        print("\n承認の後に、1行ずつ実行するコマンド:")
        for _, pid, kind, role, scope, *_ in plan:
            print(f'az role assignment create --assignee-object-id {pid} --assignee-principal-type {kind} --role {ROLES[role]} --scope "{scope}"')
        return
    missing = 0
    print("| 誰に | ロール | 範囲 | 状態 |\n|---|---|---|---|")
    for who, pid, _, role, scope, *_ in plan:
        rows = az("role", "assignment", "list", "--scope", scope, "--query",
                  f"[?principalId=='{pid}' && ends_with(roleDefinitionId, '{ROLES[role]}')].id")
        missing += not rows
        print(f"| {who} | {role} | {short(scope)} | {'付与済み' if rows else '未付与'} |")
    agent = plan[3][1]
    extra = [r["role"] for r in az("role", "assignment", "list", "--all", "--assignee", agent, "--query", "[].{role:roleDefinitionName}") if r["role"] != "Search Index Data Reader"]
    print(f"\nエージェントの ID に付いている、計画にないロール: {', '.join(extra) or 'なし'}")
    print("OK" if not missing else f"未付与 {missing} 件（反映に数分かかることがあります）")
    sys.exit(1 if missing or extra else 0)


if __name__ == "__main__":
    main()
