// フックの共通処理（Agent Plugins 1.1 のフック入出力: 標準入力に JSON、標準出力に JSON）。
export async function readInput() {
  let raw = "";
  for await (const chunk of process.stdin) raw += chunk;
  return raw.trim() ? JSON.parse(raw) : {};
}

export function reply(obj) {
  process.stdout.write(JSON.stringify(obj));
}