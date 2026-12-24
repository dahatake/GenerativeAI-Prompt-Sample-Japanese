---
name: iq-access-setup
description: エージェントが Foundry IQ・Fabric IQ・Work IQ・Web IQ と台帳サーバーを使うためのアクセス権を、最小権限で計画・設定・確認する。「権限を設定して」「誰が何を読めるか教えて」「Work IQ を使えるようにして」「Web IQ を使えるようにして」「事業部門の人にも使わせたい」と頼まれたときに使う。
license: MIT
compatibility: Azure CLI（az login 済み）と Python 3.10 以上。ロールを付ける操作には、対象リソースでロールを割り当てられる権限が必要。
metadata:
  owner: ソフトウェアエンジニア / 情報システム部
---

# アクセス権を会話で設定する

設定そのものより、**「誰が・何を・なぜ読めるのか」を利用者が理解して承認できること**を優先する。承認の前には何も変更しない。

## 4つの ID を区別する

| ID | 使う場面 | 付ける権限 |
|---|---|---|
| 構築担当（会話の相手） | 作る・登録する | 作業の間だけ。終わったら外す |
| エージェント（Foundry プロジェクトの ID） | 動くとき | 読み取りだけ |
| 台帳サーバー（App Service の ID） | Microsoft-Decision を呼ぶとき | モデルの呼び出しだけ |
| 利用者本人 | Work IQ・Fabric IQ を使うとき | 元のシステムの権限がそのまま効く。エージェント側で広げない |

## 手順（Azure のロール）

1. リソースグループ名と接尾辞を確かめる。
2. `python scripts/roles.py plan --rg <RG> --suffix <接尾辞>` を実行し、表をそのまま見せて承認を待つ。
3. 承認されたら、表示された `az role assignment create` を**1行ずつ**実行する。フックに止められたら理由を伝え、別の書き方で回避しない。
4. 1〜2分待ち、`python scripts/roles.py verify`（引数は plan と同じ）で確かめ、結果の表を見せる。

台帳サーバーの入口は、`tools/foundry.py infra` が Entra ID の認証を有効にし、このプロジェクトの ID だけを通す設定にしている。

## Foundry IQ（規程・過去の案件）

エージェントの ID に Search Index Data Reader を付ける。読む人によって見せる範囲を変えたい文書は、この方法では登録しない（全員に見える）。文書ごとの権限が必要なら、Foundry IQ の権限付きのナレッジソースを検討する。

## Fabric IQ（業務システムの表データ）

Fabric の有償の容量が必要。既存の Fabric 環境があるときだけ使う。

1. `card.json` の `stores` を、Fabric のオントロジーまたはセマンティックモデルに対応付ける案を表で示す。
2. 利用者本人に、対象の項目の閲覧権限があることを Fabric の管理者に確認してもらう。
3. 構築担当に Foundry Project Manager、利用者に Foundry User が必要。接続の認証は「利用者本人」を選ぶ。

## Work IQ（本人のメール・会議・チャット）

利用者本人の権限でだけ動く。アプリだけの権限（全員のメールを読む権限）は使えず、付けてはいけない。

テナントの管理者による1回だけの準備が必要。あなたは実行せず、次の依頼文を埋めて利用者に渡す。

> 件名：Work IQ 利用の準備のお願い
> 目的：{業務名}で、担当者本人が読めるメール・会議の記録から、判断に必要な経緯を探すため
> お願い：Work IQ のサービスプリンシパルの準備と、委任アクセス許可 `WorkIQAgent.Ask` への管理者の同意、Copilot Credits の従量課金と上限額の設定
> 範囲：委任アクセスだけ。アプリケーション権限は不要
> 利用者：{グループ名}（{人数}名）
> 手順：https://learn.microsoft.com/microsoft-365/copilot/extensibility/work-iq/mcp/quickstart/foundry

準備ができたら、Foundry の接続で Work IQ MCP（`https://workiq.svc.cloud.microsoft/mcp`）を追加し、`require_approval` は `always` にする。

## Web IQ（公開情報）

社内の権限ではなく、**何を社外に送ってよいか**を決める。`card.json` の `web_iq` に、使う規則・検索語のひな形・検索先のサイトを書く。`web_iq` が空の業務では使わない。

1. `web_iq` の内容を表で見せ、「社外に送る語」と「検索先」の承認を取る。
2. リソースを作る（有償のサブスクリプションが必要。無料クレジットでは使えない）。
   ```
   az resource create -g <RG> -n webiq-<接尾辞> --resource-type Microsoft.WebIQ/accounts --api-version 2026-06-01-preview --is-full-object --properties '{"location":"global","kind":"WebIQ.Grounding","sku":{"name":"G3"},"properties":{"statisticsEnabled":false}}'
   ```
3. **ここからは人が行う。** Web IQ のポータル（https://webiq.microsoft.ai/profiles）でリソースをつなぎ、API キーを発行する。キーはチャットに貼らず、自分のターミナルまたは Azure ポータルで、台帳サーバーのアプリ設定 `WEBIQ_API_KEY` に入れる。本番では Key Vault の参照にする。
4. 対象の案件で `public_info` を呼び、`query` に案件の情報が入っていないことを一緒に確かめる。

## 報告

最後に「ID・ロール・範囲・状態・外す時期」の表と、まだ終わっていない人の作業を書く。
