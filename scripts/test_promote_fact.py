"""promote_factのfixture検証。CIでのみ実行し、実ユーザー環境を変更しない。"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFLICT = 10
SAFETY_ERROR = 30
SOURCE = "knowledge/04-sources/04.02-external-materials/note.md"
CANDIDATES = "knowledge/04-sources/04.00-inbox/fact-candidates"
FACTS = "knowledge/02-facts"


def candidate_text(source: str = SOURCE, extra: str = "", verified: str = "2026-10-16") -> str:
    return (
        "# サンプルfact\n\n"
        f"- 出典: {source}\n"
        f"- 検証日: {verified}\n"
        "- 検証方法: 公式ドキュメントと照合\n\n"
        f"検証済みの内容です。\n{extra}"
    )


def write_local_config(worktree: Path, target: Path) -> None:
    (worktree / "config" / "bootstrap.local.toml").write_text(
        "[profile]\n"
        'name = "default"\n\n'
        "[target]\n"
        f"root = {json.dumps(target.as_posix())}\n\n"
        "[report.server]\n"
        "port = 8765\n",
        encoding="utf-8",
        newline="\n",
    )


def run_promote(worktree: Path, home: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["HOME"] = str(home)
    env["USERPROFILE"] = str(home)
    return subprocess.run(
        [sys.executable, "-X", "utf8", str(worktree / "scripts" / "promote_fact.py"), *args],
        cwd=worktree,
        env=env,
        text=True,
        encoding="utf-8",
        capture_output=True,
        check=False,
    )


def prepare_fixture(root: Path, name: str) -> tuple[Path, Path, Path]:
    worktree = root / name
    shutil.copytree(
        ROOT,
        worktree,
        ignore=shutil.ignore_patterns(
            ".git",
            "bootstrap.local.toml",
            "bootstrap-report.json",
            "reverse-bootstrap-report.json",
            "migrate-knowledge-report.json",
            "init-knowledge-report.json",
            "promote-fact-report.json",
            "bootstrap-state.json",
        ),
    )
    home = root / f"{name}-home"
    target = root / f"{name}-target"
    home.mkdir()
    target.mkdir()
    write_local_config(worktree, target)
    source = target / SOURCE
    source.parent.mkdir(parents=True)
    source.write_text("原本\n", encoding="utf-8", newline="\n")
    (target / CANDIDATES).mkdir(parents=True)
    return worktree, home, target


def put_candidate(target: Path, name: str, text: str) -> None:
    (target / CANDIDATES / name).write_text(text, encoding="utf-8", newline="\n")


def snapshot(target: Path) -> dict[str, bytes]:
    return {path.relative_to(target).as_posix(): path.read_bytes() for path in target.rglob("*") if path.is_file()}


def read_report(worktree: Path) -> dict:
    return json.loads((worktree / "reports" / "promote-fact-report.json").read_text(encoding="utf-8"))


def statuses(worktree: Path) -> dict[str, str]:
    return {item["path"]: item["status"] for item in read_report(worktree)["items"]}


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="pkw-promote 日本語 ") as directory:
        root = Path(directory)

        worktree, home, target = prepare_fixture(root, "basic")
        put_candidate(target, "sample-fact.md", candidate_text())
        before = snapshot(target)
        result = run_promote(worktree, home)
        assert result.returncode == 0, result.stderr
        assert snapshot(target) == before, "dry-runで変更してはならない"
        assert read_report(worktree)["mode"] == "dry-run"

        result = run_promote(worktree, home, "--apply")
        assert result.returncode == SAFETY_ERROR, result.returncode
        result = run_promote(worktree, home, "--confirm")
        assert result.returncode == SAFETY_ERROR, result.returncode
        assert snapshot(target) == before, "--confirmなしで変更してはならない"

        result = run_promote(worktree, home, "--apply", "--confirm")
        assert result.returncode == 0, result.stderr
        promoted = snapshot(target)
        assert promoted[f"{FACTS}/sample-fact.md"] == before[f"{CANDIDATES}/sample-fact.md"]
        assert promoted[f"{CANDIDATES}/sample-fact.md"] == before[f"{CANDIDATES}/sample-fact.md"], "候補を変更してはならない"
        assert promoted[SOURCE] == before[SOURCE], "原本を変更してはならない"
        report_text = json.dumps(read_report(worktree), ensure_ascii=False)
        for value in (str(worktree), str(target), str(home), target.as_posix()):
            assert value not in report_text, "レポートに絶対パスが含まれている"

        result = run_promote(worktree, home, "--apply", "--confirm")
        assert result.returncode == 0, result.stderr
        assert snapshot(target) == promoted, "再実行で変更してはならない"
        assert statuses(worktree) == {f"{FACTS}/sample-fact.md": "exists"}

        worktree, home, target = prepare_fixture(root, "existing")
        put_candidate(target, "sample-fact.md", candidate_text())
        (target / FACTS).mkdir(parents=True)
        keep = target / FACTS / "sample-fact.md"
        keep.write_text("既存のfact\n", encoding="utf-8", newline="\n")
        result = run_promote(worktree, home, "--apply", "--confirm")
        assert result.returncode == 0, result.stderr
        assert keep.read_text(encoding="utf-8") == "既存のfact\n", "既存のfactを上書きしてはならない"

        rejected = {
            "no-fields.md": ("# 形式不正\n\n本文だけ\n", "invalid-format"),
            "bad-date.md": (candidate_text(verified="2026-13-40"), "invalid-date"),
            "outside-sources.md": (candidate_text(source="knowledge/02-facts/other.md"), "unsafe-source"),
            "parent-path.md": (candidate_text(source="knowledge/04-sources/../01-private/x.md"), "unsafe-source"),
            "missing-source.md": (candidate_text(source="knowledge/04-sources/missing.md"), "source-missing"),
            "has-secret.md": (candidate_text(extra="password = abcdef123456\n"), "sensitive-content"),
            "has-path.md": (candidate_text(extra="場所は C:\\Users\\someone\\notes です\n"), "absolute-path"),
            "Bad_Name.md": (candidate_text(), "invalid-name"),
        }
        worktree, home, target = prepare_fixture(root, "rejected")
        for name, (text, _status) in rejected.items():
            put_candidate(target, name, text)
        put_candidate(target, "good-fact.md", candidate_text())
        result = run_promote(worktree, home, "--apply", "--confirm")
        assert result.returncode == CONFLICT, result.returncode
        result_statuses = statuses(worktree)
        for name, (_text, status) in rejected.items():
            assert result_statuses[f"{FACTS}/{name}"] == status, (name, result_statuses)
            assert not (target / FACTS / name).exists(), f"{name}を昇格してはならない"
        assert (target / FACTS / "good-fact.md").is_file(), "正常な候補は他の失敗と無関係に昇格する"

        worktree, home, target = prepare_fixture(root, "no-candidates")
        shutil.rmtree(target / CANDIDATES)
        result = run_promote(worktree, home, "--apply", "--confirm")
        assert result.returncode == 0, result.stderr
        assert read_report(worktree)["items"] == []

    print("promote_fact checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
