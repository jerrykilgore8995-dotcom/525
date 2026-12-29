"""Isolated physical 1:3 transformer streamed at 4x or 8x 44.1k.
Native SPICE + exact frozen periodic-core benchmark at identical frequency,
source/load and drive. All four R/L, capacitances, losses and core active.
"""
from vintage_validation import *
from pathlib import Path
import ctypes as ct,subprocess,numpy as np,time,json
P=Path(__file__).parent
subprocess.run(['g++','-std=c++17','-O3','-shared','-fPIC',str(P/'ap2503_windings_test.cpp'),'-o',str(P/'ap2503_windings_test.so')],check=True)
dll=ct.CDLL(str(P/'ap2503_windings_test.so'));iptr=np.ctypeslib.ndpointer(dtype=np.int32,flags='C_CONTIGUOUS')
dll.winding_stream.argtypes=[ptr,ct.c_int,ct.c_double,ct.c_double,ct.c_double,ptr,ptr,iptr];dll.winding_stream.restype=ct.c_int
m=vintage().magnetic;rows=[]
for oversampling in (4,8):
    fs=44100*oversampling
    for requested in (50,100):
        n=round(fs/requested);f=fs/n
        # Two output loads, 40Ω driver, nominal source +4dBu;
        # actual level is generated through the connected winding circuit.
        for load in (600,10000):
            lev=4;rs=40;H=tf(m,f,rs,3,load);ref=hb(m,f,lev,H)
            if ref['status']!='complete':raise RuntimeError(ref)
            warm=max(8,int(np.ceil(1.2*f)));count=(warm+4)*n;t0=np.arange(count)/fs
            a=np.ascontiguousarray(.775*10**(lev/20)*np.sqrt(2)*np.sin(2*np.pi*f*t0))
            y=np.empty(count);b=np.empty(count);its=np.empty(count,dtype=np.int32)
            start=time.perf_counter();ret=dll.winding_stream(a,count,fs,rs,load,y,b,its);elapsed=time.perf_counter()-start
            if ret:raise RuntimeError('stream failed')
            Y=np.fft.rfft(y[-4*n:])/(4*n);fund=Y[4];maxk=min(20,int(20000/f),(len(Y)-1)//4)
            k=np.array([abs(Y[4*i]/fund) for i in range(2,maxk+1)])
            out=db(abs(fund)*2/np.sqrt(2)/.775)
            row=dict(oversampling=oversampling,frequency_Hz=f,source_ohm=rs,load_ohm=load,output_dBu=out,reference_output_dBu=ref['output_dBu'],magnitude_error_pct=100*abs(10**((out-ref['output_dBu'])/20)-1),THD_20k_pct=100*float(np.linalg.norm(k)),periodic_reference_K2_K20_THD_pct=ref['THD_pct'],mean_Newton_iterations=float(np.mean(its)),max_Newton_iterations=int(max(its)),samples_per_second=float(count/elapsed),peak_B_T=float(max(abs(b[-4*n:]))),Bdc_T=float(np.mean(b[-4*n:])),K2_dBc=db(Y[8]/fund),K3_dBc=db(Y[12]/fund))
            rows.append(row);print(row,flush=True);(P/'full_evidence/ap2503_windings_settled.json').write_text(json.dumps(rows,indent=2)+'\n')
