"""Source-derived component sensitivities, not calibration to EQ targets."""
import json,math
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from full_circuit import Settings,replace
from full_measure import ac
from magnetic_material import M6Candidate
import numpy as np
P=Path(__file__).parent/'full_evidence'
base=Settings()
# Nichicon UES 6.3V 220uF part limit (0.24 tan delta at 120Hz,
# leakage max 41.58uA). At same dielectric family, scale ESR and leakage
# conductance by capacitance, not target curve. Alternative original C41
# schematic marking is unclear; retain 250/500uF candidates.
def loss(s,c):
 return replace(s,C41_F=c,C41_ESR_Ohm=.24/(2*math.pi*120*c),C41_leakage_Ohm=6.3/(41.58e-6*c/220e-6))
m=M6Candidate(.25,.9999,8.1e-9)
jobs=[('baseline',base)]
for load in (600,10000):
 for c in (250e-6,500e-6):
  for name,mag in [('linear',base.magnetic),('m6_linear',replace(m,nonlinear=False)),('m6_material',m)]:
   jobs.append((f'{name}_{load}_{c*1e6:g}',loss(replace(base,load=load,magnetic=mag),c)))
def run(j):
 lab,s=j
 try:
  _,_,f,h,op=ac(s,'material_'+lab);h=h[:,0];gain=20*np.log10(abs(h));ref=np.interp(1000,f,gain);r=gain-ref
  # Include exact endpoints, as the default decade sweep doesn't hit 30.
  f2=np.r_[30,f[(f>30)&(f<20000)],20000];r2=np.interp(f2,f,r)
  return dict(label=lab,status='complete',gain_1k_dB=float(ref),relative_30_dB=float(r2[0]),relative_20k_dB=float(r2[-1]),max_flat_error_dB=float(max(abs(r2))),phase_30_deg=float(np.interp(30,f,np.unwrap(np.angle(h))*180/np.pi)))
 except Exception as e:return dict(label=lab,status='failed',error=str(e))
if __name__=='__main__':
 rows=[]
 with ThreadPoolExecutor(max_workers=3) as p:
  for r in p.map(run,jobs):rows.append(r);print(r,flush=True)
 B,H,spl,slope,g,Reddy=m.parameters()
 (P/'material_tests.json').write_text(json.dumps(dict(parameters=dict(effective_area_m2=m.area,estimated_path_m=m.path_m,turns=m.turns,low_flux_H_B_slope=slope,equivalent_joint_gap_m=g,eddy_resistance_Ohm=Reddy),results=rows),indent=2))
