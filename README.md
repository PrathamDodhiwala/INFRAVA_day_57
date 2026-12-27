# INFRAVA — Day 57/60

[![Watch the demo](media/poster.jpg)](media/demo.mp4)

▶ **[Watch the demo video](media/demo.mp4)**
![Screenshot 1](media/screenshot-1.png)
![Screenshot 2](media/screenshot-2.png)
![Screenshot 3](media/screenshot-3.png)
![Screenshot 4](media/screenshot-4.png)
![Screenshot 5](media/screenshot-5.png)
![Screenshot 6](media/screenshot-6.png)

**Infrastructure & Project Finance Intelligence** | Synthetic research only | INR million unless stated

This archive contains a reproducible project-finance lab, not financing advice or a bankable feasibility study. Asset names, terms, prices, loans, public support and outcomes are fictional. No external institution's portfolio is represented.

## Start here
1. Open `model/INFRAVA_Financial_Model.xlsx`. The Controls worksheet uses numeric 1-based project/scenario row selectors. The Annual Engine calculates each year; other live tabs link to it. Blue numbers are input or Python snapshots; green formulas are links/calculations.
2. Read `docs/01_Methodology.md` and `docs/02_Business_Requirements.md`.
3. Use CSVs in `data/` as the source/expected-output contract. The project and scenario inputs are separate from results. All other CSVs are generated outputs.
4. Run `python code/model.py` from any directory after installing `code/requirements.txt`. Run `python code/supplemental.py` for supplementary financing screens; run `python code/workbook_specs.py` after regenerating data; the optional JS builder (run prepare_validation.py first) requires the OpenAI spreadsheet artifact runtime. The delivered XLSX works without this runtime.
5. Validation: `validation/validation_cases.csv` is the complete executed test register; `INFRAVA_Validation.xlsx` contains a representative stratified subset and Excel PASS/FAIL formulas. Numerical differences at floating-point scale are not financial discrepancies.

### Architecture
Annual engine is selected-project and selected-scenario live; portfolio, scenario, optimisation, break-even and Monte Carlo outputs are **Python snapshots**. Editing workbook inputs does not automatically rerun portfolio or stochastic outputs. Export changed inputs and rerun Python with corresponding records in the source code or call `model(p,s)` with edited dictionaries. Excel's formula engine is not a Python/Monte Carlo engine.

### Contents
- **model/** 45-sheet editable workbook (annual formulas, selected cash flow, capital, PPP, financing and valuation controls; portfolio snapshots).
- **data/** 16 projects, 32 scenarios, 15,360 annual project-scenario rows, 30,000 simulation paths on INF01, sensitivity and financing grid.
- **validation/** executed cases, Excel sample, cross-check report.
- **docs/** methodology, business requirements, data dictionary, technical handoff, research insights, LinkedIn copy.
- **code/** reproducible calculation and workbook assembly source.

All rates and percentage inputs are decimals (0.085 = 8.5%); coverage ratios are multiples, e.g. 1.30x. Time is integer year index, 0–29; monetary amounts are INR million; capacity and output are million units; tariff is INR per physical unit. Missing IRRs are intentionally blank; do not convert to zero.
