"""Retest graph comparison and bandpass after winding electrical refinement."""
from vintage_fast_validation import *
from concurrent.futures import ThreadPoolExecutor
def setting(load=600):
    s=vintage(load);m=s.magnetic
    return replace(s,magnetic=VintageLinearization(m.L_H,m.K,m.Cp_F))
s=setting()
jobs=[('flat',s),('filter',replace(s,filter_in=True))]
jobs += [(f'lo{j}_{g}',replace(s,lo=g,lf=j,low_shelf=True)) for j in range(5) for g in (-12,12)]
with ThreadPoolExecutor(max_workers=4) as ex:
    out=dict(ex.map(lambda job:(job[0],ac(job[1],'vintage_recheck_'+job[0],80)),jobs))
_,_,f,h,_=out['flat'];flat=h[:,0]
ref=json.loads((E/'api_chart_comparison.json').read_text());rows=[];errors=[]
for j,a in enumerate(ref['lf_shelf_boost']):
    _,_,fq,hh,_=out[f'lo{j}_12'];curve=20*np.log10(abs(hh[:,0]/flat))
    chart=a['trace'];ef=np.array([np.interp(np.log(r['f_Hz']),np.log(fq),curve)-r['chart_dB'] for r in chart]);errors.extend(ef)
    _,_,_,cut,_=out[f'lo{j}_-12'];cut=20*np.log10(abs(cut[:,0]/flat))
    valid=(f>=20)&(f<=20000)
    rows.append(dict(nominal_Hz=a['nominal_Hz'],rms_dB=float(np.sqrt(np.mean(ef**2))),max_abs_dB=float(max(abs(ef))),boost_max_dB=float(max(curve[valid])),cut_min_dB=float(min(cut[valid]))))
_,_,f,bp,_=out['filter'];g=20*np.log10(abs(bp[:,0]/flat));g-=np.interp(1000,f,g);i=np.argmax(g)
lf=float(np.exp(np.interp(-3,g[:i+1],np.log(f[:i+1]))));hf=float(np.exp(np.interp(-3,g[i:][::-1],np.log(f[i:][::-1]))))
o=dict(rows=rows,combined_rms_dB=float(np.sqrt(np.mean(np.array(errors)**2))),worst_dB=float(max(abs(np.array(errors)))),lower_filter_Hz=lf,upper_filter_Hz=hf)
(E/'vintage_eq_recheck.json').write_text(json.dumps(o,indent=2)); print(o,flush=True)
