// フックの共通処理（Agent Plugins 1.1: 標準入力に JSON、標準出力に JSON。何も出さなければ「意見なし」）。
export async function readInput() {
  let raw = "";
  for await (const chunk of process.stdin) raw += chunk;
  return raw.trim() ? JSON.parse(raw) : {};
}

export const reply = (obj) => process.stdout.write(JSON.stringify(obj));