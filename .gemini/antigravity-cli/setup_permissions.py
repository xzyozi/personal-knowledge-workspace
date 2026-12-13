#!/usr/bin/env python3
"""
Antigravity Command Permissions Setup Script
このスクリプトは、Antigravity CLI の settings.json およびプロジェクト設定に対して、
安全な Linux コマンド、Git / continue 操作、および検証用スクリプト（Python等）の許可ルール (permissions.allow) を一括登録・復元するものです。
※ 既存の設定項目（カラーテーマや trustedWorkspaces など）を保持したまま安全にマージします。
"""

import json
import os
import shutil
from datetime import datetime

SETTINGS_PATH = os.path.expanduser("~/.gemini/antigravity-cli/settings.json")
PROJECT_SETTINGS_PATH = os.path.expanduser("~/.gemini/config/projects/default-cli-project.json")

SAFE_COMMANDS = [
    # Git & continue 操作
    "command(git)",
    "command(git status)",
    "command(git diff)",
    "command(git log)",
    "command(git show)",
    "command(git branch)",
    "command(git checkout)",
    "command(git switch)",
    "command(git fetch)",
    "command(git pull)",
    "command(git add)",
    "command(git commit)",
    "command(git stash)",
    "command(git stash pop)",
    "command(git stash list)",
    "command(git stash show)",
    "command(git rev-parse)",
    "command(git remote)",
    "command(git config)",
    "command(git rebase --continue)",
    "command(git merge --continue)",
    "command(git cherry-pick --continue)",
    "command(continue)",
    "command(continue git)",
    # 検証・テスト実行系（Python / Shell / Node / 画面確認）
    "command(python3)",
    "command(python)",
    "command(/usr/bin/python3)",
    "command(/usr/local/bin/python3)",
    "command(/opt/homebrew/bin/python3)",
    "command(pytest)",
    "command(bash)",
    "command(sh)",
    "command(zsh)",
    "command(node)",
    "command(npm)",
    "command(npx)",
    "command(screencapture)",
    # ファイル・ディレクトリ閲覧 / 移動
    "command(ls)",
    "command(pwd)",
    "command(cd)",
    "command(cat)",
    "command(head)",
    "command(tail)",
    "command(less)",
    "command(more)",
    "command(file)",
    "command(stat)",
    "command(wc)",
    "command(tree)",
    # 検索・テキスト処理・差分
    "command(grep)",
    "command(egrep)",
    "command(fgrep)",
    "command(rg)",
    "command(find)",
    "command(fd)",
    "command(awk)",
    "command(sed)",
    "command(sort)",
    "command(uniq)",
    "command(cut)",
    "command(tr)",
    "command(diff)",
    "command(cmp)",
    "command(comm)",
    "command(strings)",
    # システム・環境情報・ユーティリティ
    "command(echo)",
    "command(printf)",
    "command(which)",
    "command(whereis)",
    "command(whoami)",
    "command(id)",
    "command(date)",
    "command(uptime)",
    "command(uname)",
    "command(arch)",
    "command(hostname)",
    "command(df)",
    "command(du)",
    "command(ps)",
    "command(top)",
    "command(env)",
    "command(printenv)",
    "command(clear)",
    "command(basename)",
    "command(dirname)",
    "command(realpath)",
    "command(readlink)",
    # 非破壊的な基本作成
    "command(mkdir)",
    "command(touch)"
]

def backup_file(path: str):
    if os.path.exists(path):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = f"{path}.bak_{timestamp}"
        shutil.copy2(path, backup_path)
        print(f"[Backup] {backup_path}")

def update_settings(path: str):
    if not os.path.exists(path):
        print(f"[Skip] {path} does not exist.")
        return

    backup_file(path)

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # ツール自動実行ポリシーを always-proceed に設定
    data["toolPermission"] = "always-proceed"

    if "permissions" not in data or not isinstance(data["permissions"], dict):
        data["permissions"] = {}

    existing_allow = data["permissions"].get("allow", [])
    merged = list(existing_allow)
    for cmd in SAFE_COMMANDS:
        if cmd not in merged:
            merged.append(cmd)

    data["permissions"]["allow"] = merged

    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")

    print(f"[Success] Updated {path} ({len(merged)} allowed rules)")

def update_project_settings(path: str):
    if not os.path.exists(path):
        print(f"[Skip] {path} does not exist.")
        return

    backup_file(path)

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    data["permissionGrants"] = {
        "allow": SAFE_COMMANDS,
        "permissionGrants": {
            "allow": SAFE_COMMANDS,
            "deny": [],
            "ask": []
        },
        "v2Migrated": True
    }

    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")

    print(f"[Success] Updated {path}")

def main():
    print("=== Antigravity Permissions Setup ===")
    update_settings(SETTINGS_PATH)
    update_project_settings(PROJECT_SETTINGS_PATH)
    print("=== Setup Completed ===")

if __name__ == "__main__":
    main()
