---
name: pkw-promote-template
description: ユーザー環境で検証・修正したテンプレート（入口、索引、共通ルール、共有エージェント、Skill）を、テンプレートリポジトリの作業ツリーへ戻す。反映前に差分を確認したい時に使う
---

# pkw-promote-template

## 目的

bootstrapで配布したテンプレートをユーザー環境で修正した後、その変更をテンプレートリポジトリの作業ツリーへ戻します。個人factやprivate領域の同期には使いません。

## 実行（スクリプト）

実際の反映は、テンプレートリポジトリの `scripts/reverse_bootstrap.py` が行います。

- dry-run: `python scripts/reverse_bootstrap.py`（既定。作業ツリーを変更しません）
- 適用: `python scripts/reverse_bootstrap.py --apply --confirm`
- 終了コード: `0` は成功、`20` は設定不正、`30` は安全上の停止（Gitがcleanでない、状態ファイルがない、秘密情報の候補など）です。
- レポート: `python scripts/view_bootstrap_report.py --report reverse`
- 実行前にテンプレートリポジトリのGit作業ツリーがcleanである必要があります。
- テンプレートリポジトリがない環境では実行できません。その場合は利用者に実行を依頼します。

## 判断（モデル）

- テンプレートリポジトリの場所を、利用者に確認します。推測しません。
- dry-runの各行の意味を説明します。

  | 表示 | 意味 |
  |---|---|
  | UPDATE | ユーザー環境の変更をリポジトリへ反映する |
  | CREATE | ユーザー環境で追加されたファイルをリポジトリへ作成する |
  | SKIP | 同一内容のため何もしない |
  | WARNING | 取り込まない、または削除しない（管理ブロック方式、適用状態なし） |

- 変更の採否は判断しません。採否は利用者が `git diff` で決めます。
- 反映後は `git status` と `git diff` を利用者に案内します。

## 承認ゲート

1. dry-runの結果を利用者に見せます。UPDATEとCREATEの対象を相対パスで示します。
2. 利用者が内容を承認したことを確認します。承認がなければ、ここで止めます。
3. 承認後だけ、`--apply --confirm` を実行します。
4. commitとpushは実行しません。利用者が `git diff` を確認して行います。

## 出力形式

UPDATE、CREATE、SKIP、WARNINGの件数と、UPDATEとCREATEの相対パスを報告します。

## 禁止事項

- 利用者の承認なしに `--apply` を実行しない。
- commitとpushを実行しない。
- 秘密情報、個人情報、絶対パス、ファイルの内容そのものを出力しない。
- `knowledge/01-private/` の中身を読まない。
