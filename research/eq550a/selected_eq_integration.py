"""Connected EQ/independent filter and bypass test using accepted AP2503 AC model."""
import numpy as np,json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from full_measure import ac,EVID
from selected_reference import selected_ac as accepted_ac

def main():
    base=EVID/'selected_2503_matrix'
    jobs=[]
    for load in (600,10000):
        s=accepted_ac(load); states={
            'flat':s,
            'filter':replace(s,filter_in=True),
            'bypass':replace(s,lo=12,mid=-12,hi=12,eq_in=False),
            'bypass_filter':replace(s,lo=12,mid=-12,hi=12,eq_in=False,filter_in=True),
            'all_boost':replace(s,lo=12,mid=12,hi=12),
            'all_cut':replace(s,lo=-12,mid=-12,hi=-12),
            'mixed':replace(s,lo=4,mid=-6,hi=2,low_shelf=True,high_shelf=True),
            'mixed_filter':replace(s,lo=4,mid=-6,hi=2,low_shelf=True,high_shelf=True,filter_in=True),
        }
        jobs += [(load,k,v) for k,v in states.items()]
    def run(j):
        load,k,s=j
        _,_,f,h,op=ac(s,f'selected_2503_matrix/integration_{load}_{k}')
        return (load,k),(f,h[:,0],op)
    with ThreadPoolExecutor(max_workers=4) as e: results=dict(e.map(run,jobs))
    out={}
    for load in (600,10000):
        f,flat,op=results[load,'flat']; sel=(f>=20)&(f<=20000)
        def rel(k,ref=flat):return 20*np.log10(abs(results[load,k][1]/ref))
        g=20*np.log10(abs(flat)); norm=g-np.interp(1000,f,g)
        bp=rel('filter');bp-=np.interp(1000,f,bp); i=np.argmax(bp)
        lo=float(np.exp(np.interp(-3,bp[:i+1],np.log(f[:i+1]))));hi=float(np.exp(np.interp(-3,bp[i:][::-1],np.log(f[i:][::-1]))))
        out[load]=dict(flat_20Hz_dB=float(np.interp(20,f,norm)),flat_30Hz_dB=float(np.interp(30,f,norm)),flat_20kHz_dB=float(np.interp(20000,f,norm)),filter_corners_Hz=[lo,hi],
            bypass_diff_max_dB=float(max(abs(rel('bypass')[sel]))),
            bypass_filter_diff_max_dB=float(max(abs(rel('bypass_filter',results[load,'filter'][1])[sel]))),
            mixed_filter_superposition_error_dB=float(max(abs((rel('mixed_filter')-rel('mixed')-rel('filter'))[sel]))),
            all_boost_max_dB=float(max(rel('all_boost')[sel])),
            all_cut_min_dB=float(min(rel('all_cut')[sel])))
    (base/'integration.json').write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps(out,indent=2))
if __name__=='__main__':main()
