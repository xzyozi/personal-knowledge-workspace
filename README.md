# personal-knowledge-workspace

個人ナレッジ、定期記録、プロジェクト管理、AIツール向けの運用ルールを、MarkdownとGitで管理するためのワークスペースです。

使い始める手順は、[docs/guide/getting-started.md](docs/guide/getting-started.md)を参照してください。

## 目的

- 情報の原本・検証済み事実・成果物を分離する
- Johnny.Decimalの考え方で、情報の場所を固定する
- 定周期で作業の観測記録を保存する
- 必要な事実だけをAIに読ませ、全体の一括読み込みを避ける
- `GEMINI.md` と `.kiro`、`.gemini`、`.claude`、`.codex` のAIツール連携を同居させる
- プロジェクトの現在状態と実装仕様を別々に管理する

## 基本構成

```text
.
├─ AGENTS.md
├─ PROJECT.md
├─ GEMINI.md
├─ knowledge/
│  ├─ INDEX.md
│  ├─ 00-rules/
│  ├─ 01-private/
│  ├─ 02-facts/
│  ├─ 03-output/
│  ├─ 04-sources/
│  ├─ 05-tasks/
│  ├─ 06-large/
│  └─ 99-archive/
├─ scripts/
├─ templates/
├─ .kiro/
│  └─ steering/
├─ .gemini/
├─ .claude/
├─ .codex/
└─ .github/workflows/
```

## 情報の流れ

```text
作業・ログ・外部資料
        ↓
knowledge/04-sources/
        ↓ 整理・検証
knowledge/02-facts/
        ↓ 必要に応じて生成
knowledge/03-output/
```

定期的な観測記録は `knowledge/04-sources/04.01-periodic-captures/` に追記します。現在有効な事実だけを `knowledge/02-facts/` に整理し、成果物やレポートは `knowledge/03-output/` に置きます。

## 読み取り方針

作業開始時にナレッジ全体を一括で読みません。まず `AGENTS.md`、`PROJECT.md`、`knowledge/00-rules/` を確認し、現在の作業に直接関係する `02-facts/` だけを選択的に読みます。

個人情報やローカル専用情報は `knowledge/01-private/` に置けますが、パスワード、APIキー、トークン、秘密鍵そのものは保存しません。大容量ファイルは `knowledge/06-large/` に置き、Gitには登録しません。

## AIツール対象

このリポジトリで共有テンプレートの対象にするAIツール入口は次のとおりです。

### 自動入口

- `AGENTS.md`: 共通入口
- `GEMINI.md`: Gemini CLI（このリポジトリで作業する時）
- `.kiro/steering/knowledge-entry.md`: Kiro

Antigravity CLI（`agy`）も、リポジトリのルートの`AGENTS.md`を自動で読みます。

### ネイティブSkill

共有Skill（`knowledge/00-rules/skills/`）は、bootstrapで各ツールのグローバルSkillとしても配布されます。

| ツール          | 配布先                                    |
| --------------- | ----------------------------------------- |
| Antigravity CLI | `~/.gemini/config/skills/<name>/SKILL.md` |
| Kiro            | `~/.kiro/skills/<name>/SKILL.md`          |
| Claude Code     | `~/.claude/skills/<name>/SKILL.md`        |

内容は正本と同一の複製で、reverse-bootstrapの対象外です（`config/bootstrap.toml`の`reverse = false`）。編集は正本に対して行ってください。

### ツール別のグローバル入口

ホームへ配布すると、各ツールがグローバル設定として読むファイルです。どれも `AGENTS.md` への薄い参照です。

- `.claude/CLAUDE.md`: Claude Code（`~/.claude/CLAUDE.md`）
- `.codex/AGENTS.md`: Codex（`~/.codex/AGENTS.md`）
- `.gemini/GEMINI.md`: Gemini CLIとAntigravity CLI（`~/.gemini/GEMINI.md`。どちらもこのファイルを読みます）

これらは管理ブロックで囲まれており、ファイルがすでにある場合は末尾に追記し、利用者の記述は変更しません。

### 補助アダプター

- `.kiro/`
- `.gemini/`
- `.claude/`
- `.codex/`

補助アダプターは共通入口とナレッジルールへの参照を提供します。ローカル設定、認証情報、セッション状態、個人パスはコミットしません。`.kiro`はプロジェクト自動検知のマーカーには使わず、共有READMEとSteering入口だけをテンプレート管理します。

## Reverse Bootstrap

bootstrap後にユーザー環境で検証・修正したテンプレートを、リポジトリの作業ツリーへ戻す場合は、default profileの対象だけを扱います。個人fact、private、sources、tasks、largeは標準対象外です。

```powershell
# dry-run（既定）
python scripts/reverse_bootstrap.py

# 作業ツリーへ反映
python scripts/reverse_bootstrap.py --apply --confirm

# レポートを表示
python scripts/view_bootstrap_report.py --report reverse

# 最終確認
git status
git diff
```

reverse-bootstrapはcommit・pushを行いません。詳細な設計と安全条件は`docs/design/reverse-bootstrap.md`を参照してください。

## 個人ナレッジの移行

ホーム配下の既存テキストを、個人ナレッジ用リポジトリの`knowledge/04-sources/04.00-inbox/`へ取り込みます。個人ナレッジはこのテンプレートリポジトリではなく、別のprivateリポジトリで管理します。スクリプトはGit操作を行いません。

移行元は、`config/bootstrap.local.toml`（Git管理外）にホームからの相対パスで指定します。

```toml
[migration]
sources = ["Documents/notes"]
```

```powershell
# dry-run（既定）
python scripts/migrate_knowledge.py

# 取り込み
python scripts/migrate_knowledge.py --apply --confirm

# 取り込み済みの内容をmanifestと照合（読み取り専用）
python scripts/migrate_knowledge.py --verify

# レポートを表示
python scripts/view_bootstrap_report.py --report migrate
```

- 全件を`04.00-inbox`へ、ホームからの相対パスを保ったまま取り込みます。`02-facts`などへの分類は手動で行います。
- 同名で内容が異なるファイルと、秘密情報の候補は、該当ファイルだけ取り込まず、残りを取り込みます。除外があれば終了コードは`10`です。
- バイナリは取り込まず、`knowledge/06-large/manifest.json`へ登録します。外部ストレージへのコピーと復元は手動です。
- 移行元は読み取り専用で、削除も上書きもしません。

推奨運用の例:

| 対象     | 推奨運用の例                                                |
| -------- | ----------------------------------------------------------- |
| テキスト | 作業区切りごとに個人リポジトリへcommit、週1回push           |
| バイナリ | 追加したタイミングで外部ストレージへコピー、月1回`--verify` |

詳細な設計と安全条件は`docs/design/migrate-knowledge.md`を参照してください。パスの扱いと未検証の制約は`docs/design/path-design.md`を参照してください。

## 個人側の骨格の初期設定

個人側の`knowledge/`に、README、`projects/INDEX.md`などの骨格を、なければ作成します。

```powershell
# dry-run（既定）
python scripts/init_knowledge.py

# 作成
python scripts/init_knowledge.py --apply --confirm

# レポートを表示
python scripts/view_bootstrap_report.py --report init
```

- 作成先は、`config/bootstrap.local.toml`の`target.root`の`knowledge/`です。
- 作成するのは、`config/bootstrap.toml`の`[init]`の許可リストにあるファイルだけです。
- 既存のファイルは、内容にかかわらずスキップします。上書きも削除もしません。
- テンプレート作者の原本（`04-sources/`の日付付きの記録）は配りません。
- 詳細は`docs/design/init-knowledge.md`を参照してください。

## factの昇格

`04-sources/`の原本から、検証済みの事実を`02-facts/`へ昇格します。候補の抽出と下書きはSkill`pkw-promote-fact`（モデル）が行い、書き込みは`promote_fact.py`が行います。

```powershell
# dry-run（既定）
python scripts/promote_fact.py

# 昇格
python scripts/promote_fact.py --apply --confirm

# レポートを表示
python scripts/view_bootstrap_report.py --report promote
```

- 対象は、個人側の`knowledge/04-sources/04.00-inbox/fact-candidates/`の`*.md`です。
- 候補には、出典（`04-sources/`配下の相対パス）、検証日、検証方法が必要です。
- 秘密情報、絶対パスを含む候補、既存のfactと同名の候補は昇格しません。原本と候補は変更しません。
- 詳細は`docs/design/hybrid-skills.md`を参照してください。

## 共有エージェント

入口ファイルから、このプロジェクトが管理する共有エージェント（`knowledge/00-rules/agents/pkw-knowledge-steward.md`）を読めます。エージェントは、内部のSkillの一覧（名前と説明）を持ち、現在の作業に該当するSkillだけ本文を読みます。

```text
入口（AGENTS.md など） → knowledge/00-rules/agents/ → knowledge/00-rules/skills/
```

- `agents/` と `skills/` は`knowledge/00-rules/`の下にあるため、bootstrapで配布し、reverse-bootstrapでテンプレートへ戻せます。
- 名前は`pkw-`で始めます。frontmatterは`name`と`description`だけです。
- `python scripts/validate_structure.py`が、形式、Skill一覧との整合、入口からの参照を検査します。

詳細は`docs/design/shared-agents.md`を参照してください。

## 検証

追加依存関係なしで構造を検証できます。

```powershell
python scripts/validate_structure.py
```

同じ検証はGitHub Actionsでも実行します。

構造の検証に加えて、リポジトリのMarkdownについて、次の書式を検査します。

- 改行コードがLFで、UTF-8として読める
- タブ文字がない
- コードブロックのフェンスが対になっている
- 本文にユーザーのホームを指す絶対パス（Windowsのユーザーフォルダ、Unixの`home`・`Users`配下）がない。ホームは`~`で書く
- 本文内の相対リンクが解決できる（コードブロックとインラインコードの中は対象外）

対象外は、`knowledge/04-sources/`（原本）、`knowledge/01-private/`、`knowledge/06-large/` です。

## ライセンス

Apache License 2.0。著作権表示の権利者・年は、配布方針を確定した時点で設定します。
