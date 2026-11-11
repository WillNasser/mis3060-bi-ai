# HW6: DAX Measure Library (AUM & Performance)

MIS3060 Business Intelligence with AI. This folder holds a library of 16 DAX measures on the Wildcat Capital star-schema model, a pandas reconciliation of every measure, answers to four design questions, and one measure drafted with Claude and verified.

## Structure

```
hw06/
  README.md                         this file
  HW06_DAX_Measure_Library.md       the assignment
  powerbi/
    hw06.pbix                       posted model + _Measures table + "Measures" report page
    measures.md                     Part A documentation (DAX, additivity pattern, meaning) and Part C answers
    export_values_query.dax         DAX query that exports the 83 Power BI values for reconciliation
  scripts/
    01_reconcile_measures.py        Part B: independent pandas reconciliation
    02_part_c_evidence.py           Part C: pandas evidence behind the design-question answers
  reports/
    powerbi_values.csv              Power BI values (measure, slice, value), exported from DAX query view
    measure_reconciliation.csv      reconciliation output (83 rows)
  claude/
    model_metadata.md               Part D: INFO.VIEW exports (tables, columns, relationships)
    dax_session.md                  Part D: my prompt and Claude's full reply
    verification.md                 Part D: how I tested Claude's measure
```

The scripts read the Wildcat Capital Clean CSVs from `hw05/data` (the same CSVs the Assignment 5 model was built from). Pass `--data-dir` to use another folder.

## How to run

From the `hw06` folder, with the repo's virtual environment active (needs `pandas` and `numpy`):

1. `python scripts/01_reconcile_measures.py --write-dax` writes `powerbi/export_values_query.dax`.
2. In Power BI Desktop, open DAX query view, paste that query, run it, and save the result as `reports/powerbi_values.csv` (columns `measure, slice, value`).
3. `python scripts/01_reconcile_measures.py` writes `reports/measure_reconciliation.csv` and exits with an error code if any row fails.
4. `python scripts/02_part_c_evidence.py` prints the numbers quoted in the Part C answers.

## Results

- **Part A:** 16 measures in `_Measures` (14 required measures including the naive SUM, plus the base `Total Fees` and `Net Flows`). The **Measures** page has four cards, a table by year, and a table by client tier with a visual-level filter on 2024. `AUM (naive SUM)` is kept only to show the trap and is not on the report.
- **Part B:** 83 slices reconciled (grand total, each year, each 2024 tier, and December 2024). **All 83 rows matched on the first run**, so no mismatch needed fixing. Tolerances: 0.01 for currency and client counts, 0.0001 for ratios and bps. Fee Yield is in basis points, so a 0.0001 tolerance there is stricter than 0.0001 on a plain ratio.
- **Part C:** answers are in `powerbi/measures.md`, each backed by output from `02_part_c_evidence.py`.
- **Part D:** I used `AUM-Weighted Alpha`. Claude's measure ran unchanged, and its nine test slices matched pandas and my own measure.

## Process: how Claude was used

Claude drafted the reconciliation script and the DAX; I ran everything myself in VS Code and Power BI. Claude Code reviewed `01_reconcile_measures.py` before the commit. What it flagged and what I did:

| # | Finding | What I did |
|---|---|---|
| 1 | A UTF-8 BOM in a re-saved CSV would crash the read | Fixed: read with `utf-8-sig` |
| 2 | `to_num` could crash on an unparseable value | Fixed: returns blank so only that row fails |
| 3 | Empty slices would give 0 in pandas but blank in DAX | Not changed; no current slice is empty |
| 4 | `nlargest(10)` drops ties that DAX `TOPN` keeps | Fixed: `keep="all"` |
| 5 | Duplicate or unrecognized rows in the export were silent | Fixed: the script now warns |
| 6 | The bps tolerance is stricter than a ratio tolerance | Kept, and documented above |
| 7 | Full-precision floats make the output file change in the last digits | Not changed |
| 8 | The data folder used was not printed | Fixed: the script prints it |
| 9 | `YEARS` and `TIERS` are hardcoded | Not changed; they match the data |
| 10 | The text and numeric branches share variable names | Not changed |

After the fixes the script still reported 83 of 83 rows matching, and the output was identical to the earlier run.

Claude Code also noted that `Top 10 Client Share` ranks each client by its own last balance but divides by the firm's last-snapshot AUM, so a top client who left earlier would still count. I checked this in pandas: all 10 of the largest clients have a December 2024 snapshot, so it does not affect any result. I left the measure as the assignment's hint describes it.

## Notes

- The `.pbix` is about 22 MB, under GitHub's 100 MB limit, so it is committed here.
- The repo's `.gitignore` ignores `*.csv` except files directly in `hw*/`. I added `!hw*/reports/*.csv` so the two required CSVs in `reports/` can be committed.
- `powerbi_dax_guide.md`, which the assignment mentions, was not among the files posted on Brightspace, so measure patterns came from the assignment text and Claude.
