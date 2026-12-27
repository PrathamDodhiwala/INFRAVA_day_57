# INFRAVA | Python implementation handoff
Primary executable: code/model.py. The callable `model(p,s,full=True)` accepts a single project dict and scalar or vector scenario drivers. It returns metric dictionary of arrays (n paths) and annual dictionary of arrays (n×30). It does not mutate the project inputs. See methodology for the exact formulas and the executable for operation order; workbook Annual Engine is an independent cell-by-cell representation.

## Suggested endpoints/contracts
- GET /projects → project_inputs records.
- GET /scenarios → scenario_inputs records.
- POST /calculate: {project_id, scenario_id, overrides: {driver: numeric}}. Validate, merge scenario defaults, call model; serialize array index zero, null nonfinite.
- POST /compare: project_ids, scenario_ids; use stress_results cached if no overrides.
- POST /optimize: project_id; return candidate grid and selected best (do not hide infeasible).
- POST /simulate: project_id=INF01; seed=57057; paths=30000; correlation matrix equal to mc_correlation.csv. For changed inputs, rerun full path model and return provenance.
- GET /validate: full register or grouped summary. No certification or “regulatory pass” label.

## Calculation order
1. Input domain validation, determine t=0…29, stressed construction duration, cost, rate floors, committed senior/sub debt and grant.
2. For each annual period: opening debt/PPE/reserve/restricted cash/WC → construction spend/draws/grants/IDC/fees/seed and sponsor equity → operating age, ramp, tariff, availability and output → expense, maintenance/lifecycle, depreciation, WC and terminal residual → unlevered tax/CFADS and levered tax/CFADS → contractual senior interest, scheduled principal, sweep and refinancing → senior cash gap and reserve draw → reserve release/top-up → junior service/gap → lock-up, restricted retention/release and distribution → operating/financing/exposure roll-forward and reconciliation.
3. Portfolio metric arrays: discounted CFs/NPV; unique-sign-change IRR; service-only coverage; LLCR/PLCR at COD; debt-capacity PV proxy; discounted payback/BCR/LCOE; gaps, balances and max errors.
4. Base and 32 stress cases per asset; compare stressed construction funding against base budget + 10% buffer and add emergency funding.
5. Sensitivity and break-even; optimise grid; seeded stochastic paths. Keep deterministic and stochastic outputs separate.
 
## Numerical and schema conventions
`project_inputs.csv` and `scenario_inputs.csv` are canonical editable sources; all rows from scripts are generated, not live market data. Keys: project_id, scenario_id; annual cashflow compound key (project_id, scenario_id, year); MC path_id unique within INF01 run. No timezone or day count because annual. Do not round internal calculations. CSV exports use 12 significant digits; XLSX uses display rounding only. Monetary amount INR m, nominal annual rates decimal, ratios multiple, output million units. Rate shock in decimal; e.g. +100 bp = +0.01. Use abs tolerance 1e-6 INR m, 1e-8 rate for cross-runtime checks. NaN encoded blank, JSON null. 
## Implementation acceptance
Use expected outputs in portfolio_valuation.csv and stress_results.csv, annual_cashflows.csv for detailed golden vectors. Recompute all 30 rows, not only terminal totals. Cash sources−uses and balance assets−liabilities/equity close to zero. Test project selection, severe stress, zero grants, zero demand, rate shift and all repayment modes. Check no residual unpaid senior/sub principal, but emergency equity differs from ability to repay. Use a consistent IRR convention (single sign change and finite bracket) across UI/API. Explicitly annotate Excel snapshot tabs and Monte Carlo limitations.
 
## Source reproducibility
Install numpy/pandas; run model.py. It regenerates all source assumptions and outputs including validation. For custom inputs call model(p,s) from a separate runner; do not expect edited Excel control cells to update Python CSVs automatically. workbook_specs.py builds live-cell formula JSON from canonical inputs and snapshot outputs. build_workbooks.mjs uses @oai/artifact-tool; optional runtime only. Excel users can operate the provided workbook normally. 

Run `python code/supplemental.py` after model.py to regenerate tariff feasibility, reserve optimization, recourse bridge and enriched optimum grid. The selected minimum viable tariff uses the lowest feasible discrete tariff candidate, not a continuous solution; the separate economic break-even file uses bisection. For recourse comparison key = project_id/scenario_id/recourse_mode. Base cashflow engine itself retains hypothetical emergency equity for reconciliation.
