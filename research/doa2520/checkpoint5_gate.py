"""Simulation/implementation gate only; no hardware qualification."""
import json,math
from pathlib import Path
from ceramic_models import DATA,geometry_thickness_mm
from build_model import render
HERE=Path(__file__).resolve().parent
def rows(kind):return json.loads((HERE/'checkpoint5'/f'{kind}-results.json').read_text())
t,f,a,s=map(rows,['tone','fixture','ac','step'])
assert [len(x) for x in (t,f,a,s)]==[40,18,15,20]
assert all(x['status']=='complete' for x in t+f+a+s)
assert all(x['settled'] for x in s)
for mat in ['R700','R1400']:
    x=next(x for x in f if x['material']==mat and x['cap_pF']>990 and x['bias_V']==0 and x['target_Vrms']==1)
    assert abs(x['capacitance_1k_pF']/1000-1)<.001
    assert abs(x['DF_1k']/DATA[mat+'_DF'][2]-1)<.03
    assert x['THD_pct']>1e-5
    assert all(x['C1_field_V_per_mm']<=1000 for x in t if x.get('C1_field_V_per_mm') is not None)
    model,_=render(passive='cf-y5p-'+mat.lower()+'-sl',temp=25)
    assert 'C1 c1_ceramic q2c Q=' in model
    assert 'C2 c2_ceramic q9_ac ' in model
    assert 'C3 c3_ceramic bias_lower ' in model
    assert 'C4 c4_ceramic q1c ' in model
    assert 'C5 c5_ceramic bias_lower ' in model
print('Component/circuit simulation gate: PASS (93 completed, 20 steps settled).')
print('HARDWARE QUALIFICATION: NOT PASSED; exact geometry, SL distortion, temperature and hardware measurements remain unresolved.')
