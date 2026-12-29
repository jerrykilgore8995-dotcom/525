"""Vishay 021 ASM 470uF/6.3V *limit-based* physical loss equivalent.
Related CAPI BT50 BOM part MAL202133471E3; NOT an identified vintage C41.
ESR at 100Hz and leakage use published maxima. Infer frequency-dependent
loss from rated ripple-current multipliers under equal dissipated power;
not a direct impedance or nonlinear dielectric measurement.
"""
import numpy as np
from scipy.optimize import nnls

F=np.array([50.,100.,300.,1000.,3000.,10000.])
RIPPLE=np.array([.95,1.,1.07,1.12,1.15,1.2])
NOMINAL=470e-6
LEAK=6.3/10e-6
ESR100=.850

def parameters():
    poles=np.geomspace(25,10000,32)
    x=np.column_stack([np.ones(len(F)),1/(1+(F[:,None]/poles)**2)])
    target=ESR100/RIPPLE**2
    r,_=nnls(x,target)
    branches=[(float(rk),float(1/(2*np.pi*pk*rk))) for rk,pk in zip(r[1:],poles) if rk>1e-10]
    def loss(f):
        return r[0]+sum(a/(1+2j*np.pi*f*a*c) for a,c in branches)
    # Set the measured *terminal* series capacitance to nominal at 100 Hz.
    bulk=1/(2*np.pi*100*(1/(2*np.pi*100*NOMINAL)+loss(100).imag))
    return float(r[0]),branches,float(bulk)

def impedance(f):
    r,branches,c=parameters()
    z=r+1/(2j*np.pi*f*c)+sum(a/(1+2j*np.pi*f*a*b) for a,b in branches)
    return 1/(1/z+1/LEAK)

def render(a,b):
    r,branches,c=parameters()
    nodes=[f'c41loss{i}' for i in range(len(branches)+1)]
    lines=[f'C41 {a} {nodes[0]} {c:.12g}']
    for k,(rk,ck) in enumerate(branches):
        lines.extend([f'Rc41loss{k} {nodes[k]} {nodes[k+1]} {rk:.12g}',
                      f'Cc41loss{k} {nodes[k]} {nodes[k+1]} {ck:.12g}'])
    lines.append(f'Rc41floor {nodes[-1]} {b} {r:.12g}' if r>1e-10 else f'Vc41floor {nodes[-1]} {b} 0')
    lines.append(f'Rleak41 {a} {b} {LEAK:.12g}')
    return '\n'.join(lines)

if __name__=='__main__':
    print(parameters())
    for f in F:print(f,impedance(f),abs(impedance(f)))
