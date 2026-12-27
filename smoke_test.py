import json,sys
from urllib.request import urlopen,Request
from urllib.error import HTTPError
port=int(sys.argv[1]) if len(sys.argv)>1 else 8057
root=f'http://127.0.0.1:{port}'
def call(path,q=None):
 return json.load(urlopen(Request(root+path,data=None if q is None else json.dumps(q).encode(),headers={'Content-Type':'application/json'})))
def reject(q):
 try:call('/api/calculate',q)
 except HTTPError as e:assert e.code==400
 else:raise AssertionError('Invalid input accepted')
d=call('/api/initial');assert len(d['projects'])==16 and len(d['scenarios'])==32
assert sum(x['failed'] for x in d['replay'])==0 and sum(x['values'] for x in d['replay'])==1103872
base=d['initial'];assert len(base['annual'])==30
for meth in ['Sculpt','Annuity','Equal','Balloon','Sweep']:
 r=call('/api/calculate',{'project_id':'INF01','scenario_id':'S30','project_overrides':{'method':meth}});assert len(r['annual'])==30 and r['metrics']['max_cash_residual']<1e-6
r=call('/api/calculate',{'project_id':'INF03','scenario_id':'S22'});assert r['metrics']['grant']==0
reject({'overrides':{'delay':.5}});reject({'project_overrides':{'senior_share':1}});reject({'overrides':{'capex_mult':-1}})
a=call('/api/simulate',{'paths':1000,'seed':42});b=call('/api/simulate',{'paths':1000,'seed':42});assert a==b and sum(a['hist']['project_npv']['counts'])==1000
o=call('/api/optimise',{'project_id':'INF01'});assert len(o['rows'])==24
assert 'INFRAVA' in urlopen(root).read().decode()
print('PASS: all assets and stress cases replay, all repayment modes, rejection, reproducible simulations, financing grid, HTML')
