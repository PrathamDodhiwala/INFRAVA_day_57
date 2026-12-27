"""Synthetic annual project finance engine. INR million; rates decimals."""
import numpy as np
import pandas as pd
from pathlib import Path
from itertools import product
P=Path(__file__).resolve().parents[1]
D=P/'data'; V=P/'validation'; D.mkdir(exist_ok=True); V.mkdir(exist_ok=True)
rng=np.random.default_rng(5701)
sectors=['Solar','Wind','Highway','Airport','Port','Data centre','Water','Metro/rail']
units=['MWh','MWh','vehicle trips','passengers','tonnes','rack-year','m3','passenger trips']
caps=[.65,.65,35,12,9,.045,150,105]
tariffs=[3500,4200,85,220,300,85000,22,32]
ppps=['BOOT','BOO','BOT','User-pay','BOT','BOO','Availability','Hybrid annuity']
methods=['Sculpt','Annuity','Equal','Balloon','Sweep']
rows=[]
for i in range(16):
 k=i%8; capex=round(caps[k]*tariffs[k]*(5.0+0.2*k)*(1+.12*(i//8))*([.82,.70,.88,.72,.72,.65,.72,.90] if i<8 else [.72,.74,.68,.83,.67,.72,.68,.80])[k],2)
 rows.append(dict(project_id=f'INF{i+1:02}',project_name=f'{sectors[k]} Research Asset {i//8+1:02}',sector=sectors[k],asset_type='Greenfield' if i<8 else 'Brownfield',unit=units[k],capacity=caps[k]*(1+.10*(i//8)),tariff=tariffs[k],capex=capex,construction_years=2+(k%3) if i<8 else 1,utilisation=.78+.02*(k%4),tariff_growth=.035,inflation=.045,fixed_opex=.022+.002*(k%3),var_opex=.16+.025*(k%4),maintenance=.008,lifecycle=.035,wc=.035,tax=.25,terminal=.05,senior_share=.50+.025*(k%3),sub_share=.05,grant_share=.10 if k in (2,6,7) else 0,senior_rate=.085+.003*(k%3),sub_rate=.12,tenor=15+(k%3),sub_tenor=18,fee=.012,dsra_months=6,target_dscr=1.30,lock_dscr=1.15,method=methods[i%5],ppp=ppps[k],availability=.65 if k==6 else .45 if k==7 else 0,revenue_share=.04 if k in (2,3,4) else 0,import_share=.25 if k in (0,1,5) else .10,wacc=.105,equity_discount=.14,recourse='Limited recourse' if i%2 else 'Non-recourse',sponsor_buffer=.10))
projects=pd.DataFrame(rows)
keys=['capex_mult','delay','demand_mult','tariff_mult','opex_mult','rate_shift','fx_shift','refi_fail','avail_mult','extra_lifecycle','grant_mult','sweep_share']
default=dict(zip(keys,[1,0,1,1,1,0,0,0,1,0,1,.5]))
sc=[('Base',{}) ,('Delay 1y',{'delay':1}),('Delay 2y',{'delay':2}),('Overrun 10%',{'capex_mult':1.1}),('Overrun 25%',{'capex_mult':1.25}),('Rates +100bp',{'rate_shift':.01}),('Rates +250bp',{'rate_shift':.025}),('Rates -100bp',{'rate_shift':-.01}),('Demand -10%',{'demand_mult':.9}),('Demand -25%',{'demand_mult':.75}),('Demand +10%',{'demand_mult':1.1}),('Tariff -10%',{'tariff_mult':.9}),('Tariff -20%',{'tariff_mult':.8}),('Tariff +10%',{'tariff_mult':1.1}),('Opex +15%',{'opex_mult':1.15}),('Opex +35%',{'opex_mult':1.35}),('Refinance failure',{'refi_fail':1}),('FX depreciation 15%',{'fx_shift':.15}),('FX depreciation 30%',{'fx_shift':.30}),('Equipment failure',{'extra_lifecycle':.08}),('Availability penalty',{'avail_mult':.75}),('Government grant cut',{'grant_mult':.5}),('Government grant lost',{'grant_mult':0}),('Sweep disabled',{'sweep_share':0}),('Full sweep',{'sweep_share':1}),('Delay and overrun',{'delay':1,'capex_mult':1.2}),('Demand and tariff',{'demand_mult':.8,'tariff_mult':.9}),('Inflation and rates',{'opex_mult':1.25,'rate_shift':.02}),('FX and equipment',{'fx_shift':.2,'extra_lifecycle':.05}),('Refinance and rates',{'refi_fail':1,'rate_shift':.025}),('Severe combined',{'delay':2,'capex_mult':1.3,'demand_mult':.7,'tariff_mult':.85,'opex_mult':1.35,'rate_shift':.03,'fx_shift':.2,'refi_fail':1,'avail_mult':.8,'grant_mult':.5}),('Moderate combined',{'delay':1,'capex_mult':1.15,'demand_mult':.9,'opex_mult':1.1,'rate_shift':.01})]
scenarios=pd.DataFrame([dict(scenario_id=f'S{i:02}',scenario=name,**(default|s)) for i,(name,s) in enumerate(sc)])
def validate(p,s):
 if not 1<=p['construction_years']<=8 or not 1<=p['tenor']<=25 or not 1<=p['sub_tenor']<=25: raise ValueError('invalid timing')
 if p['capex']<=0 or p['capacity']<=0 or p['tariff']<0 or not 0<=p['utilisation']<=1: raise ValueError('invalid asset')
 if min(p['senior_share'],p['sub_share'],p['grant_share'])<0 or p['senior_share']+p['sub_share']+p['grant_share']>1: raise ValueError('invalid leverage')
 if p['target_dscr']<=0 or p['wacc']<=-1 or p['equity_discount']<=-1: raise ValueError('invalid discount/target')
 for k in ['capex_mult','demand_mult','tariff_mult','opex_mult','grant_mult','avail_mult']:
  if np.any(np.asarray(s[k])<0): raise ValueError('negative multiplier')
 if np.any(np.asarray(s['delay'])<0) or np.any(np.asarray(s['delay'])%1!=0) or np.any(np.asarray(s['delay'])+p['construction_years']>=29): raise ValueError('invalid delay')
 if np.any(np.asarray(s['sweep_share'])<0) or np.any(np.asarray(s['sweep_share'])>1): raise ValueError('invalid sweep')
def irr(cf):
 # convention: unique sign change only; bracket [-0.95, 5]
 sg=np.sign(cf); last=np.zeros(cf.shape[0]); changes=np.zeros(cf.shape[0])
 for j in range(cf.shape[1]):
  a=sg[:,j]; changes+=(a!=0)&(last!=0)&(a!=last);last=np.where(a!=0,a,last)
 lo=np.full(cf.shape[0],-.95);hi=np.full(cf.shape[0],5.)
 t=np.arange(cf.shape[1]); pv=lambda r:np.sum(cf/(1+r[:,None])**t,axis=1)
 a=pv(lo);b=pv(hi); ok=(changes==1)&(a*b<=0)
 for _ in range(45):
  mid=(lo+hi)/2;m=pv(mid);side=np.sign(m)==np.sign(a);lo=np.where(side,mid,lo);hi=np.where(side,hi,mid)
 return np.where(ok,(lo+hi)/2,np.nan)
def model(p,s,full=True):
 s=default|dict(s);validate(p,s)
 n=max([np.size(s[k]) for k in keys]); z=lambda v:np.broadcast_to(np.asarray(v,float),(n,)).copy()
 a={k:z(s[k]) for k in keys}; c=p['construction_years']+a['delay']; cap=p['capex']*a['capex_mult']*(1+p['import_share']*a['fx_shift'])
 r=np.maximum(0,p['senior_rate']+a['rate_shift']); sr=np.maximum(0,p['sub_rate']+a['rate_shift'])
 sd=z(p['capex']*p['senior_share']); sub=z(p['capex']*p['sub_share']); grant=p['capex']*p['grant_share']*a['grant_mult']
 senior=z(0);jun=z(0);reserve=z(0);restricted=z(0);wc0=z(0);ppe=z(0);depr_life=z(0);idc_total=z(0);equity_book=z(0)
 term=np.minimum(p['tenor'],30-c); jterm=np.minimum(p['sub_tenor'],30-c); refi_age=np.minimum(8,term)
 # annual nominal payment and reserve target
 ann=np.divide(sd*r,1-(1+r)**(-term),out=sd/term,where=r>1e-10)
 reserve_target=ann*p['dsra_months']/12
 hist=[]
 for t in range(30):
  construction=t<c; op=~construction;age=t-c+1;last=t==29
  spend=np.where(construction,cap/c,0);draw=np.where(construction,sd/c,0);jdraw=np.where(construction,sub/c,0);g=np.where(construction,grant/c,0)
  idc=np.where(construction,(senior+draw/2)*r+(jun+jdraw/2)*sr,0);idc_total+=idc
  fee=(draw+jdraw)*p['fee']; reserve_seed=np.where(t==c-1,reserve_target,0)
  construction_equity=spend+idc+fee+reserve_seed-draw-jdraw-g
  util=np.where(op,np.minimum(1,p['utilisation']*a['demand_mult']*np.where(age==1,.75,np.where(age==2,.9,1))),0)
  tariff=p['tariff']*a['tariff_mult']*(1+p['tariff_growth'])**np.maximum(age-1,0)
  output=p['capacity']*util; user=output*tariff*(1-p['availability']); availability=np.where(op,p['capacity']*p['utilisation']*tariff*p['availability']*a['avail_mult'],0)
  gross=user+availability; rev=gross*(1-p['revenue_share'])
  infl=(1+p['inflation'])**np.maximum(age-1,0)
  opex=np.where(op,(p['capex']*p['fixed_opex']+output*p['tariff']*p['var_opex'])*infl*a['opex_mult'],0); maint=np.where(op,p['capex']*p['maintenance']*infl,0)
  life=np.where(op&((age%8==0)&(age>0)),p['capex']*p['lifecycle']*infl,0)+np.where(op&(age==5),p['capex']*a['extra_lifecycle'],0)
  depr_life+=np.where(op,life/(30-t),0); depr=np.where(op,cap/(30-c)+depr_life,0); bdep=depr+np.where(op,idc_total/(30-c),0)
  nwc=np.where(op&(not last),rev*p['wc'],0);dwc=nwc-wc0;wc0=nwc
  residual=np.where(last,cap*p['terminal'],0);ebitda=rev-opex-maint
  taxu=np.maximum(0,ebitda-depr+residual)*p['tax']; cfads_u=ebitda-taxu-dwc-life
  interest=np.where(op,senior*r,0);jint=np.where(op,jun*sr,0)
  tax=np.maximum(0,ebitda-bdep-interest-jint+residual)*p['tax']; cfads=ebitda-tax-dwc-life
  # construction loan rolls into senior at COD; balloon refinance replaces original at age 8; same nominal rate
  active=op&(age<=term)&(senior>1e-9)
  if p['method']=='Annuity': scheduled=np.maximum(0,ann-interest)
  elif p['method']=='Sculpt': scheduled=np.maximum(0,cfads/p['target_dscr']-interest)
  elif p['method']=='Balloon': scheduled=sd*.70/term
  else: scheduled=sd/term
  refi=np.where(active&(p['method']=='Balloon')&(age==refi_age)&(a['refi_fail']==0)&(age<term),senior,0)
  refi_fee=refi*p['fee']
  fail=(p['method']=='Balloon')&(age==refi_age)&(a['refi_fail']==1)
  principal=np.where(active,np.minimum(senior,np.where((age==term)|fail,senior,scheduled)),0)
  sweep=np.where(active&(p['method']=='Sweep'),np.minimum(np.maximum(0,senior-principal),np.maximum(0,cfads-interest-principal)*a['sweep_share']),0);principal+=sweep
  service=interest+principal
  jprincipal=np.where(op&(age<=jterm),np.minimum(jun,np.where(age==jterm,jun,sub/jterm)),0)
  dscr=np.divide(cfads,service,out=np.full(n,np.nan),where=service>1e-9)
  cash=cfads+residual-refi_fee
  release=np.where(op,np.minimum(reserve,np.maximum(0,service-cash)),0)
  remaining=cash+release-service
  senior_gap=np.where(op,np.maximum(0,-remaining),0);remaining=np.where(op,np.maximum(0,remaining),0)
  reserve_after=reserve+reserve_seed-release
  final_debt=op&(senior-principal<=1e-8)
  reserve_final=np.where(final_debt,reserve_after,0);reserve_after-=reserve_final;remaining+=reserve_final
  topup=np.where(op&~final_debt,np.minimum(np.maximum(0,reserve_target-reserve_after),remaining),0);remaining-=topup
  reserve_close=reserve_after+topup
  jservice=jint+jprincipal
  sub_gap=np.where(op,np.maximum(0,jservice-remaining),0);remaining=np.maximum(0,remaining-jservice)
  lock=op&(not last)&(((service>1e-9)&(cfads<p['lock_dscr']*service))|(reserve_close<reserve_target-1e-8)&~final_debt)
  retained=np.where(lock,remaining,0);release_restricted=np.where(op&~lock,restricted,0);distribution=np.where(op&~lock,remaining+release_restricted,0)
  restricted_close=restricted+retained-release_restricted
  emergency=senior_gap+sub_gap; eqcf=distribution-construction_equity-emergency
  project_cf=cfads_u+residual-spend
  senior_close=senior+draw-principal;jun_close=jun+jdraw-jprincipal
  ppe_close=ppe+spend+idc+life-bdep-np.where(last,ppe+spend+idc+life-bdep,0)
  profit=ebitda-bdep-interest-jint-tax-fee-refi_fee+residual
  # grant recognised as direct capital contribution; terminal disposal at fully depreciated basis
  equity_close=equity_book+construction_equity+emergency+g+profit-distribution
  sources=draw+jdraw+g+construction_equity+np.where(op,cfads+residual+emergency+release+reserve_final+release_restricted,0)+refi
  uses=spend+idc+fee+reserve_seed+service+jservice+refi_fee+topup+retained+distribution+refi
  cash_resid=sources-uses; bs_resid=ppe_close+nwc+reserve_close+restricted_close-senior_close-jun_close-equity_close
  hist.append(dict(year=z(t),construction=construction.astype(float),operating=op.astype(float),capex=spend,senior_draw=draw,sub_draw=jdraw,grant=g,idc=idc,financing_fee=fee,reserve_seed=reserve_seed,sponsor_construction=construction_equity,utilisation=util,tariff=tariff,output=output,user_revenue=user,availability_revenue=availability,gross_revenue=gross,revenue=rev,opex=opex,maintenance=maint,lifecycle_capex=life,depreciation=depr,book_depreciation=bdep,wc=nwc,delta_wc=dwc,residual=residual,ebitda=ebitda,unlevered_tax=taxu,cfads_unlevered=cfads_u,senior_open=senior,sub_open=jun,senior_interest=interest,sub_interest=jint,tax=tax,cfads=cfads,refinance_draw=refi,refinance_repay=refi,refinance_fee=refi_fee,senior_principal=principal,cash_sweep=sweep,senior_service=service,sub_principal=jprincipal,sub_service=jservice,dscr=dscr,reserve_open=reserve,reserve_draw=release,reserve_release=reserve_final,reserve_topup=topup,reserve_close=reserve_close,senior_gap=senior_gap,sub_gap=sub_gap,emergency=emergency,lockup=lock.astype(float),restricted_open=restricted,restricted_retention=retained,restricted_release=release_restricted,restricted_close=restricted_close,distribution=distribution,project_cf=project_cf,equity_cf=eqcf,senior_close=senior_close,sub_close=jun_close,ppe=ppe_close,profit=profit,equity_book=equity_close,cash_sources=sources,cash_uses=uses,cash_residual=cash_resid,balance_residual=bs_resid))
  senior,jun,reserve,restricted,ppe,equity_book=senior_close,jun_close,reserve_close,restricted_close,ppe_close,equity_close
 h={k:np.stack([x[k] for x in hist],axis=1) for k in hist[0]}
 t=np.arange(30); pv=lambda x,r:np.sum(x/(1+r)**t,axis=1)
 pcf=h['project_cf'];ecf=h['equity_cf']; discounts=np.cumsum(pcf/(1+p['wacc'])**t,axis=1); positive=discounts>=0
 min_dscr=np.min(np.where(np.isfinite(h['dscr']),h['dscr'],np.inf),axis=1)
 min_dscr=np.where(np.isfinite(min_dscr),min_dscr,np.nan)
 avg=np.divide(np.nansum(h['dscr'],axis=1),np.sum(np.isfinite(h['dscr']),axis=1),out=np.full(n,np.nan),where=np.sum(np.isfinite(h['dscr']),axis=1)>0)
 # coverage at COD, use first operating CFADS discounted one period
 op_age=t-c[:,None]+1; disc=(1+r[:,None])**np.maximum(op_age,0)
 loan_cf=np.where((op_age>0)&(op_age<=term[:,None]),h['cfads'],0)
 lc=np.sum(loan_cf/disc,axis=1);pc=np.sum(np.where(op_age>0,h['cfads']/disc,0),axis=1)
 dep=np.sum(h['sponsor_construction'],axis=1); em=np.sum(h['emergency'],axis=1)
 pvbenef=pv(h['revenue']+h['residual'],p['wacc']); pvcost=pv(h['capex']+h['opex']+h['maintenance']+h['lifecycle_capex']+h['unlevered_tax']+h['delta_wc'],p['wacc'])
 m=dict(project_npv=pv(pcf,p['wacc']),equity_npv=pv(ecf,p['equity_discount']),project_irr=irr(pcf),equity_irr=irr(ecf),min_dscr=min_dscr,avg_dscr=avg,llcr=np.divide(lc,sd,out=np.full(n,np.nan),where=sd>0),plcr=np.divide(pc,sd,out=np.full(n,np.nan),where=sd>0),debt_capacity=np.maximum(0,lc/p['target_dscr']),sponsor_construction=dep,emergency_funding=em,breach_years=np.sum((h['dscr']<p['lock_dscr'])&np.isfinite(h['dscr']),axis=1),lockup_years=h['lockup'].sum(axis=1),capex=cap,senior_debt=sd,sub_debt=sub,grant=grant,construction_idc=h['idc'].sum(axis=1),discounted_payback=np.where(positive.any(axis=1),positive.argmax(axis=1),np.nan),benefit_cost=np.divide(pvbenef,pvcost,out=np.full(n,np.nan),where=pvcost>0),lcoe=np.divide(pv(h['capex']+h['opex']+h['maintenance']+h['lifecycle_capex'],p['wacc']),pv(h['output'],p['wacc']),out=np.full(n,np.nan),where=pv(h['output'],p['wacc'])>0) if p['sector'] in ['Solar','Wind'] else np.full(n,np.nan),max_cash_residual=np.max(abs(h['cash_residual']),axis=1),max_balance_residual=np.max(abs(h['balance_residual']),axis=1),closing_senior=h['senior_close'][:,-1],closing_sub=h['sub_close'][:,-1])
 return m,h
def scalar(m):return {k:float(v[0]) for k,v in m.items()}
def write(df,name,folder=D):df.to_csv(folder/(name+'.csv'),index=False,float_format='%.12g')
if __name__=='__main__':
 projects.to_csv(D/'project_inputs.csv',index=False);scenarios.to_csv(D/'scenario_inputs.csv',index=False)
 base=[];stress=[];annual=[];checks=[]
 def check(group,desc,exp,act,tol=1e-7):
  if not np.isfinite(exp) or not np.isfinite(act):return
  checks.append([f'V{len(checks)+1:05}',group,desc,float(exp),float(act),tol,'PASS' if abs(exp-act)<=tol else 'FAIL'])
 for p in projects.to_dict('records'):
  bm,bh=model(p,default);b=scalar(bm);base.append({'project_id':p['project_id'],**b})
  for s in scenarios.to_dict('records'):
   m,h=model(p,s);sm=scalar(m);sm['financing_shortfall']=max(0,sm['sponsor_construction']-b['sponsor_construction']*(1+p['sponsor_buffer']))+sm['emergency_funding'];stress.append(dict(project_id=p['project_id'],scenario_id=s['scenario_id'],**sm))
   frame=pd.DataFrame({k:v[0] for k,v in h.items()});frame.insert(0,'scenario_id',s['scenario_id']);frame.insert(0,'project_id',p['project_id']);annual.append(frame)
   for t in range(30):
    check('cash waterfall',f"{p['project_id']}/{s['scenario_id']}/Y{t}",frame.cash_sources[t],frame.cash_uses[t],1e-6)
    check('balance sheet',f"{p['project_id']}/{s['scenario_id']}/Y{t}",frame.ppe[t]+frame.wc[t]+frame.reserve_close[t]+frame.restricted_close[t],frame.senior_close[t]+frame.sub_close[t]+frame.equity_book[t],1e-6)
   check('debt roll',p['project_id']+'/'+s['scenario_id'],sm['senior_debt'],frame.senior_principal.sum(),1e-6)
   check('sub loan roll',p['project_id']+'/'+s['scenario_id'],sm['sub_debt'],frame.sub_principal.sum(),1e-6)
   check('project NPV',p['project_id']+'/'+s['scenario_id'],sum(float(x)/(1+p['wacc'])**j for j,x in enumerate(frame.project_cf)),sm['project_npv'],1e-6)
  for s in [dict(capex_mult=-1),dict(delay=-1),dict(sweep_share=2),dict(delay=.5)]:
   try:model(p,s);actual=0
   except ValueError:actual=1
   check('invalid inputs',p['project_id']+' '+str(s),1,actual,0)
  for ss,description in [({'demand_mult':0,'avail_mult':0},'zero revenue'),({'grant_mult':0},'zero grant'),({'sweep_share':0},'zero sweep')]:
   vm,vh=model(p,ss);col={'zero revenue':'gross_revenue','zero grant':'grant','zero sweep':'cash_sweep'}[description];check('boundary',p['project_id']+' '+description,0,float(vh[col].sum()),1e-8)
 write(pd.DataFrame(base),'portfolio_valuation');write(pd.DataFrame(stress),'stress_results');write(pd.concat(annual,ignore_index=True),'annual_cashflows')
 # sensitivity and optimisation; skip IRR computation overhead only if necessary
 sens=[];opt=[];breaks=[];rep=[]
 for p in projects.to_dict('records'):
  for var,values in [('wacc',[.075,.09,.105,.12,.135]),('capex_mult',[.8,.9,1,1.1,1.2]),('tariff_mult',[.8,.9,1,1.1,1.2]),('demand_mult',[.7,.85,1,1.15,1.3])]:
   for v in values:
    pp=p.copy();ss=default.copy()
    if var=='wacc':pp[var]=v
    else:ss[var]=v
    mm,_=model(pp,ss);sens.append(dict(project_id=p['project_id'],driver=var,value=v,**scalar(mm)))
  for meth in methods:
   mm,_=model(p|{'method':meth},default);rep.append(dict(project_id=p['project_id'],method=meth,**scalar(mm)))
  for tenor,share in product([10,12,15,18],[.30,.40,.50,.60,.70,.80]):
   if share+p['sub_share']+p['grant_share']>1:continue
   mm,_=model(p|{'tenor':tenor,'senior_share':share,'method':'Sculpt'},default);x=scalar(mm);opt.append(dict(project_id=p['project_id'],tenor=tenor,senior_share=share,feasible=int(x['min_dscr']>=p['lock_dscr'] and x['emergency_funding']<1e-7),**x))
  for driver in ['tariff_mult','demand_mult']:
   lo,hi=0.,3.
   def val(v):return scalar(model(p,{driver:v})[0])['project_npv']
   if val(lo)>=0:root=lo
   elif val(hi)<0:root=np.nan
   else:
    for _ in range(26):
     mid=(lo+hi)/2
     if val(mid)>=0:hi=mid
     else:lo=mid
    root=hi
   breaks.append(dict(project_id=p['project_id'],driver=driver,multiplier=root,break_even=(root*p['tariff'] if driver=='tariff_mult' else min(1,root*p['utilisation'])) if np.isfinite(root) else np.nan))
 matrix=[]
 for p in projects.to_dict('records'):
  for a,b in product([.08,.095,.105,.12,.14],[.8,.9,1,1.1,1.2]):
   x=scalar(model(p|{'wacc':a},{'capex_mult':b})[0]);matrix.append(dict(project_id=p['project_id'],matrix='wacc_capex',x=a,y=b,project_npv=x['project_npv'],equity_irr=x['equity_irr']))
  for a,b in product([.8,.9,1,1.1,1.2],[.75,.9,1,1.1,1.25]):
   x=scalar(model(p,{'tariff_mult':a,'demand_mult':b})[0]);matrix.append(dict(project_id=p['project_id'],matrix='tariff_demand',x=a,y=b,project_npv=x['project_npv'],equity_irr=x['equity_irr']))
 write(pd.DataFrame(matrix),'sensitivity_matrices')
 optdf=pd.DataFrame(opt); best=[]
 for pid,df in optdf.groupby('project_id'):
  f=df[df.feasible==1].sort_values(['senior_debt','tenor'],ascending=[False,True])
  if f.empty:best.append(dict(project_id=pid,feasible=0,selection='NO FEASIBLE GRID POINT'))
  else:
   rr=f.iloc[0].to_dict();rr['selection']='MAX SENIOR DEBT; SHORTEST TENOR TIE';best.append(rr)
 write(pd.DataFrame(best),'optimisation_best')
 write(pd.DataFrame(sens),'sensitivity_results');write(pd.DataFrame(rep),'repayment_comparison');write(pd.DataFrame(opt),'optimisation_grid');write(pd.DataFrame(breaks),'break_even')
 # 30k full-model paths, representative solar asset; positive definite factor correlation
 n=30000;load=np.array([.55,-.5,-.15,.5,.6]);corr=np.outer(load,load)+np.diag(1-load*load)
 shocks=np.random.default_rng(57057).multivariate_normal(np.zeros(5),corr,n)
 s=dict(capex_mult=np.exp(.15*shocks[:,0]-.5*.15**2),demand_mult=np.clip(1+.16*shocks[:,1],0,1.5),tariff_mult=np.clip(1+.09*shocks[:,2],0,1.5),rate_shift=np.clip(.012*shocks[:,3],-.04,.06),opex_mult=np.exp(.14*shocks[:,4]-.5*.14**2),delay=(shocks[:,0]>1.25).astype(int)+(shocks[:,0]>2.3).astype(int))
 p=projects.iloc[0].to_dict();mm,hh=model(p,s);mc=pd.DataFrame(mm);mc.insert(0,'path_id',np.arange(1,n+1));mc.insert(1,'project_id',p['project_id'])
 for k,v in s.items():mc[k]=v
 b=base[0];mc['financing_shortfall']=np.maximum(0,mc.sponsor_construction-b['sponsor_construction']*(1+p['sponsor_buffer']))+mc.emergency_funding
 write(mc,'monte_carlo_paths');write(pd.DataFrame(corr,index=['capex','demand','tariff','rate','opex'],columns=['capex','demand','tariff','rate','opex']).reset_index(names='driver'),'mc_correlation')
 summary=[]
 for k in ['project_npv','equity_irr','min_dscr','financing_shortfall']:
  a=mc[k].dropna();summary.append(dict(metric=k,valid_paths=len(a),mean=a.mean(),p05=a.quantile(.05),median=a.median(),p95=a.quantile(.95)))
 write(pd.DataFrame(summary),'mc_summary');probs=pd.DataFrame([['negative_npv',(mc.project_npv<0).mean()],['covenant_breach',(mc.breach_years>0).mean()],['capex_overrun',(mc.capex_mult>1).mean()],['financing_shortfall',(mc.financing_shortfall>1e-7).mean()],['undefined_equity_irr',mc.equity_irr.isna().mean()]],columns=['metric','probability']);write(probs,'mc_probabilities')
 for j in range(n//100):
  i=j*100;check('MC source/use',str(i),0,mc.max_cash_residual.iloc[i],1e-6);check('MC balance',str(i),0,mc.max_balance_residual.iloc[i],1e-6)
 vd=pd.DataFrame(checks,columns=['case_id','group','description','expected','actual','tolerance','status']);write(vd,'validation_cases',V);print('validation',vd.status.value_counts().to_dict());print('base',base[0]);print(probs)
