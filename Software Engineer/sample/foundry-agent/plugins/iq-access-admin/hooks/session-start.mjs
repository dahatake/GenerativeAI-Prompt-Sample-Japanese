// SessionStart: 権限設定の会話を始めるときに、守るべき前提を AI に伝える。
import { reply } from "./lib.mjs";

const rg = process.env.CLAIM_AGENT_RG_PREFIX || "rg-claim-agent";
reply({
  additional_context: [
    "このセッションでは、苦情対応エージェントの権限設定を手伝います。次を守ってください。",
    `1. 操作するのはリソースグループ ${rg}* の中だけ。`,
    "2. ロールはリソース単位で、必要最小限のものだけ付与する。付与の前に「誰に・どのロールを・どの範囲に・なぜ」を表にして利用者の確認を取る。",
    "3. 削除とテナント全体への管理者同意は実行しない。手順や依頼文を作って人に渡す。",
    "4. 付与後は az role assignment list で結果を確認し、表で報告する。",
  ].join("\n"),
});
