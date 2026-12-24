// PreToolUse: このプラグインは「読むだけ」。書き込み・送信・コマンド実行・自由な Web 検索を止める。
import { readInput, reply } from "./lib.mjs";

const WRITE = /(^|[_\-.])(create|update|delete|remove|send|reply|forward|post|upload|write|do_action|grant|assign)([_\-.]|$)/i;

const input = await readInput();
const profile = input.tool_profile?.name;
const name = input.tool_profile?.input?.name ?? input.tool_name ?? "";

if (profile === "shell" || profile === "file.modify") {
  reply({ decision: "deny", reason: "このプラグインは読み取り専用です。ファイルの変更やコマンドの実行はできません。" });
} else if (profile === "web.fetch" || profile === "web.search") {
  reply({ decision: "deny", reason: "自由な Web 検索は、メールの本文が検索語として社外に出るおそれがあるため使えません。public_info を使ってください。" });
} else if (WRITE.test(name)) {
  reply({ decision: "deny", reason: `「${name}」は登録・送信を伴うため使えません。結果を担当者に渡し、担当者が業務システムで操作してください。` });
}