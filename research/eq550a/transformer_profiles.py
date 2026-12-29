"""Named, source-traceable working hardware equivalents, not an OEM fit.
Original scan / baseline remains Settings(). No assumed exact AP2503.
Use with complete connected circuit; no gain/phase correction table.
"""
from dataclasses import replace
from full_circuit import Settings
from model import MagneticFixture
from math import sqrt
from magnetic_material import M6Candidate

def equivalent(load=600, candidate="fabio", material=False):
    if candidate in ("vintage_linearized","vintage_core"):
        from vintage_core import vintage,vintage_linearized
        return (vintage_linearized if candidate=="vintage_linearized" else vintage)(load)
    l,r={"fabio":(1.3,8.8),"cinemag_sample":(3.2,18.5)}[candidate]
    base=Settings()
    old=base.magnetic
    lsc=old.L_H*(1-old.K**2) # retained unmeasured leakage hypothesis
    kwargs=dict(L_H=l,K=sqrt(1-lsc/l),Cp_F=old.Cp_F,
                Rprimary_Ohm=r,Rsecondary_Ohm=r)
    # Measured sample did not provide core material or adjacent coil DCR;
    # M6 is optional, explicitly experimental and not qualified saturation.
    m=M6Candidate(**kwargs) if material else MagneticFixture(**kwargs)
    return replace(base,load=load,magnetic=m,C41_F=470e-6,C41_profile="vishay-021-470")
