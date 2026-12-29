"""Periodic nonlinear four-winding circuit harmonic-balance evaluation.
The linear transfer from native SPICE has all four DCR/leakage/C matrix,
ideal winding coupling, load and eddy resistance. A periodic physical MMF
state current is injected into that same core port. No isolated waveshaper.
Symmetric AC cycles only, no DC bias, no claim of broadband runtime solver.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import ctypes as ct,numpy as np,json,math
from scipy.interpolate import PchipInterpolator
from transformer_profiles import equivalent
from ja_spice import JACandidate
from magnetic_material import MU0
from fit_ja import build
from bench import execute,control,read,db
P=Path(__file__).parent
E=P/'full_evidence'
N=4096;NH=128
JA=np.array(list(json.loads((E/'ja_material_fit.json').read_text())['parameters'].values()))
M=np.loadtxt(P/'m6_virgin_curve.csv',skiprows=1,delimiter=',');virgin=PchipInterpolator(np.r_[0,M[:,0]],np.r_[0,M[:,1]])
LIB=build();PTR=np.ctypeslib.ndpointer(dtype=np.float64,flags='C_CONTIGUOUS')
LIB.ja_wave.argtypes=[PTR,PTR,ct.c_int,ct.c_int,PTR];LIB.ja_wave.restype=ct.c_int
def get_transfer(name,rs,f):
    m0=equivalent(candidate=name).magnetic
    m=JACandidate(L_H=m0.L_H,K=m0.K,Cp_F=m0.Cp_F,Rprimary_Ohm=m0.Rprimary_Ohm,Rsecondary_Ohm=m0.Rsecondary_Ohm)
    l=m.render().splitlines()
    l=[s for s in l if not s.startswith(('.func JA','CHstate','RHreference','BHstate','Bmaterial'))]
    c='\n'.join(l)
    def run(inj):
        net='Quadfilar core-port transfer\n'+c.replace('.ends EQ_AP2503',f'Iinject corep p2 ac {int(inj)}\n.ends EQ_AP2503')+f'\nVin src 0 ac {int(not inj)}\nRsrc src drive {rs}\nXtf drive prim_mid prim_mid 0 out sec_mid sec_mid 0 EQ_AP2503\nRload out 0 604\n'
        d=E/'hb_transfer'/f'{name}_{rs}_{f}_{inj}'
        execute(d,net+control(f'ac lin {NH} {f} {f*NH}\nwrdata ac.dat v(xtf.bflux) v(out)'),timeout=25)
        a=read(d,'ac.dat')
        return a[:,1]+1j*a[:,2],a[:,3]+1j*a[:,4]
    return m,*run(False),*run(True)

def law(B,bspec,f,mode,m):
    if mode=='linear':return np.zeros(N)
    if mode=='virgin':
        slope=virgin.derivative()(0)
        H=np.sign(B)*virgin(np.minimum(abs(B),1.95))
        # same final point tangent continuation as native material candidate
        H+=np.sign(B)*np.maximum(abs(B)-1.95,0)*virgin.derivative()(1.95)
    else:
        ms,a,k,c,alpha=JA;rev=c*ms/(3*a);slope=1/(MU0*(1+rev/(1-alpha*rev)))
        H=np.zeros(N);ret=LIB.ja_wave(JA,np.ascontiguousarray(B),N,12,H)
        if ret:raise ValueError('JA state invalid')
        if mode=='ja_dynamic':
            d=json.loads((E/'m6_dynamic_loss.json').read_text())
            v=np.fft.irfft(bspec*1j*2*np.pi*f*np.arange(len(bspec)),n=N)
            eta=np.interp(abs(B),d['knots_B_T'],d['eta'])
            H+=eta*np.sign(v)*np.sqrt(abs(v))
    return m.path_m/m.turns*(H-slope*B)

def case(job):
    name,rs,f,lev,mode,tf=job;m,bs,ys,bi,yi=tf
    try:
        # core/source = cos phasor, numpy FFT coefficients
        drive=np.zeros(N//2+1,complex);drive[1]=N/2*.775*math.sqrt(2)*10**(lev/20)
        bsrc=np.zeros_like(drive);bsrc[1:NH+1]=drive[1:NH+1]*bs
        bspec=bsrc.copy();error=0
        for it in range(200):
            b=np.fft.irfft(bspec,n=N)
            if max(abs(b))>2.5:raise ValueError('outside measured material domain')
            I=law(b,bspec,f,mode,m)
            ispec=np.fft.rfft(I)
            target=bsrc.copy();target[1:NH+1]+=bi*ispec[1:NH+1]
            error=np.max(abs(target-bspec))/(N/2)/max(abs(b).max(),1e-12)
            if error<1e-9:break
            bspec+=.15*(target-bspec)
        if error>=1e-9:raise ValueError(f'did not converge: {error}')
        yspec=drive.copy();yspec[1:NH+1]=ys*drive[1:NH+1]+yi*ispec[1:NH+1]
        ks=abs(yspec[2:21])/abs(yspec[1])
        return dict(candidate=name,source_ohm=rs,load_ohm=604,f_Hz=f,input_dBu=lev,model=mode,status='complete',THD_pct=float(100*np.linalg.norm(ks)),K2_dBc=db(ks[0]),K3_dBc=db(ks[1]),output_dBu=db(abs(yspec[1])*2/N/math.sqrt(2)/.775),peak_B_T=float(max(abs(b))),iterations=it+1,error=error,harmonics_dBc={str(i):db(k) for i,k in enumerate(ks,2)})
    except Exception as e:return dict(candidate=name,source_ohm=rs,load_ohm=604,f_Hz=f,input_dBu=lev,model=mode,status='failed',error=str(e))
def main():
 rows=[]
 for name in ('fabio','cinemag_sample'):
  for rs in (40,150):
   for f in (20,50,1000):
    tf=get_transfer(name,rs,f)
    # Only fit material tests; these are solely independent audio checks.
    for lev in (0,14,28) if f<1000 else (0,):
     for mode in ('linear','virgin','ja','ja_dynamic'):
      # For the CineMag 3.2H and assumed geometry, original virgin model's
      # inferred effective gap is negative; do not run that material combination.
      if name=='cinemag_sample' and mode=='virgin':continue
      r=case((name,rs,f,lev,mode,tf));rows.append(r)
      print(name,rs,f,lev,mode,r.get('THD_pct'),r['status'],r.get('error'),flush=True)
      (E/'xf_harmonic_balance.json').write_text(json.dumps(rows,indent=2))
if __name__=='__main__':main()
