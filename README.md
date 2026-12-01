# Cash Flow Intelligence

*App Studio · Build. Show. Share. · Episode V01 R2*

A business can end a month with positive cash and still run out of liquidity before paying its suppliers or employees. A monthly total hides the timing of individual cash movements.

This local decision tool is for treasury teams, finance business partners, controllers and SME leaders who need to explore payment timing before making commitments. It replaces a static month-end view with a daily transaction forecast, a visible funding-gap calculation and a traceable ledger. It does not replace a treasury management system or approve payments.

### Example: a delayed customer receipt

| Metric | Baseline | 12-day delay | Delay + €10,000 expense |
|---|---:|---:|---:|
| Opening cash | €85,000 | €85,000 | €85,000 |
| Expected receipts in horizon | €105,000 | €105,000 | €105,000 |
| Commitments | €130,000 | €130,000 | €140,000 |
| Minimum cash | €15,000 | −€45,000 | −€55,000 |
| Peak funding gap | €0 | €45,000 | €55,000 |
| Day 30 cash | €60,000 | €60,000 | €50,000 |
| Days below zero | 0 | 10 | 10 |

A €60,000 receipt moves from day 7 to day 19. Even though the stress case without extra expense closes at €60,000, it requires additional liquidity during days 9–18. The additional expense is on day 12. All data are synthetic; results were verified in automated tests and in the Windows application.

### Management decision framework

| Information | User and possible action | Suggested measurement |
|---|---|---|
| Minimum daily cash and funding gap | Treasury: assess facility headroom or reschedule commitments | Forecast versus actual minimum cash; days below liquidity buffer |
| First negative day and duration | Credit control: prioritise collection of the delayed receipt | Payment-date variance; overdue balances; days past due |
| Transaction ledger | Controller: validate scheduled cash movements and assumptions | Forecast error by receipt/payment category; completeness of ledger |

Expected value is earlier visibility and a more explicit discussion of funding actions; no actual savings, ROI or real-world improvement has been measured. Future extensions could include multi-customer delays, rolling dated forecasts, bank reconciliation and facility/interest modelling.

## Application preview

![Actual application screenshot](assets/R2_studio_desktop.png)

The screenshot shows the working application with synthetic data. Studio mode presents the principal metrics and controls together. Original 22-second 4:5 and 9:16 demonstrations and silent masters are preserved separately; no media binaries are included in this source candidate or authorised for distribution yet.

## How it works

```mermaid
flowchart LR
 A[Synthetic assumptions] --> B[Scenario controls]
 B --> C[FastAPI]
 C --> D[Python Decimal model]
 D --> E[Verified metrics and comparisons]
 E --> F[Management review and action]
 F --> B
```

For each day, aggregate receipts minus commitments. Add the net movement to the previous daily closing balance, starting from opening cash. Move only the marked receipt by the chosen delay; add an unexpected commitment on the chosen day. Amounts after day 30 are excluded from the daily balances (deferred receipts are reported separately). Minimum = lowest balance including day 0; funding gap = max(0, −minimum). Negative days count closing balances strictly below zero. Baseline uses the same current dataset and opening cash with no delay or extra expense. Decimal is used for monetary arithmetic.

Controls: delay 0–21 whole days; extra expense 0–€200,000; expense day 1–30; opening cash 0–€100,000,000. No intraday ordering, financing, interest, default probability, credit limits or multi-currency modelling. The forecast is deterministic and educational.

## Architecture

Python, Decimal, pandas, openpyxl, FastAPI; TypeScript, CSS and native SVG. React, Vite, ECharts and Motion were not installed due to registry access restrictions. Native components keep the runtime lightweight and separate calculation logic from rendering. Playwright and FFmpeg are optional development/production tools. No Node.js is needed for the compiled frontend at runtime. All processing is local; no cloud, external AI, or telemetry is implemented. No authentication; bind to loopback only.

| Path | Purpose |
|---|---|
| `app/model.py` | Financial logic and validation |
| `app/main.py` | API and static frontend serving |
| `frontend/` | Editable TypeScript source and shared components |
| `app/static/` | Compiled browser interface and CSS |
| `data/` | Synthetic data |
| `tests/` | Automated financial and API tests |
| `scripts/` | Browser checks and media generation |
| `assets/` | Actual screenshots |
| `docs/` | Licence and dependency evidence |

## Run on Windows

Python 3.11.9 was tested on Windows. Open PowerShell in this repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8765
```

Open http://127.0.0.1:8765 in a browser; stop the server using Ctrl+C in its terminal. Use a new virtual environment per repository. Requirements pin direct dependencies, not a fully portable transitive lock. Initial package installation requires network access.

## Data dictionary

| Field | Meaning / validation |
|---|---|
| id | Unique 1–40 character identifier; letters, digits, underscore or hyphen; EXTRA reserved |
| day | Whole calendar day 1–30 |
| description | Non-empty text, up to 100 characters; no formula-like prefix or control characters |
| type | receipt or commitment |
| amount | Positive EUR amount up to 10,000,000; two decimals maximum |
| delayable | true or false; exactly one receipt marked true |

`data/transactions.csv` and `data/transactions.xlsx` contain the same nine synthetic transactions. Imports require these columns in this order, 1–500 rows, and no workbook formula cells. API size limit 2 MB; XLSX expanded size limit 15 MB. Opening balance, delay and extra expense are scenario inputs, not dataset fields. Imports retain scenario assumptions; Restore synthetic restores the default dataset and assumptions. Never import confidential or untrusted files.

## API

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/forecast` | Scenario JSON: delay, expense, expense_day, opening, optional transactions; returns baseline and active forecasts |
| POST | `/api/import` | Multipart file upload; returns validated transactions |
| GET | `/api/sample/{kind}` | csv or xlsx synthetic template |
| GET | `/docs` | FastAPI interactive API specification |

Example: `{"delay":12,"expense":"10000.00","expense_day":12,"opening":"85000.00"}`. Validation failures return HTTP 422 (oversized upload 413).

## Verification and development

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

Expected: **113 tests pass**. The owner reproduced that count on Windows. The observed third-party Starlette/AnyIO deprecation warning is not a failed test. Browser checks in the restricted development environment used the real compiled UI and ASGI model through an in-process bridge; direct local HTTP execution was subsequently confirmed on Windows. The model tests do not certify production suitability.

Use `tsc -p tsconfig.json` to rebuild after modifying TypeScript (compiler installed separately). Make focused changes, add regression tests, rebuild generated JS where needed, review the diff and commit both source and compiled changes. See [CONTRIBUTING.md](CONTRIBUTING.md).

For recording, install Playwright Chromium with `.\.venv\Scripts\python.exe -m playwright install chromium`, install FFmpeg separately, and run the local server in a separate terminal. Then run:

```powershell
$env:STUDIO_HEIGHT = "1350"
.\.venv\Scripts\python.exe scripts/record_demo_r2.py
$env:STUDIO_HEIGHT = "1920"
.\.venv\Scripts\python.exe scripts/record_demo_r2.py
.\.venv\Scripts\python.exe scripts/score_r2.py
```

Media creation uses sampled application states and genuine code excerpts. It can overwrite generated files in `assets/`; use a disposable development copy, not the frozen review archive. The soundtrack is procedurally generated without supplied third-party samples. See licensing conditions before distribution.

## AI and human review

AI-assisted development helped produce the software, documentation and procedural media generation code. Deterministic Python code performs the calculations; there is no runtime AI agent, LLM call or external AI service. The project owner reviewed the financial scenarios, Windows execution, visual interface and demonstration assets. Future AI capabilities, if any, are proposals only.

## Release history and licence

R1 established the daily model and import controls (111 tests). R1.1 corrected import-control alignment. R2 added Studio mode, full screen, improved import feedback and two changed-data tests (113 tests). The owner accepted both video formats and soundtrack; Master froze R2 on 29 November 2026.

Software version: **1.0.0** (prepared release), independent of the App Studio episode number and historical API version. See [CHANGELOG.md](CHANGELOG.md). Original source is licensed under [MIT](LICENSE), copyright (c) 2026 Alexander Naudé. Third-party dependencies retain their own licences; see [licensing and notices](docs/LICENSING.md). Illustrative media distribution is separate from the code licence.
