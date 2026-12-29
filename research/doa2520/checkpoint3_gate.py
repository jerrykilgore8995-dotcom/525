"""Research acceptance check; hardware qualification is deliberately separate."""
import json,math
from pathlib import Path
HERE=Path(__file__).resolve().parent
j=json.loads((HERE/'checkpoint3/bc414c-fit.json').read_text())
r=json.loads((HERE/'checkpoint3/circuit-results.json').read_text())
i=json.loads((HERE/'checkpoint3/independent-bc414c.json').read_text())
p=j['fit_predictions'];t=j['target'];fit=[x for x in r if x['variant']=='fit_BC414C']
assert len(r)==84 and all(x['status']=='complete' for x in r)
assert all(x['settled'] for x in r if x['kind']=='step')
assert 380<=p['beta_2m']<=800 and 450<=p['hfe']<=900 and 6000<=p['hie_ohm']<=15000
assert p['hoe_S']<110e-6 and abs(p['Ccb_F']/t['Ccb_F']-1)<.01 and abs(p['f_times_hfe_Hz']/t['f_times_hfe_Hz']-1)<.01
assert p['NF_30Hz_15kHz_dB']<2.5
l25=next(x for x in i['results']['fit'] if x['temp_C']==25);l150=next(x for x in i['results']['fit'] if x['temp_C']==150)
assert l25['ICBO_A']<15e-9 and l25['IEBO_A']<15e-9 and l150['ICBO_A']<5e-6
a=[x for x in fit if x['kind']=='tone' and x['freq_Hz']==1000 and x['load_Ohm']==600 and x['level_dBu']==17]
assert len(a)==2 and abs(a[0]['THD_pct']/a[1]['THD_pct']-1)<.001
print('Research candidate: PASS; 84 tests complete; 20 steps settled.')
print('HARDWARE QUALIFICATION: NOT PASSED (missing revision, measurements, and dynamic/noise/thermal evidence).')
