// 入力に電話番号・メールアドレス・マイナンバーらしき文字列があれば止める（個人情報取扱い規程 第8条1）。
import { readInput, reply } from "./lib.mjs";

const PII = [
  ["電話番号", /(?<![\w-])0\d{1,4}-\d{1,4}-\d{4}(?!\d)|(?<![\w-])0\d{9,10}(?!\d)/],
  ["メールアドレス", /[\w.+-]+@[\w-]+\.[\w.-]+/],
  ["12桁の番号（マイナンバーの可能性）", /(?<!\d)\d{4}\s?\d{4}\s?\d{4}(?!\d)/],
];

const input = await readInput();
const prompt = input.prompt ?? "";
const found = PII.filter(([, re]) => re.test(prompt)).map(([label]) => label);
if (found.length) {
  reply({
    decision: "deny",
    reason: `入力に${found.join("・")}が含まれているようです。個人情報は生成AIに入力できません。会員ID（C00001 など）や案件番号に置き換えてから、もう一度送ってください。`,
  });
}
