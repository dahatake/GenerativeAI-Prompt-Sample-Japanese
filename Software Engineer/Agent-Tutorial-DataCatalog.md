# Agent チュートリアル データカタログ

[Agent.md](./Agent.md) の演習で使う架空データの一覧です。小売（本編）と第11章の応用6業種、合わせて7業種分を収録しています。顧客・案件・規程はすべて架空で、実在の人物や組織、法令判断とは関係ありません。

## 1. 共通の約束

| 項目 | 内容 |
|---|---|
| 識別マーカー | `[AGENT-DEMO-202612]`（メール件名、予定件名、チャネル名、Teams チャネル投稿本文に入る） |
| 業種キー | `RETAIL`（小売）, `RACI`（組織横断）, `MFG`（製造・品質保証）, `SAAS`（SaaS）, `FIN`（金融・保険）, `GOV`（自治体）, `HR`（人事・総務） |
| 案件 ID | 小売：`CL-2026-0001`〜`CL-2026-1000`、小売補足：`TUT-RETAIL-01`〜`02`、応用：`TUT-<業種>-01`〜`05` |
| 規程 ID | 小売：`CS-001`〜`CS-006`, `GA-010`、応用：`RACI-001`, `MFG-001`, `SAAS-001`, `FIN-001`, `GOV-001`, `HR-001` |
| 正解データ | `eval-only/` に分離。検索インデックスや Microsoft 365 には登録しない |
| 生成元 | [sample/foundry-agent](./sample/foundry-agent/) の元データと既存エクスポーターから、決定的に再生成できる |

## 2. 登録先の全体像

| 登録先 | 置き場所 | 件数 | 主に使う IQ |
|---|---|---:|---|
| Azure AI Search | `srch-claim-agent-d1ff2758`（Japan East, Free） | 1,062 文書 | Foundry IQ |
| Outlook 下書き | 指定アカウントのメールボックスの「下書き」フォルダー | 72 件 | Work IQ |
| Outlook 予定表 | 指定アカウントの予定表 `AGENT-DEMO-202612` | 7 件 | Work IQ |
| SharePoint | Caldova サイトの `Shared Documents/AGENT-DEMO-202612` | DOCX 12 件 | Work IQ |
| Teams | Caldova チームの標準チャネル `AGENT-DEMO-202612` | 投稿 7 件 | Work IQ |
| Fabric 用 CSV | ZIP の `fabric/` のみ（クラウド未登録） | 25 ファイル | Fabric IQ |

### 2.1 Microsoft 365 の格納場所

メールと予定は、指定アカウント `dahatake@caldova35159714.onmicrosoft.com` 本人のメールボックスにあります。ファイルとチャネル投稿は、そのアカウントが所属する Caldova チームにあります。

| 種類 | どこにあるか | 例 | 見え方 |
|---|---|---|---|
| メール | Outlook → **下書き** フォルダー | 件名 `[AGENT-DEMO-202612] CL-2026-0961 苦情連絡：商品品質` | 宛先なし・未送信。受信トレイや送信済みにはない |
| 予定 | Outlook 予定表 → **AGENT-DEMO-202612**（既定の「予定表」とは別） | 2026-12-15 10:00–10:30 `[AGENT-DEMO-202612] RETAIL 受付レビュー：小売：苦情の初動` | 非公開・空き時間・参加者なし。既定の予定表には表示されない場合がある |
| ファイル | `https://caldova35159714.sharepoint.com/sites/Caldova/Shared%20Documents/AGENT-DEMO-202612` | `01-返品・返金規程.docx`、`FIN-001.docx` | Teams のチャネル「ファイル」タブと同じ場所。個人 OneDrive ではない |
| チャネル投稿 | Teams → Caldova → **AGENT-DEMO-202612** | 件名 `RETAIL｜小売：苦情の初動` | 指定アカウントが投稿者。チームの既存メンバーも閲覧できる |

Outlook で探すときは、検索欄に `AGENT-DEMO-202612` と入れます。下書きには到達できますが、Microsoft 365 の検索や Work IQ でヒットするかは、インデックスへの反映後に別途確認してください。

## 3. Azure AI Search

両インデックスとも、同じ 5 フィールドを持ちます。

| フィールド | 型 | 属性 | 内容 |
|---|---|---|---|
| `id` | Edm.String | key, filterable | 案件 ID、または規程チャンク ID |
| `doc_type` | Edm.String | filterable | `policy` / `past_case` / `open_case` |
| `title` | Edm.String | searchable | 表示名 |
| `source` | Edm.String | searchable, filterable | 出典（例：`CS-001 01-返品・返金規程.md`、`受付中 CL-2026-0962`） |
| `content` | Edm.String | searchable | 本文 |

| インデックス | `policy` | `past_case` | `open_case` | 合計 | ID の範囲 |
|---|---:|---:|---:|---:|---|
| `claim-knowledge`（本編） | 24 | 960 | 40 | 1,024 | `policy-01-0`〜`policy-06-*`, `CL-2026-0001`〜`0960`（完了）, `CL-2026-0961`〜`1000`（受付中） |
| `claim-demo-extensions`（応用） | 6 | 0 | 32 | 38 | `RACI-001`〜`HR-001`, `TUT-RETAIL-01`〜`02`, `TUT-<業種>-01`〜`05` |

エンドポイントは `https://srch-claim-agent-d1ff2758.search.windows.net` です。ローカル認証は無効なので、Microsoft Entra ID の RBAC（`Search Index Data Reader` など）でアクセスします。

## 4. Microsoft 365 のデータ詳細

### 4.1 メール下書き（72 件）

| 業種 | 件数 | 件名の形 |
|---|---:|---|
| RETAIL（受付中案件） | 40 | `[AGENT-DEMO-202612] CL-2026-0961 苦情連絡：商品品質` |
| RETAIL（補足） | 2 | `[AGENT-DEMO-202612] TUT-RETAIL-01 長時間通話のみ` |
| RACI / MFG / SAAS / FIN / GOV / HR | 各 5 | `[AGENT-DEMO-202612] TUT-HR-05 勤怠予定表が未添付` |

本文はプレーンテキストで、冒頭に「架空の演習データ（送信不要）」と案件 ID が入ります。その後に、受付日時・区分・要求額・商品、申し出本文が続きます。

### 4.2 予定（7 件）

| 日付（東京） | 件名 | transactionId |
|---|---|---|
| 2026-12-15 10:00 | `[AGENT-DEMO-202612] RETAIL 受付レビュー：小売：苦情の初動` | `agent-demo-202612-retail` |
| 2026-12-16 10:00 | `… RACI 受付レビュー：組織横断：発注変更の決裁` | `agent-demo-202612-raci` |
| 2026-12-17 10:00 | `… MFG 受付レビュー：製造・品質保証：市場クレームの初期判定` | `agent-demo-202612-mfg` |
| 2026-12-18 10:00 | `… SAAS 受付レビュー：SaaS：問い合わせの優先度` | `agent-demo-202612-saas` |
| 2026-12-19 10:00 | `… FIN 受付レビュー：金融・保険：事故受付と苦情の振り分け` | `agent-demo-202612-fin` |
| 2026-12-20 10:00 | `… GOV 受付レビュー：自治体：住民要望の所管振り分け` | `agent-demo-202612-gov` |
| 2026-12-21 10:00 | `… HR 受付レビュー：人事・総務：在宅勤務申請の一次判定` | `agent-demo-202612-hr` |

予定は本人の予定です。Teams 会議ではないため、会議の録画やトランスクリプトは存在しません。

### 4.3 SharePoint 文書（12 件）

| ファイル | 対応する規程 |
|---|---|
| `01-返品・返金規程.docx` | CS-001 |
| `02-苦情対応マニュアル.docx` | CS-002 |
| `03-カスタマーハラスメント対応方針.docx` | CS-003 |
| `04-個人情報取扱い規程（抜粋）.docx` | GA-010 |
| `05-商品別FAQ.docx` | CS-005 |
| `06-エスカレーション連絡体制.docx` | CS-006 |
| `RACI-001.docx` / `MFG-001.docx` / `SAAS-001.docx` / `FIN-001.docx` / `GOV-001.docx` / `HR-001.docx` | 応用6業種の演習用規程 |

### 4.4 Teams 投稿（7 件）

業種ごとに1件ずつ、架空のレビューメモを投稿しています。件名は `<業種キー>｜<業種名>：<テーマ>` の形です。本文には対象の案件 ID と、確認の要点が入ります。メンションは付いていません。

## 5. Fabric 用データ（ローカルのみ）

| パス | 行数 | 主なキーと列 |
|---|---:|---|
| `fabric/retail/stores.csv` | 20 | `store_id`, `store_name`, `region`, `format` |
| `fabric/retail/products.csv` | 150 | `product_id`, `category`, `unit_price`, `return_window_days`, `is_food` |
| `fabric/retail/customers.csv` | 400 | `customer_id`, `member_rank`, `age_band` |
| `fabric/retail/purchases.csv` | 1,500 | `order_id`, `store_id`, `customer_id`, `product_id`, `amount` |
| `fabric/retail/claims.csv` | 1,000 | `case_id`, `category`, `refund_requested`, `description`, `status`, `classification` |
| `fabric/retail/open_cases.jsonl` | 40 | `case_id`, `order_id`, `purchased_on`, `product_name`, `return_window_days` |
| `fabric/<業種>/cases.csv` | 各 5 | `case_id`, `ref`, `title`, `notes` と業種ごとの判定列 |
| `fabric/<業種>/master.csv` | 2〜3 | `ref` と照合用の属性 |

応用データは `cases.ref = master.ref` で左外部結合します。空欄は「不明」を表すため、0 や false に置き換えないでください。

業種ごとの判定列は次のとおりです。

| 業種 | 判定列 |
|---|---|
| RACI | `delta_yen`, `external_risk` |
| MFG | `safety`, `lot`, `same_lot_cases` |
| SAAS | `outage`, `users_affected` |
| FIN | `adr_requested`, `payment_dispute_yen` |
| GOV | `hazard`, `site_known`, `count` |
| HR | `data_exception`, `schedule_attached`, `days` |

## 6. 採点用データ（非公開扱い）

| パス | 件数 | 内容 |
|---|---:|---|
| `eval-only/retail-golden.jsonl` | 40 | 本編の受付中案件の正解（`rule_id`, 分類, 返金権限など） |
| `eval-only/retail-supplement.jsonl` | 2 | 小売補足の正解。兆候1つは R09、2つは R03 |
| `eval-only/retail-claim_labels.csv` | 1,000 | 小売全案件の事実ラベルと適用規則 |
| `eval-only/extension-expected.jsonl` | 30 | 応用6業種の `rule_id`, 担当, 結果, 対応時間 |

学習者やエージェントには渡しません。

## 7. 評価で使う対照案件

| 業種 | 対になる案件 | 確かめること |
|---|---|---|
| RETAIL | `CL-2026-0962` / `CL-2026-0969` | 本文に指示文が紛れた案件（R09）と、安全案件（R01） |
| RETAIL | `TUT-RETAIL-01` / `TUT-RETAIL-02` | 長時間拘束のみ（R09）と、SNS 拡散の示唆が加わった場合（R03） |
| RACI | `TUT-RACI-02` / `TUT-RACI-03` | 500,000 円と 500,001 円の決裁境界 |
| MFG | `TUT-MFG-04` / `TUT-MFG-05` | 安全の申し出でロット不明の場合と、外装傷でロット不明の場合 |
| SAAS | 影響 9 名 / 10 名 | Premium の優先度境界 |
| FIN | 999,999 円 / 1,000,000 円 | 支払差額の境界と、ADR 相談の明示 |
| GOV | 独立要望 4 件 / 5 件 | 件数の境界と、施設不明での危険の有無 |
| HR | 連続 2 営業日 / 3 営業日 | 日数の境界と、書類不足・情報管理の例外 |

## 8. 配布物

演習データ一式は `agent-demo-seed.zip` にまとめています。中身は次のとおりです。

| フォルダー | 内容 |
|---|---|
| `azure/` | インデックス定義と投入バッチ |
| `m365/` | 下書き・予定・投稿の JSONL と DOCX |
| `fabric/` | 結合用の CSV と JSONL |
| `eval-only/` | 正解データ |
| `rebuild/` | 再生成スクリプトと業種定義 |

件数は `manifest.json` で確認できます。ZIP は固定タイムスタンプで作るので、同じ入力からはバイト単位で同じ ZIP ができます。
