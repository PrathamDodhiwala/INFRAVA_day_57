import json, math
from pathlib import Path
import pandas as pd
import numpy as np
from model import projects,scenarios
P=Path(__file__).resolve().parents[1];D=P/'data'; specs=[]
def add(name,headers,rows,raw=False):
 specs.append(dict(name=name,headers=list(headers),rows=[[None if isinstance(v,float) and not math.isfinite(v) else v.item() if isinstance(v,np.generic) else v for v in row] for row in rows],raw=raw))
def csv(name,file,cols=None):
 d=pd.read_csv(D/(file+'.csv'));d=d if cols is None else d[cols];add(name,d.columns,d.itertuples(index=False,name=None),True)
def col(x):
 s='';x+=2
 while x:s=chr(65+(x-1)%26)+s;x=(x-1)//26
 return s
def ref(sheet,c,r):return f"'{sheet}'!{c}{r}"
add('Start Here',['Topic','Instruction'],[['INFRAVA','Day 57/60 | synthetic institutional infrastructure finance research'],['Units','INR million; rates/ratios decimal; time t=0..29, end-year convention'],['Live model','Edit project/scenario row in Controls. Selected Inputs pulls the inputs; annual core recomputes.'],['Source inputs','Project Inputs and Stress Inputs are editable. Do not change column order.'],['Python snapshots','Portfolio, scenario, optimisation and MC exports are static results; rerun code to regenerate.'],['IRR','Only unique sign change accepted; blank otherwise.'],['Funding','Emergency funding is hypothetical equity rescue, not committed support.'],['Accounting','Research balance sheet; grant direct capital contribution; not statutory.'],['Credit','Covenant threshold 1.15x, sculpting target 1.30x by default.'],['Documentation','Read methodology and technical handoff before using results.']],True)
add('Dashboard',['Metric','Selected result','Description'],[])
add('Controls',['Selector','Row index','Instructions'],[['Project',1,'1 through 16'],['Stress scenario',1,'1 through 32']],True)
add('Project Inputs',projects.columns,projects.itertuples(index=False,name=None),True)
add('Stress Inputs',scenarios.columns,scenarios.itertuples(index=False,name=None),True)
pi={k:ref('Selected Inputs','C',i+6) for i,k in enumerate(projects.columns)}
si={k:ref('Selected Inputs','C',i+6+len(projects.columns)) for i,k in enumerate(scenarios.columns)}
add('Selected Inputs',['Field','Selected value'],[[k,f"=INDEX('Project Inputs'!{col(i)}6:{col(i)}21,Controls!C6)"] for i,k in enumerate(projects.columns)]+[[k,f"=INDEX('Stress Inputs'!{col(i)}6:{col(i)}37,Controls!C7)"] for i,k in enumerate(scenarios.columns)])
# calculation helper values
calc=[
('Construction years',f"={pi['construction_years']}+{si['delay']}"),
('Stressed capex',f"={pi['capex']}*{si['capex_mult']}*(1+{pi['import_share']}*{si['fx_shift']})"),
('Senior rate',f"=MAX(0,{pi['senior_rate']}+{si['rate_shift']})"),
('Sub rate',f"=MAX(0,{pi['sub_rate']}+{si['rate_shift']})"),
('Senior commitment',f"={pi['capex']}*{pi['senior_share']}"),
('Sub commitment',f"={pi['capex']}*{pi['sub_share']}"),
('Grant',f"={pi['capex']}*{pi['grant_share']}*{si['grant_mult']}"),
('Senior tenor',f"=MIN({pi['tenor']},30-C6)"),
('Sub tenor',f"=MIN({pi['sub_tenor']},30-C6)"),
('Refinance age','=MIN(8,C13)'),
('Annual annuity','=IF(C8=0,C10/C13,C10*C8/(1-(1+C8)^-C13))'),
('Reserve target',f"=C16*{pi['dsra_months']}/12"),
('WACC',f"={pi['wacc']}"),
('Equity hurdle',f"={pi['equity_discount']}")]
add('Financing Setup',['Field','Value'],calc)
g=lambda i:ref('Financing Setup','C',i)
c,cap,r,sr,sd,jd,grant,term,jterm,refage,ann,rt,wacc,ed=[g(i) for i in range(6,20)]
fields='year construction operating capex senior_draw sub_draw grant idc financing_fee reserve_seed sponsor_construction utilisation tariff output user_revenue availability_revenue gross_revenue revenue opex maintenance lifecycle_capex depreciation book_depreciation wc delta_wc residual ebitda unlevered_tax cfads_unlevered senior_open sub_open senior_interest sub_interest tax cfads refinance_draw refinance_repay refinance_fee senior_principal cash_sweep senior_service sub_principal sub_service dscr reserve_open reserve_draw reserve_release reserve_topup reserve_close senior_gap sub_gap emergency lockup restricted_open restricted_retention restricted_release restricted_close distribution project_cf equity_cf senior_close sub_close ppe profit equity_book cash_sources cash_uses cash_residual balance_residual age inflation lifecycle_depr cumulative_idc scheduled_principal cash_pre_reserve cash_after_senior reserve_after cash_after_release cash_after_topup cash_after_sub before_sweep discounted_project discounted_equity loan_pv project_life_pv project_sign equity_sign project_changes equity_changes'.split()
fcol={k:col(i) for i,k in enumerate(fields)}
core=[]
for t in range(30):
 row=t+6;R=lambda k:fcol[k]+str(row);prev=lambda k:'0' if t==0 else fcol[k]+str(row-1)
 x={};setf=lambda k,v:x.__setitem__(k,'='+v)
 # short aliases for same-row references
 y,co,op,age,inf=[R(k) for k in ['year','construction','operating','age','inflation']]
 x['year']=t
 setf('construction',f'--({y}<{c})');setf('operating',f'1-{co}');setf('age',f'{y}-{c}+1');setf('inflation',f"(1+{pi['inflation']})^MAX(0,{age}-1)")
 for k,v in [('capex',cap),('senior_draw',sd),('sub_draw',jd),('grant',grant)]:setf(k,f'{co}*{v}/{c}')
 setf('senior_open',prev('senior_close'));setf('sub_open',prev('sub_close'))
 setf('idc',f"{co}*(({R('senior_open')}+{R('senior_draw')}/2)*{r}+({R('sub_open')}+{R('sub_draw')}/2)*{sr})")
 setf('financing_fee',f"({R('senior_draw')}+{R('sub_draw')})*{pi['fee']}")
 setf('reserve_seed',f'IF({y}={c}-1,{rt},0)')
 setf('sponsor_construction',f"{R('capex')}+{R('idc')}+{R('financing_fee')}+{R('reserve_seed')}-{R('senior_draw')}-{R('sub_draw')}-{R('grant')}")
 setf('utilisation',f"{op}*MIN(1,{pi['utilisation']}*{si['demand_mult']}*IF({age}=1,0.75,IF({age}=2,0.9,1)))")
 setf('tariff',f"{pi['tariff']}*{si['tariff_mult']}*(1+{pi['tariff_growth']})^MAX(0,{age}-1)")
 setf('output',f"{pi['capacity']}*{R('utilisation')}")
 setf('user_revenue',f"{R('output')}*{R('tariff')}*(1-{pi['availability']})")
 setf('availability_revenue',f"{op}*{pi['capacity']}*{pi['utilisation']}*{R('tariff')}*{pi['availability']}*{si['avail_mult']}")
 setf('gross_revenue',f"{R('user_revenue')}+{R('availability_revenue')}")
 setf('revenue',f"{R('gross_revenue')}*(1-{pi['revenue_share']})")
 setf('opex',f"{op}*({pi['capex']}*{pi['fixed_opex']}+{R('output')}*{pi['tariff']}*{pi['var_opex']})*{inf}*{si['opex_mult']}")
 # ensure Python uses same opex mult (patch below)
 setf('maintenance',f"{op}*{pi['capex']}*{pi['maintenance']}*{inf}")
 setf('lifecycle_capex',f"IF(AND({op}=1,MOD({age},8)=0),{pi['capex']}*{pi['lifecycle']}*{inf},0)+IF({age}=5,{pi['capex']}*{si['extra_lifecycle']},0)")
 setf('lifecycle_depr',f"{prev('lifecycle_depr')}+{R('lifecycle_capex')}/(30-{y})")
 setf('cumulative_idc',f"{prev('cumulative_idc')}+{R('idc')}")
 setf('depreciation',f"{op}*({cap}/(30-{c})+{R('lifecycle_depr')})")
 setf('book_depreciation',f"{R('depreciation')}+{op}*{R('cumulative_idc')}/(30-{c})")
 setf('wc',f"IF({y}=29,0,{R('revenue')}*{pi['wc']})")
 setf('delta_wc',f"{R('wc')}-{prev('wc')}")
 setf('residual',f"IF({y}=29,{cap}*{pi['terminal']},0)")
 setf('ebitda',f"{R('revenue')}-{R('opex')}-{R('maintenance')}")
 setf('unlevered_tax',f"MAX(0,{R('ebitda')}-{R('depreciation')}+{R('residual')})*{pi['tax']}")
 setf('cfads_unlevered',f"{R('ebitda')}-{R('unlevered_tax')}-{R('delta_wc')}-{R('lifecycle_capex')}")
 setf('senior_interest',f"{op}*{R('senior_open')}*{r}");setf('sub_interest',f"{op}*{R('sub_open')}*{sr}")
 setf('tax',f"MAX(0,{R('ebitda')}-{R('book_depreciation')}-{R('senior_interest')}-{R('sub_interest')}+{R('residual')})*{pi['tax']}")
 setf('cfads',f"{R('ebitda')}-{R('tax')}-{R('delta_wc')}-{R('lifecycle_capex')}")
 m=pi['method'];active=f'AND({op}=1,{age}<={term},{R("senior_open")}>0.000000001)'
 setf('refinance_draw',f'IF(AND({active},{m}="Balloon",{age}={refage},{si["refi_fail"]}=0,{age}<{term}),{R("senior_open")},0)')
 setf('refinance_repay',R('refinance_draw'));setf('refinance_fee',f"{R('refinance_draw')}*{pi['fee']}")
 setf('scheduled_principal',f'IF({m}="Annuity",MAX(0,{ann}-{R("senior_interest")}),IF({m}="Sculpt",MAX(0,{R("cfads")}/{pi["target_dscr"]}-{R("senior_interest")}),IF({m}="Balloon",{sd}*0.7/{term},{sd}/{term})))')
 fail=f'AND({m}="Balloon",{age}={refage},{si["refi_fail"]}=1)'
 setf('before_sweep',f'IF({active},MIN({R("senior_open")},IF(OR({age}={term},{fail}),{R("senior_open")},{R("scheduled_principal")})),0)')
 setf('cash_sweep',f'IF(AND({active},{m}="Sweep"),MIN(MAX(0,{R("senior_open")}-{R("before_sweep")}),MAX(0,{R("cfads")}-{R("senior_interest")}-{R("before_sweep")})*{si["sweep_share"]}),0)')
 setf('senior_principal',f"{R('before_sweep')}+{R('cash_sweep')}");setf('senior_service',f"{R('senior_interest')}+{R('senior_principal')}")
 setf('sub_principal',f'IF(AND({op}=1,{age}<={jterm}),MIN({R("sub_open")},IF({age}={jterm},{R("sub_open")},{jd}/{jterm})),0)')
 setf('sub_service',f"{R('sub_interest')}+{R('sub_principal')}")
 setf('dscr',f'IF({R("senior_service")}>0.000000001,{R("cfads")}/{R("senior_service")},"")')
 setf('reserve_open',prev('reserve_close'))
 setf('cash_pre_reserve',f"{R('cfads')}+{R('residual')}-{R('refinance_fee')}")
 setf('reserve_draw',f"{op}*MIN({R('reserve_open')},MAX(0,{R('senior_service')}-{R('cash_pre_reserve')}))")
 setf('senior_gap',f"{op}*MAX(0,{R('senior_service')}-{R('cash_pre_reserve')}-{R('reserve_draw')})")
 setf('cash_after_senior',f"{op}*MAX(0,{R('cash_pre_reserve')}+{R('reserve_draw')}-{R('senior_service')})")
 setf('reserve_after',f"{R('reserve_open')}+{R('reserve_seed')}-{R('reserve_draw')}")
 final=f'AND({op}=1,{R("senior_open")}-{R("senior_principal")}<=0.00000001)'
 setf('reserve_release',f'IF({final},{R("reserve_after")},0)')
 setf('cash_after_release',f"{R('cash_after_senior')}+{R('reserve_release')}")
 setf('reserve_topup',f'IF(AND({op}=1,NOT({final})),MIN(MAX(0,{rt}-{R("reserve_after")}),{R("cash_after_release")}),0)')
 setf('reserve_close',f"{R('reserve_after')}-{R('reserve_release')}+{R('reserve_topup')}")
 setf('cash_after_topup',f"{R('cash_after_release')}-{R('reserve_topup')}")
 setf('sub_gap',f"{op}*MAX(0,{R('sub_service')}-{R('cash_after_topup')})")
 setf('cash_after_sub',f"MAX(0,{R('cash_after_topup')}-{R('sub_service')})")
 setf('emergency',f"{R('senior_gap')}+{R('sub_gap')}")
 setf('lockup',f'--AND({op}=1,{y}<29,OR(AND({R("senior_service")}>0.000000001,{R("cfads")}<{pi["lock_dscr"]}*{R("senior_service")}),AND({R("reserve_close")}<{rt}-0.00000001,NOT({final}))))')
 setf('restricted_open',prev('restricted_close'));setf('restricted_retention',f"{R('lockup')}*{R('cash_after_sub')}")
 setf('restricted_release',f"{op}*(1-{R('lockup')})*{R('restricted_open')}")
 setf('restricted_close',f"{R('restricted_open')}+{R('restricted_retention')}-{R('restricted_release')}")
 setf('distribution',f"{op}*(1-{R('lockup')})*{R('cash_after_sub')}+{R('restricted_release')}")
 setf('project_cf',f"{R('cfads_unlevered')}+{R('residual')}-{R('capex')}")
 setf('equity_cf',f"{R('distribution')}-{R('sponsor_construction')}-{R('emergency')}")
 setf('senior_close',f"{R('senior_open')}+{R('senior_draw')}-{R('senior_principal')}")
 setf('sub_close',f"{R('sub_open')}+{R('sub_draw')}-{R('sub_principal')}")
 setf('ppe',f"IF({y}=29,0,{prev('ppe')}+{R('capex')}+{R('idc')}+{R('lifecycle_capex')}-{R('book_depreciation')})")
 setf('profit',f"{R('ebitda')}-{R('book_depreciation')}-{R('senior_interest')}-{R('sub_interest')}-{R('tax')}-{R('financing_fee')}-{R('refinance_fee')}+{R('residual')}")
 setf('equity_book',f"{prev('equity_book')}+{R('sponsor_construction')}+{R('emergency')}+{R('grant')}+{R('profit')}-{R('distribution')}")
 setf('cash_sources',f"{R('senior_draw')}+{R('sub_draw')}+{R('grant')}+{R('sponsor_construction')}+{op}*({R('cfads')}+{R('residual')}+{R('emergency')}+{R('reserve_draw')}+{R('reserve_release')}+{R('restricted_release')})+{R('refinance_draw')}")
 setf('cash_uses',"+".join(R(k) for k in ['capex','idc','financing_fee','reserve_seed','senior_service','sub_service','refinance_fee','reserve_topup','restricted_retention','distribution','refinance_repay']))
 setf('cash_residual',f"{R('cash_sources')}-{R('cash_uses')}")
 setf('balance_residual',f"{R('ppe')}+{R('wc')}+{R('reserve_close')}+{R('restricted_close')}-{R('senior_close')}-{R('sub_close')}-{R('equity_book')}")
 setf('discounted_project',f"{R('project_cf')}/(1+{wacc})^{y}")
 setf('discounted_equity',f"{R('equity_cf')}/(1+{ed})^{y}")
 setf('loan_pv',f"IF(AND({age}>0,{age}<={term}),{R('cfads')}/(1+{r})^{age},0)")
 setf('project_life_pv',f"IF({age}>0,{R('cfads')}/(1+{r})^{age},0)")
 for prefix,cf in [('project','project_cf'),('equity','equity_cf')]:
  setf(prefix+'_sign',f'IF({R(cf)}=0,{prev(prefix+"_sign")},SIGN({R(cf)}))')
  setf(prefix+'_changes',f'{prev(prefix+"_changes")}+IF(AND({prev(prefix+"_sign")}<>0,{R(prefix+"_sign")}<>{prev(prefix+"_sign")}),1,0)')
 core.append([x[k] for k in fields])
add('Annual Engine',fields,core)
def rng(k):return f"'Annual Engine'!{fcol[k]}6:{fcol[k]}35"
def sumf(k):return f'SUM({rng(k)})'
def view(name,fs):
 f=['year']+fs.split();add(name,f,[['='+ref('Annual Engine',fcol[k],t+6) for k in f] for t in range(30)])
view('Construction','construction capex senior_draw sub_draw grant idc financing_fee reserve_seed sponsor_construction')
view('Operating Drivers','operating age utilisation tariff output inflation')
view('Revenue','output tariff user_revenue availability_revenue gross_revenue revenue')
view('Operating Costs','revenue opex maintenance lifecycle_capex ebitda')
view('Working Capital','revenue wc delta_wc')
view('Fixed Assets','capex idc lifecycle_capex depreciation book_depreciation ppe residual')
view('Tax','ebitda depreciation book_depreciation senior_interest sub_interest unlevered_tax tax')
view('Project Cashflow','capex ebitda unlevered_tax delta_wc lifecycle_capex residual cfads_unlevered project_cf discounted_project')
view('Senior Debt','senior_open senior_draw senior_interest scheduled_principal cash_sweep senior_principal refinance_draw refinance_repay refinance_fee senior_close senior_service')
view('Subordinated Debt','sub_open sub_draw sub_interest sub_principal sub_service sub_close')
view('CFADS','ebitda tax delta_wc lifecycle_capex cfads senior_service dscr')
view('Reserve Account','reserve_open reserve_seed reserve_draw reserve_topup reserve_release reserve_close')
view('Waterfall','cfads residual senior_service reserve_draw reserve_topup sub_service emergency distribution restricted_retention restricted_release cash_sources cash_uses cash_residual')
view('Distribution Lockup','dscr lockup restricted_open restricted_retention restricted_release restricted_close distribution')
view('Equity Cashflow','sponsor_construction emergency distribution equity_cf discounted_equity')
view('Balance Sheet','ppe wc reserve_close restricted_close senior_close sub_close equity_book balance_residual')
view('Income Statement','revenue opex maintenance ebitda book_depreciation senior_interest sub_interest financing_fee refinance_fee tax residual profit')
view('Cash Flow Statement','cash_sources cash_uses cash_residual project_cf equity_cf')
view('Coverage','cfads senior_service dscr loan_pv project_life_pv')
# sign change IRR Excel uses IFERROR; independently show unique sign status via helper
add('Valuation',['Metric','Result'],[
 ['Project NPV','='+sumf('discounted_project')],['Equity NPV','='+sumf('discounted_equity')],['Project IRR',f'=IF({ref("Annual Engine",fcol["project_changes"],35)}=1,IFERROR(IRR({rng("project_cf")}),"N/A"),"N/A")'],['Equity IRR',f'=IF({ref("Annual Engine",fcol["equity_changes"],35)}=1,IFERROR(IRR({rng("equity_cf")}),"N/A"),"N/A")'],['Minimum DSCR',f'=IF(COUNT({rng("dscr")})=0,"N/A",MIN({rng("dscr")}))'],['Average DSCR',f'=IFERROR(AVERAGE({rng("dscr")}),"N/A")'],['LLCR',f'=IFERROR({sumf("loan_pv")}/{sd},"N/A")'],['PLCR',f'=IFERROR({sumf("project_life_pv")}/{sd},"N/A")'],['Indicative debt capacity',f'=MAX(0,{sumf("loan_pv")}/{pi["target_dscr"]})'],['Sponsor construction equity','='+sumf('sponsor_construction')],['Emergency rescue equity','='+sumf('emergency')],['Lockup years','='+sumf('lockup')],['Life-cycle capex','='+sumf('lifecycle_capex')]])
add('Sources and Uses',['Component','Amount'],[[k,'='+sumf(v)] for k,v in [('Senior borrowing','senior_draw'),('Sub debt','sub_draw'),('Grants','grant'),('Sponsor equity','sponsor_construction'),('Capex','capex'),('IDC','idc'),('Financing fee','financing_fee'),('Reserve seed','reserve_seed')]]+[['Sources less uses','=SUM(C6:C9)-SUM(C10:C13)']])
add('Discounted Payback',['Year','Discounted CF','Cumulative','Recovered'],[[t,'='+ref('Annual Engine',fcol['discounted_project'],t+6),f'=SUM(C6:C{t+6})',f'=--(D{t+6}>=0)'] for t in range(30)])
add('WACC and BCR',['Metric','Value'],[['Assumed nominal WACC','='+wacc],['Assumed equity hurdle','='+ed],['Discounted revenue + residual',f'=SUMPRODUCT(({rng("revenue")}+{rng("residual")})/(1+{wacc})^{rng("year")})'],['Discounted costs',f'=C8-Valuation!C6'],['Benefit-cost ratio','=IFERROR(C8/C9,"N/A")'],['Indicative cost of senior debt','='+r],['Indicative cost of equity','='+ed],['Weighted financing cost proxy',f'={pi["senior_share"]}*{r}*(1-{pi["tax"]})+{pi["sub_share"]}*{sr}*(1-{pi["tax"]})+(1-{pi["senior_share"]}-{pi["sub_share"]})*{ed}']])
add('LCOE',['Metric','Value'],[['Discounted CAPEX and costs',f'=SUMPRODUCT(({rng("capex")}+{rng("opex")}+{rng("maintenance")}+{rng("lifecycle_capex")})/(1+{wacc})^{rng("year")})'],['Discounted units',f'=SUMPRODUCT({rng("output")}/(1+{wacc})^{rng("year")})'],['LCOE INR/MWh',f'=IF(OR({pi["sector"]}="Solar",{pi["sector"]}="Wind"),IFERROR(C6/C7,"N/A"),"N/A")']])
add('Covenants',['Metric','Value'],[['Covenant floor','='+pi['lock_dscr']],['Sculpt target','='+pi['target_dscr']],['Minimum DSCR','=Valuation!C10'],['Covenant headroom','=IFERROR(C8-C6,"N/A")'],['Breach count',f'=SUMPRODUCT(--({rng("senior_service")}>0.000000001),--({rng("cfads")}<{rng("senior_service")}*C6))',],['Reserve target','='+rt],['Emergency funding','=Valuation!C16']])
add('Checks',['Check','Residual','Status'],[['Construction sources/uses',"='Sources and Uses'!C14",'=IF(ABS(C6)<0.000001,"PASS","FAIL")'],['Maximum waterfall error',f'=MAX(MAX({rng("cash_residual")}),-MIN({rng("cash_residual")}))','=IF(ABS(C7)<0.000001,"PASS","FAIL")'],['Maximum balance sheet error',f'=MAX(MAX({rng("balance_residual")}),-MIN({rng("balance_residual")}))','=IF(ABS(C8)<0.000001,"PASS","FAIL")'],['Terminal senior',f'={ref("Annual Engine",fcol["senior_close"],35)}','=IF(ABS(C9)<0.000001,"PASS","FAIL")'],['Terminal sub',f'={ref("Annual Engine",fcol["sub_close"],35)}','=IF(ABS(C10)<0.000001,"PASS","FAIL")']])
# snapshot tabs
for name,file,cols in [('Portfolio Results','portfolio_valuation',None),('Scenario Results','stress_results',['project_id','scenario_id','project_npv','equity_npv','project_irr','equity_irr','min_dscr','debt_capacity','financing_shortfall','breach_years']),('Repayment Compare','repayment_comparison',['project_id','method','project_npv','equity_irr','min_dscr','emergency_funding']),('Sensitivity','sensitivity_results',['project_id','driver','value','project_npv','equity_irr','min_dscr']),('Break Even','break_even',None),('Optimisation Grid','optimisation_grid',['project_id','tenor','senior_share','feasible','senior_debt','min_dscr','equity_irr','emergency_funding']),('MC Summary','mc_summary',None),('MC Probabilities','mc_probabilities',None),('MC Correlation','mc_correlation',None)]:csv(name,file,cols)
csv('Two Driver Matrix','sensitivity_matrices',['project_id','matrix','x','y','project_npv','equity_irr'])
add('PPP Structures',['Model','Revenue source','Transfer','Risk allocation'],[['BOT','User fee','End concession','Traffic/demand risk'],['BOOT','User fee / PPA','End concession','Construction and performance'],['BOO','Contract/user fee','No transfer assumed','Sponsor owns'],['Hybrid annuity','User and availability / grants','End concession','Mixed public/private funding'],['Availability','Performance-indexed payment','End concession','Performance and availability'],['User-pay','Demand-linked fee','Per contract','Traffic/demand'] ],True)
specs[1]['rows']=[['Project','='+pi['project_id'],'Selected asset'],['Scenario','='+si['scenario'],'Selected scenario'],['NPV','=Valuation!C6','Unlevered, INR m'],['Equity NPV','=Valuation!C7','INR m'],['Project IRR','=Valuation!C8','Annual decimal'],['Equity IRR','=Valuation!C9','Annual decimal'],['Minimum DSCR','=Valuation!C10','Senior only'],['LLCR','=Valuation!C12','COD'],['PLCR','=Valuation!C13','COD'],['Emergency funding','=Valuation!C16','Hypothetical rescue'],['Lockup years','=Valuation!C17','Count'],['Reconciliation','=IF(COUNTIF(Checks!D6:D10,"FAIL")=0,"PASS","FAIL")','Live model checks']]
print('sheet count',len(specs))
(P/'code'/'workbook_spec.json').write_text(json.dumps(specs,allow_nan=False))
