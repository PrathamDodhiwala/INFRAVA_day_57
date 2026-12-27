"""INFRAVA integration using the collaborator's unchanged calculation module."""
import sys, math, json
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'finance/code'))
import model as M
DATA=ROOT/'finance/data'
def read(n):return pd.read_csv(DATA/(n+'.csv'))
P=read('project_inputs'); S=read('scenario_inputs'); BASE=read('portfolio_valuation')
TABLES={k:read(k) for k in ['stress_results','repayment_comparison','optimisation_grid','optimisation_best','minimum_viable_tariff','tariff_feasibility_grid','reserve_optimisation','recourse_comparison','break_even','sensitivity_matrices','sensitivity_results','mc_correlation','mc_summary','mc_probabilities']}
def clean(v):
 if isinstance(v,pd.DataFrame):return json.loads(v.to_json(orient='records',double_precision=15))
 if isinstance(v,np.ndarray):return clean(v.tolist())
 if isinstance(v,np.generic):return clean(v.item())
 if isinstance(v,dict):return {k:clean(x) for k,x in v.items()}
 if isinstance(v,(list,tuple)):return [clean(x) for x in v]
 if isinstance(v,float) and not math.isfinite(v):return None
 return v
def pick(t,key,v):
 r=t[t[key]==v]
 if r.empty:raise ValueError('Unknown '+key)
 return r.iloc[0].to_dict()
def bounded(x,key,lo,hi,integer=False):
 if isinstance(x,bool):raise ValueError(key+' must be numeric')
 x=float(x)
 if not np.isfinite(x) or not lo<=x<=hi or (integer and x!=int(x)):raise ValueError(f'{key} must be between {lo} and {hi}'+(' (integer)' if integer else ''))
 return int(x) if integer else x
PR={'tariff':(0,1e7),'capex':(.01,1e9),'utilisation':(0,1),'senior_share':(0,1),'sub_share':(0,1),'grant_share':(0,1),'senior_rate':(0,.5),'sub_rate':(0,.5),'wacc':(.001,.5),'equity_discount':(.001,.5),'tenor':(1,25,True),'sub_tenor':(1,25,True),'dsra_months':(0,24),'target_dscr':(.1,5),'lock_dscr':(.1,5),'construction_years':(1,8,True)}
SR={k:(0,5) for k in ['capex_mult','demand_mult','tariff_mult','opex_mult','grant_mult','avail_mult']}
SR.update(delay=(0,10,True),rate_shift=(-.2,.5),fx_shift=(-.5,2),refi_fail=(0,1,True),extra_lifecycle=(0,1),sweep_share=(0,1))
def params(q):
 p=pick(P,'project_id',q.get('project_id','INF01'));s=pick(S,'scenario_id',q.get('scenario_id','S00'))
 for k,v in q.get('project_overrides',{}).items():
  if k=='method':
   if v not in M.methods:raise ValueError('Unknown repayment method')
   p[k]=v
  elif k in PR:p[k]=bounded(v,k,*PR[k])
  else:raise ValueError('Unknown project input '+k)
 for k,v in q.get('overrides',{}).items():
  if k not in SR:raise ValueError('Unknown scenario driver '+k)
  s[k]=bounded(v,k,*SR[k])
 M.validate(p,s)
 return p,s
def compute(q):
 p,s=params(q);m,h=M.model(p,s);r=M.scalar(m);b=pick(BASE,'project_id',p['project_id'])
 r['financing_shortfall']=max(0,r['sponsor_construction']-b['sponsor_construction']*(1+p['sponsor_buffer']))+r['emergency_funding']
 annual=pd.DataFrame({k:v[0] for k,v in h.items()});annual.insert(0,'scenario_id',s['scenario_id']);annual.insert(0,'project_id',p['project_id'])
 return dict(project=p,scenario=s,metrics=r,annual=annual)
def simulate(q):
 p,s=params(q);n=bounded(q.get('paths',30000),'paths',1000,30000,True);seed=bounded(q.get('seed',57057),'seed',0,2**32-1,True)
 load=np.array([.55,-.5,-.15,.5,.6]);corr=np.outer(load,load)+np.diag(1-load*load)
 z=np.random.default_rng(seed).multivariate_normal(np.zeros(5),corr,n)
 # Stochastic drivers centred on chosen scenario (base case reproduces the reference).
 shocks=dict(capex_mult=s['capex_mult']*np.exp(.15*z[:,0]-.5*.15**2),demand_mult=np.clip(s['demand_mult']*(1+.16*z[:,1]),0,1.5*max(1,s['demand_mult'])),tariff_mult=np.clip(s['tariff_mult']*(1+.09*z[:,2]),0,1.5*max(1,s['tariff_mult'])),rate_shift=s['rate_shift']+np.clip(.012*z[:,3],-.04,.06),opex_mult=s['opex_mult']*np.exp(.14*z[:,4]-.5*.14**2),delay=s['delay']+(z[:,0]>1.25).astype(int)+(z[:,0]>2.3).astype(int))
 chunks=[]
 for i in range(0,n,1000):
  ss={**s,**{k:v[i:i+1000] for k,v in shocks.items()}};mm,hh=M.model(p,ss);chunks.append(pd.DataFrame(mm))
 mc=pd.concat(chunks,ignore_index=True);b=pick(BASE,'project_id',p['project_id']);mc['financing_shortfall']=np.maximum(0,mc.sponsor_construction-b['sponsor_construction']*(1+p['sponsor_buffer']))+mc.emergency_funding
 return simulation_summary(mc,shocks['capex_mult'],n,seed,p['project_id'],s['scenario_id'])
def simulation_summary(mc,capex_mult,n,seed,pid,sid):
 summary=[];hist={}
 for k in ['project_npv','equity_irr','min_dscr','financing_shortfall']:
  a=mc[k].dropna();summary.append(dict(metric=k,valid_paths=len(a),mean=a.mean(),p05=a.quantile(.05),median=a.median(),p95=a.quantile(.95)))
  counts,edges=np.histogram(a,bins=28);hist[k]=dict(counts=counts,edges=edges)
 probs=[dict(metric=k,probability=float(v)) for k,v in [('negative_npv',(mc.project_npv<0).mean()),('covenant_breach',(mc.breach_years>0).mean()),('capex_overrun',(capex_mult>1).mean()),('financing_shortfall',(mc.financing_shortfall>1e-7).mean()),('undefined_equity_irr',mc.equity_irr.isna().mean())]]
 return dict(project_id=pid,scenario_id=sid,paths=n,seed=seed,summary=summary,probabilities=probs,hist=hist)
def initial():
 val=pd.read_csv(ROOT/'finance/validation/validation_cases.csv')
 v=val.groupby('group').agg(cases=('case_id','size'),passed=('status',lambda s:(s=='PASS').sum())).reset_index()
 # application replay results generated separately by verify.py.
 replay=pd.read_csv(ROOT/'application_validation.csv') if (ROOT/'application_validation.csv').exists() else pd.DataFrame()
 mc=read('monte_carlo_paths')
 return dict(projects=P,scenarios=S,base=BASE,**TABLES,initial=compute({}),mc=simulation_summary(mc,mc.capex_mult,len(mc),57057,'INF01','S00'),reference_validation=v,replay=replay)
def optimise(q):
 p,s=params(q); rows=[]
 for tenor in [10,12,15,18]:
  for share in [.3,.4,.5,.6,.7,.8]:
   if share+p['sub_share']+p['grant_share']>1:continue
   pp=p|dict(tenor=tenor,senior_share=share,method='Sculpt');mm,h=M.model(pp,s);r=M.scalar(mm)
   rows.append(dict(tenor=tenor,senior_share=share,feasible=bool(r['min_dscr']>=p['lock_dscr'] and r['emergency_funding']<1e-7),required_reserve=float(h['reserve_seed'].sum()),**r))
 viable=sorted([r for r in rows if r['feasible']],key=lambda r:(-r['senior_debt'],r['tenor']))
 return dict(project_id=p['project_id'],scenario_id=s['scenario_id'],rows=rows,best=viable[0] if viable else None)
