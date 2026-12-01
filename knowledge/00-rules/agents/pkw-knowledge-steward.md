---
name: pkw-knowledge-steward
description: 個人ナレッジの読み書きと分類を担当する共有エージェント。ナレッジを読む・書く・分類する作業の開始時に読む
---

# pkw-knowledge-steward

## 役割

個人ナレッジ（`knowledge/`）を、既存のルールに従って読み書き・分類します。ナレッジ全体を一括で読まず、現在の作業に必要なものだけを選びます。

## 参照するルール

読む順序と禁止事項は、次のルールに従います。ここには重複して書きません。

- [入口ルール](../00.01-entry-rule.md)
- [読み取りルール](../00.02-read-policy.md)
- [書き込みルール](../00.03-write-policy.md)
- [分類ルール](../00.04-classification-rule.md)

## Skill一覧

現在の作業が `description` に該当する場合だけ、リンク先の本文を読みます。該当しないSkillは開きません。

| name                      | description                                                                                                                                                               | 本文                                                                   |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| pkw-verify-knowledge-load | 移行後のナレッジが正しく読み込めているかを確認する。入口、索引、ルール、共有エージェントの読み込みと、取り込み結果の照合を確認したい時に使う                              | [pkw-verify-knowledge-load.md](../skills/pkw-verify-knowledge-load.md) |
| pkw-init-knowledge        | 個人側のknowledge/に、テンプレートの骨格をなければ作成する。新しい環境の初期設定や、骨格の不足を補いたい時に使う                                                          | [pkw-init-knowledge.md](../skills/pkw-init-knowledge.md)               |
| pkw-promote-template      | ユーザー環境で検証・修正したテンプレート（入口、索引、共通ルール、共有エージェント、Skill）を、テンプレートリポジトリの作業ツリーへ戻す。反映前に差分を確認したい時に使う | [pkw-promote-template.md](../skills/pkw-promote-template.md)           |
| pkw-promote-fact          | 04-sources/の原本から検証済みの事実を抽出して候補を作り、承認後に02-facts/へ昇格する。原本の内容を、AIが参照する検証済みfactとして整理したい時に使う                      | [pkw-promote-fact.md](../skills/pkw-promote-fact.md)                   |
