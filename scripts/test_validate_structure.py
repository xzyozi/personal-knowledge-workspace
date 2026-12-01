"""validate_structureの共有定義の検査を、一時ツリーで検証する。"""

from __future__ import annotations

import tempfile
from pathlib import Path

import validate_structure as checker

AGENT_NAME = "pkw-knowledge-steward"
SKILL_NAME = "pkw-sample-skill"
SKILL_DESCRIPTION = "skill description"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def front(name: str, description: str, extra: str = "") -> str:
    return f"---\nname: {name}\ndescription: {description}\n{extra}---\n\n# {name}\n"


def row(name: str = SKILL_NAME, description: str = SKILL_DESCRIPTION, link: str = f"../skills/{SKILL_NAME}.md") -> str:
    return f"| {name} | {description} | [{name}.md]({link}) |\n"


def agent_text(rows: str) -> str:
    return front(AGENT_NAME, "agent description") + "\n## Skill一覧\n\n| name | description | 本文 |\n|---|---|---|\n" + rows


def make_tree(root: Path) -> None:
    agents = root / checker.AGENT_DIRECTORY
    skills = root / checker.SKILL_DIRECTORY
    write(agents / "README.md", "# Agents\n")
    write(skills / "README.md", "# Skills\n")
    write(agents / f"{AGENT_NAME}.md", agent_text(row()))
    write(skills / f"{SKILL_NAME}.md", front(SKILL_NAME, SKILL_DESCRIPTION))
    for entry in checker.ENTRY_FILES:
        write(root / entry, f"see {AGENT_NAME}.md\n")


def run(root: Path) -> list[str]:
    errors: list[str] = []
    checker.check_shared_definitions(errors, root)
    return errors


def assert_reports(root: Path, fragment: str) -> None:
    errors = run(root)
    assert any(fragment in error for error in errors), (fragment, errors)


ENTRY_CONFIG = (
    "[profiles.default]\n"
    'description = "fixture"\n\n'
    "[[profiles.default.targets]]\n"
    'id = "claude-entry"\n'
    'source = ".claude/CLAUDE.md"\n'
    'destination = ".claude/CLAUDE.md"\n'
    'mode = "managed-block"\n'
    "revision = 1\n"
)


def managed(entry_id: str, body: str) -> str:
    return (
        f'<!-- pkw:managed:start id="{entry_id}" revision="1" -->\n'
        f"{body}"
        f'<!-- pkw:managed:end id="{entry_id}" -->\n'
    )


def make_entry_tree(root: Path) -> None:
    write(root / "AGENTS.md", "# AGENTS\n")
    write(root / "config" / "bootstrap.toml", ENTRY_CONFIG)
    write(root / ".claude" / "CLAUDE.md", managed("claude-entry", "see AGENTS.md\n@../AGENTS.md\n"))
    write(root / checker.GLOBAL_STEERING, "---\ninclusion: always\n---\n\nRead AGENTS.md first.\n")


def run_entries(root: Path) -> list[str]:
    errors: list[str] = []
    checker.check_global_entries(errors, root)
    return errors


def assert_entry_reports(root: Path, fragment: str) -> None:
    errors = run_entries(root)
    assert any(fragment in error for error in errors), (fragment, errors)


FENCE = "`" * 3


def write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def run_hygiene(root: Path) -> list[str]:
    errors: list[str] = []
    checker.check_markdown_hygiene(errors, root)
    return errors


def assert_hygiene_reports(root: Path, fragment: str) -> None:
    errors = run_hygiene(root)
    assert any(fragment in error for error in errors), (fragment, errors)


def hybrid_skill(name: str, execution: str, gate: str) -> str:
    return (
        front(name, "hybrid skill")
        + "\n## 目的\n\n目的\n\n"
        + f"## 実行（スクリプト）\n\n{execution}\n"
        + "## 判断（モデル）\n\n判断\n\n"
        + f"## 承認ゲート\n\n{gate}\n"
        + "## 禁止事項\n\n禁止\n"
    )


def run_hybrid(root: Path) -> list[str]:
    errors: list[str] = []
    checker.check_hybrid_skills(errors, root)
    return errors


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="pkw-validate-") as directory:
        base = Path(directory)
        skill_path = checker.SKILL_DIRECTORY + f"/{SKILL_NAME}.md"
        agent_path = checker.AGENT_DIRECTORY + f"/{AGENT_NAME}.md"

        valid = base / "valid"
        make_tree(valid)
        assert run(valid) == [], run(valid)

        no_frontmatter = base / "no-frontmatter"
        make_tree(no_frontmatter)
        write(no_frontmatter / skill_path, "# no frontmatter\n")
        assert_reports(no_frontmatter, "requires frontmatter")

        bad_name = base / "bad-name"
        make_tree(bad_name)
        write(bad_name / skill_path, front("sample", SKILL_DESCRIPTION))
        assert_reports(bad_name, "pkw- kebab-case")
        assert_reports(bad_name, "must match file name")

        long_description = base / "long-description"
        make_tree(long_description)
        write(long_description / skill_path, front(SKILL_NAME, "x" * 201))
        assert_reports(long_description, "longer than 200")

        pipe_description = base / "pipe-description"
        make_tree(pipe_description)
        write(pipe_description / skill_path, front(SKILL_NAME, "a | b"))
        assert_reports(pipe_description, "must not contain a pipe")

        unknown_key = base / "unknown-key"
        make_tree(unknown_key)
        write(unknown_key / skill_path, front(SKILL_NAME, SKILL_DESCRIPTION, "tags: x\n"))
        assert_reports(unknown_key, "unsupported frontmatter keys")

        unlisted = base / "unlisted"
        make_tree(unlisted)
        write(unlisted / agent_path, agent_text(""))
        assert_reports(unlisted, "not listed in any agent")

        broken_link = base / "broken-link"
        make_tree(broken_link)
        write(broken_link / agent_path, agent_text(row(link="../skills/missing.md")))
        assert_reports(broken_link, "broken or outside skills/")

        table_mismatch = base / "table-mismatch"
        make_tree(table_mismatch)
        write(table_mismatch / agent_path, agent_text(row(description="different description")))
        assert_reports(table_mismatch, "table description differs")

        missing_reference = base / "missing-reference"
        make_tree(missing_reference)
        write(missing_reference / "GEMINI.md", "no reference here\n")
        assert_reports(missing_reference, "entry does not reference agent")

        entries = base / "entries"
        make_entry_tree(entries)
        assert run_entries(entries) == [], run_entries(entries)

        missing_import = base / "missing-import"
        make_entry_tree(missing_import)
        write(missing_import / ".claude" / "CLAUDE.md", managed("claude-entry", "AGENTS.md\n@../MISSING.md\n"))
        assert_entry_reports(missing_import, "import does not resolve")

        other_import = base / "other-import"
        make_entry_tree(other_import)
        write(other_import / "OTHER.md", "# other\n")
        write(other_import / ".claude" / "CLAUDE.md", managed("claude-entry", "AGENTS.md\n@../OTHER.md\n"))
        assert_entry_reports(other_import, "must resolve to AGENTS.md")

        wrong_id = base / "wrong-id"
        make_entry_tree(wrong_id)
        write(wrong_id / ".claude" / "CLAUDE.md", managed("wrong", "AGENTS.md\n@../AGENTS.md\n"))
        assert_entry_reports(wrong_id, "must match target id")

        no_marker = base / "no-marker"
        make_entry_tree(no_marker)
        write(no_marker / ".claude" / "CLAUDE.md", "AGENTS.md\n@../AGENTS.md\n")
        assert_entry_reports(no_marker, "must match target id")

        steering_reference = base / "steering-reference"
        make_entry_tree(steering_reference)
        write(steering_reference / checker.GLOBAL_STEERING, "---\ninclusion: always\n---\n\n#[[file:../../AGENTS.md]]\n")
        assert_entry_reports(steering_reference, "must not use file references")

        legacy = base / "legacy"
        make_entry_tree(legacy)
        write(legacy / "AGENTS.md", "# AGENTS\n" + checker.LEGACY_NAME + "\n")
        legacy_errors: list[str] = []
        checker.check_legacy_names(legacy_errors, legacy)
        assert any("legacy name remains" in error for error in legacy_errors), legacy_errors

        clean = base / "hygiene-clean"
        write(clean / "docs" / "b.md", "# b\n")
        write(
            clean / "docs" / "a.md",
            "# a\n\n"
            "[b](./b.md) [b with anchor](./b.md#section) [web](https://example.com/x) [anchor](#top)\n\n"
            "`[inline](./missing.md)`\n\n"
            + FENCE + "markdown\n[example](./missing.md)\n" + FENCE + "\n",
        )
        assert run_hygiene(clean) == [], run_hygiene(clean)

        unclosed = base / "hygiene-unclosed"
        write(unclosed / "a.md", "# a\n\n" + FENCE + "text\nno end\n")
        assert_hygiene_reports(unclosed, "unclosed code fence")

        tab = base / "hygiene-tab"
        write(tab / "a.md", "# a\n\n\tindented with a tab\n")
        assert_hygiene_reports(tab, "tab characters")

        windows_path = base / "hygiene-windows-path"
        write(windows_path / "a.md", "# a\n\nsee C:\\Users\\someone\\notes\n")
        assert_hygiene_reports(windows_path, "absolute path")

        unix_path = base / "hygiene-unix-path"
        write(unix_path / "a.md", "# a\n\nsee /home/someone/notes\n")
        assert_hygiene_reports(unix_path, "absolute path")

        broken_link = base / "hygiene-broken-link"
        write(broken_link / "a.md", "# a\n\n[missing](./missing.md)\n")
        assert_hygiene_reports(broken_link, "link is broken")

        crlf = base / "hygiene-crlf"
        write_bytes(crlf / "a.md", b"# a\r\n\r\ntext\r\n")
        assert_hygiene_reports(crlf, "LF line endings")

        not_utf8 = base / "hygiene-not-utf8"
        write_bytes(not_utf8 / "a.md", b"\xff\xfe\x00")
        assert_hygiene_reports(not_utf8, "not UTF-8")

        excluded = base / "hygiene-excluded"
        for excluded_directory in ("knowledge/04-sources", "knowledge/01-private", "knowledge/06-large"):
            write(excluded / excluded_directory / "raw.md", "\tC:\\Users\\someone\n[missing](./missing.md)\n" + FENCE + "\n")
        assert run_hygiene(excluded) == [], run_hygiene(excluded)

        tracked = base / "tracked-abs"
        write(tracked / "config" / "a.toml", 'root = "C:\\Users\\someone\\x"\n')
        write(tracked / "scripts" / "b.py", 'PATH = "/home/someone/x"\n')
        write(tracked / "scripts" / "test_c.py", 'PATH = "/home/someone/x"\n')
        write(tracked / "knowledge" / "04-sources" / "d.md", "C:\\Users\\someone\n")
        write(tracked / "knowledge" / "02-facts" / "ok.md", "相対パスだけ\n")
        write_bytes(tracked / "bin.dat", b"\x00C:\\Users\\someone\\\n")
        found: list[str] = []
        checker.check_tracked_absolute_paths(
            found,
            tracked,
            ["config/a.toml", "scripts/b.py", "scripts/test_c.py", "knowledge/04-sources/d.md", "knowledge/02-facts/ok.md", "bin.dat", "missing.txt"],
        )
        assert sorted(found) == [
            "tracked file contains an absolute path: config/a.toml",
            "tracked file contains an absolute path: scripts/b.py",
        ], found

        header = "## Projects\n\n| name | 状態 | 概要 | 次のアクション | リポジトリ | 最終確認日 |\n|---|---|---|---|---|---|\n"
        good_row = "| my-app | active | 概要 | 次 | owner/repo | 2026-10-07 |\n"

        def index_errors(name: str, rows: str) -> list[str]:
            tree = base / name
            write(tree / checker.PROJECTS_INDEX, "# Projects Index\n\n" + header + rows)
            errors: list[str] = []
            checker.check_projects_index(errors, tree)
            return errors

        assert index_errors("idx-empty", "") == []
        assert index_errors("idx-good", good_row + "| other-app | paused | a | b | - | - |\n") == []
        assert index_errors("idx-url", "| my-app | active | a | b | https://example.com/o/r.git | 2026-10-07 |\n") == []
        for case, rows, fragment in (
            ("idx-dup", good_row + good_row, "duplicated"),
            ("idx-name", "| My_App | active | a | b | - | - |\n", "kebab-case"),
            ("idx-number", "| 01 app | active | a | b | - | - |\n", "kebab-case"),
            ("idx-status", "| my-app | busy | a | b | - | - |\n", "status is invalid"),
            ("idx-cred", "| my-app | active | a | b | https://user:pass@example.com/o/r | - |\n", "credentials"),
            ("idx-path", "| my-app | active | a | b | C:/work/app | - |\n", "owner/repo"),
            ("idx-date", "| my-app | active | a | b | - | 2026/10/07 |\n", "YYYY-MM-DD"),
            ("idx-cols", "| my-app | active | a |\n", "6 columns"),
        ):
            found = index_errors(case, rows)
            assert any(fragment in error for error in found), (case, found)

        hybrid = base / "hybrid"
        skills_dir = hybrid / checker.SKILL_DIRECTORY
        write(hybrid / "scripts" / "sample.py", "")
        write(skills_dir / "pkw-good.md", hybrid_skill("pkw-good", "python scripts/sample.py\npython scripts/sample.py --apply --confirm\n", "`--apply --confirm` を実行します。\n"))
        assert run_hybrid(hybrid) == [], run_hybrid(hybrid)

        write(skills_dir / "pkw-no-section.md", hybrid_skill("pkw-no-section", "なし\n", "不要\n").replace("## 判断（モデル）\n\n判断\n\n", ""))
        write(skills_dir / "pkw-missing-script.md", hybrid_skill("pkw-missing-script", "python scripts/absent.py\n", "不要\n"))
        write(skills_dir / "pkw-no-confirm.md", hybrid_skill("pkw-no-confirm", "python scripts/sample.py --apply\n", "承認を得ます。\n"))
        found = run_hybrid(hybrid)
        for fragment, name in (
            ("requires section '## 判断（モデル）'", "pkw-no-section"),
            ("references a missing script scripts/absent.py", "pkw-missing-script"),
            ("must require '--apply --confirm'", "pkw-no-confirm"),
        ):
            assert any(fragment in error and name in error for error in found), (fragment, found)
        assert not any("pkw-good" in error for error in found), found

        native = base / "native"
        native_skills = native / checker.SKILL_DIRECTORY
        good = hybrid_skill("pkw-native", "なし\n", "不要\n")
        write(native_skills / "pkw-native.md", good)
        write(native_skills / "pkw-unregistered.md", hybrid_skill("pkw-unregistered", "なし\n", "不要\n"))
        write(native_skills / "pkw-linked.md", hybrid_skill("pkw-linked", "なし\n", "不要\n") + "\n[関連](../00.04-classification-rule.md)\n")
        def native_target(target_id: str, name: str, native_root: str, reverse: bool = False) -> str:
            return (
                "[[profiles.default.targets]]\n"
                f'id = "{target_id}"\n'
                f'source = "knowledge/00-rules/skills/{name}.md"\n'
                f'destination = "{native_root}/{name}/SKILL.md"\n'
                'mode = "update-if-unmodified"\n'
                + ("" if reverse else "reverse = false\n")
                + "\n"
            )

        config = "".join(native_target(f"native-{index}", "pkw-native", native_root) for index, native_root in enumerate(checker.NATIVE_SKILL_ROOTS))
        config += native_target("linked-gemini", "pkw-linked", checker.NATIVE_SKILL_ROOTS[0])
        config += native_target("linked-kiro", "pkw-linked", checker.NATIVE_SKILL_ROOTS[1], reverse=True)
        write(native / "config" / "bootstrap.toml", config)
        found = run_hybrid(native)
        assert not any("pkw-native.md" in error for error in found), found
        assert any(".kiro/skills/pkw-linked/SKILL.md" in error and "non-reverse" in error for error in found), found
        assert any(".claude/skills/pkw-linked/SKILL.md" in error and "non-reverse" in error for error in found), found
        assert any("requires a non-reverse native target" in error and "pkw-unregistered" in error for error in found), found
        assert any("requires a non-reverse native target" in error and "pkw-linked" in error for error in found), found
        assert any("must not use relative links" in error and "pkw-linked" in error for error in found), found

    print("validate_structure shared definition checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())