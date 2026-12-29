"""Original API published electrical envelope, 30Hz–20kHz ±0.5 dB,
rated maximum +30dBm. Source not specified in catalog; bracket low Rs.
"""
from vintage_fast_validation import *
from concurrent.futures import ThreadPoolExecutor
m=vintage().magnetic
ml=VintageLinearization(m.L_H,m.K,m.Cp_F)
jobs=[(rs,n,l) for rs in (.1,6.8) for n,l in ((1,75),(2,300),(3,600))]
def job(x):
    rs,n,l=x;d=E/'vintage_api_spec'/f'{rs}_{n}_{l}'
    net='Original rated winding hookup\n'+ml.render()+f'Vin src 0 ac 1\nRsrc src drive {rs}\n'+transformer_fixture(n,l)
    execute(d,net+control('ac dec 100 10 100k\nwrdata ac.dat v(s0)'),timeout=20)
    a=read(d,'ac.dat');f=a[:,0];h=a[:,1]+1j*a[:,2];g=20*np.log10(abs(h));ref=np.interp(1000,f,g);g-=ref
    fi=np.geomspace(30,20000,2000);gi=np.interp(np.log(fi),np.log(f),g)
    return dict(source_ohm=rs,ratio=n,load_ohm=l,max_abs_30_20k_dB=float(max(abs(gi))),gain_1k_dB=float(ref),gain_30_relative_dB=float(gi[0]),gain_20k_relative_dB=float(gi[-1]),phase_30_deg=float(np.interp(30,f,np.unwrap(np.angle(h))*180/np.pi)),phase_20k_deg=float(np.interp(20000,f,np.unwrap(np.angle(h))*180/np.pi)))
with ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(job,jobs))
# +30dBm = +30dBu only for 600 ohm; verify the 1:3 tap capable of
# the published nominal level in an isolated winding, not amplifier clipping.
H=tf(m,30,.1,3,600);lev=30-db(abs(H[1][0]))
r=hb(m,30,lev,H);r.update(input_dBu=lev,f_Hz=30,ratio=3,source_ohm=.1,load_ohm=600)
o=dict(linear=rows,rated_level_30Hz=r);(E/'vintage_api_spec.json').write_text(json.dumps(o,indent=2));print(o,flush=True)
