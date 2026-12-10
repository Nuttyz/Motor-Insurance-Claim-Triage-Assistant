# Design source and PDF reproduction

The current design is [solution_design.pdf](solution_design.pdf), revised 3 December 2026: exactly eight A4 pages including its title area, with all eleven Section 3.1 headings numbered and ordered explicitly. The [coverage review](../reports/design/revision_20261203/coverage_review.md) records the information audit. [solution_design.md](solution_design.md) is its editable content source. [build_solution_design.py](../scripts/build_solution_design.py) contains typography, table layout, vector diagrams and evidence-derived blocks. The prototype does not need PDF-authoring libraries to run.

## Source format

The small renderer supports headings, paragraphs, bold/code spans, pipe tables, fenced text commands, and seven `<!-- PAGE -->` markers. It deliberately checks the eight-page limit instead of creating unnoticed overflow pages. Keep ASCII punctuation in the design source. Required sections use `## 1. ...` through `## 11. ...` with the exact assignment titles; optional subheadings use `###`. The builder validates both source and extracted-PDF section order.

Named blocks in the Markdown are resolved at build time:

| Block | Source of content |
|---|---|
| `:::diagram workflow` | Editable vector officer workflow in the builder's `Diagram` class. |
| `:::diagram pipeline` | Editable interpretation/rules/explanation diagram. |
| `:::diagram architecture` | Editable local components and an unconnected dashed future boundary. |
| `:::actual case3` | The actual seven display fields from final case 3, repeat 1; confidence score is supplemental. |
| `:::metrics evaluation` | Actual final-batch counts from the saved report. |
| `:::results core` | All six core cases and their three-repeat results, including degraded/incomplete outcomes. |
| `:::measurements performance` | Actual latency, request count and native local usage from the saved report. |

These data blocks read [test_results.json](../reports/test_results.json) and verify its referenced evidence hashes and frozen implementation/evaluator files. The actual example is compared with its original run. The builder makes no provider calls and never replaces an actual output with a golden answer. It also checks for eight generated pages and selected expected page contents. It is not a general Markdown renderer.

## Authoring environment

Use a separate Python environment with ReportLab and pypdf; this task used the Codex bundled authoring runtime rather than adding dependencies to the application's lock. Tested library versions and font details are recorded in [design verification](../reports/design/verification.json). For example, in an authoring environment with those dependencies:

```bash
python scripts/build_solution_design.py
```

The default font directory is `/System/Library/Fonts/Supplemental`. It must contain `Arial.ttf`, `Arial Bold.ttf`, `Arial Italic.ttf` and `Courier New.ttf`. On another machine, provide a directory containing the required fonts:

```bash
python scripts/build_solution_design.py --font-dir /absolute/path/to/fonts
```

The PDF embeds the used TrueType faces. The builder uses the declared document date, 3 December 2026, for deterministic metadata rather than wall-clock creation time. Rebuilding with the recorded source, evidence, fonts and authoring environment should reproduce the recorded PDF hash. Source/prompt/evidence changes require a new reviewed design snapshot; do not edit historical evaluation files to make a build pass.

## Render and inspect

With Poppler installed, render at the inspection resolution:

```bash
pdftoppm -r 130 -png docs/solution_design.pdf tmp/pdfs/solution_design
pdfinfo docs/solution_design.pdf
```

Create `tmp/pdfs` first if it does not exist; the builder normally creates it for its measured layout record. Temporary page PNGs are kept there during authoring and removed after final inspection. The current [contact sheet](../reports/design/revision_20261203/contact_sheet.jpg) and [verification record](../reports/design/revision_20261203/verification.json) document this revision. The earlier December-2 QA files remain historical. The record stores individual render hashes, dimensions, page-by-page checks and evidence provenance.

Visually inspect every page after meaningful content/layout changes: no clipped text, overlapping boxes/arrows, broken glyphs, unreadable tables or footer collisions. Text extraction alone is insufficient. This version was inspected individually on all eight pages, as well as as a contact sheet. The measured layout and PDF character bounds also pass; every final display field in the theft example and the core result counts match saved evidence.

Updating the design and its status links changes documentation hashes captured by the historical step-12 verification record. That record describes the prior documentation snapshot; do not rewrite it as if it verified later edits. Step-13 verification records the design/documentation snapshot. [Step-14 verification](../reports/submission/verification.json) subsequently records the clean installation and final package preparation; the archive manifest identifies the delivered bytes. The December-2 ZIP retains that original PDF. The canonical PDF/source and builder were revised on December 3; review the new QA and refresh the package before submitting the revised design.
