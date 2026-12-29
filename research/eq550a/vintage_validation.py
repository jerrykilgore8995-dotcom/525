"""Native SPICE four-winding tests and periodic core-port harmonic balance."""
import json,math,numpy as np,ctypes as ct,subprocess
from pathlib import Path
from dataclasses import replace
from vintage_core import vintage,parameters,small_slope
from full_measure import ac
from model import transformer_fixture
from bench import execute,control,read,db
from scipy.optimize import least_squares
from scipy.signal import lfilter
P=Path(__file__).parent;E=P/'full_evidence'
p=parameters();K=np.array(p['reversible_knots_T']);R=np.array(p['stop_radii_T']);W=np.array(p['stop_weights_A_m_T']);S=np.array(p['reversible_tanh_scale_T']);SW=np.array(p['reversible_tanh_slopes_A_m_T']);KS=np.array(p['reversible_slopes']);T=np.array(p['relaxation_tau_s']);TW=np.array(p['relaxation_weights_A_m_T']);N=2048;NH=64
# Original digitized envelope; pixel y=526 zero, y=60 one percent.
# Avoid red clone; trace black/gray/cyan observed min/max. Width includes
# graph resolution; unknown drive, hookup, termination and analyzer residual.
points=np.array([(11,176,274),(12,258,347),(14,358,414),(16,408,444),(20,460,472),(25,483,488),(30,493,498),(40,501,506),(50,504,510),(70,508,514),(100,512,517),(150,514,520),(200,515,521),(300,517,522),(500,518,523),(1000,520,523)],float)
fref=points[:,0];lo=(526-points[:,2])/466;hi=(526-points[:,1])/466
# Compile native exact return-point solver (research bench).
libpath=P/'vintage_stop_solver.so'
if not libpath.exists() or libpath.stat().st_mtime<(P/'vintage_stop_solver.cpp').stat().st_mtime:
    subprocess.run(['g++','-O3','-shared','-fPIC',str(P/'vintage_stop_solver.cpp'),'-o',str(libpath)],check=True)
lib=ct.CDLL(str(libpath)); ptr=np.ctypeslib.ndpointer(dtype=np.float64,flags='C_CONTIGUOUS')
lib.stopfield.argtypes=[ptr,ct.c_int,ptr,ptr,ct.c_int,ptr,ptr,ct.c_int,ptr,ptr,ct.c_int,ptr,ptr,ct.c_int,ptr]
lib.stopfield.restype=None
G=np.array(p['field_knots_T']);GW=np.array(p['field_multiplier'])
def field(b,f):
    b=np.ascontiguousarray(b);a=abs(b);h=np.empty(len(b))
    lib.stopfield(b,len(b),R,W,len(R),K,KS,len(K),S,SW,len(S),G,GW,len(G),h)
    F=np.fft.rfft(b);o=2j*np.pi*f*np.arange(len(F))
    der=np.fft.irfft(o*F,n=N)
    rel=np.fft.irfft(F*np.sum((o[:,None]*T/(1+o[:,None]*T))*TW,axis=1),n=N)
    return h+rel+np.interp(a,p['viscosity_knots_T'],p['viscosity_A_s_m_T'])*der-small_slope(p)*b
def tf(m,f,rs,ratio,load):
    rows=[]
    for inj in (0,1):
        c=m.linear_render()+f'Iprobe corep p2 ac {inj}\n.ends EQ_AP2503\n'
        net='AP2503 vintage four winding port\n'+c+f'Vin src 0 ac {1-inj}\nRsrc src drive {rs}\n'+transformer_fixture(ratio,load)
        d=E/'vintage_transfer'/f'L{m.L_H:.5g}_{f}_{rs}_{ratio}_{load}_{inj}'
        execute(d,net+control(f'ac lin {NH} {f} {f*NH}\nwrdata ac.dat v(xtf.bflux) v(s0)'),timeout=25)
        a=read(d,'ac.dat'); rows.append((a[:,1]+1j*a[:,2],a[:,3]+1j*a[:,4]))
    return (*rows[0],*rows[1])
def hb(m,f,lev,H):
    bs,ys,bi,yi=H
    d=np.zeros(N//2+1,complex);d[1]=N/2*.775*math.sqrt(2)*10**(lev/20)
    bsrc=np.zeros_like(d);bsrc[1:NH+1]=d[1:NH+1]*bs
    bspec=bsrc.copy()
    for i in range(200):
        b=np.fft.irfft(bspec,n=N)
        if np.max(abs(b))>1.95:return dict(status='outside_material_domain',peak_B_T=float(max(abs(b))))
        I=np.fft.rfft(field(b,f)*m.path_m/m.turns)
        target=bsrc.copy();target[1:NH+1]+=bi*I[1:NH+1]
        err=np.max(abs(target-bspec))/(N/2*max(abs(b).max(),1e-12))
        if err<2e-8:break
        bspec+=.25*(target-bspec)
    else:return dict(status='not_converged',error=float(err))
    y=d.copy();y[1:NH+1]=d[1:NH+1]*ys+I[1:NH+1]*yi
    k=abs(y[2:21])/abs(y[1])
    return dict(status='complete',THD_pct=100*float(np.linalg.norm(k)),K2_dBc=db(k[0]),K3_dBc=db(k[1]),K5_dBc=db(k[3]),peak_B_T=float(max(abs(b))),output_dBu=db(abs(y[1])*2/N/math.sqrt(2)/.775),error=float(err))
def main():
    m=vintage().magnetic
    rows=[]
    for ld in (600,10000):
      for L in (None,.25):
        for state in ('flat','low_shelf','filter'):
          s=vintage(ld,L)
          if state=='low_shelf':s=replace(s,lo=12,lf=2,low_shelf=True)
          if state=='filter':s=replace(s,filter_in=True)
          lab=f'vintage_{ld}_{L}_{state}'
          try:
            _,_,f,h,op=ac(s,lab,points=40);g=20*np.log10(abs(h[:,0]));g0=np.interp(1000,f,g);rel=g-g0
            sel=(f>=30)&(f<=20000);phase=np.unwrap(np.angle(h[:,0]))*180/np.pi
            row=dict(load=ld,L_H=s.magnetic.L_H,setting=state,status='complete',gain1k_dB=float(g0),max_abs_30Hz_20kHz_dB=float(max(abs(rel[sel]))),relative30_dB=float(np.interp(30,f,rel)),relative20k_dB=float(np.interp(20000,f,rel)),phase30_deg=float(np.interp(30,f,phase)),phase20k_deg=float(np.interp(20000,f,phase)),output_dc_V=float(op[1]))
          except Exception as ex:row=dict(status='failed',load=ld,L_H=s.magnetic.L_H,setting=state,error=str(ex))
          rows.append(row);print(row,flush=True)
    (E/'vintage_full_ac.json').write_text(json.dumps(rows,indent=2))
    # Actual 1:3, 600-ohm (API service hookup), and 1:1, 75 ohm comparison.
    # Sweep stipulated conditions; only choose a conditional JLM fixture after
    # comparing training frequencies, never present it as a documented fixture.
    ref=[]
    for rs,ratio,ld in [(0.1,3,600),(40,3,600),(150,3,600),(40,1,600),(150,1,600),(40,1,75),(0.1,3,10000)]:
      for f in (12,20,30,50,100,200,1000):
        H=tf(m,f,rs,ratio,ld)
        for lev in (0,6,12,18,24):
          v=hb(m,f,lev,H);v.update(f_Hz=f,source_ohm=rs,ratio=ratio,load_ohm=ld,input_dBu=lev)
          ref.append(v)
        print(rs,ratio,ld,f,[(x['input_dBu'],round(x.get('THD_pct',-1),4)) for x in ref[-5:]],flush=True)
      (E/'vintage_jlm_conditions.json').write_text(json.dumps(ref,indent=2))
    o=dict(source='JLM vintage original trace envelope',readbacks=[dict(f_Hz=float(f),min_THD_pct=float(l),max_THD_pct=float(h),low_y=int(q[2]),high_y=int(q[1])) for f,l,h,q in zip(fref,lo,hi,points)])
    (E/'jlm_digitized.json').write_text(json.dumps(o,indent=2))
if __name__=='__main__':main()
