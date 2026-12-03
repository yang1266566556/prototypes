#!/usr/bin/env python3
# 可复制到笔记项目的 docs/tools/check_docs.py；只使用 Python 标准库。

"""Check Markdown links and heading anchors.

Copy this file to a notes project's docs/tools/check_docs.py when a project
uses the layout in SKILL.md. The standard library is enough; nothing here
reads a machine-specific path or the network.

Usage:
    python check_docs.py <file-or-directory>...

With no arguments, a copy living at docs/tools/check_docs.py checks that
docs/ directory. Otherwise the current directory's docs/ folder is checked.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote


SKIP_SCHEMES = {"http", "https", "mailto", "data", "ftp", "javascript", "tel"}
MARKDOWN_SUFFIXES = {".md", ".markdown"}
ANCHOR_CACHE: dict[Path, set[str]] = {}


@dataclass(frozen=True)
class Issue:
    path: Path
    line: int
    message: str


def configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def mask_comments(text: str) -> str:
    return re.sub(
        r"<!--.*?-->",
        lambda match: re.sub(r"[^\n]", " ", match.group(0)),
        text,
        flags=re.S,
    )


def strip_inline_code(line: str) -> str:
    return re.sub(r"``[^`]*``|`[^`\n]*`", "", line)


def iter_content_lines(text: str):
    """Yield non-code lines as (lineno, line), 1-based."""
    in_fence = False
    fence_char = ""
    fence_len = 0
    for lineno, line in enumerate(text.splitlines(), start=1):
        if in_fence:
            closing = re.match(r"^[ ]{0,3}(`{3,}|~{3,})[ \t]*$", line)
            if closing:
                token = closing.group(1)
                if token[0] == fence_char and len(token) >= fence_len:
                    in_fence = False
            continue
        opening = re.match(r"^[ ]{0,3}(`{3,}|~{3,})", line)
        if opening:
            token = opening.group(1)
            in_fence = True
            fence_char = token[0]
            fence_len = len(token)
            continue
        if re.match(r"^(?: {4,}|\t)", line):
            continue
        yield lineno, line


def plain_heading(raw: str) -> str:
    text = raw.strip()
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"\*([^*]+)\*", r"\1", text)
    text = re.sub(r"__([^_]+)__", r"\1", text)
    text = re.sub(r"(?<!\w)_([^_]+)_(?!\w)", r"\1", text)
    text = text.replace("`", "")
    return text.strip()


def slugify(raw: str) -> str:
    """GitHub-style heading slug: lowercase, punctuation dropped, spaces dashed."""
    text = plain_heading(raw).lower()
    text = re.sub(r"[^\w\s-]", "", text, flags=re.UNICODE)
    text = re.sub(r"\s+", "-", text.strip())
    text = re.sub(r"-{2,}", "-", text)
    return text.strip("-")


def heading_anchors(text: str) -> set[str]:
    counts: dict[str, int] = {}
    found: set[str] = set()
    previous: str | None = None

    def add(raw: str) -> None:
        base = slugify(raw)
        if not base:
            return
        seen = counts.get(base, 0)
        counts[base] = seen + 1
        found.add(base if seen == 0 else f"{base}-{seen}")

    for _lineno, line in iter_content_lines(mask_comments(text)):
        stripped = strip_inline_code(line).strip()
        atx = re.match(r"^(#{1,6})[ \t]+(.+)$", stripped)
        if atx:
            add(re.sub(r"[ \t]+#+\s*$", "", atx.group(2)))
            previous = None
            continue
        if previous and re.match(r"^(=+|-+)$", stripped):
            add(previous)
            previous = None
            continue
        previous = stripped if stripped else None
    return found


def parse_destination(raw: str) -> str:
    raw = raw.strip()
    if not raw:
        return ""
    if raw[0] == "<":
        end = raw.find(">")
        if end != -1:
            return raw[1:end].strip()
    return raw.split()[0]


def parse_definition(line: str) -> tuple[str, str] | None:
    match = re.match(r"^[ ]{0,3}\[([^\]]+)\]:[ \t]*(.*)$", line)
    if not match:
        return None
    return match.group(1).strip(), parse_destination(match.group(2))


def scheme_of(dest: str) -> str | None:
    if dest.startswith("#") or dest.startswith("//"):
        return None
    match = re.match(r"^([A-Za-z][A-Za-z0-9+.-]*):", dest)
    if not match or len(match.group(1)) == 1:
        # A single letter is a Windows drive, not a URL scheme.
        return None
    return match.group(1).lower()


def split_fragment(dest: str) -> tuple[str, str | None]:
    if dest.startswith("#"):
        return "", dest[1:]
    path, sep, fragment = dest.partition("#")
    if not sep:
        return dest, None
    return path, fragment


def find_label_start(line: str, close_bracket: int) -> int | None:
    depth = 0
    index = close_bracket
    while index >= 0:
        if line[index] == "]":
            depth += 1
        elif line[index] == "[":
            depth -= 1
            if depth == 0:
                return index
        index -= 1
    return None


def iter_inline_links(line: str):
    """Yield (start, end, destination) for [text](dest) and ![text](dest)."""
    index = 0
    length = len(line)
    while index < length:
        close = line.find("](", index)
        if close < 0:
            return
        start = find_label_start(line, close)
        if start is None:
            index = close + 2
            continue
        depth = 1
        cursor = close + 2
        while cursor < length and depth:
            if line[cursor] == "(":
                depth += 1
            elif line[cursor] == ")":
                depth -= 1
                if depth == 0:
                    break
            cursor += 1
        if depth != 0:
            return
        yield start, cursor + 1, line[close + 2 : cursor]
        index = cursor + 1


def blank_spans(line: str, spans: list[tuple[int, int]]) -> str:
    chars = list(line)
    for start, end in spans:
        for index in range(start, min(end, len(chars))):
            chars[index] = " "
    return "".join(chars)


def anchors_for(path: Path) -> set[str]:
    key = path.resolve()
    cached = ANCHOR_CACHE.get(key)
    if cached is None:
        text = key.read_text(encoding="utf-8-sig", errors="replace")
        cached = heading_anchors(text)
        ANCHOR_CACHE[key] = cached
    return cached


def anchor_matches(fragment: str, anchors: set[str]) -> bool:
    raw = unquote(fragment).strip().lower()
    if raw in anchors:
        return True
    return slugify(fragment) in anchors


def judge_link(path: Path, line: int, dest: str) -> list[Issue]:
    dest = dest.strip()
    if not dest:
        return [Issue(path, line, "空链接")]
    if dest.startswith("//"):
        return []
    scheme = scheme_of(dest)
    if scheme in SKIP_SCHEMES:
        return []
    if scheme == "file":
        dest = unquote(re.sub(r"^file://", "", dest))
        if dest.startswith("/") and re.match(r"^/[A-Za-z]:", dest):
            dest = dest[1:]
    path_part, fragment = split_fragment(dest)
    path_part = unquote(path_part).split("?", 1)[0].replace("\\", "/")
    if path_part in ("", "."):
        target = path
    else:
        target = path.parent / path_part
        if not target.exists():
            return [Issue(path, line, f"找不到链接目标 {dest}")]
        if target.is_dir():
            if fragment:
                return [Issue(path, line, f"目录没有标题锚点 {dest}")]
            return []
    if fragment is None:
        return []
    if fragment == "":
        return [Issue(path, line, f"找不到锚点 {dest}")]
    if target.suffix.lower() not in MARKDOWN_SUFFIXES or not target.is_file():
        return []
    if not anchor_matches(fragment, anchors_for(target)):
        shown = dest if path_part else f"#{fragment}"
        return [Issue(path, line, f"找不到锚点 {shown}")]
    return []


def check_file(path: Path) -> tuple[list[Issue], int]:
    text = mask_comments(path.read_text(encoding="utf-8-sig", errors="replace"))
    definitions: dict[str, str] = {}
    definition_lines: set[int] = set()
    content = list(iter_content_lines(text))
    for lineno, line in content:
        parsed = parse_definition(strip_inline_code(line))
        if not parsed:
            continue
        key, dest = parsed
        definition_lines.add(lineno)
        definitions.setdefault(key.casefold(), dest)

    issues: list[Issue] = []
    link_count = 0
    for lineno, line in content:
        if lineno in definition_lines:
            continue
        visible = strip_inline_code(line)
        spans: list[tuple[int, int]] = []
        for start, end, dest in iter_inline_links(visible):
            spans.append((start, end))
            link_count += 1
            issues.extend(judge_link(path, lineno, parse_destination(dest)))
        without_inline = blank_spans(visible, spans)
        for match in re.finditer(r"!?\[[^\]]+\]\[([^\]]*)\]", without_inline):
            link_count += 1
            ref = match.group(1).strip()
            if ref == "":
                label = re.match(r"!?\[([^\]]+)\]", match.group(0))
                ref = label.group(1).strip() if label else ""
            dest = definitions.get(ref.casefold())
            if dest is None:
                issues.append(Issue(path, lineno, f"未定义的引用 {ref}"))
                continue
            issues.extend(judge_link(path, lineno, dest))
    return issues, link_count


def collect_markdown(paths: list[Path]) -> list[Path]:
    files: list[Path] = []
    for path in paths:
        if not path.exists():
            raise FileNotFoundError(f"找不到路径：{path}")
        if path.is_file():
            if path.suffix.lower() not in MARKDOWN_SUFFIXES:
                raise ValueError(f"不是 Markdown 文件：{path}")
            files.append(path)
            continue
        if not path.is_dir():
            raise FileNotFoundError(f"找不到路径：{path}")
        for dirpath, dirnames, filenames in os.walk(path):
            dirnames[:] = sorted(name for name in dirnames if not name.startswith("."))
            for name in sorted(filenames):
                if Path(name).suffix.lower() in MARKDOWN_SUFFIXES:
                    files.append(Path(dirpath) / name)
    return files


def display_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def check_paths(paths: list[Path]) -> int:
    ANCHOR_CACHE.clear()
    files = collect_markdown(paths)
    issues: list[Issue] = []
    link_count = 0
    for path in files:
        found, count = check_file(path)
        issues.extend(found)
        link_count += count
    for issue in issues:
        print(f"ERROR {display_path(issue.path)}:{issue.line}: {issue.message}")
    print(f"检查 {len(files)} 个文件，{link_count} 个链接，{len(issues)} 个问题")
    return 1 if issues else 0


def default_targets(script_path: Path, cwd: Path) -> list[Path] | None:
    parent = script_path.parent
    if parent.name == "tools" and parent.parent.name == "docs":
        return [parent.parent]
    docs = cwd / "docs"
    if docs.is_dir():
        return [docs]
    return None


def main(argv: list[str] | None = None) -> int:
    configure_stdio()
    parser = argparse.ArgumentParser(
        prog="check_docs.py",
        description="检查 Markdown 相对链接是否存在，以及标题锚点是否对得上。",
    )
    parser.add_argument("paths", nargs="*", help="Markdown 文件或目录；省略时检查 docs/")
    args = parser.parse_args(argv)
    if args.paths:
        targets = [Path(item) for item in args.paths]
    else:
        targets = default_targets(Path(__file__).resolve(), Path.cwd())
        if targets is None:
            print(
                "用法：python check_docs.py <Markdown 文件或目录>...\n"
                "未指定路径时：若本文件位于 docs/tools/，则检查上一层 docs/；"
                "否则检查当前目录下的 docs/。",
                file=sys.stderr,
            )
            return 2
    try:
        return check_paths(targets)
    except (OSError, ValueError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
