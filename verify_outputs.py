"""Read-only verification of delivered workbook vs deterministic CSV."""
from pathlib import Path
import pandas as pd
import openpyxl
p=Path(__file__).resolve().parents[1]
d=p/'data'
w=openpyxl.load_workbook(p/'model'/'INFRAVA_Financial_Model.xlsx',data_only=True)
a=pd.read_csv(d/'annual_cashflows.csv')
assert len(a)==15360
assert len(pd.read_csv(d/'monte_carlo_paths.csv'))==30000
assert len(w.sheetnames)==45
errors=[(s.title,c.coordinate,c.value) for s in w for row in s for c in row if c.data_type=='e']
assert not errors,errors
project=w['Dashboard']['C6'].value;scenario_name=w['Dashboard']['C7'].value
scenarios=pd.read_csv(d/'scenario_inputs.csv')
scenario=scenarios.loc[scenarios.scenario==scenario_name,'scenario_id'].iloc[0]
a=a[(a.project_id==project)&(a.scenario_id==scenario)].reset_index(drop=True)
ws=w['Annual Engine'];n=0;delta=0
for col,k in enumerate([c.value for c in ws[5]][1:],2):
 if k not in a:continue
 for i,y in enumerate(a[k]):
  x=ws.cell(i+6,col).value
  if pd.isna(y):assert x in ('',None),(k,i,x,y)
  else:
   assert isinstance(x,(int,float)) and abs(x-y)<=1e-6,(k,i,x,y)
   n+=1;delta=max(delta,abs(x-y))
v=pd.read_csv(p/'validation'/'validation_cases.csv')
assert (abs(v.expected-v.actual)<=v.tolerance+1e-12).all()
print(f'{n} workbook numeric fields matched; max residual {delta:.6g}; {len(v)} Python validation cases pass')
