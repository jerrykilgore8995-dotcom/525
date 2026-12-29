"""Fast screening using physical port impedance then native SPICE check.
The 100-stop nonlinear transient solver is separately a research candidate;
its DC/time-domain convergence must pass before production use.
"""
from vintage_validation import *
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from scipy.interpolate import interp1d
from vintage_core import VintageLinearization
def acjob(j):
    ld,L,state=j
    s=vintage(ld,L);m=s.magnetic
    s=replace(s,magnetic=VintageLinearization(m.L_H,m.K,m.Cp_F))
    if state=='low_shelf':s=replace(s,lo=12,lf=2,low_shelf=True)
    if state=='filter':s=replace(s,filter_in=True)
    try:
        _,_,f,h,op=ac(s,f'vintage_lin_{ld}_{L}_{state}',40);g=20*np.log10(abs(h[:,0]));g0=np.interp(1000,f,g);rel=g-g0
        sel=(f>=30)&(f<=20000);phase=np.unwrap(np.angle(h[:,0]))*180/np.pi
        return dict(load=ld,L_H=m.L_H,setting=state,status='complete',gain1k_dB=float(g0),max_abs_30Hz_20kHz_dB=float(max(abs(rel[sel]))),relative30_dB=float(np.interp(30,f,rel)),relative20k_dB=float(np.interp(20000,f,rel)),phase30_deg=float(np.interp(30,f,phase)),phase20k_deg=float(np.interp(20000,f,phase)),output_dc_V=float(op[1]),drive_dc_V=float(op[2]))
    except Exception as ex:return dict(status='failed',load=ld,L_H=m.L_H,setting=state,error=str(ex))
# Low-frequency port with measured copper and actual 1:n load.
# Ignore Cp only for initial screening below 200Hz. Confirm final selected
# conditions with native four-winding transfer including all parasitics.
def approx_transfer(m,f,rs,ratio,load):
    omega=2j*np.pi*f*np.arange(1,NH+1)
    ll=m.L_H*(1-m.K);nA=m.turns*m.area
    Rp=rs+m.Rprimary_Ohm+omega*ll
    Rl=(load+ratio*m.Rsecondary_Ohm+ratio*omega*ll)/(ratio*ratio)
    Reddy=nA*nA*12*m.resistivity/(m.lamination_m**2*m.area*m.path_m)
    Y=1/(omega*m.lm)+1/Reddy+1/Rp+1/Rl
    e=1/(Rp*Y); ei=-1/Y
    h=ratio*load/(load+ratio*m.Rsecondary_Ohm+ratio*omega*ll)
    return (e/(omega*nA),h*e,ei/(omega*nA),h*ei)
def perturb(m,f,lev,H):
    bs,ys,bi,yi=H
    a=.775*math.sqrt(2)*10**(lev/20)
    B=np.real(bs[0]*a*np.exp(2j*np.pi*np.arange(N)/N))
    if max(abs(B))>1.95:return None
    I=np.fft.rfft(field(B,f)*m.path_m/m.turns)/(N/2)
    y=ys[0]*a+yi[0]*I[1];ks=np.abs(yi[1:20]*I[2:21]/y)
    return 100*float(np.linalg.norm(ks))
def main():
    jobs=[(ld,L,state) for ld in (600,10000) for L in (None,.25) for state in ('flat','low_shelf','filter')]
    with ThreadPoolExecutor(max_workers=4) as pool:
        out=list(pool.map(acjob,jobs))
    (E/'vintage_linearized_ac.json').write_text(json.dumps(out,indent=2));print('AC',out,flush=True)
    m=vintage().magnetic
    # Broad candidate source / fixture / input level sweep, train at 12/20/50/100,
    # validate at 14/16/25/30/40/70/150. Unknown fixture must remain conditional.
    trains=[12,20,50,100]; idx=[int(np.where(fref==f)[0][0]) for f in trains]
    target=np.sqrt(lo[idx]*hi[idx]); candidates=[]
    # Flux scaling and source impedance are nuisance variables only; do not
    # modify fitted material law or gain ladder to match unknown JLM test.
    for ratio,load in ((1,75),(1,600),(2,600),(3,600),(3,10000)):
      for rs in (.1,10,40,75,150,300,600):
        tf0=[approx_transfer(m,f,rs,ratio,load) for f in trains]
        for lev in np.arange(0,31,2):
            vals=[perturb(m,f,float(lev),H) for f,H in zip(trains,tf0)]
            if any(v is None or v<=0 for v in vals):continue
            err=float(np.sqrt(np.mean((20*np.log10(np.array(vals)/target))**2)))
            candidates.append(dict(source_ohm=rs,ratio=ratio,load_ohm=load,input_dBu=int(lev),train_error_dB=err,train_THD_pct=vals))
    candidates.sort(key=lambda x:x['train_error_dB']);print('Best candidates',candidates[:6],flush=True)
    (E/'vintage_fixture_screen.json').write_text(json.dumps(candidates[:30],indent=2))
    best=candidates[0]; rows=[]
    for f,low,high in zip(fref,lo,hi):
        H=tf(m,float(f),best['source_ohm'],best['ratio'],best['load_ohm'])
        r=hb(m,float(f),best['input_dBu'],H);r.update(f_Hz=float(f),ref_min_pct=float(low),ref_max_pct=float(high),train=float(f) in trains)
        rows.append(r);print('JLM',r,flush=True)
        (E/'vintage_jlm_conditional.json').write_text(json.dumps(dict(fixture=best,rows=rows),indent=2))
    # Absolute reference standard native 1:3 600ohm output and known stimulus.
    rows=[]
    for f in (20,50,1000):
        H=tf(m,f,.1,3,600)
        for lev in (0,6,12,18):
            r=hb(m,f,lev,H);r.update(f_Hz=f,input_dBu=lev,source_ohm=.1,ratio=3,load_ohm=600);rows.append(r);print('specified',r,flush=True)
        (E/'vintage_specified_fixture.json').write_text(json.dumps(rows,indent=2))
if __name__=='__main__':main()
