from circuit_tolerance_screen import *
p=PROFILES['physical_candidate']
# Remaining HF detents with explicit 10% tolerance bound. No new circuit elements.
profiles={
'selected_1':dict(p,C45=1.07e-9,C50=1.07e-9,C32=297e-12,C47=297e-12,C33=351e-12,C48=351e-12,C34=660e-12,C49=660e-12,C31=.98e-9,C46=.98e-9),
'selected_2':dict(p,C45=1.065e-9,C50=1.065e-9,C32=297e-12,C47=297e-12,C33=351e-12,C48=351e-12,C34=646e-12,C49=646e-12,C31=.98e-9,C46=.98e-9),
'selected_3':dict(p,C45=1.075e-9,C50=1.075e-9,C32=297e-12,C47=297e-12,C33=351e-12,C48=351e-12,C34=646e-12,C49=646e-12,C31=.98e-9,C46=.98e-9),
}
jobs=[(l,i,g,replace(accepted_ac(),cap_overrides=tuple(ov.items()),hi=g,hf=i)) for l,ov in profiles.items() for i in range(5) for g in (2,12,-12)]
def run(job):
    l,i,g,s=job
    _,_,f,h,op=ac(s,f'tolerance_hf/{l}/{i}_{g}',points=120)
    _,_,ff,flat,op=ac(replace(s,hi=0),f'tolerance_hf/{l}/flat_{i}_{g}',points=120)
    fp,pk=peak(f,np.sign(g)*20*np.log10(abs(h[:,0]/flat[:,0])));return dict(profile=l,nominal_Hz=F['hi'][i],gain_dB=g,peak_Hz=fp,peak_dB=pk*np.sign(g),error_pct=abs(fp/F['hi'][i]-1)*100)
with ThreadPoolExecutor(max_workers=4) as ex: rows=list(ex.map(run,jobs))
o=[]
for l,p in profiles.items():
    a=[x for x in rows if x['profile']==l];out=dict(profile=l,overrides_F=p,within5=sum(x['error_pct']<=5 for x in a),max_freq_error_pct=max(x['error_pct'] for x in a),rows=a)
    print(l,out['within5'],out['max_freq_error_pct'],flush=True);o.append(out)
(EVID/'tolerance_hf_check.json').write_text(json.dumps(o,indent=2)+'\n')
