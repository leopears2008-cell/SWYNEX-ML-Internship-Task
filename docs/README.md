# Official Assignment Documentation (`docs/`)

This directory corresponds to the official Swynex Technologies assignment specifications for **ML Engineer Internship – Curriculum V2, Task 01: Prepare Time Series**:

- `task-brief.pdf` *(external assignment brief)*
- `learning-guide.pdf` *(external practical walkthrough)*
- `submission-checklist.pdf` *(external submission checklist)*

> **Note:** The binary `.pdf` files were supplied externally with the internship assignment prompt rather than as local files in the workspace, so they are not redistributed as binary artifacts here. All official requirements, acceptance criteria, and rubric weights from those three documents are documented below and verified in [../README.md](../README.md) and [../assumptions.md](../assumptions.md).

## Official 100-Point Evaluation Rubric (`task-brief.pdf`)
| Category | Weight | Target Deliverable |
| :--- | :--- | :--- |
| Correctness and task requirements | 40 pts | Sort dates by SKU (`sku` asc, `date` asc) and detect daily gaps without future values; produce `output/clean_series.csv` |
| Validation and evidence | 30 pts | At least 3 validation cases (`T01` normal, `T02` empty/missing, `T03` constraint violation + `T04` synthetic missing-date) with expected, observed, and evidence |
| Clarity and documentation | 20 pts | Clear README/report documenting inputs, assumptions, setup, workflow, and limitations |
| Reproducibility | 10 pts | Clean repository layout, `requirements.txt`, executable tests, and verifiable logs |
