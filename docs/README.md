# Official Assignment Documentation (`docs/`)

This directory contains the three official Swynex Technologies specification documents for **ML Engineer Internship – Curriculum V2, Task 01: Prepare Time Series**:

- [task-brief.pdf](task-brief.pdf) — Assignment scope, deliverables, acceptance criteria, 100-point rubric, and working conditions
- [learning-guide.pdf](learning-guide.pdf) — Project context, practical walkthrough, expected outcome, and quality review
- [submission-checklist.pdf](submission-checklist.pdf) — Required submission, task-specific verification, and submission hygiene

> **Provenance note:** These PDFs are clean text-rendered reference copies generated directly from the exact official OCR text of the three Swynex documents supplied in the assignment session.

## Official 100-Point Evaluation Rubric (`task-brief.pdf`)
| Category | Weight | Target Deliverable |
| :--- | :--- | :--- |
| Correctness and task requirements | 40 pts | Sort dates by SKU (`sku` asc, `date` asc) and detect daily gaps without future values; produce `output/clean_series.csv` |
| Validation and evidence | 30 pts | At least 3 validation cases (`T01` normal, `T02` empty/missing, `T03` constraint violation + `T04` synthetic missing-date) with expected, observed, and evidence |
| Clarity and documentation | 20 pts | Clear README/report documenting inputs, assumptions, setup, workflow, and limitations |
| Reproducibility | 10 pts | Clean repository layout, `requirements.txt`, executable tests, and verifiable logs |
