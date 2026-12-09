# HW8: Wildcat Capital Insights — Your Power BI Report as a Multi-Page Streamlit App, Deployed
## MIS3060 Business Intelligence with AI | Villanova University
### Covers Weeks 13–14: data apps with Python, Streamlit and Plotly; testing; deployment · Extends Assignment 7 (Power BI) and ICE 13

> **Due:** 12/9/2026 | **Individual** 

> **Submission:** push to your `mis3060-bi-ai` repo, folder `hw08/`, and paste **two URLs** into Brightspace: the `hw08/` folder URL and your **public Streamlit Community Cloud app URL**
> **Tools:** VS Code + Python (run and test) · Claude Desktop (draft code and text) · Claude Code (review) · GitHub · Streamlit Community Cloud (free) ·

---

## The business question

In Assignment 7 you built a Power BI report that answered *"Where did 2024 growth come from?"*. Assignment 8 **extends that report from Power BI to Streamlit**: the same questions and the same verified numbers, now as a web app that advisors open in a browser, filter themselves, and drill into. The managing director's request:

> **"Give us one app where we can see how the firm, each advisor and each client is doing — and trust the numbers."**

You will rebuild your Assignment 7 report as a **multi-page Streamlit app** on the Wildcat Capital Clean data, extend it with advisor and client drill-downs, put the KPI logic in a tested Python module, deploy it publicly, and document how you used Claude. Work the way you did in ICE 13: **describe → run → check → understand → save**, using the five-part prompt recipe (who I am · goal · data · business rules · how to work with me).

## Starting point
- **Your Assignment 7 Power BI report** (.pbix) and a screenshot of each report page: this is your **design spec**
- **Your ICE 13 project:** `wildcat_data.py` (built and tested in Task 2), `check_data.py`, and `app.py`, including the Power BI page you rebuilt in Task 7
- **Your Assignment 6 KPI definitions and verified values:** the "truth" both your Power BI report and your app must match
- The six Wildcat Capital Clean CSVs the app uses (`dim_advisor`, `dim_client`, `dim_benchmark`, `fact_portfolio_snapshot`, `fact_fees`, `fact_transactions`): copy them into `hw08/data/wildcat/` and commit them (all are under GitHub's 100 MB limit). ICE 13 used five; `dim_benchmark` is new here, for the Client Explorer.

## From ICE 13 to Assignment 8

| In ICE 13 you built… | In Assignment 8 it becomes… | What you add |
|---|---|---|
| `wildcat_data.py`: `load_tables()`, `build_monthly()` | `wildcat/data.py` | Read `dim_benchmark` too; add the alpha parts to `build_monthly()`; add `client_snapshots()` (Part B) |
| `wildcat_data.py`: KPI functions, `money()` | `wildcat/metrics.py` (no Streamlit code) | `ending_clients`, `fee_yield_bps`, `growth_split`, `weighted_alpha`, `alpha_signal` |
| `check_data.py` printing the 2024 KPIs | `tests/test_metrics.py` (pytest) | Real asserted values, a trap test, a first-year test (Part D) |
| `app.py`: one page, sidebar filters | `streamlit_app.py` + `app_pages/` | `st.navigation`; filters stored with `key=` so they persist across pages |
| Task 7: one Power BI page rebuilt from a screenshot | `design/` + the Growth Overview page | Every Assignment 7 page mapped to Streamlit (Part A) |
| Task 8: Claude Code review | Part F.2 | Review of the whole `hw08/` folder |

Keep the ICE 13 business rules unchanged: **AUM is a balance** (last month in the selection, never summed across months), **flows and fees are summed**, **rates are recomputed from sums**, and net flows count **Deposits − Withdrawals only**.

## Required structure
```
hw08/
├── streamlit_app.py        # entry point: page config, load data once, shared sidebar, st.navigation
├── app_pages/              # one file per page
├── wildcat/
│   ├── data.py             # load + aggregate (cached)
│   └── metrics.py          # KPI functions: no Streamlit code in this file
├── tests/test_metrics.py
├── conftest.py             # empty file: lets pytest find the wildcat/ folder
├── data/wildcat/*.csv
├── design/                 # Assignment 7 page screenshots + your Power BI → Streamlit map
├── screenshots/            # one screenshot per app page (Part D)
├── .streamlit/config.toml  # theme (for local runs; also copy it to the repo root, see Part E)
├── requirements.txt        # streamlit>=1.50, pandas>=2.0, plotly>=5.20 (+ anything else you import)
├── .gitignore              # .venv/ and __pycache__/ (as in ICE 13)
├── README.md
├── spec.md
└── claude/ai_use_log.md
```

---

## Part A — App spec from your Power BI report (10 points)
Before writing code, write `spec.md`:
1. **Users and questions:** who opens each page and the one question each page answers
2. **Design from Power BI:** put a screenshot of each Assignment 7 report page in `design/` (as in ICE 13 Task 7). For each page, list its visuals and the Streamlit element you will use (card → `st.metric`, slicer → sidebar widget, chart → Plotly, table → `st.dataframe`, report page → app page), and mark what you **add** beyond Power BI (drill-downs, download, tests) or **change** (and why)
3. **Data plan:** which table(s) each page uses and at what grain; which measures are **balances** (last month, never summed across months) and which are **flows** (summed)
4. **Shared state:** which filters live in the sidebar for all pages (stored with `key=` in `st.session_state`) and which are page-specific

## Part B — Data layer and metrics module (20 points)
Start from your ICE 13 `wildcat_data.py`; split it into two files and extend it.
1. `wildcat/data.py`:
   - `load_tables()`: as in ICE 13, plus `dim_benchmark`; paths relative to the code file. **Watch the path:** `data.py` now sits in `wildcat/`, one folder below `hw08/`, so the ICE 13 path (`data/wildcat` next to the code file) would point to `hw08/wildcat/data/wildcat` and fail with `FileNotFoundError`. Build it from the folder above: `Path(__file__).resolve().parent.parent / "data" / "wildcat"`
   - `build_monthly()`: the ICE 13 monthly table (month × client tier × advisor, **4,500 rows**) plus two columns for alpha: `alpha_num` = sum of `aum × active_alpha_ytd` and `alpha_den` = sum of `aum`, both counting **only rows with `is_return_suspect = 0`**
   - `client_snapshots()`: client-month rows with client name, tier, risk profile, advisor, region and benchmark name, for the Client Explorer
   - Called through a cached wrapper (`@st.cache_data`) in `streamlit_app.py`, so pages never re-read the raw facts
2. `wildcat/metrics.py`: plain functions that take a filtered DataFrame and return a number, mirroring your Assignment 6 measures (the same measures behind your Assignment 7 report):
   - From ICE 13: `ending_aum`, `total_fees`, `net_flows`, `effective_fee_rate_bps`, `money`. **Extend `money()`:** the ICE 13 version handles only positive numbers, but Market Change can be negative (2022) and has no value in 2020. Negative values must show with the sign first, e.g. `-$1.2M` (not `$-1.2M`), and missing values (NaN) as `n/a` (not `$nanK`)
   - New: `ending_clients`, `fee_yield_bps` (fees × 12 × 10,000 ÷ sum of monthly AUM)
   - `growth_split(df, year)` → Ending AUM, Ending AUM LY, AUM YoY %, Net Flows, **Market Change** = (Ending AUM − Ending AUM LY) − Net Flows, Organic Growth Rate = Net Flows ÷ Ending AUM LY
   - `weighted_alpha` (AUM-weighted at the last month, = `alpha_num` ÷ `alpha_den`, so suspect returns are **excluded**) and `alpha_signal` (state your thresholds)
3. Rates are recomputed from sums, never averaged; the first year (2020) returns *no prior year* (NaN), not zero
4. Every function has a one-line docstring stating its definition

## Part C — Pages (30 points)
At least **three** pages via `st.navigation` / `st.Page`, plus an **About** page. The Growth Overview rebuilds your Assignment 7 report in Streamlit; the explorers extend it.

| Page | Required content |
|---|---|
| **Growth Overview** | Your Assignment 7 growth analysis: KPI cards (Ending AUM with YoY delta, Net Flows, Market Change, Organic Growth); a flows-vs-market chart (e.g., `go.Waterfall`); the same split by client tier **and** region; an AUM trend |
| **Advisor Explorer** | A scorecard table for all advisors (Ending AUM, clients, fee rate, **gap vs. firm** and a flag) with `st.column_config` formatting; a `selectbox` drill into one advisor showing KPIs, trend and top 10 clients |
| **Client Explorer** | Filters (e.g., risk profile, AUM range, exclude suspect returns); a client list with a CSV `st.download_button`; a detail view for one client (return vs. benchmark) |
| **About** | KPI definitions, data limitations (synthetic data, Market Change caveat, suspect returns), and your audited AI-assisted summary (Part F) |

Across all pages:
- **Shared sidebar filters** (at minimum Year, Client tier, Region) apply to every page, and every page shows a caption stating the active filters
- **Empty states:** a filter combination with no data shows `st.warning(...)` and `st.stop()`, never a traceback or an empty chart
- **Week 11 principles:** insight titles, sorted bars from zero, one accent color, readable number formats ($ B/M, bps, %)
- `width="stretch"` (not the deprecated `use_container_width`); a theme in `.streamlit/config.toml`; tables formatted with `st.column_config`, not pandas Styler

## Part D — Tests and reconciliation (15 points)
1. `tests/test_metrics.py` with **at least five** `pytest` tests that call your **metrics module** (not the app) and assert values against your Assignment 6 verified numbers, including:
   - 2024 Ending AUM, Total Fees, Net Flows, Effective Fee Rate (bps) at the firm level (the ICE 13 Checkpoint 2b values)
   - the 2024 growth split (Market Change, Organic Growth)
   - one segment (a client tier or a region)
   - **a trap test:** Ending AUM is *not* the sum of monthly AUM
   - the first year has no prior year
2. Run the tests from the `hw08/` folder with `pytest -q` (install it once with `pip install pytest`). The empty `conftest.py` in `hw08/` is what lets the tests import `wildcat`; without it you get `ModuleNotFoundError: No module named 'wildcat'` (`python -m pytest -q` also works). Paste the output in `README.md` (all tests pass)
3. **App check:** a screenshot of each page with the 2024 default filters in `screenshots/`, and a short table in `README.md` matching three on-screen numbers to your Assignment 6 values **and** to your Assignment 7 Power BI report (same filters). Add one side-by-side image of a Power BI page and its Streamlit page in `design/`

## Part E — Deployment and README (15 points)
1. Deploy to **Streamlit Community Cloud** (share.streamlit.io; main file `hw08/streamlit_app.py`). The app must be **public** and load without errors in a private/incognito window at grading time. *(Apps sleep after a period of inactivity; that is fine — it must wake when opened.)*
   - **Private repository?** An app deployed from a private repo starts **private**. Open the app, click **Share → Make this app public**, then test it in an incognito window. (Community Cloud allows only one private app per account.)
   - **Theme:** Community Cloud reads `.streamlit/config.toml` only from the **root of the repository**, not from `hw08/`. Copy your `hw08/.streamlit/config.toml` to `mis3060-bi-ai/.streamlit/config.toml` so the deployed app uses your theme.
2. `requirements.txt` lists every package **the app** imports, with minimum versions (pytest is only for local testing and does not need to be listed); all file paths are relative to the code file; `.gitignore` keeps `.venv/` out of the repo
3. `README.md`: the app URL at the top; what each page answers and which Assignment 7 page it replaces or extends; how to run locally and test; the Claude Code review findings and what you fixed; known limitations

## Part F — AI use (10 points)
1. `claude/ai_use_log.md`: for **at least four** prompts (to Claude Desktop or Claude Code), record the prompt, what you used, what you changed, and **one error Claude made** that your tests or checks caught. A screenshot-to-page prompt (as in ICE 13 Task 7) may be one of them
2. **Claude Code review:** run a review of the whole `hw08/` folder (correctness of balances vs. flows, caching, empty states, deployment readiness); log at least three findings with **fix / won't fix + reason**
3. **Audited summary (About page):** give Claude your **verified** 2024 numbers and ask for a 120–150-word summary for the managing director. Edit it, then show it in the app under a label saying it was AI-assisted and audited, with a short audit table: each number → metric function → test or reconciliation row. No live API calls: the text is static in your code or a Markdown file

---

## Submission checklist (`hw08/`)
- [ ] App URL in Brightspace **and** at the top of `README.md` (public, loads in incognito)
- [ ] `spec.md` · `design/` (Assignment 7 page screenshots, Power BI → Streamlit map, one side-by-side image)
- [ ] `streamlit_app.py` · `app_pages/` · `wildcat/data.py` · `wildcat/metrics.py` · `.streamlit/config.toml` (also at the repo root) · `requirements.txt` · `.gitignore` · `data/wildcat/*.csv`
- [ ] `tests/test_metrics.py` (≥ 5 tests, all pass) · `conftest.py` · `screenshots/` (each page)
- [ ] `README.md` · `claude/ai_use_log.md`

## Grading rubric *(indicative — set final weights in Brightspace)*
| Component | Pts | Full credit |
|---|---:|---|
| A App spec | 10 | Users and questions per page; Assignment 7 pages mapped to Streamlit with additions/changes stated; balances vs. flows identified; shared vs. page filters planned |
| B Data layer & metrics | 20 | Cached load; aggregated table extended from ICE 13; correct KPI functions (balances last month, rates from sums, suspect returns excluded, 2020 = no prior year); no Streamlit in `metrics.py` |
| C Pages | 30 | ≥ 3 pages + About with required content; Growth Overview covers the Assignment 7 analysis; shared filters work on every page; drill-downs; empty states; Week 11 principles; formatted tables; download |
| D Tests & reconciliation | 15 | ≥ 5 meaningful passing tests incl. trap and first-year tests; on-screen values match Assignment 6 and the Power BI report |
| E Deployment & README | 15 | Public app loads cleanly; complete requirements; relative paths; clear README with Claude Code findings |
| F AI use | 10 | Specific log with an AI error caught; review findings with decisions; audited, labeled summary |
| **Total** | **100** | |

**Late or broken deployment:** if the app URL does not load at grading time, Part E earns at most 5 points and Part C is graded from your screenshots and a local run.
