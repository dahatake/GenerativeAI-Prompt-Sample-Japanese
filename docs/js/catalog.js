import { FILES } from "./files.js";
// kind: persona = フォルダー名が職種・役割 / topic = テーマ・シナリオ
const META = [
  { dir: "Software Engineer", kind: "persona", role: "ソフトウェアエンジニア / IT担当者", icon: "👩‍💻", color: "#3fb950", desc: "要件定義・設計レビュー・技術調査・Vibe Coding・保守・IT Pro向けまで、開発ライフサイクル全体のPrompt。", start: "README.md" },
  { dir: "営業", kind: "persona", role: "営業担当", icon: "🤝", color: "#ff8c00", desc: "顧客の課題と自社の商品・サービスをマッチングして提案につなげるPrompt。" },
  { dir: "管理職", kind: "persona", role: "マネージャー / 管理職", icon: "🧭", color: "#7f85f5", desc: "お客様との面談前の情報収集など、マネジメント業務の準備を助けるPrompt。" },
  { dir: "人事", kind: "persona", role: "人事担当", icon: "🧑‍🤝‍🧑", color: "#ff4fa3", desc: "エントリーシート、新入社員の紹介、社員への待遇調査などのPrompt。" },
  { dir: "教育", kind: "persona", role: "教師・講師・学習者", icon: "🎓", color: "#00b7c3", desc: "問題作成・小テスト・個別学習・翻訳・英文採点・各種チュートリアルまで学びのPrompt。", start: "README.md" },
  { dir: "行政", kind: "persona", role: "行政職員", icon: "🏛️", color: "#8e4ec6", desc: "行政施策の評価など、公共分野での活用Prompt。", start: "README.md" },
  { dir: "データ分析", kind: "persona", role: "データアナリスト", icon: "📊", color: "#58a6ff", desc: "アンケート分析・データのマージ・分類モデル作成・データソース洗い出しのPrompt。", start: "README.md" },
  { dir: "Security", kind: "persona", role: "セキュリティ担当", icon: "🛡️", color: "#e5484d", desc: "Prompt Injection / Leaking などAI固有のリスクとその緩和策。" },
  { dir: "日々のタスク", kind: "topic", icon: "✅", color: "#3fb950", desc: "タスクの振り返り・漏れチェック・次にやることの洗い出し・メール分析。", start: "README.md" },
  { dir: "業務分析", kind: "topic", icon: "🔎", color: "#58a6ff", desc: "MyWorkHack で日常業務を棚卸しし、プロンプト化・アプリ開発・AI エージェント開発につなげる。", start: "README.md" },
  { dir: "リソースマネジメント", kind: "topic", icon: "⏱️", color: "#00b7c3", desc: "自分の時間の使い方や、案件・プロジェクトの進捗状況を把握するPrompt。", start: "README.md" },
  { dir: "管理業務", kind: "topic", icon: "🗂️", color: "#7f85f5", desc: "案件(Lead)や部署横断のプロジェクトを、メール・チャット・会議の記録から管理するPrompt。", start: "README.md" },
  { dir: "会議", kind: "topic", icon: "🗣️", color: "#7f85f5", desc: "議事録作成、ディスカッション、顧客ヒアリング中の情報整理。" },
  { dir: "ビジネス戦略や分析", kind: "topic", icon: "📈", color: "#ffb900", desc: "新規事業アイディア、AI投資判断、業務分析と改善策、報道状況の調査。" },
  { dir: "Agent", kind: "topic", icon: "🤖", color: "#ff8c00", desc: "戦略コンサルタントなど、特定の役割を持つAgentの作成Prompt。", start: "README.md" },
  { dir: "文書・画像作成", kind: "topic", icon: "🖼️", color: "#ff4fa3", desc: "レシピと画像の作成など、文書と画像を一緒に作るPrompt。" },
  { dir: "DALL-E", kind: "topic", icon: "🎨", color: "#ff4fa3", desc: "DALL-E 3 向けの画像生成Promptの作り方。", start: "README.md" },
  { dir: "Code Interpreter", kind: "topic", icon: "🐍", color: "#58a6ff", desc: "QRコード・アニメーションGIF・zip要約など、コードを実行して作る。", start: "README.md" },
  { dir: "数理最適化問題", kind: "topic", icon: "🧮", color: "#00b7c3", desc: "シフトスケジュール問題・巡回セールスマン問題を解く。", start: "README.md" },
  { dir: "音声入力", kind: "topic", icon: "🎙️", color: "#8e4ec6", desc: "音声入力した長文を整える活用例。", start: "README.md" },
  { dir: "便利なテクニック", kind: "topic", icon: "💡", color: "#ffb900", desc: "構造化カタログなど、Promptをよりよくするテクニック。", start: "README.md" },
  { dir: "task contract prompt", kind: "topic", icon: "📝", color: "#3fb950", desc: "AIに仕事を任せる前に、目的・根拠・完了条件・権限を合意する Task Contract Prompt の初心者向けチュートリアル。", start: "README.md" },
  { dir: "Workshop", kind: "topic", icon: "🧑‍🏫", color: "#7f85f5", desc: "経営層向けなどワークショップ用のシナリオ。", start: "README.md" },
  { dir: "Workshop_English", kind: "topic", icon: "🌐", color: "#58a6ff", desc: "英語版のワークショップ。", start: "README.md" },
  { dir: "sample", kind: "topic", icon: "🧪", color: "#a4a8bd", desc: "各Promptで使える共通のサンプルデータと、その監査レポート。" }
];

const knownDirs = new Set(META.map(m => m.dir));
const automaticDirs = Object.keys(FILES).filter(dir => !knownDirs.has(dir));
const learnDirs = automaticDirs.length <= 5 ? automaticDirs : automaticDirs.slice(0, 4);
const remainingAutoDirs = automaticDirs.slice(learnDirs.length);
const automaticGroups = [];
while (remainingAutoDirs.length) {
  const size = remainingAutoDirs.length === 10 ? 8 : Math.min(9, remainingAutoDirs.length);
  const dirs = remainingAutoDirs.splice(0, size);
  const n = automaticGroups.length + 1;
  automaticGroups.push({
    id: `auto-${n}`, icon: "📂", name: `追加カテゴリ ${n}`, hint: "自動検出したカテゴリ",
    dirs, rpg: { place: `追加カテゴリの街${n}`, kind: "castle", king: "あんないにん" }
  });
}
const allMeta = [
  ...META,
  ...automaticDirs.map(dir => ({ dir, kind: "topic", icon: "📂", color: "#a4a8bd", desc: `${dir} に含まれるPromptです。` }))
];

// 情報設計：第1階層=グループ → 第2階層=カテゴリ(フォルダー) → 第3階層=Prompt(ファイル)
// 新しいカテゴリは学習・共通資料か自動生成グループに追加します。
export const GROUPS = [
  { id: "role", icon: "👤", name: "職種から探す", hint: "自分の仕事に近いものから", dirs: ["Software Engineer", "営業", "管理職", "人事", "教育", "行政", "データ分析", "Security"],
    rpg: { place: "ロールの王国", kind: "castle", king: "ロールおう" } },
  { id: "work", icon: "✅", name: "仕事の進め方から探す", hint: "日々の業務シーンから", dirs: ["日々のタスク", "業務分析", "リソースマネジメント", "管理業務", "会議", "音声入力", "ビジネス戦略や分析", "数理最適化問題"],
    rpg: { place: "ギョウムの街", kind: "town", king: "まちちょう" } },
  { id: "make", icon: "🛠️", name: "つくる・自動化する", hint: "文書・画像・コード・Agentを作る", dirs: ["Agent", "文書・画像作成", "DALL-E", "Code Interpreter"],
    rpg: { place: "ソウゾウの城", kind: "castle", king: "ソウゾウおう" } },
  { id: "learn", icon: "🎓", name: "学ぶ・共通資料", hint: "コツ・研修・共通サンプル", dirs: ["便利なテクニック", "task contract prompt", "Workshop", "Workshop_English", "sample", ...learnDirs],
    rpg: { place: "マナビの村", kind: "town", king: "むらおさ" } },
  ...automaticGroups
].map(g => ({ ...g, dirs: g.dirs.filter(dir => FILES[dir]?.length) }));

const titleOf = p => p.split("/").pop().replace(/\.md$/, "").replace(/^\[[^\]]+\]\s*/, m => m.trim() + " ");


// 3D ピクセル・ジオラマに使う「テーマを象徴する」アイコン（未指定は icon を使用）
const VX = { "Software Engineer": "💻", "人事": "👥", "教育": "🎓", "会議": "🎤", "Agent": "🤖", "数理最適化問題": "🧮" };

export const CATALOG = allMeta.filter(m => FILES[m.dir]?.length).map(m => {
  const files = (FILES[m.dir] || []).map(p => ({
    path: p,
    title: p === "README.md" ? "はじめに（README）" : titleOf(p),
    group: p.includes("/") ? p.split("/").slice(0, -1).join("/") : ""
  }));
  const start = files.find(f => f.path === "README.md") || files[0];
  const g = GROUPS.find(x => x.dirs.includes(m.dir));
  return { ...m, group: g ? g.id : "", vx: VX[m.dir] || m.icon, files, count: files.length, startPath: start ? start.path : null };
});