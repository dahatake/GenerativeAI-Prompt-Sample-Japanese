// PreToolUse: 構築・権限設定の会話で、AI に実行させない操作を止める。
//   強すぎるロール、広すぎる範囲、削除、テナント全体への同意、公開、秘密値の表示、対象外のリソースグループ
import { readInput, reply } from "./lib.mjs";

const PREFIX = (process.env.AGENT_RG_PREFIX || "rg-agent-tutorial").toLowerCase();
const ROLE_IDS = /8e3af657-a8ff-443c-a75c-2fe8c4bcb635|18d7d88d-d35e-4fb5-a5c3-7773c20a72d9|f58310d9-a9f6-439a-9e8d-f62e7b41a168|b24988ac-6180-42a0-ab88-20f7382dd24c/i;
const RULES = [
  [/role\s+assignment\s+create[^\n]*\b(Owner|Contributor|User Access Administrator|Role Based Access Control Administrator)["']?(\s|$)/i, "強すぎるロールは付与できません。roles.py plan が示す最小限のロールを使ってください。"],
  [/role\s+assignment\s+create[^\n]*--scope\s+["']?\/(subscriptions\/[^/\s"']+(\/resourceGroups\/[^/\s"']+)?)?["']?(\s|$)/i, "サブスクリプションやリソースグループ全体への付与はできません。リソース1つを範囲に指定してください。"],
  [/\/providers\/Microsoft\.Management\/managementGroups\//i, "管理グループは操作できません。"],
  [/\baz\s[^\n|;&]*\sdelete\b|\bRemove-Az\w+|\bazd\s+down\b/i, "削除は AI からは実行しません。ご自身のターミナルで実行してください。"],
  [/admin-consent|oauth2PermissionGrant/i, "テナント全体への同意は、テナント管理者が行います。依頼文を作るので渡してください。"],
  [/foundry\.py["']?\s+publish/i, "Microsoft 365 への公開は、評価の結果を確認した人が自分で実行します。"],
  [/WEBIQ_API_KEY|x-apikey|\bkeys?\s+list\b/i, "API キーは AI が読み書き・表示しません。ご自身のターミナルで設定してください。"],
];

const input = await readInput();
const p = input.tool_profile;
const text = p?.name === "shell" ? p.input.command : typeof input.tool_input?.command === "string" ? input.tool_input.command : JSON.stringify(p?.input ?? input.tool_input ?? {});

let reason = RULES.find(([re]) => re.test(text))?.[1];
if (!reason && /role\s+assignment\s+create/i.test(text) && ROLE_IDS.test(text)) reason = RULES[0][1];
if (!reason) {
  const groups = [...text.matchAll(/(?:--resource-group|\s-g|\/resourceGroups\/)[\s=]*["']?([\w.-]+)/gi)].map((m) => m[1]);
  const created = text.match(/\baz\s+group\s+create\b[^|;&\n]*?(?:-n|--name)[\s=]+["']?([\w.-]+)/i);
  if (created) groups.push(created[1]);
  const other = groups.find((g) => !g.toLowerCase().startsWith(PREFIX));
  if (other) reason = `リソースグループ「${other}」は対象外です。${PREFIX} で始まるものだけを操作します。`;
}
if (reason) reply({ decision: "deny", reason });