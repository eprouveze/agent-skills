<!-- 日本語版 README。英語版は README.md を参照してください。 / Japanese README. See README.md for English. -->

# Agent Skills（エージェント・スキル集）

[Agent Skills](https://agentskills.io) 仕様に準拠した **56 個のクロスハーネス AI スキル集**です。
[Claude Code](https://docs.claude.com/ja/docs/claude-code/overview)、[OpenAI Codex CLI](https://developers.openai.com/codex/skills)、[Google Antigravity](https://antigravity.google) に対応しています。マルチ LLM ワークフロー、計画・実装カバレッジ検証、文章品質改善、画像/資料/動画/印刷メディア、ドメイン・SaaS 運用まで幅広くカバーします。MIT ライセンス。

> **初めての方へ** — まずは [インストール手順（日本語）](INSTALL.ja.md) をご覧ください。
> GitHub アカウントもターミナルも不要で始められます。

---

## 「スキル」とは？

**スキル**とは、`SKILL.md`（指示書）と任意の `references/`・`scripts/` をまとめたフォルダです。チャットで `/council`・`/deslop`・`/plan`（Codex CLI では `$council`）と入力するか、自然な日本語・英語で依頼するだけで呼び出せます。

プロンプトのみで動作するスキルはインストール直後から使えます。別モデル CLI・ローカルツール・API キーを使うスキルは [各スキルに必要なもの](#各スキルに必要なもの) をご確認ください。

---

## 何が入っているか（全 56 スキル）

### ワークフロー・計画・品質ゲート（12）

| スキル | 何をするか |
| --- | --- |
| [`ai-native-check`](skills/ai-native-check/SKILL.md) | 4 段階・12 の質問からなる AI ネイティブ事前チェック。 |
| [`auto-validate`](skills/auto-validate/SKILL.md) | ゲート先行ビルド：実装前に完了検証テストを書き、通るまでループ検証。 |
| [`brainstorm`](skills/brainstorm/SKILL.md) | 実装前に要件と選択肢（HOW ではなく WHAT と WHY）を深掘り。 |
| [`brief`](skills/brief/SKILL.md) | プロジェクトの状況・過去の決定事項・保留タスクをセッション開始時に把握。 |
| [`dev`](skills/dev/SKILL.md) | `docs/plans/<slug>.state.json` で管理する 7 段階の統一開発ライフサイクル。 |
| [`evaluate-implementation`](skills/evaluate-implementation/SKILL.md) | 実装コード・差分を仕様書と突き合わせ、配線・テスト・忠実度を検証。 |
| [`evaluate-plan`](skills/evaluate-plan/SKILL.md) | 実装計画を仕様書に対して 3 つの独立ゲートでカバレッジ監査。 |
| [`feature-branch-workflow`](skills/feature-branch-workflow/SKILL.md) | 新機能開発前に適切な Git フィーチャーブランチ手順をセットアップ。 |
| [`perf-loop`](skills/perf-loop/SKILL.md) | 計測 → 1 箇所のみ変更 → 再計測 → 採用/差し戻し を徹底する最適化ループ。 |
| [`plan`](skills/plan/SKILL.md) | リサーチ先行計画：並列探索のうえ検証可能な実装計画書を作成。 |
| [`tldr`](skills/tldr/SKILL.md) | 前回の会話以降の要約（TL;DR・要判断事項・セッション終了確認）を出力。 |
| [`visualize-gaps`](skills/visualize-gaps/SKILL.md) | `evaluate-plan` の結果を単一ファイルの HTML カバレッジ画面に可視化。 |

### マルチモデル連携・コードレビュー（10）

| スキル | 何をするか |
| --- | --- |
| [`battle`](skills/battle/SKILL.md) | 同一コーディング課題で複数 AI モデル・ペアの速度・コスト・品質をベンチマーク。 |
| [`codex-write`](skills/codex-write/SKILL.md) | 大規模コード生成・テスト・リファクタを Codex CLI に委譲しレビュー。 |
| [`council`](skills/council/SKILL.md) | 役割固定の 5 モデル戦略会議＋統合レポート。 |
| [`fusion`](skills/fusion/SKILL.md) | 2 モデルの出力を「合意 / 分岐 / 却下」に統合（勝敗は決めない）。 |
| [`k3`](skills/k3/SKILL.md) | Kimi K3（Kimi CLI または Moonshot API）から高速セカンドオピニオンを取得。 |
| [`mode`](skills/mode/SKILL.md) | 単一 LLM / マルチ LLM ルーティングの切り替えと利用統計確認。 |
| [`model-scan`](skills/model-scan/SKILL.md) | 各プロバイダ API と公式情報を走査し、モデル一覧・料金・廃止予定を更新。 |
| [`pair-session`](skills/pair-session/SKILL.md) | 第 2 モデルを助言役に据えた AI ペアプログラミング（Standard / TDD / Strong-Style）。 |
| [`review`](skills/review/SKILL.md) | 異種ファミリー AI を交えたマルチモデルコードレビュー（P1/P2/P3 分類）。 |
| [`second-opinion`](skills/second-opinion/SKILL.md) | Codex CLI / Antigravity による独立コードレビュー・反証・相談。 |

### 安全ガード・作業整理・メタスキル（8）

| スキル | 何をするか |
| --- | --- |
| [`careful`](skills/careful/SKILL.md) | `rm -rf`・`DROP TABLE`・強制 push など破壊的コマンド実行前に警告。 |
| [`freeze`](skills/freeze/SKILL.md) | セッション中の編集（Edit / Write）を特定ディレクトリ内に制限。 |
| [`learn`](skills/learn/SKILL.md) | セッションでの学び・修正を永続メモリや決定論的ガードに昇格。 |
| [`retro`](skills/retro/SKILL.md) | マージ済み PR と履歴からコーディング規約・ドキュメント不足・無駄を抽出。 |
| [`skill-audit`](skills/skill-audit/SKILL.md) | スキルの利用率・シンボリックリンク切れ・スキーマ・連携の継ぎ目を監査。 |
| [`skill-creator`](skills/skill-creator/SKILL.md) | ハウス規約・`agentskills.io` 準拠の `SKILL.md` 生成と構造チェック。 |
| [`unfreeze`](skills/unfreeze/SKILL.md) | `/freeze` で設定したディレクトリ編集制限を解除。 |
| [`workspace-cleanup`](skills/workspace-cleanup/SKILL.md) | コミット前に一時ファイル・デバッグ用スクリプト・出力残骸を掃除。 |

### 執筆・リサーチ・Web 収集（8）

| スキル | 何をするか |
| --- | --- |
| [`crawl`](skills/crawl/SKILL.md) | Web ページ（JS SPA や 403 対策済みサイト含む）をクリーンな Markdown に変換。 |
| [`deep-research`](skills/deep-research/SKILL.md) | Playwright または API で Perplexity Deep Research を実行。 |
| [`deslop`](skills/deslop/SKILL.md) | 27 パターンの「AI っぽい表現・文体・構成」を検出・除去。 |
| [`keyword-research`](skills/keyword-research/SKILL.md) | Google トレンドから検索関心度・関連クエリ・地域需要を調査。 |
| [`medium-reader`](skills/medium-reader/SKILL.md) | 隔離 Chrome プロファイル経由で Medium 記事（会員限定含む）を Markdown 取得。 |
| [`socratic`](skills/socratic/SKILL.md) | 質問のみで思考を深める壁打ちモード（下書きや提案は一切出さない）。 |
| [`writer`](skills/writer/SKILL.md) | 長文記事向け 6 段階オーケストレーター（調査 → 取材 → 公開境界 → 執筆・QA）。 |
| [`youtube`](skills/youtube/SKILL.md) | `yt-dlp` を使い YouTube 動画の字幕・メタデータを Markdown 取得。 |

### ビジュアル・プレゼン・動画・印刷（7）

| スキル | 何をするか |
| --- | --- |
| [`camera-movements`](skills/camera-movements/SKILL.md) | 46 種の AI シネマトグラフィーカメラワーク文法と動画プロンプト支援。 |
| [`design-dna`](skills/design-dna/SKILL.md) | Web サイトや CSS からカラー・フォント・余白などのデザイントークンを抽出。 |
| [`hands-on-deck`](skills/hands-on-deck/SKILL.md) | `.pptx` パワーポイント資料の作成・差分パッチ・並び替え・統合・目視検証。 |
| [`image`](skills/image/SKILL.md) | OpenAI（`gpt-image-2.6-sunburst`）または Gemini API で画像生成・編集。 |
| [`logo-creator`](skills/logo-creator/SKILL.md) | 編集可能 SVG またはラスター画像でのロゴ生成・プレビュー・サイズ別書き出し。 |
| [`print-ready`](skills/print-ready/SKILL.md) | 印刷入稿用 PDF のプリフライト（塗り足し・CMYK・DPI・フォント・総インキ量・QR）。 |
| [`video-review`](skills/video-review/SKILL.md) | レンダリング後動画の視覚品質監査（冒頭フック・視認性・動き・尺整合性）。 |

### インフラ・ドメイン・自動化（6）

| スキル | 何をするか |
| --- | --- |
| [`domains`](skills/domains/SKILL.md) | Cloudflare・Gandi・Namecheap・ムームードメイン等を横断する DNS/登録ルーター。 |
| [`make`](skills/make/SKILL.md) | Make.com API v2 自動化（シナリオ・ブループリント・Webhook・n8n 移行）。 |
| [`muumuu`](skills/muumuu/SKILL.md) | ムームードメイン REST API v2 経由で `.jp` 等のドメイン見積/購入/DNS 管理。 |
| [`namecheap`](skills/namecheap/SKILL.md) | Namecheap XML API 経由のドメイン確認・取得・DNS・移管・更新。 |
| [`update-machine`](skills/update-machine/SKILL.md) | APFS 空き容量ゲート・罠回避ガード付きの安全な brew/npm/pipx/uv/apt 更新。 |
| [`warmkeeper`](skills/warmkeeper/SKILL.md) | 作業小休止中にプロンプトキャッシュを維持する予算管理型ウェイクアップ。 |

### ビジネス・会議・連携（5）

| スキル | 何をするか |
| --- | --- |
| [`gmail-attachment`](skills/gmail-attachment/SKILL.md) | インライン base64 または `gws`/MCP 経由での確実な Gmail 添付メール送信。 |
| [`interactive-workshop-builder`](skills/interactive-workshop-builder/SKILL.md) | 会議の論点比較・参加者フィードバック・共有議事録を作るローカル Web 画面。 |
| [`meeting-prep`](skills/meeting-prep/SKILL.md) | カレンダー / `.ics` から公開 Web 情報のみを用いて社外会議の事前ブリーフィングを作成。 |
| [`salesforce-reports`](skills/salesforce-reports/SKILL.md) | Analytics REST API ＋ `sf` CLI で Salesforce レポートを作成・複製・実行・削除。 |
| [`week-ahead`](skills/week-ahead/SKILL.md) | Salesforce パイプラインと連携ツールから営業の週間計画をまとめ Slack DM で配信。 |

---

## 各スキルに必要なもの

| スキル | 単体動作？ | フル機能に必要な追加ツール・CLI・キー |
| --- | --- | --- |
| `ai-native-check`, `auto-validate`, `brainstorm`, `brief`, `careful`, `deslop`, `dev`, `evaluate-implementation`, `evaluate-plan`, `feature-branch-workflow`, `freeze`, `learn`, `perf-loop`, `plan`, `retro`, `skill-audit`, `skill-creator`, `socratic`, `tldr`, `unfreeze`, `visualize-gaps`, `warmkeeper`, `workspace-cleanup`, `writer` | ✅ | — |
| `camera-movements`, `design-dna`, `meeting-prep`, `update-machine` | ✅ | Python 3 標準、`update-machine` はお使いの `brew`/`apt`/`npm`/`pipx`/`uv` |
| `crawl` | ✅ 基本機能 | Node（`npx tsx`）。JS 重ページには `CLOUDFLARE_*` キー |
| `fusion`, `mode` | ◑ 一部 | 保存済み出力の統合は単体で可。Live 比較には追加モデル CLI/API |
| `battle`, `council`, `pair-session`, `review`, `second-opinion` | ◑ 一部 | 第 2 モデル CLI（`codex`, `agy` 等）またはプロバイダ API キー |
| `codex-write`, `k3` | — | `codex` CLI（`codex-write`）、`kimi` CLI または `KIMI_API_KEY`（`k3`） |
| `hands-on-deck`, `interactive-workshop-builder`, `print-ready`, `video-review` | — | 各スキル記載のメディア依存ツール（LibreOffice/Poppler/Playwright/PyMuPDF/ffmpeg） |
| `deep-research`, `medium-reader` | — | Playwright / 隔離 Chrome プロファイル（または `PERPLEXITY_API_KEY`） |
| `keyword-research`, `model-scan`, `youtube` | — | Node + `google-trends-api`、プロバイダ API キー、`yt-dlp` + `jq` |
| `image`, `logo-creator` | — | `OPENAI_API_KEY` および/または `GEMINI_API_KEY` |
| `domains`, `make`, `muumuu`, `namecheap` | — | 各 API トークン（環境変数または `--setup`） |
| `gmail-attachment`, `salesforce-reports`, `week-ahead` | — | Google Workspace MCP/`gws`、`sf` CLI、Salesforce + Slack 連携 |

✅ そのまま動く ・ ◑ 動くが追加モデルがあるとより良い ・ — 上記の準備が先に必要

---

## 実行する前に

一部はお金を使ったり、本番環境やローカル環境を変更したりできます：

- `domains`・`muumuu`・`namecheap` は**ドメインの取得・更新**（課金）および DNS レコード変更が可能です。
- `image`・`logo-creator`・`k3`（API モード）は API キー設定時に従量課金 API を呼び出します。
- `salesforce-reports` はレポートを**削除**でき、`make` は本番シナリオを更新・実行できます。
- `update-machine` はマシンのパッケージを更新します。

実行前に各スキルの `SKILL.md` と `scripts/` を確認してください。設定用 `--setup` は `~/.config/agent-skills/<skill>.env`（一部旧スクリプトでは `~/.config/claude-skills/<skill>.env`）に書き込み、スキル本体には保存しません。

---

## 関連リポジトリ・ライセンス

- **[heartbeat](https://github.com/eprouveze/heartbeat)** — AI コーディングセッション向けの自律ワークループ基盤。
- MIT ライセンス。詳細は [LICENSE](LICENSE) と英語版 [README.md](README.md) を参照してください。Copyright Emmanuel Prouveze.
