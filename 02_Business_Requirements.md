# INFRAVA | Business requirements
## Product objective
A local institutional-style workspace for understanding why infrastructure cash flows can be economically viable yet fail financing constraints. Users are research analysts, finance specialists and quantitative developers; not actual lenders. Synthetic INR million portfolios only.

## Functional modules and acceptance criteria
| Workspace | Requirements | Acceptance |
|---|---|---|
| Deal book | Fifteen-plus projects; filter sector, stage and PPP form; compare NPV, DSCR, debt | 16 unique IDs and no real deals |
| Project model | Display construction, COD, utilisation, tariff, OPEX, tax, lifecycle, WC, financial statements | 30 annual rows per project/scenario; cash and balance residual <1e-6 INR m |
| Valuation | NPV/IRR, equity returns, BCR, WACC, break-even, LCOE where applicable | Missing IRR explicitly distinguished; INR and rate units |
| Finance structure | Original commitments, grants, IDC, fees, DSRA and sources/uses | Construction source/use reconciliation; no unexplained funding |
| Debt desk | Equal, annuity, sculpt, balloon/refinance, sweep; loan/project coverage | Service and outstanding roll-forward; actual final balloon disclosed |
| Waterfall | Senior, reserve, sub, restricted cash, distributions | Each annual source/use, rescue and lockup reconciles |
| PPP comparison | User-pay, BOT, BOOT, BOO, HAM-style, availability | Display fictional public payments and demand allocation; legal disclaimer |
| Stress lab | Choose or edit scenario; compare debt capacity, project/equity NPV, funding and breaches | 32 named scenarios; base and scenario outputs never silently mixed |
| Simulation | 30k seeded correlated paths and output distributions | Show representative INF01; probability denominator and valid IRR count |
| Optimisation | Discrete financing grid and feasibility | Display infeasible points, max debt policy, sponsor capital and cost tradeoff |
| Validation | Show executed check results, tolerances, actual values | No invented pass counts; read saved register |
| Export | CSV of current outputs and scenario metadata | IDs, units, assumptions, schema version retained |

## UX and engineering
Use a coherent institutional design distinct from earlier platforms (suggest deep petrol, warm ivory, copper accents). Make risk, funding shortfall and covenant flags prominent; charts with zero line, labeled units, chronological ordering and direct comparison. Do not mark an asset "approved". Accessible color plus text status; no reliance on color alone. Missing values are em dash, never 0. Use explicit "synthetic" label and source/snapshot indicator. Cache deterministic requests using scenario hash, avoid recalculating 30k paths with every UI event. Validate inputs server-side. Export exact scenario identity, input snapshot and seed. 
## Non-functional
Deterministic results reproduce within 1e-6 INR m or 1e-8 rate; thread-safe random generator; no network/external pricing needed. Separate source, deterministic calculations, stochastic outputs and renderer. Maintain stable IDs, date conventions and percent decimals. Reject invalid leverage/share, negative inputs, invalid timing, and invalid covariance. Show an informative error rather than silent clipping except documented stochastic clipping.
