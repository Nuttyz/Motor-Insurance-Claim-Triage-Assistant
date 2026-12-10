"""Render the eight-page editable Markdown design using ReportLab; no model calls.

Authoring dependencies (separate from the application): reportlab and pypdf.
The Markdown supports page markers plus named vector/data blocks. See
docs/solution_design_authoring.md. All generated figures remain vector PDF content.
"""

import argparse
import hashlib
import json
import os
import re
from datetime import UTC, datetime
from html import escape
from pathlib import Path

from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Flowable, Paragraph, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = A4
MARGIN = 43
CONTENT_WIDTH = WIDTH - 2 * MARGIN
TOP = HEIGHT - 72
BOTTOM = 49
NAVY = colors.HexColor("#162E44")
TEAL = colors.HexColor("#087E83")
INK = colors.HexColor("#263C4D")
MUTED = colors.HexColor("#536878")
PALE = colors.HexColor("#EAF4F4")
LIGHT = colors.HexColor("#F2F5F8")
LINE = colors.HexColor("#D8E2E9")
REQUIRED_SECTIONS = (
    "Business problem and pain points",
    "Target users and user journey",
    "AI use case definition",
    "Conceptual solution design",
    "Technical architecture design",
    "Model and technique selection",
    "Data requirements",
    "Prompting / RAG / workflow design",
    "Evaluation method",
    "Risks and mitigation",
    "MVP scope and roadmap",
)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def register_fonts(directory):
    names = {
        "Design": "Arial.ttf",
        "DesignBold": "Arial Bold.ttf",
        "DesignItalic": "Arial Italic.ttf",
        "DesignMono": "Courier New.ttf",
    }
    for name, file in names.items():
        path = directory / file
        if not path.is_file():
            raise ValueError(f"Authoring font unavailable: {path}")
        pdfmetrics.registerFont(TTFont(name, str(path)))
    pdfmetrics.registerFontFamily(
        "Design",
        normal="Design",
        bold="DesignBold",
        italic="DesignItalic",
        boldItalic="DesignBold",
    )


def inline(text):
    text = escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    return re.sub(r"`([^`]+)`", r'<font name="DesignMono">\1</font>', text)


def styles():
    return {
        "title": ParagraphStyle(
            "title", fontName="DesignBold", fontSize=25, leading=28, textColor=NAVY
        ),
        "section": ParagraphStyle(
            "section", fontName="DesignBold", fontSize=11.8, leading=15, textColor=TEAL
        ),
        "required": ParagraphStyle(
            "required", fontName="DesignBold", fontSize=14, leading=17, textColor=TEAL
        ),
        "body": ParagraphStyle(
            "body", fontName="Design", fontSize=10.1, leading=13.25, textColor=INK
        ),
        "small": ParagraphStyle(
            "small", fontName="Design", fontSize=8.1, leading=10.1, textColor=MUTED
        ),
        "table": ParagraphStyle(
            "table", fontName="Design", fontSize=9.1, leading=11.6, textColor=INK
        ),
        "head": ParagraphStyle(
            "head", fontName="DesignBold", fontSize=9.1, leading=11.6, textColor=colors.white
        ),
        "code": ParagraphStyle(
            "code", fontName="DesignMono", fontSize=8.45, leading=11.6, textColor=NAVY
        ),
    }


def make_table(rows, widths=None):
    s = styles()
    if widths is None:
        widths = [
            CONTENT_WIDTH * v for v in ([0.29, 0.71] if len(rows[0]) == 2 else [0.17, 0.39, 0.44])
        ]
    table = Table(
        [
            [Paragraph(inline(cell), s["head" if i == 0 else "table"]) for cell in row]
            for i, row in enumerate(rows)
        ],
        colWidths=widths,
        hAlign="LEFT",
    )
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [LIGHT, colors.white]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 4.8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4.8),
                ("LINEBELOW", (0, 0), (-1, 0), 0.7, NAVY),
                ("LINEBELOW", (0, 1), (-1, -1), 0.35, LINE),
            ]
        )
    )
    return table


class Diagram(Flowable):
    def __init__(self, kind):
        super().__init__()
        self.kind = kind
        self.width = CONTENT_WIDTH
        self.height = {"workflow": 113, "pipeline": 149, "architecture": 218}[kind]

    def para(self, text, x, top, width, size=9.1, color=INK, bold=False, center=True):
        style = ParagraphStyle(
            "diagram",
            fontName="DesignBold" if bold else "Design",
            fontSize=size,
            leading=size * 1.19,
            textColor=color,
            alignment=TA_CENTER if center else 0,
        )
        p = Paragraph(text, style)
        _, height = p.wrap(width, self.height)
        p.drawOn(self.canv, x, top - height)
        return height

    def box(self, x, y, width, height, heading, detail="", final=False):
        c = self.canv
        c.setFillColor(PALE if final else LIGHT)
        c.setStrokeColor(TEAL if final else LINE)
        c.setLineWidth(1.2 if final else 0.8)
        c.roundRect(x, y, width, height, 6, stroke=1, fill=1)
        used = self.para(
            heading,
            x + 7,
            y + height - 9,
            width - 14,
            size=10.1,
            bold=True,
            color=TEAL if final else NAVY,
        )
        if detail:
            used += 5 + self.para(detail, x + 7, y + height - 14 - used, width - 14)
        if used > height - 16:
            raise ValueError(f"Diagram box text overflow: {heading}")

    def arrow(self, x1, y1, x2, y2):
        c = self.canv
        c.setStrokeColor(TEAL)
        c.setFillColor(TEAL)
        c.setLineWidth(1.2)
        c.line(x1, y1, x2, y2)
        path = c.beginPath()
        if y1 == y2:
            sign = 1 if x2 > x1 else -1
            path.moveTo(x2, y2)
            path.lineTo(x2 - sign * 4, y2 + 2.5)
            path.lineTo(x2 - sign * 4, y2 - 2.5)
        else:
            sign = 1 if y2 > y1 else -1
            path.moveTo(x2, y2)
            path.lineTo(x2 - 2.5, y2 - sign * 4)
            path.lineTo(x2 + 2.5, y2 - sign * 4)
        path.close()
        c.drawPath(path, stroke=0, fill=1)

    def draw(self):
        w = self.width
        if self.kind == "workflow":
            gap = 12
            bw = (w - 4 * gap) / 5
            labels = [
                ("Enter / load", "Claim input"),
                ("Validate / run", "Local triage"),
                ("Review", "Fields + sources"),
                ("Follow up", "Evidence / referral"),
                ("Officer decision", "Final authority"),
            ]
            for i, (heading, detail) in enumerate(labels):
                x = i * (bw + gap)
                self.box(x, 37, bw, 76, heading, detail, final=i == 4)
                if i < 4:
                    self.arrow(x + bw + 1, 75, x + bw + gap - 1, 75)
            self.para(
                "Advisory output only - no automated approval, denial, payment or notification",
                0,
                24,
                w,
                size=9,
                color=MUTED,
            )
        elif self.kind == "pipeline":
            gap = 19
            bw = (w - 2 * gap) / 3
            labels = [
                ("1. Interpret", "LLM: narrative + evidence"),
                ("2. Apply policy", "Python: checks + routing"),
                ("3. Explain", "LLM: summary + confidence"),
            ]
            for i, (heading, detail) in enumerate(labels):
                x = i * (bw + gap)
                self.box(x, 68, bw, 76, heading, detail, final=i == 1)
                if i < 2:
                    self.arrow(x + bw + 1, 106, x + bw + gap - 1, 106)
            self.canv.setFillColor(PALE)
            self.canv.roundRect(0, 8, w, 44, 6, stroke=0, fill=1)
            self.para(
                "Validate facts / prose -> bounded correction or explicit degraded Low/1",
                9,
                43,
                w - 18,
                size=9.5,
                bold=True,
                color=TEAL,
            )
            self.para(
                "Human review remains required for every output",
                9,
                26,
                w - 18,
                size=9.1,
                color=MUTED,
            )
        else:
            half = (w - 18) / 2
            self.box(0, 180, half, 35, "CLI: JSON input / exports")
            self.box(half + 18, 180, half, 35, "Streamlit: form / review")
            self.arrow(half / 2, 179, half / 2, 167)
            self.arrow(w - half / 2, 179, w - half / 2, 167)
            self.box(
                0,
                118,
                w,
                48,
                "Shared Python service",
                "Validate / interpret / rules / explain / fallback",
                True,
            )
            self.arrow(half / 2, 117, half / 2, 105)
            self.arrow(w - half / 2, 117, w - half / 2, 105)
            self.box(
                0, 54, half, 50, "Packaged policy + contracts", "Structured claim + scoped history"
            )
            self.box(half + 18, 54, half, 50, "Local Ollama / qwen3:8b", "Loopback 127.0.0.1:11434")
            self.para(
                "Service-owned audit: facts, findings, result, traces and hashes -> optional JSON",
                0,
                44,
                w,
                size=9.1,
                color=MUTED,
            )
            self.canv.setDash(3, 2)
            self.canv.setStrokeColor(MUTED)
            self.canv.roundRect(0, 0, w, 22, 4, stroke=1, fill=0)
            self.canv.setDash()
            self.para(
                "Future only: insurer systems / document ingestion / identity and monitoring",
                4,
                16,
                w - 8,
                size=9,
                color=MUTED,
            )


def load_evidence():
    path = ROOT / "reports/test_results.json"
    data = json.loads(path.read_text())
    for name, expected in data["evidence_sha256"].items():
        if sha(ROOT / name) != expected:
            raise ValueError(f"Changed report evidence: {name}")
    batch = json.loads((ROOT / data["candidate"]).read_text())
    for category in ("source_sha256", "evaluator_sha256"):
        for name, expected in batch[category].items():
            if sha(ROOT / name) != expected:
                raise ValueError(f"Changed frozen implementation: {name}")
    for representative in data["representatives"]:
        row = representative["row"]
        source = json.loads((ROOT / Path(data["candidate"]).parent / row["run_file"]).read_text())
        if representative["actual_output"] != source["output"]:
            raise ValueError("Representative output differs from the frozen run")
    return data


def actual_case(data):
    output = next(r["actual_output"] for r in data["representatives"] if r["case_id"] == "case_3")
    rows = [["Required field", "Actual final value - case 3, repeat 1"]]
    fields = [
        ("Claim Summary", "claim_summary"),
        ("Initial Coverage Assessment", "initial_coverage_assessment"),
        ("Missing Information", "missing_information"),
        ("Risk Flags", "risk_flags"),
        ("Recommended Routing", "recommended_routing"),
        ("Reasoning", "reasoning"),
    ]
    for label, key in fields:
        value = output[key]
        rows.append([label, json.dumps(value) if isinstance(value, list) else value])
    rows.append(
        ["Confidence Level", f"{output['confidence_level']} / {output['confidence_score']}"]
    )
    return make_table(rows, [CONTENT_WIDTH * 0.24, CONTENT_WIDTH * 0.76])


def core_table(data):
    rows = [["Input / actual route", "Completed", "Policy", "Extraction", "Combined"]]
    for rep in data["representatives"]:
        name = rep["case_id"]
        m = data["per_case"][name]
        label = name.replace("case_", "Case ").replace("standard", "Standard path")
        rows.append(
            [
                f"{label}: {rep['actual_output']['recommended_routing']}",
                *[
                    f"{m[k]}/3"
                    for k in ("completed", "policy_pass", "extraction_match", "targeted_pass")
                ],
            ]
        )
    return make_table(rows, [CONTENT_WIDTH * v for v in (0.36, 0.16, 0.14, 0.18, 0.16)])


def metrics(data):
    m = data["cohorts"]["candidate_all"]
    values = [
        f"{m['policy_pass']}/41",
        f"{m['extraction_match']}/41",
        f"{m['completed']} / {m['degraded']}",
        f"{m['targeted_pass']}/41",
    ]
    labels = ["Policy matches", "Exact extraction", "Complete / degraded", "Combined passes"]
    number = ParagraphStyle(
        "number",
        fontName="DesignBold",
        fontSize=21,
        leading=27,
        textColor=TEAL,
        alignment=TA_CENTER,
    )
    label = ParagraphStyle(
        "label", fontName="Design", fontSize=9, leading=12, textColor=INK, alignment=TA_CENTER
    )
    cells = [
        [Paragraph(v, number), Paragraph(t, label)] for v, t in zip(values, labels, strict=True)
    ]
    table = Table([cells], colWidths=[CONTENT_WIDTH / 4] * 4)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PALE),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    return table


def performance(data):
    m = data["cohorts"]["candidate_all"]
    timing, usage = m["latency_seconds"], m["known_token_subtotals"]
    return make_table(
        [
            ["Final 41 workflows", "Measured value"],
            [
                "Latency median / p95 / range",
                f"{timing['median']:.3f}s / {timing['p95_nearest_rank']:.3f}s / "
                f"{timing['minimum']:.3f}-{timing['maximum']:.3f}s",
            ],
            [
                "Input / output / total tokens",
                f"{usage['input_tokens']:,} / {usage['output_tokens']:,} / "
                f"{usage['total_tokens']:,}; usage known for all 41",
            ],
            ["Client generation attempts", str(m["generation_requests"])],
        ],
        [CONTENT_WIDTH * 0.38, CONTENT_WIDTH * 0.62],
    )


def parse_page(text, data):
    lines = text.strip().splitlines()
    result, i = [], 0
    s = styles()
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        if any(ord(c) > 127 for c in line):
            raise ValueError("Use ASCII punctuation in design source")
        if line.startswith("# "):
            result += [Paragraph(inline(line[2:]), s["title"]), Spacer(1, 12)]
        elif line.startswith("## "):
            heading = line[3:]
            is_required = bool(re.match(r"\d+\. ", heading))
            style = (
                s["title"]
                if is_required and not result
                else s["required" if is_required else "section"]
            )
            result += [Paragraph(inline(heading), style), Spacer(1, 8)]
        elif line.startswith("### "):
            result += [Paragraph(inline(line[4:]), s["section"]), Spacer(1, 6)]
        elif line.startswith(":::diagram "):
            result += [Diagram(line.split()[-1]), Spacer(1, 9)]
        elif line == ":::actual case3":
            result += [actual_case(data), Spacer(1, 8)]
        elif line == ":::results core":
            result += [core_table(data), Spacer(1, 9)]
        elif line == ":::metrics evaluation":
            result += [metrics(data), Spacer(1, 10)]
        elif line == ":::measurements performance":
            result += [performance(data), Spacer(1, 8)]
        elif line.startswith("```"):
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                result += [Paragraph(escape(lines[i]), s["code"]), Spacer(1, 2)]
                i += 1
            result.append(Spacer(1, 6))
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [cell.strip() for cell in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r"[-: ]+", cell) for cell in cells):
                    rows.append(cells)
                i += 1
            result += [make_table(rows), Spacer(1, 10)]
            continue
        else:
            parts = [line]
            while i + 1 < len(lines) and lines[i + 1].strip():
                i += 1
                parts.append(lines[i].strip())
            body = " ".join(parts)
            style = s["small"] if body.startswith("Source:") else s["body"]
            result += [Paragraph(inline(body), style), Spacer(1, 7.5)]
        i += 1
    if result and isinstance(result[-1], Spacer):
        result.pop()
    return result


def decorate(c, number):
    c.setFillColor(TEAL)
    c.rect(MARGIN, HEIGHT - 29, 26, 3, stroke=0, fill=1)
    c.setFillColor(MUTED)
    c.setFont("DesignBold", 8)
    c.drawString(MARGIN + 36, HEIGHT - 30, "MOTOR CLAIM TRIAGE  /  SOLUTION DESIGN")
    c.setStrokeColor(LINE)
    c.setLineWidth(0.6)
    c.line(MARGIN, 39, WIDTH - MARGIN, 39)
    c.setFont("Design", 8)
    c.drawString(MARGIN, 25, "3 DEC 2026  |  SYNTHETIC DATA  |  HUMAN FINAL DECISIONS")
    c.setFont("DesignBold", 8)
    c.drawRightString(WIDTH - MARGIN, 25, f"{number:02d} / 08")


def build(source, output, font_dir, layout_path):
    # Use the declared document date for deterministic PDF metadata, not wall-clock time.
    os.environ["SOURCE_DATE_EPOCH"] = str(int(datetime(2026, 12, 3, tzinfo=UTC).timestamp()))
    register_fonts(font_dir)
    data = load_evidence()
    source_text = source.read_text()
    headings = re.findall(r"^## (\d+)\. (.+)$", source_text, flags=re.MULTILINE)
    if headings != [(str(i), name) for i, name in enumerate(REQUIRED_SECTIONS, 1)]:
        raise ValueError("Use all eleven exact Section 3.1 headings, numbered and in order")
    pages = source_text.split("<!-- PAGE -->")
    if len(pages) != 8:
        raise ValueError("Design source must contain exactly eight pages")
    prepared, layout = [], []
    for number, page in enumerate(pages, 1):
        blocks = parse_page(page, data)
        measured = [(block, block.wrap(CONTENT_WIDTH, HEIGHT)[1]) for block in blocks]
        total = sum(height for _, height in measured)
        layout.append(
            {
                "page": number,
                "content_height_pt": total,
                "available_height_pt": TOP - BOTTOM,
                "fits": total <= TOP - BOTTOM,
            }
        )
        prepared.append(measured)
    layout_path.parent.mkdir(parents=True, exist_ok=True)
    layout_path.write_text(json.dumps(layout, indent=2) + "\n")
    if not all(page["fits"] for page in layout):
        raise ValueError(f"Page overflow; inspect {layout_path}")
    output.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(output), pagesize=A4, pageCompression=1, invariant=1)
    c.setTitle("Motor Insurance Claim Triage Assistant - Solution Design")
    c.setAuthor("Motor Claim Triage Prototype")
    c.setSubject("Eight-page assignment design, actual local evaluation and human review")
    c.setCreator("ReportLab; scripts/build_solution_design.py; saved evidence only")
    for number, measured in enumerate(prepared, 1):
        decorate(c, number)
        y = TOP
        for block, height in measured:
            y -= height
            block.drawOn(c, MARGIN, y)
        c.showPage()
    c.save()
    reader = PdfReader(output)
    if len(reader.pages) != 8:
        raise ValueError("Generated PDF is not eight pages")
    full_text = re.sub(r"\s+", " ", " ".join(page.extract_text() for page in reader.pages))
    positions = [full_text.find(f"{i}. {name}") for i, name in enumerate(REQUIRED_SECTIONS, 1)]
    if any(position < 0 for position in positions) or positions != sorted(positions):
        raise ValueError("Generated PDF lost the required section headings or their order")
    expected = {5: "Provide police report.", 6: "41/41", 7: "281,207", 8: "Evidence index"}
    for number, phrase in expected.items():
        if phrase not in reader.pages[number - 1].extract_text():
            raise ValueError(f"Missing expected content on page {number}")
    print(
        json.dumps(
            {
                "pages": 8,
                "output": str(output.relative_to(ROOT)),
                "sha256": sha(output),
                "actual_generation_requests": 0,
                "content_heights_pt": [round(p["content_height_pt"], 1) for p in layout],
            }
        )
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font-dir", type=Path, default=Path("/System/Library/Fonts/Supplemental"))
    args = parser.parse_args()
    build(
        ROOT / "docs/solution_design.md",
        ROOT / "docs/solution_design.pdf",
        args.font_dir,
        ROOT / "tmp/pdfs/solution_design_layout.json",
    )


if __name__ == "__main__":
    main()
