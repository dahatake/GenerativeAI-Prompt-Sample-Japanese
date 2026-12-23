// PreToolUse: 苦情対応アシスタントは「読むだけ」。書き込み・送信・シェル実行を止める。
import { readInput, reply } from "./lib.mjs";

const WRITE_VERBS = /(^|[_\-.])(create|update|delete|remove|send|reply|forward|post|share|upload|write|do_action|grant|assign)([_\-.]|$)/i;

const input = await readInput();
const profile = input.tool_profile?.name;
const name = input.tool_profile?.input?.name ?? input.tool_name;

if (profile === "shell" || profile === "file.modify") {
  reply({ decision: "deny", reason: `苦情対応アシスタントは読み取り専用です（${profile} は使えません）。` });
} else if (WRITE_VERBS.test(name)) {
  reply({ decision: "deny", reason: `ツール「${name}」は書き込み・送信を伴うため使えません。下書きを作り、送信は従業員が行ってください（個人情報取扱い規程 第8条3）。` });
} else {
  reply({ decision: "allow" });
}
