"""Causal stateful solver vs frozen exact periodic material law.
Independent flux waveform tests, no changes to accepted core parameters.
"""
from vintage_validation import field,small_slope,p,N,lib,ptr
from pathlib import Path
import ctypes as ct,subprocess,numpy as np,json,time
P=Path(__file__).parent
subprocess.run(['g++','-std=c++17','-O3','-shared','-fPIC',str(P/'ap2503_state_test.cpp'),'-o',str(P/'ap2503_state_test.so')],check=True)
dll=ct.CDLL(str(P/'ap2503_state_test.so'));dll.stream_core.argtypes=[ptr,ct.c_int,ct.c_double,ct.c_int,ptr,ptr,ptr];dll.stream_core.restype=ct.c_int
rows=[]
for f in (20,50,100,1000,5000,10000):
    for Bp in (.015,.1,.5,1.25):
        for bias in (0.,.025):
            theta=np.arange(N)*2*np.pi/N
            b=np.ascontiguousarray(bias+Bp*(.92*np.sin(theta)+.08*np.sin(3*theta+.2)))
            # Ensure slowest relaxation is fully settled. Repeat minimum 16 cycles.
            cycles=max(16,int(np.ceil(15*max(p['relaxation_tau_s'])*f)))
            # Avoid needless huge work for high-rate tests: relaxation poles
            # with zero/negligible weight have no impact; use active tau only.
            active=[t for t,w in zip(p['relaxation_tau_s'],p['relaxation_weights_A_m_T']) if w>1e-8]
            cycles=max(8,int(np.ceil(10*max(active,default=0)*f)))
            # Fixed point init via repeated periodic paths; not realtime workload.
            h=np.empty(N);i=np.empty(N);v=np.empty(N)
            start=time.perf_counter();ret=dll.stream_core(b,N,1/(f*N),cycles,h,i,v);elapsed=time.perf_counter()-start
            if ret:raise RuntimeError(ret)
            ref=field(b,f)+small_slope(p)*b
            err=100*np.linalg.norm(h-ref)/np.linalg.norm(ref)
            # Compare coherent harmonic vectors and magnetic cycle work.
            H=np.fft.rfft(h);R=np.fft.rfft(ref)
            hr=100*np.linalg.norm(H[2:21]-R[2:21])/max(np.linalg.norm(R[2:21]),1e-30)
            work=float(np.sum((h+np.roll(h,1))*.5*(b-np.roll(b,1))))
            rows.append(dict(f_Hz=f,B_peak_T=Bp,B_bias_T=bias,cycles=cycles,relative_field_RMS_error_pct=float(err),nonlinear_harmonics_relative_vector_error_pct=float(hr),cycle_HdB_J_m3=work))
            print(rows[-1],flush=True)
            (P/'full_evidence/ap2503_state_validation.json').write_text(json.dumps(rows,indent=2)+'\n')
