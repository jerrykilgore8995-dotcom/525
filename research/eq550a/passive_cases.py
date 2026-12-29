"""Compare manufacturer limit-loss candidate against the unmodified nominal network."""
import json
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from full_measure import ac,EVID
from full_circuit import *
from film_loss import profile
def run():
    jobs=[('flat',Settings()),('lo_2_12',Settings(lo=12)),('mid_2_12',Settings(mid=12)),('hi_2_12',Settings(hi=12)),('lo_shelf_2_12',Settings(lo=12,low_shelf=True)),('hi_shelf_2_12',Settings(hi=12,high_shelf=True))]
    rows=[]
    for name,s in jobs:
        _,_,f,h,_=ac(replace(s,passive_profile='pet-sl0-limit'),"loss_"+name)
        ref=np.load(EVID/name/'complex_ac.npz');assert np.allclose(f,ref['f'])
        delta=20*np.log10(abs(h[:,0]/ref['h'][:,0]));mask=(f>=20)&(f<=20000)
        rows.append(dict(label=name,max_abs_change_20_20k_dB=float(np.max(abs(delta[mask]))),change_1k_dB=float(np.interp(1000,f,delta))))
    (EVID/'passive_loss_candidate.json').write_text(json.dumps(dict(profile="TDK B32520-529 limit and Vishay SL0 limit",fits={k:profile(k) for k in ('small','medium')},rows=rows),indent=2)+"\n")
    print(rows)
if __name__=="__main__":run()
