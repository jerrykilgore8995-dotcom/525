"""Schematic-value/tolerance cases: not claimed measured specimen component values.
All values are actual components in native circuit; no curve shaping.
"""
from accepted_reference import accepted_ac
from full_circuit import replace
from full_measure import ac,EVID
from concurrent.futures import ThreadPoolExecutor
import json,numpy as np
# Separate plausible alternate reading C45 1200p, C50 1000p in second scan.
# Matched +/-10% LF/HF cap sensitivity and BPF +20% polar/+15% unpolarized.
# Last cap on each shorting rotary bank affects all selections.
PROFILES={
    'nominal':{},
    'C45_alternate_scan':{'C45':1.2e-9},
    'bank_high_10pct':{'C18':42.9e-9,'C20':42.9e-9,'C45':1.1e-9,'C50':1.1e-9},
    'physical_candidate':{'C18':42e-9,'C20':42e-9,'C6':157.5e-9,'C5':157.5e-9,'C45':1.08e-9,'C50':1.08e-9,'C32':300e-12,'C47':300e-12,'C1':7.68e-6,'C2':.768e-6,'C3':11.5e-9,'C4':1.15e-9},
    'filter_tolerance_only':{'C1':7.68e-6,'C2':.768e-6,'C3':11.5e-9,'C4':1.15e-9},
}
F={'lo':[50,100,200,300,400],'mid':[400,800,1500,3000,5000],'hi':[5000,7000,10000,12500,15000]}
def peak(f,g):
    i=np.argmax(g)
    # Refine on log-frequency with quadratic interpolation, not response fit.
    x=np.log(f[i-1:i+2]); y=g[i-1:i+2]
    a,b,c=np.polyfit(x,y,2);return float(np.exp(-b/(2*a))),float(np.polyval([a,b,c],-b/(2*a)))
def main():
    jobs=[];out={}
    for label,overrides in PROFILES.items():
        s=replace(accepted_ac(),cap_overrides=tuple(overrides.items()))
        for k,z in [('flat',s),('filter',replace(s,filter_in=True))]:jobs.append((label,k,z))
        if label=='filter_tolerance_only':continue
        for b,fk in [('lo','lf'),('mid','mf'),('hi','hf')]:
            for i,nom in enumerate(F[b]):
                for gain in (2,12,-12):
                    jobs.append((label,f'{b}_{i}_{gain}',replace(s,**{b:gain,fk:i})))
    def run(job):
        label,k,s=job;_,_,f,h,op=ac(s,f'tolerance_screen/{label}/{k}',points=120);return (label,k),(f,h[:,0])
    with ThreadPoolExecutor(max_workers=4) as ex:
        for key,val in ex.map(run,jobs):out[key]=val
    rows=[]
    for label,overrides in PROFILES.items():
        f,flat=out[label,'flat'];bp=20*np.log10(abs(out[label,'filter'][1]/flat));bp-=np.interp(1000,f,bp);i=np.argmax(bp);lo=float(np.exp(np.interp(-3,bp[:i+1],np.log(f[:i+1]))));hi=float(np.exp(np.interp(-3,bp[i:][::-1],np.log(f[i:][::-1]))))
        row=dict(profile=label,overrides_F=overrides,filter_Hz=[lo,hi],filter_nominal_error_pct=[abs(lo/50-1)*100,abs(hi/15000-1)*100],peaks=[])
        if label!='filter_tolerance_only':
            for b in F:
                for i,nom in enumerate(F[b]):
                    for g in (2,12,-12):
                        h=out[label,f'{b}_{i}_{g}'][1];rel=20*np.log10(abs(h/flat));fp,pk=peak(f,np.sign(g)*rel)
                        row['peaks'].append(dict(band=b,nominal_Hz=nom,gain_dB=g,peak_Hz=fp,peak_dB=pk*np.sign(g),freq_error_pct=abs(fp/nom-1)*100))
            row['all_center_within5_count']=sum(p['freq_error_pct']<=5 for p in row['peaks'])
            row['max_freq_error_pct']=max(p['freq_error_pct'] for p in row['peaks'])
        rows.append(row);print(label,row['filter_Hz'],row.get('all_center_within5_count'),row.get('max_freq_error_pct'),flush=True)
    (EVID/'circuit_tolerance_screen.json').write_text(json.dumps(rows,indent=2)+'\n')
if __name__=='__main__':main()
