// UserPromptSubmit: 電話番号・メールアドレス・12桁の番号らしき文字列が入った依頼を止める。
import { readInput, reply } from "./lib.mjs";

const PII = [
  ["電話番号", /(?<![\w-])0\d{1,4}-\d{1,4}-\d{4}(?!\d)|(?<![\w-])0[789]0\d{8}(?!\d)/],
  ["メールアドレス", /[\w.+-]+@[\w-]+\.[\w.-]+/],
  ["12桁の番号（マイナンバーの可能性）", /(?<!\d)\d{4}[\s-]?\d{4}[\s-]?\d{4}(?!\d)/],
];

const prompt = (await readInput()).prompt ?? "";
const found = PII.filter(([, re]) => re.test(prompt)).map(([label]) => label);
if (found.length) {
  reply({ decision: "deny", reason: `${found.join("・")}らしき文字列が含まれています。個人情報は入力せず、案件番号に置き換えて送ってください。` });
}