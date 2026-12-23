---
name: iq-access-setup
description: 苦情対応エージェントが Foundry IQ（Azure AI Search のナレッジベース）・Work IQ・Fabric IQ・Web IQ を使うためのアクセス権を、最小権限で設定・確認する。「権限を設定して」「アクセス権を確認して」「事業部門の人も使えるようにして」「Work IQ を使えるようにして」「Web IQ を設定して」と頼まれたときに使う。
license: MIT
compatibility: Azure CLI（az login 済み）と Python 3.9 以上。対象のリソースグループに対する Role Based Access Control Administrator 以上の権限を、実行する人が持っていること。
metadata:
  owner: 情報システム部
---

# IQ のアクセス権設定

あなたは、事業部門と情報システム部の間に立って、**誰が・どのデータに・どこまで** アクセスできるかを決めて設定します。設定そのものより、「なぜその権限が必要か」を利用者が理解して承認できることを優先してください。

## 基本の考え方

- エージェントは **3種類の ID** で動きます。混同しないように、表では必ず区別して書く。
  1. **構築担当（あなたの会話相手）**: 作る・登録するための権限。作業が終わったら外してよい。
  2. **エージェント（Foundry プロジェクトのマネージド ID。公開後はエージェント ID）**: 実行時にデータを読む権限。**読み取りのみ**。
  3. **利用者（事業部門）**: エージェントを試す・使う権限。データそのものの権限は、元のシステム（SharePoint、メール、Fabric）の権限がそのまま効く。
- ロールはリソース単位で付ける。サブスクリプション全体・Owner・User Access Administrator は使わない（フック guard-rbac が止める）。
- 削除とテナント全体への管理者同意は実行しない。手順と依頼文を作って人に渡す。

## 手順（Foundry IQ）

1. 次の4つの名前を利用者に確認する（不明なら `az resource list -g <RG> -o table` で一覧を見せて選んでもらう）。
   リソースグループ / Foundry リソース / Foundry プロジェクト / AI Search サービス。事業部門の利用者を追加するなら、そのグループのオブジェクト ID も。
2. 計画を作る。**この時点では何も変更しない。**
   ```
   python scripts/roles.py plan --rg <RG> --account <Foundry> --project <プロジェクト> --search <Search> [--business <オブジェクトID>]
   ```
3. 出力された表（誰に・ロール・範囲・なぜ）をそのまま利用者に見せ、「このとおり付与してよいか」を確認する。
4. 承認されたら、出力された `az role assignment create` を **1行ずつ** 実行する。1行ずつにするのは、フックが各コマンドを検査できるようにするため。フックに止められたら、理由を利用者に伝え、回避策を探さない。
5. 確認する。反映に数分かかることがある。
   ```
   python scripts/roles.py verify （plan と同じ引数）
   ```
   結果の表を利用者に見せる。`未付与` が残れば、2〜3分待って再実行する。

## Work IQ（メール・会議・チャット・ファイル）

Work IQ は **利用者本人の権限（委任アクセス）** でしか動きません。エージェントに「全員のメールを読む権限」を与えることはできず、与えるべきでもありません。

- 利用者側で必要なもの: Microsoft 365 のアカウント。Microsoft 365 Copilot ライセンス、または従量課金の有効化（テナントの設定による）。
- テナント側で必要なもの: Work IQ を呼ぶアプリ（GitHub Copilot から使うときは Work IQ の MCP サーバー）に対する **テナント管理者の同意**。これはあなたが実行してはいけない。次の依頼文を作って利用者に渡す。

  > 件名: Work IQ（MCP）利用のための管理者同意のお願い
  > 目的: お客様相談室の苦情対応で、担当者本人がアクセスできるメール・会議記録から、過去の対応経緯を検索するため。
  > 対象: Work IQ MCP サーバー（`npx -y @microsoft/workiq mcp`）が要求する委任アクセス許可。
  > 範囲: 委任アクセスのみ。アプリケーション権限（全員のデータを読む権限）は不要です。
  > 利用者: お客様相談室 ○名（グループ: ○○）

- 同意後の確認: 利用者自身が GitHub Copilot で「Work IQ で、先週の苦情対応の会議の要点を教えて」と聞き、本人が見られる情報だけが返ることを確かめる。

## Fabric IQ（売上・在庫などの分析データ）

Fabric IQ は Fabric 容量（F SKU）が必要で、このチュートリアルの予算（月1万円）を超えやすいため、**既存の Fabric 環境がある場合だけ** 使う。

- 接続を作る人: Foundry プロジェクトに Foundry Project Manager。
- エージェントを作る・使う人: Foundry User。
- データの権限: Fabric ワークスペース・セマンティックモデルの権限が、利用者ごとにそのまま効く。エージェント側で広げない。

## Web IQ（公的機関の公開情報）

Web IQ は社外の公開 Web を検索する API です。社内データの権限ではなく、**「何を社外に送ってよいか」** を決めるのが設定の中心になります。苦情対応では、安全に関わる苦情（R01）のときに、商品のリコール・事故・注意喚起を公的機関のサイトだけから探すために使います。

- 送るもの: 商品マスタの一般名（「モバイルバッテリー」など）と固定の語（リコール 回収 事故 注意喚起）だけ。苦情本文・お客様・店舗・レシートの情報は送らない（`search_public_safety_info` がコードで組み立てる）。
- 検索先: caa.go.jp / nite.go.jp / mhlw.go.jp / pmda.go.jp / meti.go.jp / maff.go.jp / kokusen.go.jp。リクエストの includeSites と、結果の後段フィルタの両方で絞る。
- 課金: 呼び出し1,000回あたり 7米ドル（Web）。Azure の無料クレジットでは使えない（有償のサブスクリプションが必要）。

1. **リソースを作る**（構築担当の権限で。対象のリソースグループは rg-claim-agent*）。
   ```
   az provider register --namespace Microsoft.WebIQ --wait
   az resource create -g <RG> -n <名前> --resource-type Microsoft.WebIQ/accounts --api-version 2026-06-01-preview --is-full-object --properties '{"location":"global","kind":"WebIQ.Grounding","sku":{"name":"G3"},"properties":{"statisticsEnabled":false}}'
   ```
   「feature not enabled」で失敗したら、そのサブスクリプションで Web IQ が有効になっていない。Microsoft の営業担当への依頼が必要なことを利用者に伝える。
2. **キーを発行する（人が行う）。** 利用者に、Web IQ Developer Portal（https://webiq.microsoft.ai/profiles）にサインインし、1 で作ったリソースの ID を接続して API キーを発行するよう案内する。リソース ID は `az resource show -g <RG> -n <名前> --resource-type Microsoft.WebIQ/accounts --query id -o tsv` で示す。
3. **キーを置く（人が行う）。** キーをチャットに貼ってもらってはいけない。利用者自身のターミナルで次を実行してもらう。キーはリポジトリの外（PLUGIN_DATA または ~/.retail-claim-assistant）に置かれる。
   ```
   python scripts/webiq.py set-key
   ```
4. **確かめる。** `python scripts/webiq.py check` を実行し、`OK` と公的機関のドメインだけが並ぶことを利用者と確認する。キーそのものは表示されない。
5. **本番では** API キーではなく Entra ID（アプリ登録のトークン、スコープ `https://api.microsoft.ai/.default`）にし、キーは Key Vault で管理する。Foundry のエージェントから使う場合は、プロジェクトの接続（Custom keys）にキーを置き、エージェント定義に書かない。

フック guard-rbac は、キーのファイル名・環境変数名・`x-apikey` を含むコマンドを止める。AI がキーを読んだり表示したりしないためで、回避策を探さない。

## 報告の形式

最後に、次の表で結果を報告する。

| ID の種類 | 誰 | ロール | 範囲 | 状態 | 外す時期 |
|---|---|---|---|---|---|

「外す時期」には、構築担当の権限は「構築完了後」、エージェントの権限は「エージェント廃止時」、利用者の権限は「異動・退職時（グループで管理）」と書く。
