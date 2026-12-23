// PreToolUse: 社外 Web へ出る経路を search_public_safety_info だけに絞る。
// 汎用の Web 検索・取得や Web IQ の生ツールは、苦情本文をそのまま検索語にできてしまうため止める。
import { readInput, reply } from "./lib.mjs";

const RAW_WEB_TOOLS = /^(auto|web|news|browse|images|videos|places)$|web[_\-.]?(iq|search|fetch|browse)|bing|google/i;

const input = await readInput();
const profile = input.tool_profile?.name;
const name = input.tool_profile?.input?.name ?? input.tool_name ?? "";

if (profile === "web.fetch" || profile === "web.search") {
  reply({ decision: "deny", reason: `汎用の Web ツール（${profile}）は使えません。公的機関の安全情報は search_public_safety_info で調べてください（検索語は商品名だけから作られます）。` });
} else if (profile === "mcp" && RAW_WEB_TOOLS.test(name)) {
  reply({ decision: "deny", reason: `ツール「${name}」は任意の検索語で社外へ問い合わせるため使えません。search_public_safety_info を使ってください。` });
} else {
  reply({ decision: "allow" });
}
