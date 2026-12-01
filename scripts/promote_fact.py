"""承認済みのfact候補を、個人側の02-facts/へ昇格する。

候補は04.00-inbox/fact-candidates/にあるMarkdownだけを対象にする。
既存のfactは上書きせず、原本と候補は変更も削除もしない。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from bootstrap import FALLBACK_EXIT_CODE, ROOT, BootstrapError, load_settings, validate_relative_path
from migrate_knowledge import contains_secret

CANDIDATE_DIRECTORY = Path("knowledge/04-sources/04.00-inbox/fact-candidates")
FACT_DIRECTORY = Path("knowledge/02-facts")
SOURCE_PREFIX = ("knowledge", "04-sources")
CANDIDATE_NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*\.md$")
SOURCE_LINE = re.compile(r"^- 出典:\s*(\S+)\s*$", re.MULTILINE)
DATE_LINE = re.compile(r"^- 検証日:\s*(\d{4}-\d{2}-\d{2})\s*$", re.MULTILINE)
METHOD_LINE = re.compile(r"^- 検証方法:\s*(\S.*?)\s*$", re.MULTILINE)
ABSOLUTE_PATH = re.compile(r"[A-Za-z]:[\\/](?:Users|Documents and Settings)[\\/]|(?<![\w.~])/(?:home|Users)/[^/\s]+")


class PromoteError(BootstrapError):
    """promote-fact固有のエラー。"""


@dataclass
class PromoteItem:
    path: str
    action: str
    status: str
    message: str

    def report(self) -> dict[str, str]:
        return {
            "id": self.path,
            "path": self.path,
            "destination": self.path,
            "action": self.action,
            "status": self.status,
            "message": self.message,
        }


def safe_detail(detail: str) -> str:
    return detail.replace(str(ROOT), "<repository>").replace(str(Path.home()), "<home>")


def is_plain_file(path: Path) -> bool:
    return path.is_file() and not path.is_symlink()


def validate_candidate(target_root: Path, name: str, text: str) -> tuple[str, str] | None:
    """候補の形式と安全性を検査する。問題があれば (status, message) を返す。"""
    source = SOURCE_LINE.search(text)
    verified = DATE_LINE.search(text)
    method = METHOD_LINE.search(text)
    if source is None or verified is None or method is None:
        return "invalid-format", "出典・検証日・検証方法の3項目が必要です"
    try:
        date.fromisoformat(verified.group(1))
    except ValueError:
        return "invalid-date", "検証日が実在する日付ではありません"
    try:
        relative = validate_relative_path(source.group(1), "出典")
    except BootstrapError:
        return "unsafe-source", "出典は相対パスだけ指定できます"
    if relative.parts[:2] != SOURCE_PREFIX or len(relative.parts) < 3:
        return "unsafe-source", "出典は04-sources/配下だけ指定できます"
    if not is_plain_file(target_root / relative):
        return "source-missing", "出典のファイルがありません"
    if contains_secret(text):
        return "sensitive-content", "秘密情報の候補を検出したため昇格しません"
    if ABSOLUTE_PATH.search(text):
        return "absolute-path", "絶対パスを含むため昇格しません"
    return None


def plan_item(target_root: Path, candidate: Path) -> tuple[PromoteItem, Path | None]:
    label = f"{FACT_DIRECTORY.as_posix()}/{candidate.name}"
    if not CANDIDATE_NAME.match(candidate.name):
        return PromoteItem(label, "error", "invalid-name", "候補のファイル名は小文字ASCIIのkebab-caseにしてください"), None
    if not is_plain_file(candidate):
        return PromoteItem(label, "error", "unsafe-candidate", "候補が通常のファイルではありません"), None
    try:
        text = candidate.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return PromoteItem(label, "error", "unreadable", "候補をUTF-8として読めません"), None
    problem = validate_candidate(target_root, candidate.name, text)
    if problem is not None:
        return PromoteItem(label, "error", problem[0], problem[1]), None
    destination = target_root / FACT_DIRECTORY / candidate.name
    facts_directory = target_root / FACT_DIRECTORY
    if facts_directory.is_symlink() or (facts_directory.exists() and not facts_directory.is_dir()):
        return PromoteItem(label, "error", "unsafe-destination", "昇格先がディレクトリではありません"), None
    if destination.exists() or destination.is_symlink():
        return PromoteItem(label, "skip", "exists", "既に存在するためスキップします"), None
    return PromoteItem(label, "create", "planned", "昇格します"), candidate


def run_promote(settings: dict[str, Any], applying: bool) -> list[PromoteItem]:
    target_root = settings["target_root"]
    if target_root.exists() and not target_root.is_dir():
        raise PromoteError("configuration_error", "target.rootがディレクトリではありません")
    directory = target_root / CANDIDATE_DIRECTORY
    if directory.is_symlink() or not directory.is_dir():
        return []
    items: list[PromoteItem] = []
    for candidate in sorted(directory.glob("*.md")):
        item, source = plan_item(target_root, candidate)
        items.append(item)
        if not applying or source is None:
            continue
        destination = target_root / FACT_DIRECTORY / candidate.name
        try:
            data = source.read_bytes()
            destination.parent.mkdir(parents=True, exist_ok=True)
            with open(destination, "xb") as handle:
                handle.write(data)
        except FileExistsError:
            item.action, item.status, item.message = "skip", "exists", "既に存在するためスキップします"
        except OSError:
            item.action, item.status, item.message = "error", "failed", "書き込みに失敗しました"
        else:
            item.status, item.message = "created", "昇格しました"
    return items


def build_report(settings: dict[str, Any], items: list[PromoteItem], mode: str, failure: BootstrapError | None = None) -> dict[str, Any]:
    if failure is not None:
        result_key = failure.key if failure.key in settings["codes"] else "internal_error"
        status, message = "error", settings["messages"].get(result_key, "昇格でエラーが発生しました")
    elif any(item.action == "error" for item in items):
        result_key, status, message = "conflict", "conflict", "昇格できない候補があります"
    else:
        result_key, status, message = "success", "success", "fact昇格を完了しました"
    return {
        "schema_version": 1,
        "operation": "promote-fact",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "profile": settings["profile"],
        "mode": mode,
        "status": status,
        "result_key": result_key,
        "exit_code": settings["codes"].get(result_key, FALLBACK_EXIT_CODE),
        "message": message,
        "items": [item.report() for item in items],
    }


def write_report(settings: dict[str, Any], report: dict[str, Any]) -> None:
    path = settings["promote_report_json"]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def print_report(settings: dict[str, Any], report: dict[str, Any]) -> None:
    print(f"status: {report['status']}")
    print(f"mode: {report['mode']}")
    counts = Counter(item["action"] for item in report["items"])
    print("summary: " + (", ".join(f"{name}={counts[name]}" for name in sorted(counts)) or "items=0"))
    for item in report["items"]:
        if item["action"] != "skip":
            print(f"{item['action'].upper():8} {item['path']} - {item['message']}")
    print(f"report: {settings['promote_report_json'].relative_to(ROOT).as_posix()}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="承認済みのfact候補を02-facts/へ昇格する")
    parser.add_argument("--apply", action="store_true", help="計画を昇格先へ反映する")
    parser.add_argument("--confirm", action="store_true", help="--applyの明示確認")
    args = parser.parse_args(argv)
    mode = "apply" if args.apply else "dry-run"
    settings: dict[str, Any] | None = None
    try:
        settings = load_settings(create_local_config=False)
        if args.confirm and not args.apply:
            raise PromoteError("safety_error", "--confirmは--applyと同時に指定してください")
        if args.apply and not args.confirm:
            raise PromoteError("safety_error", "適用には--confirmが必要です")
        items = run_promote(settings, bool(args.apply))
        report = build_report(settings, items, mode)
        write_report(settings, report)
        print_report(settings, report)
        return int(report["exit_code"])
    except BootstrapError as exc:
        if settings is None:
            print(f"promote-fact設定エラー: {safe_detail(exc.detail)}", file=sys.stderr)
            return FALLBACK_EXIT_CODE
        report = build_report(settings, [], mode, exc)
        try:
            write_report(settings, report)
        except OSError:
            pass
        print(f"{report['message']}: {safe_detail(exc.detail)}", file=sys.stderr)
        return int(report["exit_code"])
    except Exception as exc:  # pragma: no cover - 最終フォールバック
        print(f"promote-fact内部エラー: {safe_detail(str(exc))}", file=sys.stderr)
        return FALLBACK_EXIT_CODE


if __name__ == "__main__":
    raise SystemExit(main())
