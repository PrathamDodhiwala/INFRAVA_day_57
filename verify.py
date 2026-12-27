"""Recompute every supplied annual and stress output from canonical CSVs, and compare at source precision."""
import engine as e
import numpy as np,pandas as pd
gold=e.read('annual_cashflows');stress=e.TABLES['stress_results']; results=[]
def compare(a,b,group,case):
 a=np.asarray(a,float);b=np.asarray(b,float)
 # 12-significant-digit CSV serialization plus cross-runtime numeric tolerance.
 tol=1e-6+np.abs(b)*5.1e-12
 match=(np.isnan(a)&np.isnan(b))|(np.isfinite(a)&np.isfinite(b)&(np.abs(a-b)<=tol))
 delta=np.abs(a-b);results.append(dict(group=group,case=case,values=int(a.size),passed=int(match.sum()),failed=int(a.size-match.sum()),max_abs_error=float(np.nanmax(delta)) if np.isfinite(delta).any() else 0))
for p in e.P.to_dict('records'):
 for s in e.S.to_dict('records'):
  pid,sid=p['project_id'],s['scenario_id'];m,h=e.M.model(p,s);r=e.M.scalar(m);b=e.pick(e.BASE,'project_id',pid);r['financing_shortfall']=max(0,r['sponsor_construction']-b['sponsor_construction']*(1+p['sponsor_buffer']))+r['emergency_funding']
  g=gold[(gold.project_id==pid)&(gold.scenario_id==sid)].sort_values('year');g2=stress[(stress.project_id==pid)&(stress.scenario_id==sid)].iloc[0]
  case=pid+'/'+sid;compare(np.stack([h[k][0] for k in h]),g[list(h)].to_numpy().T,'Annual fields',case)
  compare([r[k] for k in r],[g2[k] for k in r],'Stress metrics',case)
  compare(h['cash_residual'][0],np.zeros(30),'Cash reconciliation',case);compare(h['balance_residual'][0],np.zeros(30),'Balance reconciliation',case)
df=pd.DataFrame(results);df.to_csv(e.ROOT/'application_validation.csv',index=False);print(df.groupby('group')[['values','passed','failed']].sum());assert df.failed.sum()==0
