"""TDK B32520–B32529 PET *datasheet-limit* candidate, not vintage identity.

Upper limits are not sample measurements. Network uses a positive Debye
relaxation spectrum and electrode series resistance inferred from published
DF(f), no invented voltage nonlinearity. Leakage is the 100V min limit.
The source BOM of CAPI BT50 documents PET parts but is a different design.
"""
from functools import lru_cache
from math import pi
import numpy as np
from model import HERE  # initializes path to prior component models
from ceramic_models import fit_loss,render_cap
DF_DATA={ "small":([1e3,1e4,1e5],[.008,.015,.030]),
          "medium":([1e3,1e4],[.008,.015])}
@lru_cache(None)
def profile(group):
    f,df=DF_DATA[group]
    return fit_loss(f,df)
def pet(name,a,b,C):
    group="small" if C<=.1e-6 else "medium"
    p=profile(group)
    fc=np.array(p["relaxation_Hz"]);ratio=np.array(p["ratio_to_fast_C"])
    s=2j*pi*1000;tau=1/(2*pi*fc);rc=p["series_R_times_fast_C_s"]
    y0=s*(1+np.sum(ratio/(1+s*tau)))
    # Normalize terminal susceptance to the stated 1kHz capacitance.
    yn=1/(1/y0+rc);cfast=C/(yn.imag/(2*pi*1000))
    x=name+"_pet";lines=[f"R{name}_electrode {a} {x} {max(rc/cfast,1e-9):.12g}",f"{name}_fast {x} {b} {cfast:.12g}"]
    for i,(f,r) in enumerate(zip(fc,ratio)):
        cc=cfast*r;node=f"{name}_relax{i}"
        lines.extend([f"R{name}_relax{i} {x} {node} {1/(2*pi*f*cc):.12g}",f"{name}_relax{i} {node} {b} {cc:.12g}"])
    # 100V class minimum delivered R, or RC product for larger part.
    leak=3.75e9 if C<=.33e-6 else 1250/C
    lines.append(f"R{name}_insulation {a} {b} {leak:.12g}")
    return "\n".join(lines)
def candidate(name,a,b,C,temp=25):
    if C>=1e-9:return pet(name,a,b,C)
    # Source-specific class 1 SL0 model from existing reference library.
    # The actual historical dielectric remains unknown.
    return "\n".join(render_cap(name,a,b,C,temp,"SL0-limit",nonlinear=False))
