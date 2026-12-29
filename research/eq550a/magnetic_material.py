"""Experimental measured-material core, NOT AP2503-qualified.
Cleveland-Cliffs CARLITE M-6 DC virgin curve, digitized p21. DC curve is not
a measured minor-loop/anhysteretic law. This branch is a reversible sensitivity
candidate only; it is deliberately not the default transformer. No fitted EQ
response, no invented saturation polynomial, no asserted hysteresis.
"""
from dataclasses import dataclass
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
from model import MagneticFixture
from math import pi
MU0=4e-7*pi
@dataclass(frozen=True)
class M6Candidate(MagneticFixture):
    # EI625 5/8-inch stack and about 300 turns are reported for DIY 2503
    # reproductions. The magnetic path length and effective area are geometry
    # approximations, not measured on the particular vintage hardware.
    tongue_m: float=.625*.0254
    stack_m: float=.625*.0254
    path_m: float=.10
    stacking: float=.972
    lamination_m: float=.00035
    resistivity: float=51e-8
    eddy_loss: bool=True
    nonlinear: bool=True
    @property
    def area(self):return self.tongue_m*self.stack_m*self.stacking
    @property
    def lm(self):return self.L_H*self.K
    def parameters(self):
        a=np.loadtxt(Path(__file__).parent/'m6_virgin_curve.csv',delimiter=',',skiprows=1)
        B=np.r_[0,a[:,0]];H=np.r_[0,a[:,1]]
        spl=PchipInterpolator(B,H)
        slope=float(spl.derivative()(0))
        g=MU0*(self.turns**2*self.area/self.lm-self.path_m*slope)
        if g<0:raise ValueError('reported L cannot be obtained with this specimen geometry and positive gap')
        Reddy=(self.turns*self.area)**2*12*self.resistivity/(self.lamination_m**2*self.area*self.path_m)
        return B,H,spl,slope,g,Reddy
    def render(self):
        B,H,spl,slope,g,Reddy=self.parameters()
        # Represent common magnetizing flux separately from winding leakage.
        # Four equal coils with copper DCR and series leakage; exact low-frequency
        # inductance matrix Lself=L_H, mutual=L_H*K using unity dependent sources.
        ll=self.L_H*(1-self.K);scale=self.lm/(self.turns*self.area)
        l=['.subckt EQ_AP2503 p1 p2 s1a s1b s2a s2b s3a s3b',
           f'Rw0 p1 w0 {self.Rprimary_Ohm} tc1=.00393',f'Ll0 w0 corep {ll:.12g}',
           'Vmag corep m 0',f'Lmag m p2 {self.lm:.12g}',f'Hflux bflux 0 Vmag {scale:.12g}']
        for i in range(1,4):
            l+= [f'Rw{i} s{i}a w{i} {self.Rsecondary_Ohm} tc1=.00393',
                 f'Ll{i} w{i} e{i} {ll:.12g}',f'Ew{i} e{i} s{i}b corep p2 1',f'Fw{i} corep p2 Ew{i} -1']
            if self.Cp_F:l += [f'Cpa{i} w0 w{i} {self.Cp_F/6:.12g}',f'Cpb{i} p2 s{i}b {self.Cp_F/6:.12g}']
        if self.nonlinear:
            # PCHIP is shape-preserving C1 interpolation of digitized H(B).
            # Extrapolate beyond final data slope, not an arbitrary cubic.
            tail=f'({H[-1]:.12g}+{float(spl.derivative()(B[-1])):.12g}*(x-{B[-1]:.12g}))'
            for k in reversed(range(len(B)-1)):
                c0,c1,c2,c3=spl.c[:,k];dx=f'(x-{B[k]:.12g})'
                val=f'((({c0:.12g}*{dx}+({c1:.12g}))*{dx}+({c2:.12g}))*{dx}+({c3:.12g}))'
                tail=f'ternary_fcn(x<{B[k+1]:.12g},{val},{tail})'
            l += [f'.func M6H(x) {tail}',
                  f'Bmaterial corep p2 I={{ {self.path_m/self.turns:.12g}*(sgn(v(bflux))*M6H(abs(v(bflux)))-{slope:.12g}*v(bflux)) }}']
        if self.eddy_loss:l.append(f'Reddy corep p2 {Reddy:.12g}')
        if self.Rcore_Ohm is not None:l.append(f'Rcore corep p2 {self.Rcore_Ohm}')
        l+=['.ends EQ_AP2503']
        return '\n'.join(l)+'\n'
