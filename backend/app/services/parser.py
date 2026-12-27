import io
import re
from dataclasses import dataclass
from app.models.schemas import LayoutFlag, ParsedLine
from app.services.guardrails import detect_prompt_injection

DATE_ONLY_RE = re.compile(
    r"^((Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}|20\d{2}|19\d{2}|Present|Current|\s|-|–|—|/)+$",
    re.IGNORECASE,
)


@dataclass
class ParseResult:
    raw_text: str
    ats_lines: list[ParsedLine]
    layout_flags: list[LayoutFlag]
    num_pages: int


def parse_plain_text(text: str) -> ParseResult:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    ats_lines, flags = [], []
    injection_found = False

    for ln in lines:
        if detect_prompt_injection(ln):
            injection_found = True
            ats_lines.append(ParsedLine(
                text=f"[INJECTION_BLOCKED]: {ln}",
                type="injection",
                flag_id="inj-1",
                note="Prompt-injection guardrail triggered.",
            ))
        else:
            ats_lines.append(ParsedLine(text=ln, type="normal"))

    if injection_found:
        flags.append(LayoutFlag(
            id="inj-1",
            severity="critical",
            title="Hidden prompt-injection text detected",
            detail="Detected adversarial phrasing attempting to override scoring. Stripped before LLM call.",
            penalty=15,
        ))

    return ParseResult(raw_text="\n".join(lines), ats_lines=ats_lines, layout_flags=flags, num_pages=1)


def parse_pdf_bytes(data: bytes) -> ParseResult:
    import fitz  # PyMuPDF

    doc = fitz.open(stream=data, filetype="pdf")
    num_pages = len(doc)
    ats_lines, flags, raw_lines = [], [], []
    collision_count = 0
    injection_found = False

    for page_idx in range(min(num_pages, 8)):
        words = doc[page_idx].get_text("words")
        rows = []
        for x0, y0, x1, y1, word, *_ in words:
            row = next((r for r in rows if abs(r["y"] - y0) <= 4.5), None)
            if row is None:
                row = {"y": y0, "chunks": []}
                rows.append(row)
            row["chunks"].append((x0, x1, word))

        rows.sort(key=lambda r: r["y"])
        for row in rows:
            chunks = sorted(row["chunks"], key=lambda c: c[0])
            line_parts, has_col_gap, left_len = [], False, 0

            for i, (x0, x1, w) in enumerate(chunks):
                if i > 0:
                    gap = x0 - chunks[i - 1][1]
                    if gap > 52:
                        line_parts.append("    ")
                        right_text = " ".join(c[2] for c in chunks[i:])
                        if not DATE_ONLY_RE.match(right_text) and left_len >= 10 and len(right_text) >= 10:
                            has_col_gap = True
                    else:
                        line_parts.append(" ")
                line_parts.append(w)
                if not has_col_gap:
                    left_len += len(w)

            line_text = "".join(line_parts).strip()
            if not line_text:
                continue
            raw_lines.append(line_text)

            if detect_prompt_injection(line_text):
                injection_found = True
                ats_lines.append(ParsedLine(
                    text=f"[INJECTION_BLOCKED]: {line_text}",
                    type="injection",
                    flag_id="inj-1",
                    note="Prompt-injection guardrail triggered.",
                ))
            elif has_col_gap:
                collision_count += 1
                ats_lines.append(ParsedLine(
                    text=line_text,
                    type="collision",
                    flag_id="col-1",
                    note="Wide horizontal gap detected on same baseline (2-column collision).",
                ))
            else:
                ats_lines.append(ParsedLine(text=line_text, type="normal"))

    full_text = "\n".join(raw_lines)
    if len(full_text) < 40:
        flags.append(LayoutFlag(
            id="pdf-scanned",
            severity="critical",
            title="Scanned / image-only PDF (no text layer)",
            detail="PyMuPDF extracted almost no selectable text. Export with a real text layer for ATS compatibility.",
            penalty=35,
        ))
    if collision_count >= 2:
        flags.append(LayoutFlag(
            id="col-1",
            severity="critical",
            title=f"Multi-column reading order collision ({collision_count} lines)",
            detail="Coordinate inspection detected wide horizontal gaps on the same baseline.",
            penalty=18,
        ))
    if num_pages > 2:
        flags.append(LayoutFlag(
            id="pdf-pages",
            severity="warning",
            title=f"Long resume ({num_pages} pages)",
            detail=f"Detected {num_pages} pages. Most recruiters prefer 1–2 pages.",
            penalty=5,
        ))
    if injection_found:
        flags.append(LayoutFlag(
            id="inj-1",
            severity="critical",
            title="Hidden prompt-injection text detected",
            detail="Detected adversarial phrasing attempting to override scoring.",
            penalty=15,
        ))

    return ParseResult(raw_text=full_text, ats_lines=ats_lines, layout_flags=flags, num_pages=num_pages)


def parse_docx_bytes(data: bytes) -> ParseResult:
    from docx import Document

    doc = Document(io.BytesIO(data))
    parts = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    for tbl in doc.tables:
        for row in tbl.rows:
            row_txt = " | ".join(c.text.strip() for c in row.cells if c.text.strip())
            if row_txt:
                parts.append(row_txt)

    res = parse_plain_text("\n".join(parts))
    if doc.tables:
        res.layout_flags.append(LayoutFlag(
            id="docx-table",
            severity="warning",
            title="Embedded Word table detected",
            detail="Tables in DOCX resumes can fragment text order in older ATS parsers.",
            penalty=8,
        ))
    return res


def parse_uploaded_file(filename: str, content: bytes) -> ParseResult:
    lower = filename.lower()
    if lower.endswith(".pdf"):
        return parse_pdf_bytes(content)
    if lower.endswith(".docx"):
        return parse_docx_bytes(content)
    return parse_plain_text(content.decode("utf-8", errors="ignore"))