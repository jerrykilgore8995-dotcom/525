"""Full nonlinear native transistor/audio path with iterated accepted core current.
Periodic waveform relaxation. Core response computed from actual native flux
each iteration; nonlinear material current is injected at the physical
magnetizing branch, not at output. No time-domain arbitrary-input claim.
"""
from vintage_validation import field,p,N,T,TW,small_slope
from vintage_core import VintageLinearization
from accepted_reference import accepted_ac
from coherent_fit import fit
from full_circuit import replace,render
from bench import execute,control,read,db
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np,json,math
from scipy.optimize import brentq
P=Path(__file__).parent/'full_evidence'
def periodic_flux(w,f):
    time=w[:,0];phase=np.arange(N)/N
    # average three whole aligned cycles immediately before endpoint
    end=math.floor(time[-1]*f+1e-7)
    return sum(np.interp((end-1-k+phase)/f,time,w[:,2]) for k in range(3))/3
def residual(b,f,m):
    # Native base already includes exact relaxed, linear loss branches;
    # subtract only those, retaining nonlinear inverse-stop memory, DC,
    # reversible field and flux-dependent viscosity correction.
    B=np.fft.rfft(b);o=2j*np.pi*f*np.arange(len(B))
    linrel=np.fft.irfft(B*np.sum((o[:,None]*T/(1+o[:,None]*T))*TW,axis=1),n=N)
    linvis=np.fft.irfft(B*o*p['viscosity_A_s_m_T'][0],n=N)
    I=(field(b,f)-linrel-linvis)*m.path_m/m.turns
    C=np.fft.rfft(I)/N
    return C[:33]
def injected(s,m,C,f,v):
    c=render(s,f'dc 0 ac 1 sin(0 {v} {f})')
    terms=[f'{C[0].real:.15g}']
    for k,q in enumerate(C[1:],1):
        w=2*np.pi*f*k
        terms.extend([f'({2*q.real:.15g})*cos({w:.15g}*time)',f'({-2*q.imag:.15g})*sin({w:.15g}*time)'])
    src='BcoreCorrection corep p2 I={'+ '+'.join(terms)+'}\n'
    return c.replace('.ends EQ_AP2503',src+'.ends EQ_AP2503',1)
def run(lev):
    f=1000;s=accepted_ac();m=s.magnetic
    name=f'flat_600_1000_{lev}'
    w=read(P/'accepted_dynamic'/name,'wave.dat')
    a=np.load(P/'accepted_2503_matrix/integration_600_flat/complex_ac.npz')
    gain=20*np.log10(abs(np.interp(f,a['f'],a['h'][:,0])))
    v=.775*10**((lev-gain)/20)*math.sqrt(2)
    # Small-signal native DC transfer of magnetizing current at actual port.
    op0=read(P/'vintage_connected_port/600_1000_0','op.dat')[0,1]
    op1=read(P/'vintage_connected_port/600_1000_1','op.dat')[0,1]
    dBdi=(op1-op0)/.0001
    def balanced_current(b,B0):
        a=b-b.mean()
        def root(x):return x-B0-dBdi*residual(a+x,f,m)[0].real
        lo=-1.95-min(a);hi=1.95-max(a)
        x=brentq(root,lo,hi,xtol=1e-10)
        return residual(a+x,f,m)
    b=periodic_flux(w,f);C=balanced_current(b,b.mean())
    hist=[]
    # Native transient warmup + recording identical to baseline. Validate
    # convergence using physical correction-current waveform residual.
    for it in range(4):
        d=P/'coupled_periodic'/f'dc_{lev}_{it}'
        try:
            execute(d,injected(s,m,C,f,v)+control('tran 2u 48m 40m 2u\nwrdata wave.dat v(pin2) v(xtf.bflux) v(drive)'),timeout=70)
            w=read(d,'wave.dat')
            if w[-1,0]<.048-1e-8:raise RuntimeError('incomplete transient')
            new=residual(periodic_flux(w,f),f,m)
            delta=float(np.linalg.norm(new-C)/max(np.linalg.norm(new),1e-30))
            z,thd,rms,_,_=fit(w[:,0],w[:,1],f);ii=w[:,0]<=w[-1,0]-3/f
            _,thd0,_,_,_=fit(w[ii,0],w[ii,1],f)
            row=dict(iteration=it,current_relative_residual=delta,current_RMS_A=float(np.sqrt(abs(C[0])**2+2*np.sum(abs(C[1:])**2))),THD_pct=thd,prior_window_THD_pct=thd0,output_dBu=db(abs(z[0])/math.sqrt(2)/.775),harmonics_dBc={str(k):db(z[k-1]/z[0]) for k in range(2,21)},peak_B_T=float(max(abs(w[:,2]))))
            hist.append(row);print(lev,row,flush=True)
            if delta<.01:return dict(status='converged_periodic_current',target_output_dBu=lev,iterations=hist)
            b=periodic_flux(w,f)
            # Recompute actual nonlinear electrical DC operating term from
            # latest native waveform, solve implicit DC magnetic equilibrium.
            nextC=balanced_current(b,b.mean()-dBdi*C[0].real)
            C=.3*C+.7*nextC
            C[0]=nextC[0]
        except Exception as e:return dict(status='failed',target_output_dBu=lev,iterations=hist,error=str(e))
    return dict(status='not_converged',target_output_dBu=lev,iterations=hist)
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=2) as e:
        rows=[]
        for r in e.map(run,[4,18]):
            rows.append(r);(P/'coupled_periodic_test.json').write_text(json.dumps(rows,indent=2)+'\n')
