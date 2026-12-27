"""Additional financing screens, outputs and schema. Run after model.py."""
from model import P,D,projects,model,scalar,default,write
import pandas as pd
import numpy as np
grid=pd.read_csv(D/'optimisation_grid.csv')
by=projects.set_index('project_id')
grid['required_reserve']=grid.apply(lambda a: a.senior_debt*by.loc[a.project_id,'senior_rate']/(1-(1+by.loc[a.project_id,'senior_rate'])**(-min(a.tenor,30-by.loc[a.project_id,'construction_years'])))*by.loc[a.project_id,'dsra_months']/12,axis=1)
grid['sponsor_funding_share']=grid.sponsor_construction/(grid.sponsor_construction+grid.senior_debt+grid.sub_debt+grid.grant)
write(grid,'optimisation_grid')
best=[]
for pid,g in grid.groupby('project_id'):
 f=g[g.feasible==1].sort_values(['senior_debt','tenor'],ascending=[False,True])
 if len(f):best.append(dict(**f.iloc[0].to_dict(),selection='Max senior debt; shortest tenor tie'))
 else:best.append(dict(project_id=pid,feasible=0,selection='No feasible point'))
write(pd.DataFrame(best),'optimisation_best')
results=[]
for p in projects.to_dict('records'):
 for v in np.linspace(.5,2.5,41):
  m=scalar(model(p,{'tariff_mult':float(v)})[0]);ok=m['project_npv']>=0 and m['min_dscr']>=p['lock_dscr'] and m['emergency_funding']<1e-7
  results.append(dict(project_id=p['project_id'],tariff_multiplier=v,tariff=p['tariff']*v,feasible=int(ok),**{k:m[k] for k in ['project_npv','min_dscr','sponsor_construction','emergency_funding','equity_irr']}))
tar=pd.DataFrame(results);write(tar,'tariff_feasibility_grid')
best=[]
for pid,g in tar.groupby('project_id'):
 f=g[g.feasible==1].sort_values('tariff_multiplier')
 best.append(dict(**f.iloc[0].to_dict()) if len(f) else dict(project_id=pid,feasible=0))
write(pd.DataFrame(best),'minimum_viable_tariff')
# Liquidity-reserve sensitivity for the base financed asset; simple discrete minimum.
rr=[]
for p in projects.to_dict('records'):
 for months in [0,3,6,9,12]:
  m,h=model(p|{'dsra_months':months},default);x=scalar(m);rr.append(dict(project_id=p['project_id'],dsra_months=months,required_reserve=float(h['reserve_seed'].sum()),emergency_funding=x['emergency_funding'],min_dscr=x['min_dscr'],lockup_years=x['lockup_years'],sponsor_construction=x['sponsor_construction'],feasible=int(x['emergency_funding']<1e-7 and x['min_dscr']>=p['lock_dscr'])))
rr=pd.DataFrame(rr);write(rr,'reserve_optimisation')
st=pd.read_csv(D/'stress_results.csv');base=pd.read_csv(D/'portfolio_valuation.csv').set_index('project_id')
rc=[]
for a in st.to_dict('records'):
 for mode,cap in [('Non-recourse',0),('Limited recourse',.10*base.loc[a['project_id'],'sponsor_construction'])]:
  support=min(cap,a['financing_shortfall']);rc.append(dict(project_id=a['project_id'],scenario_id=a['scenario_id'],recourse_mode=mode,gap_before_support=a['financing_shortfall'],hypothetical_support_cap=cap,assumed_support=support,residual_unfunded_gap=a['financing_shortfall']-support))
write(pd.DataFrame(rc),'recourse_comparison')
