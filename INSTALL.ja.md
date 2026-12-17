<!-- 非エンジニア向けインストール手順（日本語）。git・GitHub アカウント不要。 -->

# インストール手順（日本語・かんたん版）

> **GitHub アカウントも、git も、ターミナルの知識も要りません。**
> [Claude Code](https://docs.claude.com/ja/docs/claude-code/overview)・[OpenAI Codex CLI](https://developers.openai.com/codex/skills)・[Google Antigravity](https://antigravity.google) のいずれかがインストールされていれば使えます。

スキルとは「`SKILL.md` を中心とした指示書フォルダ」です。所定の場所にフォルダを
置くだけで使えるようになります。方法は 3 つあります。**一番かんたんなのは方法 A** です。

---

## 方法 A — エージェントに入れてもらう（一番かんたん・おすすめ）

ターミナルも git も使いません。普段使っているエージェントを開いて、こうお願いするだけです：

> `https://github.com/eprouveze/agent-skills` から `deslop` スキルを
> インストールして。

エージェントがファイルを取得し、正しい場所に置いてくれます。`deslop` の部分を
使いたいスキル名に変えてください（例：`council`、`plan`、`brief`、`muumuu`）。

入れ終わったら**セッションを再起動**してください（スキル一覧が読み直されます）。
そのあと、チャットで `/deslop`（Codex CLI は `$deslop`）のように打てば使えます。

---

## 方法 B — ZIP をダウンロードする（GitHub アカウント不要）

「自分のパソコンにファイルとして置きたい」場合の方法です。

1. ブラウザで以下のリンクを開くと、ZIP が直接ダウンロードされます：
   **https://github.com/eprouveze/agent-skills/archive/refs/heads/main.zip**
   （または、リポジトリ画面の緑色の **Code** ボタン → **Download ZIP**）
2. ダウンロードした ZIP を**ダブルクリックで解凍**します。
   `agent-skills-main` というフォルダができます。
3. その中の `skills` フォルダを開き、使いたいスキルのフォルダ
   （例：`council`）を、下記の「スキル置き場」にコピーします。
4. **アプリ / CLI を再起動**します。

### スキル置き場はどこ？

| ハーネス | すべてのプロジェクト共通 | 1 つのプロジェクト専用 |
| --- | --- | --- |
| **Claude Code** | `~/.claude/skills/` | `<プロジェクト>/.claude/skills/` |
| **OpenAI Codex CLI** | `~/.agents/skills/` | `<プロジェクト>/.agents/skills/` |
| **Google Antigravity** | `~/.gemini/config/skills/` | `<プロジェクト>/.agent/skills/` |

> **Mac で `~/.claude` などの隠しフォルダが見えないときは：** Finder で `Command + Shift + G` を
> 押し、`~/.claude/skills` と入力して移動します。`skills` フォルダが無ければ作ってください。

コピー後のイメージ（`council` を全プロジェクト用に入れた場合）：

```text
~/.claude/skills/council/SKILL.md
~/.claude/skills/council/...
```

`SKILL.md` がそのフォルダの直下に来るのが正解です（`council/council/SKILL.md` の
ように二重にならないよう注意）。

---

## 方法 C — git を使う（開発者向け）

git が使える方は、英語版 [README.md](README.md#option-c--with-git-for-developers) の
「Option C — With git」セクションを参照してください。

---

## 動作確認

1. セッション / CLI を再起動した。
2. チャットで `/`（Codex は `$`）を打つと、入れたスキル名が候補に出る。
3. 例：`/deslop` に続けて文章を貼り付けて実行してみる。

うまく出てこないときは：

- スキルフォルダが `~/.claude/skills/<名前>/SKILL.md` などの正しい形になっているか確認。
- アプリ / CLI を**もう一度再起動**。
- それでも出ないときは、方法 A でエージェント自身に入れ直してもらうのが確実です。

---

## まず試すのにおすすめの 3 つ（設定不要）

| コマンド | 何をする | 使いどころ |
| --- | --- | --- |
| `/deslop` | 文章の「AI っぽさ」を除去 | 提案書・お客様向けメール・記事の仕上げ |
| `/plan` | 進め方を調べて計画書にする | 「この開発・案件、どう攻める？」を整理 |
| `/brief` | プロジェクトの背景を読み込む | 作業再開時に状況をすぐ把握 |

---

## 安全に使うために

一部のスキルはお金を使ったり、システムを変更したりできます
（`domains` / `muumuu` / `namecheap` はドメイン課金・DNS 変更、`salesforce-reports` はレポート削除、
`update-machine` はパッケージ更新）。**まず ✅ 印（設定不要）のスキルから**
試すのがおすすめです。詳細は [README.ja.md](README.ja.md) の「実行する前に」を
参照してください。
