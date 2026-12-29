"""Core-only fixed-step test at 44.1 kHz x4/x8/x16.
Compare in-band complex harmonics to finely sampled frozen material law.
No full EQ realtime-performance claim.
"""
from vintage_validation import *
from pathlib import Path
import ctypes as ct,math,time,json
from scipy.signal import resample
from vintage_core import vintage
P=Path(__file__).parent; m=vintage().magnetic
dll=ct.CDLL(str(P/'ap2503_state_test.so'));dll.stream_core.argtypes=[ptr,ct.c_int,ct.c_double,ct.c_int,ptr,ptr,ptr];dll.stream_core.restype=ct.c_int
out=[]
for os in (4,8,16):
    fs=44100*os
    for requested in (20,50,100,1000,5000,10000):
        n=round(fs/requested); f=fs/n; theta=np.arange(n)*2*np.pi/n
        for lev in (4,18):
            Bp=.775*10**(lev/20)*math.sqrt(2)/(3*m.turns*m.area*2*np.pi*f)
            bias=.015
            b=np.ascontiguousarray(bias+Bp*np.sin(theta));br=bias+Bp*np.sin(np.arange(N)*2*np.pi/N)
            ref=field(br,f)+small_slope(p)*br
            # Compare at identical time grid, only harmonics represented at
            # both sample rates. Absolute field includes DC magnetic bias.
            rr=resample(ref,n);h=np.empty(n);i=np.empty(n);v=np.empty(n)
            cy=max(8,int(np.ceil(10*max(T)*f)))
            t0=time.perf_counter();ret=dll.stream_core(b,n,1/fs,cy,h,i,v);elapsed=time.perf_counter()-t0
            if ret:raise RuntimeError(ret)
            H=np.fft.rfft(h)/n;Rr=np.fft.rfft(rr)/n;maxk=min(n//2-1,int(20000/f),20)
            acerr=100*abs(H[1]-Rr[1])/max(abs(Rr[1]),1e-30)
            # Normalize nonfundamental error to fundamental, avoid a huge
            # ratio when distortion is almost zero.
            kerr=100*np.linalg.norm(H[2:maxk+1]-Rr[2:maxk+1])/max(abs(Rr[1]),1e-30)
            out.append(dict(oversampling=os,test_frequency_Hz=f,target_output_dBu=lev,peak_AC_flux_T=Bp,complex_fundamental_error_pct=float(acerr),absolute_harmonic_vector_error_pct_of_ref_fundamental=float(kerr),core_trial_commit_samples_per_s=float(n*cy/elapsed/2)))
            print(out[-1],flush=True)
            (P/'full_evidence/ap2503_audio_rate.json').write_text(json.dumps(out,indent=2)+'\n')
