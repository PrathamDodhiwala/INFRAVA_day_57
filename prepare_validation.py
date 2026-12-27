"""Generate deterministic stratified validation workbook input from executed CSV."""
import json
from pathlib import Path
import pandas as pd
p=Path(__file__).resolve().parents[1]
v=pd.read_csv(p/'validation'/'validation_cases.csv')
parts=[]
for group,g in v.groupby('group'):
 n=750 if group in ('cash waterfall','balance sheet') else min(150,len(g))
 parts.append(g.sample(n=min(n,len(g)),random_state=57))
s=pd.concat(parts).sort_values('case_id')
(p/'code'/'validation_spec.json').write_text(json.dumps(s.values.tolist()))
print(len(s))
