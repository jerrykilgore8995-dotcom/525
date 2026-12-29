"""Check that evidence is complete and do not promote unqualified candidate."""
from pathlib import Path
import json,math
P=Path(__file__).resolve().parent/'checkpoint6'
def load(f):
    return json.loads((P/f).read_text())
l=load('load-results.json'); f=load('followup-results.json'); n=load('native-stability.json'); t=load('thermal-results.json')
assert len(l)==41 and sum(x['status']=='complete' for x in l)==40
assert len(f)==30 and len(n)==32 and len(t)==4
assert all(x['status']=='complete' and x['converged'] for x in t)
assert all(x['status']=='complete' for x in n)
assert all(math.isfinite(x['AC_peak_dB']) for x in n)
for p in P.glob('*attribution.json'):
    d=json.loads(p.read_text())
    assert d['K2_closure_error_pct']<.002 and d['K3_closure_error_pct']<.002
    assert len(d['devices'])==12
    assert all('small_signal_port_Y_S' in q and 'mean_terminal_power_W' in q for q in d['devices'])
assert len(list(P.glob('*attribution.json')))==4
assert all(not x['settled'] for x in n if x['top']=='q9' and x['loadcap']==1e-9)
assert all(x['settled'] for x in n if x['top']=='10p')
print('Evidence gate passed. Hardware qualification remains BLOCKED (loaded/unloaded THD trend and q9 capacitive stability).')
