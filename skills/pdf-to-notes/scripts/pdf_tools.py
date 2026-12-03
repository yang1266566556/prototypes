#!/usr/bin/env python3
"""Probe, extract, render, and preview PDF pages.

The commands match skills/pdf-to-notes/SKILL.md:

    python pdf_tools.py probe FILE
    python pdf_tools.py text FILE OUTDIR
    python pdf_tools.py render FILE OUTDIR
    python pdf_tools.py sheet PAGES_DIR OUT.png --from N --to M
    python pdf_tools.py zoom PAGES_DIR OUT.png --pages a,b,c,d

Paths come from the caller. The working directory does not matter, and the
script does not embed a drive letter or a home directory. Sheet and zoom need
Pillow. Text and render try, in order, PyMuPDF, poppler (pdftotext/pdftoppm),
then workbuddy-pdf when that command is on PATH. A missing backend is skipped.
The backend that actually ran is printed.

workbuddy-pdf is optional. The first of these that returns page text is used:

    workbuddy-pdf text PDF -
    workbuddy-pdf text PDF
    workbuddy-pdf pdftotext -enc UTF-8 PDF -
    workbuddy-pdf extract PDF
    workbuddy-pdf text PDF OUTDIR

Render tries:

    workbuddy-pdf render PDF OUTDIR
    workbuddy-pdf pdftoppm -png -r DPI PDF PREFIX
    workbuddy-pdf to-png PDF OUTDIR
"""

from __future__ import annotations

import argparse
import math
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path


TEXT_MIN = 200
MIXED_MIN = 50
SHEET_PER_IMAGE = 48
ZOOM_PER_IMAGE = 4
SHEET_COLS = 8
ZOOM_COLS = 2
SHEET_THUMB_W = 160
SHEET_THUMB_H = 200
ZOOM_THUMB_W = 640
ZOOM_THUMB_H = 840
LABEL_H = 18
GAP = 8
MARGIN = 12
BACKGROUND = (255, 255, 255)
PLACEHOLDER = (232, 232, 232)
RENDER_DPI = 144
TEXT_TIMEOUT = 300
RENDER_TIMEOUT = 900
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".ppm"}


def configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def which(name: str) -> str | None:
    return shutil.which(name)


def run_command(cmd: list[str], timeout: int) -> subprocess.CompletedProcess[bytes]:
    try:
        return subprocess.run(
            cmd,
            capture_output=True,
            stdin=subprocess.DEVNULL,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"命令超时：{cmd[0]}") from exc
    except FileNotFoundError as exc:
        raise RuntimeError(f"找不到命令：{cmd[0]}") from exc


def stderr_text(proc: subprocess.CompletedProcess[bytes], limit: int = 500) -> str:
    text = (proc.stderr or b"").decode("utf-8", "replace").strip()
    if len(text) > limit:
        return text[:limit] + "…"
    return text


def import_pdf_lib():
    try:
        import pymupdf
    except ImportError:
        import warnings

        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message="The `fitz` API is deprecated")
            import fitz

        return fitz
    return pymupdf


def pymupdf_available() -> bool:
    try:
        import_pdf_lib()
    except Exception:
        return False
    return True


def backend_inventory() -> dict[str, bool]:
    return {
        "pymupdf": pymupdf_available(),
        "poppler_text": which("pdftotext") is not None,
        "poppler_render": which("pdftoppm") is not None,
        "workbuddy": which("workbuddy-pdf") is not None,
    }


def non_ws_count(text: str) -> int:
    return sum(1 for char in text if not char.isspace())


def classify(average: int) -> tuple[str, str]:
    """200 belongs to 文字型 when the skill table overlaps at that boundary."""
    if average >= TEXT_MIN:
        return "文字型", "走路线 A：text 抽取，不渲染"
    if average >= MIXED_MIN:
        return "混合", "先 text 抽文字，空页/关键页再 render 看图"
    return "图片/扫描型", "走路线 B：渲染 + 逐页看图（或 OCR）"


def summarize(pages: list[str]) -> dict[str, object]:
    counts = [non_ws_count(page) for page in pages]
    total_pages = len(counts)
    total_chars = sum(counts)
    if total_pages == 0:
        average = 0
    else:
        average = int(math.floor(total_chars / total_pages + 0.5))
    with_text = sum(1 for count in counts if count > 0)
    label, advice = classify(average)
    return {
        "pages": total_pages,
        "with_text": with_text,
        "empty": total_pages - with_text,
        "average": average,
        "label": label,
        "advice": advice,
    }


def format_probe(summary: dict[str, object], backend: str) -> str:
    line = (
        f"页数 {summary['pages']}｜有文字页 {summary['with_text']}｜空页 {summary['empty']}"
        f"｜平均 {summary['average']} 字/页｜后端 {backend}"
    )
    verdict = f"判定：{summary['label']} \u2014\u2014 {summary['advice']}"
    return line + "\n" + verdict + "\n"


def format_page(number: int, text: str) -> str:
    body = text.replace("\r\n", "\n").replace("\r", "\n")
    if body.startswith("\ufeff"):
        body = body[1:]
    if not body.endswith("\n"):
        body += "\n"
    fence = "```"
    while fence in body:
        fence += "`"
    return f"## p{number}\n\n{fence}\n{body}{fence}\n"


def write_text_bundle(pages: list[str], outdir: Path) -> None:
    outdir.mkdir(parents=True, exist_ok=True)
    width = max(4, len(str(max(len(pages), 1))))
    chunks = [format_page(index, text) for index, text in enumerate(pages, start=1)]
    for index, chunk in enumerate(chunks, start=1):
        path = outdir / f"page-{index:0{width}d}.txt"
        with path.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(chunk)
    payload = "\n".join(chunks)
    if payload and not payload.endswith("\n"):
        payload += "\n"
    with (outdir / "all.md").open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(payload)


def split_formfeed(text: str, page_count: int | None) -> list[str]:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    parts = text.split("\f")
    if text.endswith("\f") and parts and parts[-1] == "":
        parts.pop()
    if page_count is None:
        return parts if parts else [""]
    if text == "" and parts == [""]:
        parts = []
    if len(parts) < page_count:
        parts.extend([""] * (page_count - len(parts)))
    elif len(parts) > page_count:
        if page_count <= 0:
            return []
        head = parts[: page_count - 1]
        tail = "\n".join(parts[page_count - 1 :])
        parts = head + [tail]
    return parts


def poppler_page_count(pdf: Path) -> int | None:
    exe = which("pdfinfo")
    if not exe:
        return None
    try:
        proc = run_command([exe, str(pdf)], 60)
    except RuntimeError:
        return None
    if proc.returncode != 0:
        return None
    match = re.search(
        r"^Pages:\s+(\d+)",
        proc.stdout.decode("utf-8", "replace"),
        re.M,
    )
    if not match:
        return None
    return int(match.group(1))


def pymupdf_text(pdf: Path) -> list[str]:
    library = import_pdf_lib()
    document = library.open(str(pdf))
    try:
        pages = []
        for page in document:
            pages.append(page.get_text("text") or "")
        return pages
    finally:
        document.close()


def poppler_text(pdf: Path) -> list[str]:
    exe = which("pdftotext")
    if not exe:
        raise RuntimeError("找不到 pdftotext")
    proc = run_command([exe, "-enc", "UTF-8", str(pdf), "-"], TEXT_TIMEOUT)
    if proc.returncode != 0:
        raise RuntimeError(stderr_text(proc) or f"pdftotext 退出码 {proc.returncode}")
    text = proc.stdout.decode("utf-8", "replace")
    return split_formfeed(text, poppler_page_count(pdf))


def read_text_dir(directory: Path) -> list[str] | None:
    found: dict[int, str] = {}
    for path in directory.glob("*.txt"):
        match = re.fullmatch(r"(?:page|p)[-_]?0*(\d+)", path.stem, re.I)
        if not match:
            continue
        number = int(match.group(1))
        if number < 1:
            continue
        found[number] = path.read_text(encoding="utf-8", errors="replace")
    if not found:
        return None
    last = max(found)
    if last > 100000:
        return None
    return [found.get(number, "") for number in range(1, last + 1)]


def workbuddy_text(pdf: Path) -> list[str]:
    exe = which("workbuddy-pdf")
    if not exe:
        raise RuntimeError("workbuddy-pdf 不在 PATH 上")
    attempts = [
        [exe, "text", str(pdf), "-"],
        [exe, "text", str(pdf)],
        [exe, "pdftotext", "-enc", "UTF-8", str(pdf), "-"],
        [exe, "extract", str(pdf)],
    ]
    errors: list[str] = []
    saw_empty_success = False
    for cmd in attempts:
        try:
            proc = run_command(cmd, TEXT_TIMEOUT)
        except RuntimeError as exc:
            errors.append(str(exc))
            continue
        if proc.returncode != 0:
            errors.append(stderr_text(proc) or f"{cmd[1]} 退出码 {proc.returncode}")
            continue
        output = proc.stdout.decode("utf-8", "replace")
        if output.strip("\f\r\n \t") == "" and "\f" not in output:
            saw_empty_success = True
            continue
        return split_formfeed(output, None)
    with tempfile.TemporaryDirectory(prefix="pdf-tools-") as temporary:
        cmd = [exe, "text", str(pdf), temporary]
        try:
            proc = run_command(cmd, TEXT_TIMEOUT)
        except RuntimeError as exc:
            errors.append(str(exc))
            proc = None
        if proc is not None and proc.returncode == 0:
            pages = read_text_dir(Path(temporary))
            if pages is not None:
                return pages
            errors.append("workbuddy-pdf text 写出了目录，但里面没有带页码的 txt")
        elif proc is not None:
            errors.append(stderr_text(proc) or "workbuddy-pdf text 目录模式失败")
    if saw_empty_success:
        raise RuntimeError("workbuddy-pdf 返回了空文本，但没有分页信息，不能判断页数。")
    detail = "\n".join(errors) if errors else "没有可用的调用方式"
    raise RuntimeError(f"workbuddy-pdf 抽取文字失败。\n{detail}")


def no_backend_message(errors: list[str], kind: str) -> str:
    lines = [f"无法{kind}：没有可用的后端，或已安装的后端都失败了。"]
    lines.extend(errors)
    lines.append("可安装 PyMuPDF：pip install pymupdf")
    lines.append("或安装 poppler，使 pdftotext 与 pdftoppm 出现在 PATH 上。")
    lines.append("若 PATH 上有 workbuddy-pdf，会作为最后一级后端。")
    return "\n".join(lines)


def extract_text(pdf: Path, inventory: dict[str, bool] | None = None) -> tuple[str, list[str]]:
    inv = inventory or backend_inventory()
    errors: list[str] = []
    if inv.get("pymupdf"):
        try:
            return "pymupdf", pymupdf_text(pdf)
        except Exception as exc:
            errors.append(f"pymupdf: {exc}")
    if inv.get("poppler_text"):
        try:
            return "poppler", poppler_text(pdf)
        except Exception as exc:
            errors.append(f"poppler: {exc}")
    if inv.get("workbuddy"):
        try:
            return "workbuddy-pdf", workbuddy_text(pdf)
        except Exception as exc:
            errors.append(f"workbuddy-pdf: {exc}")
    raise RuntimeError(no_backend_message(errors, "抽取文字"))


def cleanup_temp(outdir: Path) -> None:
    if not outdir.is_dir():
        return
    for path in outdir.iterdir():
        if path.is_file() and path.name.startswith(".__pdf_tools_"):
            path.unlink()


def rename_numbered_images(paths: list[Path], outdir: Path) -> int:
    numbered: list[tuple[int, Path]] = []
    for path in paths:
        match = re.search(r"(\d+)$", path.stem)
        if match:
            numbered.append((int(match.group(1)), path))
    if not numbered:
        return 0
    numbered.sort(key=lambda item: item[0])
    width = max(4, len(str(numbered[-1][0])))
    staged: list[tuple[int, Path]] = []
    for number, path in numbered:
        temporary = outdir / (
            f".__pdf_tools_stage_{number}_{uuid.uuid4().hex}{path.suffix.lower()}"
        )
        path.replace(temporary)
        staged.append((number, temporary))
    pillow = None
    for number, path in staged:
        dest = outdir / f"page-{number:0{width}d}.png"
        if path.suffix.lower() == ".png":
            if dest.exists():
                dest.unlink()
            path.replace(dest)
            continue
        if pillow is None:
            pillow, _draw, _font = load_pillow()
        with pillow.open(path) as image:
            image.convert("RGB").save(dest, format="PNG")
        path.unlink()
    return len(staged)


def pymupdf_render(pdf: Path, outdir: Path, dpi: int = RENDER_DPI) -> int:
    library = import_pdf_lib()
    document = library.open(str(pdf))
    try:
        total = int(getattr(document, "page_count", len(document)))
        width = max(4, len(str(max(total, 1))))
        matrix = library.Matrix(dpi / 72, dpi / 72)
        for index, page in enumerate(document, start=1):
            pixmap = page.get_pixmap(matrix=matrix, alpha=False)
            pixmap.save(str(outdir / f"page-{index:0{width}d}.png"))
        return total
    finally:
        document.close()


def poppler_render(pdf: Path, outdir: Path, dpi: int = RENDER_DPI) -> int:
    exe = which("pdftoppm")
    if not exe:
        raise RuntimeError("找不到 pdftoppm")
    outdir.mkdir(parents=True, exist_ok=True)
    prefix = outdir / ".__pdf_tools_ppm"
    proc = run_command(
        [exe, "-png", "-r", str(dpi), str(pdf), str(prefix)],
        RENDER_TIMEOUT,
    )
    if proc.returncode != 0:
        cleanup_temp(outdir)
        raise RuntimeError(stderr_text(proc) or f"pdftoppm 退出码 {proc.returncode}")
    made = sorted(path for path in outdir.glob(".__pdf_tools_ppm-*.png") if path.is_file())
    if not made:
        cleanup_temp(outdir)
        raise RuntimeError("pdftoppm 没有写出页面图片")
    count = rename_numbered_images(made, outdir)
    cleanup_temp(outdir)
    if count == 0:
        raise RuntimeError("pdftoppm 的输出文件名里没有页码")
    return count


def snapshot_names(outdir: Path) -> set[str]:
    if not outdir.is_dir():
        return set()
    return {path.name for path in outdir.iterdir()}


def workbuddy_render(pdf: Path, outdir: Path, dpi: int = RENDER_DPI) -> int:
    exe = which("workbuddy-pdf")
    if not exe:
        raise RuntimeError("workbuddy-pdf 不在 PATH 上")
    outdir.mkdir(parents=True, exist_ok=True)
    prefix = outdir / ".__pdf_tools_wb"
    attempts = [
        [exe, "render", str(pdf), str(outdir)],
        [exe, "pdftoppm", "-png", "-r", str(dpi), str(pdf), str(prefix)],
        [exe, "to-png", str(pdf), str(outdir)],
    ]
    errors: list[str] = []
    for cmd in attempts:
        before = snapshot_names(outdir)
        try:
            proc = run_command(cmd, RENDER_TIMEOUT)
        except RuntimeError as exc:
            errors.append(str(exc))
            cleanup_temp(outdir)
            continue
        if proc.returncode != 0:
            errors.append(stderr_text(proc) or f"{cmd[1]} 退出码 {proc.returncode}")
            cleanup_temp(outdir)
            continue
        fresh = [
            path
            for path in outdir.iterdir()
            if path.is_file()
            and path.name not in before
            and not path.name.startswith(".__pdf_tools_")
            and path.suffix.lower() in IMAGE_SUFFIXES
        ]
        prefixed = [
            path
            for path in outdir.glob(".__pdf_tools_wb-*.png")
            if path.is_file()
        ]
        count = rename_numbered_images(fresh + prefixed, outdir)
        cleanup_temp(outdir)
        if count:
            return count
        errors.append(f"{cmd[1]} 没有写出带页码的图片")
    detail = "\n".join(errors) if errors else "没有可用的调用方式"
    raise RuntimeError(f"workbuddy-pdf 渲染失败。\n{detail}")


def render_pages(
    pdf: Path,
    outdir: Path,
    inventory: dict[str, bool] | None = None,
) -> tuple[str, int]:
    inv = inventory or backend_inventory()
    errors: list[str] = []
    outdir.mkdir(parents=True, exist_ok=True)
    if inv.get("pymupdf"):
        try:
            return "pymupdf", pymupdf_render(pdf, outdir)
        except Exception as exc:
            errors.append(f"pymupdf: {exc}")
    if inv.get("poppler_render"):
        try:
            return "poppler", poppler_render(pdf, outdir)
        except Exception as exc:
            errors.append(f"poppler: {exc}")
    if inv.get("workbuddy"):
        try:
            return "workbuddy-pdf", workbuddy_render(pdf, outdir)
        except Exception as exc:
            errors.append(f"workbuddy-pdf: {exc}")
    raise RuntimeError(no_backend_message(errors, "渲染"))


def load_pillow():
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError as exc:
        raise RuntimeError("拼图需要 Pillow。请先运行：pip install pillow") from exc
    return Image, ImageDraw, ImageFont


def find_page_image(directory: Path, number: int) -> Path | None:
    if number < 1 or not directory.is_dir():
        return None
    preferred = [
        f"page-{number:04d}.png",
        f"page-{number:04d}.jpg",
        f"page-{number:04d}.jpeg",
        f"page-{number:04d}.webp",
        f"page-{number:04d}.ppm",
        f"page-{number}.png",
        f"page-{number}.jpg",
        f"p{number:04d}.png",
        f"p{number}.png",
        f"{number:04d}.png",
        f"{number}.png",
    ]
    for name in preferred:
        candidate = directory / name
        if candidate.is_file():
            return candidate
    pattern = re.compile(
        rf"^(?:page|p)[-_]?0*{number}\.(?:png|jpe?g|webp|ppm)$",
        re.IGNORECASE,
    )
    plain = re.compile(rf"^0*{number}\.(?:png|jpe?g|webp|ppm)$", re.IGNORECASE)
    for path in directory.iterdir():
        if not path.is_file() or path.name.startswith("."):
            continue
        if pattern.fullmatch(path.name) or plain.fullmatch(path.name):
            return path
    return None


def grid_shape(n_cells: int, cols: int) -> tuple[int, int]:
    n_cells = max(n_cells, 1)
    cols_used = min(cols, n_cells)
    rows = math.ceil(n_cells / cols_used)
    return cols_used, rows


def canvas_size(n_cells: int, cols: int, thumb_w: int, thumb_h: int) -> tuple[int, int]:
    cols_used, rows = grid_shape(n_cells, cols)
    width = MARGIN * 2 + cols_used * thumb_w + (cols_used - 1) * GAP
    height = MARGIN * 2 + rows * (thumb_h + LABEL_H) + (rows - 1) * GAP
    return width, height


def cell_origin(
    index: int,
    n_cells: int,
    cols: int,
    thumb_w: int,
    thumb_h: int,
) -> tuple[int, int]:
    cols_used, _rows = grid_shape(n_cells, cols)
    row, col = divmod(index, cols_used)
    x = MARGIN + col * (thumb_w + GAP)
    y = MARGIN + row * (thumb_h + LABEL_H + GAP)
    return x, y


def fit_image(image_module, image, width: int, height: int):
    resampling = getattr(getattr(image_module, "Resampling", image_module), "LANCZOS")
    frame = image_module.new("RGB", (width, height), BACKGROUND)
    copy = image.convert("RGB")
    copy.thumbnail((width, height), resampling)
    frame.paste(copy, ((width - copy.width) // 2, (height - copy.height) // 2))
    return frame


def placeholder(image_module, draw_module, font_module, width: int, height: int, number: int):
    tile = image_module.new("RGB", (width, height), PLACEHOLDER)
    draw = draw_module.Draw(tile)
    draw.text((8, 8), f"p{number}", fill=(80, 80, 80), font=font_module.load_default())
    return tile


def draw_sheet(cells: list[tuple[int, Path | None]], cols: int, thumb_w: int, thumb_h: int):
    image_module, draw_module, font_module = load_pillow()
    width, height = canvas_size(len(cells), cols, thumb_w, thumb_h)
    sheet = image_module.new("RGB", (width, height), BACKGROUND)
    draw = draw_module.Draw(sheet)
    font = font_module.load_default()
    for index, (number, path) in enumerate(cells):
        x, y = cell_origin(index, len(cells), cols, thumb_w, thumb_h)
        if path is None:
            tile = placeholder(image_module, draw_module, font_module, thumb_w, thumb_h, number)
        else:
            with image_module.open(path) as source:
                tile = fit_image(image_module, source.convert("RGB"), thumb_w, thumb_h)
        sheet.paste(tile, (x, y))
        draw.text((x, y + thumb_h + 2), f"p{number}", fill=(0, 0, 0), font=font)
    return sheet


def chunked(items: list[int], size: int) -> list[list[int]]:
    if size < 1:
        raise ValueError("每张图至少要有 1 页")
    return [items[index : index + size] for index in range(0, len(items), size)]


def sibling_output(first: Path, index: int) -> Path:
    if index == 1:
        return first
    return first.with_name(f"{first.stem}-{index}{first.suffix}")


def warn_missing(missing: list[int], kind: str) -> None:
    if not missing:
        return
    preview = ", ".join(str(number) for number in missing[:12])
    extra = "" if len(missing) <= 12 else f" 等 {len(missing)} 页"
    print(f"警告：{kind}里这些页没有图片：{preview}{extra}", file=sys.stderr)


def compose_group(
    pages_dir: Path,
    numbers: list[int],
    dest: Path,
    cols: int,
    thumb_w: int,
    thumb_h: int,
) -> list[int]:
    cells: list[tuple[int, Path | None]] = []
    missing: list[int] = []
    for number in numbers:
        image = find_page_image(pages_dir, number)
        if image is None:
            missing.append(number)
        cells.append((number, image))
    sheet = draw_sheet(cells, cols, thumb_w, thumb_h)
    dest.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(dest, format="PNG")
    sheet.close()
    return missing


def parse_pages(spec: str) -> list[int]:
    if not spec.strip():
        raise ValueError("--pages 不能为空")
    pages: list[int] = []
    for part in spec.split(","):
        piece = part.strip()
        if not piece or not re.fullmatch(r"\d+", piece):
            raise ValueError(f"--pages 需要逗号分隔的页码，不能识别：{piece or spec}")
        number = int(piece)
        if number < 1:
            raise ValueError("页码从 1 开始")
        pages.append(number)
    if not pages:
        raise ValueError("--pages 不能为空")
    return pages


def ensure_pages_dir(pages_dir: Path) -> None:
    if not pages_dir.is_dir():
        raise NotADirectoryError(f"找不到页面目录：{pages_dir}")


def ensure_output_file(out: Path) -> None:
    if out.exists() and out.is_dir():
        raise IsADirectoryError(f"输出路径是目录：{out}")


def ensure_pdf(pdf: Path) -> None:
    if not pdf.is_file():
        raise FileNotFoundError(f"找不到文件：{pdf}")


def cmd_probe(pdf: Path) -> None:
    ensure_pdf(pdf)
    backend, pages = extract_text(pdf)
    sys.stdout.write(format_probe(summarize(pages), backend))


def cmd_text(pdf: Path, outdir: Path) -> None:
    ensure_pdf(pdf)
    backend, pages = extract_text(pdf)
    write_text_bundle(pages, outdir)
    summary = summarize(pages)
    print(
        f"页数 {summary['pages']}｜有文字页 {summary['with_text']}"
        f"｜空页 {summary['empty']}｜后端 {backend}"
    )
    print(f"写出 {(outdir / 'all.md').as_posix()}")


def cmd_render(pdf: Path, outdir: Path) -> None:
    ensure_pdf(pdf)
    backend, count = render_pages(pdf, outdir)
    print(f"页数 {count}｜后端 {backend}｜目录 {outdir.as_posix()}")


def cmd_sheet(pages_dir: Path, out: Path, start: int, end: int) -> None:
    ensure_pages_dir(pages_dir)
    ensure_output_file(out)
    if start < 1 or end < start:
        raise ValueError("--from 与 --to 必须满足 1 ≤ --from ≤ --to")
    groups = chunked(list(range(start, end + 1)), SHEET_PER_IMAGE)
    for index, group in enumerate(groups, start=1):
        dest = sibling_output(out, index)
        missing = compose_group(
            pages_dir,
            group,
            dest,
            SHEET_COLS,
            SHEET_THUMB_W,
            SHEET_THUMB_H,
        )
        warn_missing(missing, "联系表")
        print(f"写出 {dest.as_posix()}")


def cmd_zoom(pages_dir: Path, out: Path, spec: str) -> None:
    ensure_pages_dir(pages_dir)
    ensure_output_file(out)
    groups = chunked(parse_pages(spec), ZOOM_PER_IMAGE)
    for index, group in enumerate(groups, start=1):
        dest = sibling_output(out, index)
        missing = compose_group(
            pages_dir,
            group,
            dest,
            ZOOM_COLS,
            ZOOM_THUMB_W,
            ZOOM_THUMB_H,
        )
        warn_missing(missing, "放大图")
        print(f"写出 {dest.as_posix()}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pdf_tools.py",
        description="判断 PDF 类型，抽取文字，渲染页面，并拼联系表或放大图。",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    probe = sub.add_parser("probe", help="打印页数、空页、平均字数和文字型/混合/扫描判定")
    probe.add_argument("file")

    text = sub.add_parser("text", help="写出 page-0001.txt … 和 all.md")
    text.add_argument("file")
    text.add_argument("outdir")

    render = sub.add_parser("render", help="把每一页光栅化成 page-0001.png …")
    render.add_argument("file")
    render.add_argument("outdir")

    sheet = sub.add_parser("sheet", help="48 页一张联系表")
    sheet.add_argument("pages_dir")
    sheet.add_argument("out")
    sheet.add_argument("--from", dest="start", type=int, required=True)
    sheet.add_argument("--to", dest="end", type=int, required=True)

    zoom = sub.add_parser("zoom", help="4 页一张放大图")
    zoom.add_argument("pages_dir")
    zoom.add_argument("out")
    zoom.add_argument("--pages", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.cmd == "probe":
            cmd_probe(Path(args.file))
        elif args.cmd == "text":
            cmd_text(Path(args.file), Path(args.outdir))
        elif args.cmd == "render":
            cmd_render(Path(args.file), Path(args.outdir))
        elif args.cmd == "sheet":
            cmd_sheet(Path(args.pages_dir), Path(args.out), args.start, args.end)
        elif args.cmd == "zoom":
            cmd_zoom(Path(args.pages_dir), Path(args.out), args.pages)
        else:
            parser.error(f"未知命令 {args.cmd}")
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
