---
name: pkw-promote-fact
description: 04-sources/の原本から検証済みの事実を抽出して候補を作り、承認後に02-facts/へ昇格する。原本の内容を、AIが参照する検証済みfactとして整理したい時に使う
---

# pkw-promote-fact

## 目的

`knowledge/04-sources/` の原本から、検証できた事実だけを `knowledge/02-facts/` へ昇格します。原本と候補は変更しません。

## 実行（スクリプト）

候補の検査と昇格は、テンプレートリポジトリの `scripts/promote_fact.py` が行います。

- dry-run: `python scripts/promote_fact.py`（既定。何も書き込みません）
- 適用: `python scripts/promote_fact.py --apply --confirm`
- 終了コード: `0` は成功、`10` は昇格できない候補あり、`30` は安全上の停止です。
- レポート: `python scripts/view_bootstrap_report.py --report promote`
- 対象は `knowledge/04-sources/04.00-inbox/fact-candidates/` の `*.md` です。
- 既存のfactは上書きしません。
- テンプレートリポジトリがない環境では実行できません。その場合は利用者に実行を依頼します。

## 判断（モデル）

候補の抽出と下書きはモデルが行います。採否は決めません。

1. 利用者が指定した原本だけを読みます。`04-sources/` を一括で読みません。
2. 原本から、検証できた事実だけを選びます。推測や意見は含めません。
3. 候補ファイルを `fact-candidates/<kebab-case>.md` に作成します。形式は次のとおりです。

   ```markdown
   # タイトル

   - 出典: knowledge/04-sources/04.02-external-materials/example.md
   - 検証日: YYYY-MM-DD
   - 検証方法: 何をどう照合したか

   検証済みの内容。
   ```

4. 出典は `04-sources/` 配下の相対パスにします。検証日と検証方法は、実際に確認した内容を書きます。確認していないものは候補にしません。
5. 分類は `knowledge/00-rules/00.04-classification-rule.md` に従います。

## 承認ゲート

1. 候補ファイルの内容を利用者に見せます。出典、検証日、検証方法を必ず含めます。
2. 利用者が採否を決めます。承認されなかった候補は、利用者に確認のうえ修正するか、そのまま残します。
3. dry-runの結果を利用者に見せます。
4. 承認後だけ、`--apply --confirm` を実行します。

## 出力形式

昇格した件数、スキップした件数、エラーの件数と、各候補の結果を相対パスで報告します。エラーには、スクリプトが返した理由を添えます。

## 禁止事項

- 利用者の承認なしに `--apply` を実行しない。
- 原本、既存のfact、候補を編集、削除、上書きしない。
- 検証していない内容を、検証済みとして書かない。
- 秘密情報、個人情報、絶対パス、ファイルの内容そのものを会話に出力しない。
- `knowledge/01-private/` の中身を読まない。
