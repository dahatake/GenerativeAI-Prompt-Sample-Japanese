// PreToolUse: 権限設定の会話で、危険な操作を AI に実行させない。
// - 強すぎるロール（Owner など）の付与、サブスクリプション全体への付与
// - 削除（リソース・ロール割り当て）… 人が自分で実行する
// - テナント全体への管理者同意 … テナント管理者の承認が必要
// - Web IQ の API キーの読み書き・表示 … 本人がターミナルで set-key する
// - 決められたリソースグループ（既定 rg-claim-agent*）以外の操作
import { readInput, reply } from "./lib.mjs";

const RG_PREFIX = process.env.CLAIM_AGENT_RG_PREFIX || "rg-claim-agent";
const RULES = [
  [/\b(Owner|User Access Administrator|Role Based Access Control Administrator)\b/i, "強すぎるロールは付与できません。必要最小限のロール（例: Azure AI User, Search Index Data Reader）を指定してください。"],
  [/--scope\s+["']?\/subscriptions\/[^/\s"']+["']?(\s|$)/i, "サブスクリプション全体へのロール付与はできません。リソース単位でスコープを指定してください。"],
  [/\/providers\/Microsoft\.Management\/managementGroups\//i, "管理グループへのロール付与はできません。"],
  [/\b(az\s+\S+(\s+\S+)?\s+delete|Remove-Az\w+|azd\s+down)\b/i, "削除操作は AI からは実行しません。チュートリアルの「後片付け」の手順で、ご自身のターミナルから実行してください。"],
  [/\badmin-consent\b|\boauth2PermissionGrant/i, "テナント全体への管理者同意は、テナント管理者が Entra 管理センターで行います。依頼文を作成するので、管理者に渡してください。"],
  [/webiq-api-key|WEBIQ_API_KEY|\bx-apikey\b/i, "Web IQ の API キーは AI が読み書き・表示しません。キーの保存は「python scripts/webiq.py set-key」をご自身のターミナルで実行してください（確認は check）。"],
];

const input = await readInput();
const p = input.tool_profile;
const text = p?.name === "shell" ? p.input.command
  : typeof input.tool_input?.command === "string" ? input.tool_input.command
  : JSON.stringify(p?.input ?? input.tool_input ?? {});

let denied = RULES.find(([re]) => re.test(text));
if (!denied) {
  const groups = [...text.matchAll(/(?:--resource-group|\s-g|-ResourceGroupName|"resource[-_]?group(?:Name)?"\s*:|\/resourceGroups\/)\s*["']?([\w.-]+)/gi)].map((m) => m[1]);
  const created = text.match(/\baz\s+group\s+create\b[^|;&]*?(?:-n|--name)\s+["']?([\w.-]+)/i);
  if (created) groups.push(created[1]);
  const other = groups.find((g) => !g.toLowerCase().startsWith(RG_PREFIX.toLowerCase()));
  if (other) denied = [null, `リソースグループ「${other}」はこのチュートリアルの対象外です（${RG_PREFIX}* だけを操作します）。`];
}
reply(denied ? { decision: "deny", reason: denied[1] } : { decision: "allow" });
