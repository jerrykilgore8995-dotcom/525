"""Vintage 550A circuit building blocks, with explicit provenance gates.
No changes to the accepted DOA2520. No target-response filters.
The transformer is a measurement fixture, not a qualified nonlinear AP2503.
"""
from pathlib import Path
from dataclasses import dataclass
import sys
HERE=Path(__file__).resolve().parent
for p in (HERE.parent/'doa2520', HERE.parent/'doa2520-lab'):
    if (p/'build_model.py').exists():
        sys.path.insert(0,str(p)); break
from build_model import render_550a_reference

# Fairchild device cards (published 2N5088 datasheet and LTspice Fairchild 2N5210).
DEVICE_CARDS = """.model EQ_2N5088 NPN(Is=5.911f Xti=3 Eg=1.11 Vaf=62.37 Bf=1122 Ne=1.394 Ise=5.911f Ikf=14.92m Xtb=1.5 Br=1.271 Nc=2 Isc=0 Ikr=0 Rc=1.61 Cjc=4.017p Mjc=.3174 Vjc=.75 Fc=.5 Cje=4.973p Mje=.4146 Vje=.75 Tr=4.673n Tf=821.7p Itf=.35 Vtf=4 Xtf=7 Rb=10)
.model EQ_2N5087 PNP(Is=6.734f Xti=3 Eg=1.11 Vaf=45.7 Bf=254.1 Ne=1.741 Ise=6.734f Ikf=.1962 Xtb=1.5 Br=2.683 Nc=2 Isc=0 Ikr=0 Rc=1.67 Cjc=6.2p Mjc=.301 Vjc=.75 Fc=.5 Cje=7.5p Mje=.2861 Vje=.75 Tr=10.1n Tf=467.8p Itf=.17 Vtf=5 Xtf=8 Rb=10)
.model EQ_2N5210 NPN(Is=5.911f Xti=3 Eg=1.11 Vaf=62.37 Bf=809.9 Ne=1.358 Ise=5.911f Ikf=14.26m Xtb=1.5 Br=1.287 Nc=2 Isc=0 Ikr=0 Rc=1.61 Cjc=4.017p Mjc=.3174 Vjc=.75 Fc=.5 Cje=4.973p Mje=.4146 Vje=.75 Tr=4.68n Tf=820.9p Itf=.35 Vtf=4 Xtf=7 Rb=10)
"""
# Reference buffer redraw. Main drawing has per-stage component IDs and
# potentially per-stage variants; do not silently assign these values to all four.
BUFFER = """.subckt EQ_BUFFER inp out vp vn com
R3 vp rail 430
R4 rail q2c 39k
R7 rail q1b 36k
R2 q1b vn 2200
R1 q1e vn 200
R5 inp sense 1k
R6 sense com 2.2meg
C1 sense q1e 39p
Q2 vn sense q2c EQ_2N5087
Q3 rail q2c out EQ_2N5210
Q1 out q1b q1e EQ_2N5210
.ends EQ_BUFFER
"""
# The redraw has a PNP input symbol but labels it 2N5088 (NPN).
# Its negative-rail collector and emitter-to-upper-follower-base topology
# requires PNP. Use 2N5087 as a documented diagnostic hypothesis; the original
# Q2 part mark must be checked on a clearer drawing. Preserve literal variant.
BUFFER_LITERAL = BUFFER.replace("EQ_BUFFER", "EQ_BUFFER_REDRAW_LITERAL").replace(
    "Q2 vn sense q2c EQ_2N5087", "Q2 vn sense q2c EQ_2N5088")

@dataclass(frozen=True)
class MagneticFixture:
    # L and K REQUIRED rather than implying a calibrated original.
    L_H: float
    K: float
    Cp_F: float
    Rcore_Ohm: float | None = None
    Rprimary_Ohm: float = 6.8
    Rsecondary_Ohm: float = 6.7
    turns: int = 286
    def render(self):
        if not 0 < self.K < 1 or self.L_H <= 0 or self.Cp_F < 0:
            raise ValueError("invalid transformer fixture parameters")
        if self.Rcore_Ohm is not None and self.Rcore_Ohm <= 0:
            raise ValueError("passive loss resistance must be positive")
        l=[".subckt EQ_AP2503 p1 p2 s1a s1b s2a s2b s3a s3b"]
        pairs=[("p1","p2"),("s1a","s1b"),("s2a","s2b"),("s3a","s3b")]
        for i,(a,b) in enumerate(pairs):
            r=self.Rprimary_Ohm if i==0 else self.Rsecondary_Ohm
            l.extend([f"Rw{i} {a} w{i} {r} tc1=0.00393",f"Lw{i} w{i} {b} {self.L_H}"])
        for i in range(4):
            for j in range(i+1,4):
                l.append(f"K{i}{j} Lw{i} Lw{j} {self.K}")
        # Cp is the specified primary-to-secondary aggregate. Distributed
        # equally across the three secondary winding pairs and both ends.
        # Distribution is a bracket assumption, not original winding geometry.
        if self.Cp_F:
            for i in range(1,4):
                l.extend([f"Cpa{i} w0 w{i} {self.Cp_F/6}", f"Cpb{i} p2 s{i}b {self.Cp_F/6}"])
        if self.Rcore_Ohm is not None:
            l.append(f"Rcore w0 p2 {self.Rcore_Ohm}")
        l.append(".ends EQ_AP2503")
        return "\n".join(l)+"\n"

def library(magnetic=None, temp=25):
    parts=[render_550a_reference(temp)[0],DEVICE_CARDS,BUFFER,BUFFER_LITERAL]
    if magnetic is not None: parts.append(magnetic.render())
    return "\n".join(parts)

def transformer_fixture(ratio,load):
    """Diagnostic method; the installed 550A taps still require tracing."""
    if ratio not in (1,2,3) or load <= 0: raise ValueError("invalid load/ratio")
    # All starts (a) have positive polarity. Series-aiding ends; remaining
    # windings are open, with instrument reference purely for DC convergence.
    nodes=[]
    for i in range(3):
        a=f"s{i}" if i<ratio else f"open{i}a"
        b=("0" if i==ratio-1 else f"s{i+1}") if i<ratio else f"open{i}b"
        nodes.extend([a,b])
    lines=["Xtf drive 0 "+" ".join(nodes)+" EQ_AP2503", f"Rload s0 0 {load}"]
    for i in range(ratio,3): lines.append(f"Rref{i} open{i}b 0 1e9")
    return "\n".join(lines)+"\n"

def render_full_550a(*args,**kwargs):
    """Connected circuit research entry point; no claim of qualified magnetics."""
    from full_circuit import render
    return render(*args,**kwargs)

# Verified 613-759 high/low line input strapping. This is NOT a balanced input.
INPUT_PAD = """.subckt EQ_INPUT_PAD high low com
R1 high low 11k
R2 low com 7.5k
C44 low com 47p
.ends EQ_INPUT_PAD
"""
def bandpass(enabled, overrides=None):
    """Original S2 ladder. R99/R51 are inside the A6 buffer subcircuit.
    Nominal-value capacitors for topology/response only; actual dielectric
    and ESR have not yet been identified, so this is not distortion-qualified.
    """
    ov=overrides or {}
    values={name:ov.get(name,val) for name,val in (("C1",6.4e-6),("C2",.64e-6),("C3",.01e-6),("C4",.001e-6))}
    if min(values.values())<=0:raise ValueError("invalid S2 capacitor")
    lines=[".subckt EQ_BANDPASS inp out vp vn com",
           f"C1 inp n1 {values['C1']}", f"C2 n1 n2 {values['C2']}", "R13 n1 shunt 680",
           "R14 n2 shunt 6.8k", "R16 n2 n3 560",
           f"C3 n3 shunt {values['C3']}", "R17 n3 n4 5.6k",
           f"C4 n4 shunt {values['C4']}", "R15 shunt com 100k"]
    if enabled: lines.append("Vs2 shunt com 0")
    lines += ["Xa6 n4 out vp vn com EQ_BUFFER", ".ends EQ_BANDPASS"]
    return "\n".join(lines)+"\n"

def installed_output(coupling_F, high_level=True, load=600, esr_Ohm=None, leakage_Ohm=None, profile="nominal"):
    """Schematic-traced 2503 primary R/C branch and series secondary taps.
    C41 value and ESR must be provided by caller; no assumed physical value.
    Pins 2/3/4 = three-winding-section high, 1-section low, common low.
    Instrument load uses isolated secondary referenced at its low terminal.
    R106/C47 and R76 are part of full EQ feedback/trim; NOT part of this
    output-only test since they cannot be terminated without the switch matrix.
    """
    if coupling_F <=0 or load<=0 or (esr_Ohm is not None and esr_Ohm<=0): raise ValueError("invalid C41/load")
    cap="C41 drive primary "+str(coupling_F)
    if esr_Ohm is not None:
        cap=f"C41 drive c41r {coupling_F}\nRc41 c41r primary {esr_Ohm}"
    if leakage_Ohm is not None:
        if leakage_Ohm<=0:raise ValueError("invalid coupling leakage")
        cap+=f"\nRleak41 drive primary {leakage_Ohm}"
    if profile=="vishay-021-470":
        from electrolytic_loss import render,NOMINAL
        if coupling_F!=NOMINAL or esr_Ohm is not None or leakage_Ohm is not None:raise ValueError("Vishay profile requires 470uF and owns loss terms")
        cap=render("drive","primary")
    elif profile!="nominal":raise ValueError("unknown C41 profile")
    return f"""R104 drive primary 47
{cap}
Xtf primary 0 pin2 tap_middle tap_middle pin3 pin3 0 EQ_AP2503
Rload {'pin2' if high_level else 'pin3'} 0 {load}
"""

def doa_stage(ref):
    """A1/A2 confirmed feedback components; external inverse summing inputs
    still exposed to connect the actual switching matrix. Neither is a generic
    ideal op-amp. C37/C61 are nominal for topology until dielectric identified.
    """
    if ref=="A1": r,cap,rf,cf="R71",10e-12,"R78","C37"
    elif ref=="A2": r,cap,rf,cf="R72",22e-12,"R80","C61"
    else: raise ValueError(ref)
    return f""".subckt EQ_{ref} plus sense out vp vn com
X{ref} plus im out vp vn com trim DOA2520
{r} sense im 1k
{rf} out im 2.2meg
{cf} out im {cap}
.ends EQ_{ref}
"""
