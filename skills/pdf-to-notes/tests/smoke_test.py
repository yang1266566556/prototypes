#!/usr/bin/env python3
"""Smoke tests for the portable pdf-to-notes helpers.

Run from any working directory:

    python skills/pdf-to-notes/tests/smoke_test.py

The test builds a tiny PDF in a temporary directory, runs probe/text/render/
sheet/zoom, and runs check_docs.py on a Markdown fixture that has both a
broken link and a good link. Pillow is required. A PDF backend is required
for the round trip; PyMuPDF is the one exercised when it is installed.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = SKILL_ROOT.parents[1]
sys.path.insert(0, str(SKILL_ROOT / "scripts"))

import check_docs  # noqa: E402
import pdf_tools  # noqa: E402


PDF_TOOLS = SKILL_ROOT / "scripts" / "pdf_tools.py"
CHECK_DOCS = SKILL_ROOT / "scripts" / "check_docs.py"


def run_tool(script: Path, args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(
        [sys.executable, str(script), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )


def fail(message: str) -> None:
    raise AssertionError(message)


def assert_return(proc: subprocess.CompletedProcess[str], code: int, label: str) -> None:
    if proc.returncode != code:
        fail(
            f"{label} exit {proc.returncode}, expected {code}\n"
            f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
        )


def pdf_stream(text: str) -> bytes:
    """Draw short lines so every character lands inside the page."""
    if text == "":
        return b"BT ET"
    lines = [text[index : index + 40] for index in range(0, len(text), 40)] or [""]
    commands = [b"BT", b"/F1 11 Tf", b"13 TL", b"72 760 Td"]
    for index, line in enumerate(lines):
        if index:
            commands.append(b"T*")
        raw = line.encode("latin-1", "replace")
        raw = raw.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")
        commands.append(b"(" + raw + b") Tj")
    commands.append(b"ET")
    return b"\n".join(commands)


def build_text_pdf(path: Path, pages: list[str]) -> None:
    objects: dict[int, bytes] = {
        3: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
    }
    page_ids: list[int] = []
    next_id = 4
    for text in pages:
        stream = pdf_stream(text)
        content_id = next_id
        next_id += 1
        page_id = next_id
        next_id += 1
        objects[content_id] = (
            b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream"
        )
        objects[page_id] = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {content_id} 0 R >>"
        ).encode("ascii")
        page_ids.append(page_id)
    kids = " ".join(f"{page_id} 0 R" for page_id in page_ids)
    objects[1] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objects[2] = (
        f"<< /Type /Pages /Count {len(page_ids)} /Kids [{kids}] >>".encode("ascii")
    )
    max_id = max(objects)
    chunks = [b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"]
    offsets = [0] * (max_id + 1)
    for number in range(1, max_id + 1):
        offsets[number] = sum(len(chunk) for chunk in chunks)
        chunks.append(f"{number} 0 obj\n".encode("ascii") + objects[number] + b"\nendobj\n")
    xref_pos = sum(len(chunk) for chunk in chunks)
    xref = [f"xref\n0 {max_id + 1}\n", "0000000000 65535 f \n"]
    for number in range(1, max_id + 1):
        xref.append(f"{offsets[number]:010d} 00000 n \n")
    trailer = (
        f"trailer << /Size {max_id + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_pos}\n%%EOF\n"
    )
    path.write_bytes(b"".join(chunks) + "".join(xref).encode("ascii") + trailer.encode("ascii"))


def fenced_body(markdown: str) -> str:
    lines = markdown.splitlines()
    opening = next(index for index, line in enumerate(lines) if line.startswith("`"))
    fence = lines[opening]
    closing = next(
        index for index in range(opening + 1, len(lines)) if lines[index].startswith(fence)
    )
    return "\n".join(lines[opening + 1 : closing])


def test_thresholds() -> None:
    cases = {
        200: "文字型",
        199: "混合",
        50: "混合",
        49: "图片/扫描型",
        0: "图片/扫描型",
    }
    for average, label in cases.items():
        got, _advice = pdf_tools.classify(average)
        if got != label:
            fail(f"classify({average}) = {got}, expected {label}")
    mixed = pdf_tools.summarize(["A" * 145])
    expected = (
        "页数 1｜有文字页 1｜空页 0｜平均 145 字/页｜后端 workbuddy-pdf\n"
        "判定：混合 \u2014\u2014 先 text 抽文字，空页/关键页再 render 看图\n"
    )
    if pdf_tools.format_probe(mixed, "workbuddy-pdf") != expected:
        fail(pdf_tools.format_probe(mixed, "workbuddy-pdf"))
    rounded_up = pdf_tools.summarize(["A" * 200, "A" * 200, "A" * 199])
    if rounded_up["average"] != 200 or rounded_up["label"] != "文字型":
        fail(f"half-up average drifted: {rounded_up}")
    stay_scan = pdf_tools.summarize(["A" * 247, "", "", "", ""])
    if stay_scan["average"] != 49 or stay_scan["label"] != "图片/扫描型":
        fail(f"empty pages must stay in the average: {stay_scan}")
    become_mixed = pdf_tools.summarize(["A" * 248, "", "", "", ""])
    if become_mixed["average"] != 50 or become_mixed["label"] != "混合":
        fail(f"49.6 should display as 50 混合: {become_mixed}")
    empty_doc = pdf_tools.summarize([])
    if empty_doc["pages"] != 0 or empty_doc["label"] != "图片/扫描型":
        fail(f"empty document: {empty_doc}")


def test_formfeed_and_fence() -> None:
    if pdf_tools.split_formfeed("a\fb\f", 2) != ["a", "b"]:
        fail("trailing form feed created an extra page")
    if pdf_tools.split_formfeed("a\fb\f", None) != ["a", "b"]:
        fail("form feed split without a page count")
    if pdf_tools.split_formfeed("a\f\fb\f", None) != ["a", "", "b"]:
        fail("an empty middle page was dropped")
    if pdf_tools.split_formfeed("a\fb", 3) != ["a", "b", ""]:
        fail("short text was not padded to the known page count")
    if pdf_tools.split_formfeed("a\fb\fc", 2) != ["a", "b\nc"]:
        fail("extra text was discarded")
    if pdf_tools.split_formfeed("", 3) != ["", "", ""]:
        fail("empty extractor output lost the page count")
    fenced = pdf_tools.format_page(7, "see ``` inside")
    if not fenced.startswith("## p7\n") or "````" not in fenced:
        fail(f"fence did not grow past the page text:\n{fenced}")
    plain = pdf_tools.format_page(1, "A" * 5)
    if fenced_body(plain) != "A" * 5:
        fail(repr(fenced_body(plain)))


def test_backend_order() -> None:
    saved = (
        pdf_tools.pymupdf_text,
        pdf_tools.poppler_text,
        pdf_tools.workbuddy_text,
        pdf_tools.pymupdf_render,
        pdf_tools.poppler_render,
        pdf_tools.workbuddy_render,
    )

    def failing(tag: str):
        def inner(*_args, **_kwargs):
            calls.append(tag)
            raise RuntimeError(tag)

        return inner

    calls: list[str] = []
    try:
        pdf_tools.pymupdf_text = failing("pymupdf")
        pdf_tools.poppler_text = failing("poppler")
        pdf_tools.workbuddy_text = failing("workbuddy-pdf")
        pdf_tools.pymupdf_render = failing("pymupdf")
        pdf_tools.poppler_render = failing("poppler")
        pdf_tools.workbuddy_render = failing("workbuddy-pdf")
        try:
            pdf_tools.extract_text(
                Path("a.pdf"),
                {
                    "pymupdf": True,
                    "poppler_text": True,
                    "poppler_render": True,
                    "workbuddy": True,
                },
            )
        except RuntimeError:
            pass
        else:
            fail("extract_text should fail when every backend fails")
        if calls != ["pymupdf", "poppler", "workbuddy-pdf"]:
            fail(f"text backend order {calls}")
        calls.clear()
        try:
            pdf_tools.extract_text(
                Path("a.pdf"),
                {
                    "pymupdf": False,
                    "poppler_text": True,
                    "poppler_render": False,
                    "workbuddy": True,
                },
            )
        except RuntimeError:
            pass
        else:
            fail("disabled pymupdf still has to fail over")
        if calls != ["poppler", "workbuddy-pdf"]:
            fail(f"missing pymupdf should fall through, got {calls}")
        calls.clear()
        try:
            pdf_tools.render_pages(
                Path("a.pdf"),
                Path("."),
                {
                    "pymupdf": True,
                    "poppler_text": False,
                    "poppler_render": True,
                    "workbuddy": True,
                },
            )
        except RuntimeError:
            pass
        else:
            fail("render_pages should fail when every backend fails")
        if calls != ["pymupdf", "poppler", "workbuddy-pdf"]:
            fail(f"render backend order {calls}")
    finally:
        (
            pdf_tools.pymupdf_text,
            pdf_tools.poppler_text,
            pdf_tools.workbuddy_text,
            pdf_tools.pymupdf_render,
            pdf_tools.poppler_render,
            pdf_tools.workbuddy_render,
        ) = saved


def test_workbuddy_adapter(tmp: Path) -> None:
    from PIL import Image

    saved_which = pdf_tools.which
    saved_run = pdf_tools.run_command

    def which(name: str) -> str | None:
        if name == "workbuddy-pdf":
            return "workbuddy-pdf"
        return None

    def run_text(cmd: list[str], timeout: int) -> subprocess.CompletedProcess[bytes]:
        if cmd[1:] == ["text", "book.pdf", "-"]:
            return subprocess.CompletedProcess(cmd, 0, "一\f二\f".encode("utf-8"), b"")
        return subprocess.CompletedProcess(cmd, 1, b"", b"no")

    try:
        pdf_tools.which = which
        pdf_tools.run_command = run_text
        pages = pdf_tools.workbuddy_text(Path("book.pdf"))
        if pages != ["一", "二"]:
            fail(f"workbuddy text pages: {pages!r}")
    finally:
        pdf_tools.run_command = saved_run

    outdir = tmp / "wb-pages"
    outdir.mkdir()

    def run_render(cmd: list[str], timeout: int) -> subprocess.CompletedProcess[bytes]:
        if cmd[1] != "render":
            return subprocess.CompletedProcess(cmd, 1, b"", b"no")
        Image.new("RGB", (8, 8), (1, 2, 3)).save(Path(cmd[3]) / "page-2.png")
        return subprocess.CompletedProcess(cmd, 0, b"", b"")

    try:
        pdf_tools.run_command = run_render
        count = pdf_tools.workbuddy_render(Path("book.pdf"), outdir)
        if count != 1 or not (outdir / "page-0002.png").is_file():
            fail(f"workbuddy render count {count}, files {list(outdir.iterdir())}")
    finally:
        pdf_tools.which = saved_which
        pdf_tools.run_command = saved_run


def test_package_contract() -> None:
    skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    frontmatter = skill.split("---", 2)[1]
    if "name: pdf-to-notes" not in frontmatter:
        fail("SKILL.md name is not pdf-to-notes")
    if SKILL_ROOT.name != "pdf-to-notes":
        fail("skill directory name drifted")
    pitfalls = (SKILL_ROOT / "references" / "pitfalls.md").read_text(encoding="utf-8")
    for word in ("双栏", "页眉", "sklearn", "1.4", "1.9", "n_init"):
        if word not in pitfalls:
            fail(f"pitfalls.md is missing {word}")
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    for snippet in (
        "gh skill install yang1266566556/prototypes pdf-to-notes",
        "--agent cursor --scope user",
        "--agent claude-code --scope user",
        "--agent codex --scope user",
        "gh skill install yang1266566556/prototypes r-academic-plots",
        "自包含",
    ):
        if snippet not in readme:
            fail(f"README is missing {snippet}")
    banned = ("C:\\", "D:\\", "/Users/", "/home/")
    for path in SKILL_ROOT.rglob("*"):
        if "tests" in path.parts or path.suffix.lower() not in {".py", ".md", ".txt"}:
            continue
        text = path.read_text(encoding="utf-8")
        for item in banned:
            if item in text:
                fail(f"{path} contains a machine-specific path fragment {item}")


def test_check_docs(tmp: Path) -> None:
    if check_docs.slugify("Hello, World!") != "hello-world":
        fail(check_docs.slugify("Hello, World!"))
    duplicate = "## 目标\n\n## 目标\n"
    anchors = check_docs.heading_anchors(duplicate)
    if anchors != {"目标", "目标-1"}:
        fail(f"duplicate anchors: {anchors}")
    fenced = "# Real\n\n```\n# Fake\n```\n"
    if check_docs.heading_anchors(fenced) != {"real"}:
        fail(f"code fence leaked a heading: {check_docs.heading_anchors(fenced)}")
    docs_copy = tmp / "docs" / "tools" / "check_docs.py"
    if check_docs.default_targets(docs_copy, tmp) != [tmp / "docs"]:
        fail("a docs/tools copy should check the docs directory")
    if check_docs.default_targets(CHECK_DOCS, tmp / "empty") is not None:
        fail("no docs directory should not invent a target")

    root = tmp / "notes"
    root.mkdir()
    other = root / "other.md"
    other.write_text("# 其他\n\n## 说明\n\n在这里。\n", encoding="utf-8")
    notes = root / "notes.md"
    notes.write_text(
        "\n".join(
            [
                "# 首页",
                "",
                "[同目录文件](other.md)",
                "",
                '[带标题](other.md "说明文件")',
                "",
                "[跨文件锚点](other.md#说明)",
                "",
                "[好锚点](#用法)",
                "",
                "[坏文件](missing.md)",
                "",
                "[坏锚点](#不存在)",
                "",
                "[参考][ref]",
                "",
                "[没有定义][missing-ref]",
                "",
                "[官方说明](https://scikit-learn.org/stable/whats_new.html)",
                "",
                "<!-- [注释里的坏链接](comment-missing.md) -->",
                "",
                "示例代码不应被检查：",
                "",
                "```",
                "[不要检查](also-missing.md)",
                "```",
                "",
                "行内也不检查：`[跳过](skip.md)`",
                "",
                "## 用法",
                "",
                "正文。",
                "",
                "[Ref]: other.md",
                "",
            ]
        ),
        encoding="utf-8",
    )
    proc = run_tool(CHECK_DOCS, [str(notes), str(other)], tmp)
    assert_return(proc, 1, "check_docs mixed fixture")
    errors = [line for line in proc.stdout.splitlines() if line.startswith("ERROR")]
    blob = "\n".join(errors)
    for required in ("missing.md", "#不存在", "missing-ref"):
        if required not in blob:
            fail(f"missing expected problem {required}\n{proc.stdout}")
    for forbidden in (
        "also-missing.md",
        "skip.md",
        "comment-missing.md",
        "other.md",
        "whats_new.html",
    ):
        if forbidden in blob:
            fail(f"good or ignored link was reported: {forbidden}\n{proc.stdout}")
    if "0 个问题" in proc.stdout:
        fail(proc.stdout)

    clean = tmp / "clean"
    clean.mkdir()
    (clean / "other.md").write_text("# 其他\n", encoding="utf-8")
    (clean / "ok.md").write_text("# 只此一家\n\n见 [其他](other.md)。\n", encoding="utf-8")
    proc = run_tool(CHECK_DOCS, [str(clean / "ok.md")], tmp)
    assert_return(proc, 0, "check_docs good link")
    if "ERROR" in proc.stdout or "1 个问题" in proc.stdout:
        fail(proc.stdout)

    project = tmp / "project"
    (project / "docs").mkdir(parents=True)
    (project / "docs" / "note.md").write_text("# T\n\n[x](missing.md)\n", encoding="utf-8")
    proc = run_tool(CHECK_DOCS, [], project)
    assert_return(proc, 1, "default docs directory")
    if "missing.md" not in proc.stdout:
        fail(proc.stdout)
    (tmp / "no-docs").mkdir()
    proc = run_tool(CHECK_DOCS, [], tmp / "no-docs")
    assert_return(proc, 2, "no docs and no args")


def write_solid(path: Path, color: tuple[int, int, int]) -> None:
    from PIL import Image

    Image.new("RGB", (40, 50), color).save(path)


def sample_cell(path: Path, index: int, n_cells: int, cols: int, thumb_w: int, thumb_h: int):
    from PIL import Image

    with Image.open(path) as image:
        x, y = pdf_tools.cell_origin(index, n_cells, cols, thumb_w, thumb_h)
        return image.getpixel((x + thumb_w // 2, y + thumb_h // 2)), image.size


def test_sheet_and_zoom(tmp: Path) -> None:
    pages = tmp / "pages"
    pages.mkdir()
    colors = {
        1: (255, 0, 0),
        2: (0, 255, 0),
        3: (0, 0, 255),
        4: (255, 255, 0),
        5: (255, 0, 255),
    }
    for number, color in colors.items():
        write_solid(pages / f"page-{number:04d}.png", color)
    for number in range(6, 49):
        write_solid(pages / f"page-{number:04d}.png", (255, 255, 255))
    write_solid(pages / "page-0049.png", (0, 255, 255))

    sheet = tmp / "sheet.png"
    proc = run_tool(
        PDF_TOOLS,
        ["sheet", str(pages), str(sheet), "--from", "1", "--to", "3"],
        tmp,
    )
    assert_return(proc, 0, "sheet 1-3")
    pixel, size = sample_cell(
        sheet,
        0,
        3,
        pdf_tools.SHEET_COLS,
        pdf_tools.SHEET_THUMB_W,
        pdf_tools.SHEET_THUMB_H,
    )
    if pixel != (255, 0, 0):
        fail(f"sheet cell 0 color {pixel}")
    expected = pdf_tools.canvas_size(
        3, pdf_tools.SHEET_COLS, pdf_tools.SHEET_THUMB_W, pdf_tools.SHEET_THUMB_H
    )
    if size != expected:
        fail(f"sheet size {size}, expected {expected}")
    pixel, _size = sample_cell(
        sheet, 1, 3, pdf_tools.SHEET_COLS, pdf_tools.SHEET_THUMB_W, pdf_tools.SHEET_THUMB_H
    )
    if pixel != (0, 255, 0):
        fail(f"sheet cell 1 color {pixel}")

    missing = tmp / "missing-sheet.png"
    (pages / "page-0002.png").unlink()
    proc = run_tool(
        PDF_TOOLS,
        ["sheet", str(pages), str(missing), "--from", "1", "--to", "2"],
        tmp,
    )
    assert_return(proc, 0, "sheet with a missing page")
    if "警告" not in proc.stderr or "2" not in proc.stderr:
        fail(f"missing page was silent:\n{proc.stderr}")
    pixel, _size = sample_cell(
        missing, 1, 2, pdf_tools.SHEET_COLS, pdf_tools.SHEET_THUMB_W, pdf_tools.SHEET_THUMB_H
    )
    if pixel != pdf_tools.PLACEHOLDER:
        fail(f"placeholder color {pixel}")
    write_solid(pages / "page-0002.png", colors[2])

    wide = tmp / "wide.png"
    proc = run_tool(
        PDF_TOOLS,
        ["sheet", str(pages), str(wide), "--from", "1", "--to", "49"],
        tmp,
    )
    assert_return(proc, 0, "49-page sheet splits at 48")
    second = tmp / "wide-2.png"
    if not second.is_file():
        fail("the 49th page did not get its own contact sheet")
    full = pdf_tools.canvas_size(
        48, pdf_tools.SHEET_COLS, pdf_tools.SHEET_THUMB_W, pdf_tools.SHEET_THUMB_H
    )
    pixel, size = sample_cell(
        wide, 0, 48, pdf_tools.SHEET_COLS, pdf_tools.SHEET_THUMB_W, pdf_tools.SHEET_THUMB_H
    )
    if size != full or pixel != (255, 0, 0):
        fail(f"first 48-page sheet {size} {pixel}")
    pixel, _size = sample_cell(
        second, 0, 1, pdf_tools.SHEET_COLS, pdf_tools.SHEET_THUMB_W, pdf_tools.SHEET_THUMB_H
    )
    if pixel != (0, 255, 255):
        fail(f"page 49 landed on the wrong sheet cell: {pixel}")

    zoom = tmp / "zoom.png"
    proc = run_tool(
        PDF_TOOLS,
        ["zoom", str(pages), str(zoom), "--pages", "3,1,4,2"],
        tmp,
    )
    assert_return(proc, 0, "zoom")
    expected_colors = [colors[3], colors[1], colors[4], colors[2]]
    for index, color in enumerate(expected_colors):
        pixel, size = sample_cell(
            zoom, index, 4, pdf_tools.ZOOM_COLS, pdf_tools.ZOOM_THUMB_W, pdf_tools.ZOOM_THUMB_H
        )
        if pixel != color:
            fail(f"zoom cell {index} color {pixel}, expected {color}")
    zoom_size = pdf_tools.canvas_size(
        4, pdf_tools.ZOOM_COLS, pdf_tools.ZOOM_THUMB_W, pdf_tools.ZOOM_THUMB_H
    )
    if size != zoom_size:
        fail(f"zoom size {size}, expected {zoom_size}")

    proc = run_tool(
        PDF_TOOLS,
        ["zoom", str(pages), str(tmp / "zoom5.png"), "--pages", "1,2,3,4,5"],
        tmp,
    )
    assert_return(proc, 0, "zoom splits after 4")
    if not (tmp / "zoom5-2.png").is_file():
        fail("the fifth zoom page did not get a second image")

    proc = run_tool(PDF_TOOLS, ["sheet", str(pages), str(tmp / "bad.png")], tmp)
    assert_return(proc, 2, "sheet without --from/--to")
    proc = run_tool(
        PDF_TOOLS,
        ["sheet", str(pages), str(tmp / "bad.png"), "--from", "5", "--to", "1"],
        tmp,
    )
    assert_return(proc, 1, "reversed sheet range")
    help_sheet = run_tool(PDF_TOOLS, ["sheet", "-h"], tmp)
    assert_return(help_sheet, 0, "sheet help")
    if "--from" not in help_sheet.stdout or "--to" not in help_sheet.stdout:
        fail(help_sheet.stdout)
    help_zoom = run_tool(PDF_TOOLS, ["zoom", "-h"], tmp)
    assert_return(help_zoom, 0, "zoom help")
    if "--pages" not in help_zoom.stdout:
        fail(help_zoom.stdout)


def test_pdf_roundtrip(tmp: Path) -> None:
    from PIL import Image

    pdf = tmp / "sample.pdf"
    build_text_pdf(pdf, ["A" * 240, "B" * 10, " "])
    proc = run_tool(PDF_TOOLS, ["probe", "sample.pdf"], tmp)
    assert_return(proc, 0, "probe")
    print(proc.stdout.strip())
    match = re.search(
        r"页数 3｜有文字页 2｜空页 1｜平均 83 字/页｜后端 (pymupdf|poppler|workbuddy-pdf)",
        proc.stdout,
    )
    if not match:
        fail(f"probe output did not match the synthetic PDF:\n{proc.stdout}")
    if "判定：混合 \u2014\u2014 先 text 抽文字，空页/关键页再 render 看图" not in proc.stdout:
        fail(proc.stdout)
    backend = match.group(1)

    text_dir = tmp / "text"
    proc = run_tool(PDF_TOOLS, ["text", str(pdf), "text"], tmp)
    assert_return(proc, 0, "text")
    print(proc.stdout.strip())
    for name, expected, needle in (
        ("page-0001.txt", 240, "A"),
        ("page-0002.txt", 10, "B"),
        ("page-0003.txt", 0, "B"),
    ):
        body = fenced_body((text_dir / name).read_text(encoding="utf-8"))
        if pdf_tools.non_ws_count(body) != expected or body.count(needle) not in (
            expected,
            0 if expected == 0 else expected,
        ):
            fail(f"{name} body {body!r}")
        if expected and body.count(needle) != expected:
            fail(f"{name} lost characters: {body!r}")
    if name == "page-0003.txt" and pdf_tools.non_ws_count(body) != 0:
        fail(repr(body))
    all_md = (text_dir / "all.md").read_text(encoding="utf-8")
    positions = [all_md.index("## p1"), all_md.index("## p2"), all_md.index("## p3")]
    if positions != sorted(positions):
        fail("all.md dropped page order")
    if f"后端 {backend}" not in proc.stdout:
        fail(f"text backend {proc.stdout} did not match probe backend {backend}")

    pages = tmp / "rendered"
    proc = run_tool(PDF_TOOLS, ["render", str(pdf), str(pages)], tmp)
    assert_return(proc, 0, "render")
    print(proc.stdout.strip())
    if "页数 3｜后端 " not in proc.stdout:
        fail(proc.stdout)
    for number in (1, 2, 3):
        image = pages / f"page-{number:04d}.png"
        if not image.is_file() or image.stat().st_size < 32:
            fail(f"missing render {image}")
        with Image.open(image) as opened:
            if opened.size[0] < 100 or opened.size[1] < 100:
                fail(f"render too small: {opened.size}")
    proc = run_tool(
        PDF_TOOLS,
        ["sheet", str(pages), str(tmp / "from-pdf.png"), "--from", "1", "--to", "3"],
        tmp,
    )
    assert_return(proc, 0, "sheet of rendered pages")
    proc = run_tool(
        PDF_TOOLS,
        ["zoom", str(pages), str(tmp / "from-pdf-zoom.png"), "--pages", "1,2,3,1"],
        tmp,
    )
    assert_return(proc, 0, "zoom of rendered pages")
    with Image.open(tmp / "from-pdf-zoom.png") as opened:
        if opened.size[0] < 400:
            fail(f"zoom of rendered pages is unexpectedly small: {opened.size}")

    proc = run_tool(PDF_TOOLS, ["probe", "no-such.pdf"], tmp)
    assert_return(proc, 1, "missing pdf")
    if "找不到" not in proc.stderr:
        fail(proc.stderr)


def main() -> int:
    steps = [
        ("thresholds", test_thresholds),
        ("formfeed", test_formfeed_and_fence),
        ("backend-order", test_backend_order),
        ("package", test_package_contract),
    ]
    try:
        with tempfile.TemporaryDirectory(prefix="pdf-to-notes-") as temporary:
            tmp = Path(temporary)
            test_check_docs(tmp)
            print("PASS check-docs")
            test_workbuddy_adapter(tmp)
            print("PASS workbuddy-adapter")
            test_sheet_and_zoom(tmp)
            print("PASS sheet-zoom")
            test_pdf_roundtrip(tmp)
            print("PASS pdf-roundtrip")
        for name, func in steps:
            func()
            print(f"PASS {name}")
    except Exception:
        traceback.print_exc()
        return 1
    print("ALL PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
