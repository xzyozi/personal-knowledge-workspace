# Antigravity Global Rules: Safe Command Permissions

## コマンド認証許可リスト運用ルール

* 安全な参照・検索・Git・検証コマンドの事前承認リスト（`permissions.allow`）および `toolPermission: "always-proceed"` は、再構築スクリプト `~/.gemini/antigravity-cli/setup_permissions.py` で管理・復元する（許可リストの正本は同スクリプトを参照）。
* 以下の破壊的・権限変更コマンドは事故防止のため **絶対に許可リストに追加せず**、必ず都度確認を求めること：
  * `rm`, `rmdir`, `chmod`, `chown`, `kill`, `killall`, `sudo`, `dd`, `shutdown`, `reboot` 等
