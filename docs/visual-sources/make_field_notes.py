"""Rebuild the three-page synthetic field-notes sample; Python standard library only."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DARK = "0.094 0.114 0.165"
MINT = "0.552 0.902 0.827"
BLUE = "0.55 0.73 1"
VIOLET = "0.74 0.65 0.98"
PALE = "0.95 0.97 0.98"


def box(x, y, w, h, color):
    return f"{color} rg {x} {y} {w} {h} re f\n"


def text(x, y, s, size, color="1 1 1", font="F1"):
    escaped = s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    return f"BT /{font} {size} Tf {color} rg 1 0 0 1 {x} {y} Tm ({escaped}) Tj ET\n"


def make():
    parts = []

    def obj(data):
        parts.append(data.encode("ascii") if isinstance(data, str) else data)
        return len(parts)

    obj("<< /Type /Catalog /Pages 2 0 R >>")
    obj("")  # Page tree, completed below.
    obj("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    obj("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")
    streams = []
    for number, color, heading, lines in (
        ("01", MINT, "Read the text layer.", ["These lines are selectable PDF text.", "The probe should count this page as non-empty."]),
        ("02", BLUE, "Keep the page number.", ["Extracted notes can keep a link to their source page.", "Try the text and render commands on this same sample."]),
    ):
        page = box(0, 0, 320, 235, DARK) + box(19, 187, 24, 4, color)
        page += text(19, 203, "PROTOTYPES   /   FIELD NOTES", 9, color, "F2")
        page += text(19, 121, heading, 23, PALE, "F2")
        page += "".join(text(19, 89 - i * 15, part, 9, PALE) for i, part in enumerate(lines))
        streams.append(page + text(277, 18, number, 13, color, "F2"))
    # Deliberately no PDF text operators on page 3. The coloured pattern is visible in a render.
    art = box(0, 0, 320, 235, DARK)
    for i, col in enumerate((MINT, BLUE, VIOLET, PALE)):
        art += box(27 + i*58, 40 + i*19, 47, 18 + i*21, col)
    streams.append(art)
    pages = []
    for data in streams:
        raw = data.encode("ascii")
        stream = obj(f"<< /Length {len(raw)} >>\nstream\n".encode() + raw + b"endstream")
        pages.append(obj(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 320 235] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {stream} 0 R >>"))
    kids = " ".join(f"{n} 0 R" for n in pages)
    parts[1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>".encode()
    result = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for num, data in enumerate(parts, 1):
        offsets.append(len(result))
        result.extend(f"{num} 0 obj\n".encode() + data + b"\nendobj\n")
    xref = len(result)
    result.extend(f"xref\n0 {len(parts)+1}\n0000000000 65535 f \n".encode())
    for offset in offsets[1:]:
        result.extend(f"{offset:010d} 00000 n \n".encode())
    result.extend(f"trailer\n<< /Size {len(parts)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return result


if __name__ == "__main__":
    (ROOT / "media" / "field-notes.pdf").write_bytes(make())
