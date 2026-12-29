"""Independent reverse leakage, temperature and gain-current sensitivity.
No breakdown extrapolation is attempted: standard GP card lacks avalanche.
"""
import json
import numpy as np
from bench import HERE,execute,read,control
from fit_bc414c import dc,ac,noise
ROOT=HERE/'bc414c_independent_evidence'
def fixtures(card,temp,folder):
    deck=f"""BC414C independent component characterization
.model DUT {card}
.temp {temp}
.options reltol=1e-8 abstol=1e-16 gmin=1e-15
Vcb c 0 30
Vb b 0 0
Qcb c b e DUT
RopenE e 0 1e13
Veb cb 0 0
Vebias eb 0 4
Qeb cc cb eb DUT
RopenC cc 0 1e13
Vce ca 0 5
Vbe ba 0 .6
Qa ca ba 0 DUT
"""
    execute(folder,deck+control('op\nwrdata leakage.dat i(Vcb) i(Vebias)\ndc Vbe .15 1.18 .00025\nwrdata dc.dat v(ba) i(Vce) i(Vbe)'))
    leak=read(folder,'leakage.dat')[0,1:]
    a=read(folder,'dc.dat');ic=-a[:,2];ib=-a[:,3];q=np.array([10,25,48,100,200,500,1000,2000,5000,10000,20000,50000,100000])*1e-6
    return dict(temp_C=temp,ICBO_A=float(abs(leak[0])),IEBO_A=float(abs(leak[1])),IC_uA=(q*1e6).tolist(),beta=(q/np.interp(q,ic,ib)).tolist(),Vbe_V=np.interp(q,ic,a[:,1]).tolist())
def main():
    j=json.loads((HERE/'checkpoint3/bc414c-fit.json').read_text());results={}
    for name,k in [('raw','raw_card'),('fit','fit_card')]:
        results[name]=[fixtures(j[k],t,ROOT/f'{name}_{t}') for t in [0,25,50,75,150]]
    result={'source':'ITT 1972 p65 limits: ICBO <15nA at 25C and <5uA at 150C (VCB30V, emitter open); IEBO <15nA at 25C (VEB4V, collector open).','results':results,'notes':['Temperature sweep is simulated extrapolation, not independently validated except leakage maxima.','Potential open terminal modeled by 10 teraohm resistance; no avalanche model, no claim about breakdown.','Beta and Vbe at ~48uA are important for the 2520 pair. No measured intermediate curve, temperature beta curve, or junction thermal tracking is available.']}
    (HERE/'checkpoint3/independent-bc414c.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
