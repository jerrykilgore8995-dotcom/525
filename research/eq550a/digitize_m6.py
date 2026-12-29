"""Digitize M6 published DC half-loop chart (Cleveland-Cliffs page 25).
Reproduce using 1224x1584 screenshot of page (0-based PDF index 24).
Manual grid calibration; trace pixels selected by RGB (blue curves); skip
merged traces or labels. Do not redistribute manufacturer screenshot.
"""
from PIL import Image
import numpy as np,csv
from pathlib import Path
P=Path(__file__).parent
def digitize(path):
 a=np.array(Image.open(path).convert('RGB')).astype('int16')
 if a.shape[:2]!=(1584,1224):raise ValueError("unexpected page size")
 def field(y):
  # Metric: Oe -> A/m. Chart changes scale at +0.6 Oe.
  return (1208-y)/924*1000/(4*np.pi) if y>=654 else (.6+(654-y)/231)*1000/(4*np.pi)
 rows=[]
 for x in range(843,163,-10):
  b=(852-x)/405
  amps=[A for A in (1.7,1.5,1.3,1.0) if b<A-.025]
  # Exclude points near curve turnaround, where neighboring traces can merge.
  if not amps or any(abs(b-A)<.025 for A in (1,1.3,1.5,1.7)):continue
  t=a[287:1394,x,:];mask=(t[:,2]>t[:,0]+20)&(t[:,2]>t[:,1]+8)&(t[:,1]<200)
  # Exclude chart legend and text: x>=589, y<711 are not curves.
  if x>=589:mask[:711-287]=False
  i=np.flatnonzero(mask)+287;cl=np.split(i,np.flatnonzero(np.diff(i)>1)+1)
  yy=[float(np.mean(s)) for s in cl if len(s)]
  n=len(amps)
  if len(yy)!=2*n:continue
  for k,A in enumerate(amps):
   hu,hd=field(yy[k]),field(yy[-1-k])
   rows.append([A,b,hu,hd,x,yy[k],yy[-1-k]])
 with (P/'m6_dc_half_loops.csv').open('w') as f:
  w=csv.writer(f);w.writerow(['peak_B_T','B_T','H_rising_A_m','H_falling_A_m','pixel_x','rising_y','falling_y']);w.writerows(rows)
 print("rows",len(rows))
if __name__=='__main__':digitize(P/'m6-loop-source.png')
