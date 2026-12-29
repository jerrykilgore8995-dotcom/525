import json,numpy as np
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from full_circuit import Settings
from full_measure import ac
from circuit_audit import response,magnetic
from transformer_profiles import equivalent
from electrolytic_loss import impedance,parameters
from bench import execute,control,read
from shelf_filter_audit import bpf_case
from pathlib import Path
P=Path(__file__).parent/'full_evidence'
def job(pair):
    label,s=pair
    try:
        _,_,f,h,op=ac(s,'refined_'+label,points=120)
        return dict(label=label,status='complete',load=s.load,**response(f,h[:,0]),drive_dc_V=float(op[2]),out_dc_V=float(op[1]))
    except Exception as e:return dict(label=label,status='failed',error=str(e))
def input_z():
    # CineMag datasheet specifies both halves series: 2:2, 600-class load.
    m=magnetic("cinemag_sample_3p2H")
    c='2:2 equivalent input impedance\n'+m.render()+'''Vin src 0 ac 1
Rsrc src drive 40
Xtf drive prim_mid prim_mid 0 out sec_mid sec_mid 0 EQ_AP2503
Rload out 0 604
'''
    d=P/'refined_cinemag_2to2'
    execute(d,c+control('ac dec 80 10 100000\nwrdata ac.dat v(drive) i(Vin) v(out)'),timeout=25)
    a=read(d,'ac.dat');f=a[:,0];z=(a[:,1]+1j*a[:,2])/-(a[:,3]+1j*a[:,4])
    return {'load_ohm':604,'source_ohm':40,'input_impedance_1k_ohm':float(np.interp(1000,f,abs(z))), 'datasheet_input_impedance_ohm':680}
if __name__=='__main__':
    j=[]
    for load in (600,10000):
        for name in ('fabio','cinemag_sample'):
            j.append((f'{name}_{load}',equivalent(load,name)))
        # nonlinear M6 branch linearization tested, not harmonic qualification.
        j.append((f'fabio_M6_{load}',equivalent(load,material=True)))
    # Exact +/-1% metal-film tolerance sensitivity, not a fitted gain.
    for ratio in (.99,1,1.01):
        for gain in (-12,12):
            j.append((f'lf_R27_{ratio}_{gain}',replace(equivalent(),lo=gain,lf=2,low_shelf=True,R27_Ohm=6340*ratio)))
    with ThreadPoolExecutor(max_workers=4) as p:
        rows=list(p.map(job,j))
    flat=np.load(P/'refined_fabio_600/complex_ac.npz')
    f=flat['f'];mask=(f>=20)&(f<=20000)
    for r in rows:
        if r['label'].startswith('lf_') and r['status']=='complete':
            a=np.load(P/('refined_'+r['label'])/'complex_ac.npz')
            if not np.array_equal(a['f'],f):raise ValueError("frequency grid mismatch")
            y=20*np.log10(abs(a['h'][:,0]/flat['h'][:,0]))
            r['relative_to_flat_min_dB']=float(y[mask].min())
            r['relative_to_flat_max_dB']=float(y[mask].max())
        print(r,flush=True)
    f=np.array([50,100,300,1000,3000,10000]);z=[dict(f_Hz=int(x),ESR_ohm=impedance(x).real,impedance_ohm=abs(impedance(x))) for x in f]
    result=dict(output_cases=rows,cap_parameters=parameters(),cap_loss=z,cinemag_impedance=input_z(),
                bandpass=[bpf_case(j,equivalent(),prefix="refined_bpf")
                          for j in (("nominal",1,1),("HP_plus20",1.2,1))])
    (P/'refined_equivalent.json').write_text(json.dumps(result,indent=2))
