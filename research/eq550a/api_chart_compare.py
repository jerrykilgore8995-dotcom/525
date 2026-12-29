"""Direct manufacturer-published 550A family graph cross-check.
API BOX manual p22, 1224x1584 page screenshot, crop (475,945,893,1449)
and display enlarged x3. Published chart is low-res; no raw data, specimen
or stimulus/termination in the publication. Hand-traced clearly separable
boost shelf curves, using their printed frequency labels / continuity.
No point is used to tune circuit. Merged traces and label crossings skipped.
"""
import numpy as np,json
from pathlib import Path
P=Path(__file__).parent/'full_evidence'
# Horizontal axis labels from *printed* frequency row, not adjusted to
# simulated shelf frequency. Geometric axis inferred from five LF labels.
ax_f=np.array([30,50,100,200,400]);ax_x=np.array([126,215,330,438,548])
m,b=np.polyfit(np.log(ax_f),ax_x,1)
# Vertical axis from printed labels +15 (807), +10 (906), +5 (1005), 0 (1104),
# -5 (1203), -10 (1302), -15 (1401). Enlarge for readout only; resolution
# in original page about 6.6 px/dB.
y0=1104;scale=19.8
# Trace points x,y in the 3x crop; skip dense/crossed ends rather than
# assign unseen curves. Values are graph digitization, not raw hardware.
pts={
 50:[(250,876),(280,888),(310,906),(340,924),(370,942),(400,966),(430,984),(460,1002),(490,1026),(520,1038),(550,1056),(580,1068)],
 100:[(250,852),(280,858),(310,861),(340,870),(370,882),(400,894),(430,906),(460,930),(490,948),(520,966),(550,990),(580,1008),(610,1026),(640,1044),(670,1056),(700,1071)],
 200:[(370,852),(400,858),(430,864),(460,876),(490,888),(520,900),(550,912),(610,960),(640,978),(700,1023)],
 300:[(460,858),(490,864),(520,876),(550,894),(580,906),(610,918),(670,960),(700,978)],
 400:[(430,849),(460,846),(490,852),(520,858),(550,864),(580,876),(610,882),(640,894),(700,930)],
}
curves=np.load(P/'all_curves.npz');rows=[]
for i,(freq,xy) in enumerate(pts.items()):
    xy=np.array(xy);f=np.exp((xy[:,0]-b)/m);g=(y0-xy[:,1])/scale
    t=curves[f'lo_shelf_{i}_12'];v=np.interp(np.log(f),np.log(t[:,0]),t[:,1])
    d=v-g
    rows.append(dict(nominal_Hz=freq,points=len(f),rms_dB=float(np.sqrt(np.mean(d*d))),max_abs_dB=float(max(abs(d))),normalized_RMS_pct=float(100*np.sqrt(np.mean(d*d))/(264/scale)),trace=[dict(f_Hz=float(f0),chart_dB=float(g0),circuit_dB=float(v0),pixel_x=int(x),pixel_y=int(y)) for f0,g0,v0,(x,y) in zip(f,g,v,xy)]))
# Visible plateau (merged broad LF shelf, ends of max-detent curve).
# Graph reading uncertainty approx 1–2 original pixels or 0.15–0.30dB.
ref_boost=(1104-840)/scale;ref_cut=(1104-1370)/scale
p=curves['lo_shelf_2_12'];q=curves['lo_shelf_2_-12']
mask=(p[:,0]>=20)&(p[:,0]<=20000)
actual=[float(p[mask,1].max()),float(q[mask,1].min())]
# Bandpass from source graph: -3 dB crossing ~x250 +/- 8 px on enlarged
# graph; upper-side x scale not precise enough to infer exact corner.
# Manufacturer text explicitly specifies 50/15k for this later revision.
lower=np.exp((np.array([242,250,258])-b)/m)
o=dict(reference='API The BOX operator manual p22, published response family graph (later 7-frequency 550A); raw measurements not provided',axis_coeff=[float(m),float(b)],axis_fit_error_px=float(np.sqrt(np.mean((m*np.log(ax_f)+b-ax_x)**2))),plateau_reference_dB=[ref_boost,ref_cut],circuit_200Hz_extrema_dB=actual,plateau_gain_error_pct=[float(abs(a-b)/abs(b)*100) for a,b in zip(actual,[ref_boost,ref_cut])],lf_shelf_boost=rows,overall_rms_dB=float(np.sqrt(np.mean([ (r['circuit_dB']-r['chart_dB'])**2 for a in rows for r in a['trace']]))),low_filter_graph_corner_Hz_approx=lower.tolist(),note='Approximate plot digitization, not an independently documented raw hardware test. Do not infer full Q, all detents or overall hardware match from this figure.')
(P/'api_chart_comparison.json').write_text(json.dumps(o,indent=2))
print({k:v for k,v in o.items() if k!='lf_shelf_boost'})
for r in rows:print(r['nominal_Hz'],r['rms_dB'],r['normalized_RMS_pct'],r['max_abs_dB'])
