"""Native small-signal noise, 20Hz-20kHz unweighted, no synthetic hiss.
Source/load thermal noise and active-device native noise included; no PSU
ripple, uncalibrated excess noise, or actual vintage-device noise claim."""
from pathlib import Path
from full_circuit import Settings,replace,render
from bench import execute,control,read,db
from material_tests import loss
from magnetic_material import M6Candidate
from concurrent.futures import ThreadPoolExecutor
import numpy as np,json
P=Path(__file__).parent/'full_evidence'
s=Settings()
m=loss(replace(s,magnetic=M6Candidate(.25,.9999,8.1e-9)),250e-6)
jobs=[('high_600',s),('high_10k',replace(s,load=10000)),('low_600',replace(s,input_high=False,output_high=False)),('m6_600',m),('boost_all12',replace(s,lo=12,mid=12,hi=12))]
def run(j):
 name,s=j;node='pin2' if s.output_high else 'pin3';d=P/('noise_'+name)
 try:
  execute(d,render(s)+control(f'noise v({node}) Vin dec 100 20 20000\nsetplot noise1\nwrdata noise.dat onoise_spectrum inoise_spectrum'),timeout=30)
  a=read(d,'noise.dat');f=a[:,0];n=a[:,1];v=float(np.sqrt(np.trapezoid(n*n,f)))
  np.savetxt(d/'density.csv',a,delimiter=',',header='frequency_Hz,output_V_sqrtHz,input_V_sqrtHz',comments='')
  return dict(label=name,source_ohm=s.source_ohm,load_ohm=s.load,output_uVrms=v*1e6,output_dBu=db(v/.775),density_1k_nV_sqrtHz=float(np.interp(1000,f,n)*1e9),status='complete')
 except Exception as e:return dict(label=name,status='failed',error=str(e))
if __name__=='__main__':
 with ThreadPoolExecutor(max_workers=3) as p:r=list(p.map(run,jobs))
 (P/'noise_comparison.json').write_text(json.dumps(r,indent=2))
 for x in r:print(x)
