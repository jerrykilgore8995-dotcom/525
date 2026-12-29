"""Working transcription of 613-759, original 550A. Native flat netlist.

This is an electrically connected circuit, not a curve-fitting/biquad model.
Scan-read values and ambiguous scan readings are recorded in TRACE_NOTES.md.
Magnetics and dielectric data are still sensitivity models; no match claim.
"""
from dataclasses import dataclass, replace
from pathlib import Path
from model import library, MagneticFixture, INPUT_PAD, bandpass, installed_output, doa_stage
from switch_decks import a_deck,b_deck,A_DECKS,B_DECKS,LF_BANKS

# The original nominal values read from both scans. The first and last nominal 1 nF components are not a transcription
# duplication: the shorting wafer accumulates capacitors as frequency falls.
# Last digit of the old scan is still subject to independent verification.
HF_BANKS={
 "S9A":[("C31",1e-9),("C34",680e-12),("C33",390e-12),("C32",330e-12),("C45",1.0e-9)],
 "S9B":[("C46",1e-9),("C49",680e-12),("C48",390e-12),("C47",330e-12),("C50",1.0e-9)],
 "S9C":[("C51",1.8e-9),("C52",1.5e-9),("C53",680e-12),("C54",470e-12),("C55",2.2e-9)],
}
# Bottom-to-top resistor order: contact 1--2, 2--3, 3--4, 4--5.
C_DECKS={
 "S6C":[("R26",2550),("R25",3920),("R24",4420),("R23",9310)],
 "S8C":[("R46",2740),("R45",3830),("R44",5360),("R43",8060)],
}
MF_BANK=[("C21","C22",.022e-6),("C23","C24",.01e-6),("C25","C26",.0056e-6),
         ("C27","C28",.0022e-6),("C29","C30",.0033e-6)]
# Candidate reading of C27's resistor, R27; use physical value read from scan,
# not an audio-fit resistance. R27 and C45/C50 need better image corroboration.
R27_SCAN=6340
# The number of the MF 10k neutral feed is indistinct, use functional label.
# GI 1N4001 card from publicly distributed LTspice device library; its use is a
# candidate for CR1/CR2 because the scan has no diode part number.
RECTIFIER_CARD=".model EQ_GI1N4001 D(Is=14.11n N=1.984 Rs=33.89m Ikf=94.81 Xti=3 Eg=1.11 Cjo=25.89p M=.44 Vj=.3245 Fc=.5 BV=75 Ibv=10u Tt=5.7u)"
GAIN_POS={-12:1,-9:2,-6:3,-4:4,-2:5,0:6,2:7,4:8,6:9,9:10,12:11}

@dataclass(frozen=True)
class Settings:
    lo: int=0
    mid: int=0
    hi: int=0
    # Print-order indexes, 0 at top of bank drawing (lowest frequency).
    # Contact arc connects selected contact AND all lower print contacts.
    lf: int=2
    mf: int=2
    hf: int=2
    low_shelf: bool=False
    high_shelf: bool=False
    eq_in: bool=True
    filter_in: bool=False
    input_high: bool=True
    output_high: bool=True
    load: float=600
    source_ohm: float=150
    external_rail: float=15
    supply_diodes: bool=True
    trim_R: float|None=None
    C41_profile: str="nominal"
    C41_F: float=500e-6  # diagnostic candidate; exact marking unresolved
    C41_ESR_Ohm: float|None=None
    C41_leakage_Ohm: float|None=None
    R27_Ohm: float=R27_SCAN
    MF_neutral_R: float=10e3
    magnetic: MagneticFixture=MagneticFixture(.25,.9999,8.1e-9)
    # Empty dict of overrides not mutable: pairs refer to scan-labeled values.
    cap_overrides: tuple=()
    passive_profile: str="nominal" # optional separately documented loss candidate
    temp: float=25
    method: str="gear"
    def validate(self):
        if any(x not in GAIN_POS for x in (self.lo,self.mid,self.hi)):raise ValueError("gain must be 0, ±2, ±4, ±6, ±9, ±12")
        if any(x not in range(5) for x in (self.lf,self.mf,self.hf)):raise ValueError("frequency print index 0..4")
        if min(self.load,self.source_ohm,self.C41_F,self.external_rail,self.R27_Ohm,self.MF_neutral_R)<=0:raise ValueError("invalid physical value")
        if self.passive_profile not in ("nominal","pet-sl0-limit"):raise ValueError("unknown passive profile")
        if self.trim_R is not None and self.trim_R<0:raise ValueError("negative trim resistor")

def folded_deck(name,pos):
    # S6C/S8C folded mirrored decks, like B deck with different physical R.
    lines=[f".subckt {name}_{pos} p1 p5 w"]
    for j,(r,val) in enumerate(C_DECKS[name],1):lines.append(f"{r} p{j} p{j+1} {val}")
    if pos!=6:lines.append(f"Vcontact w p{min(pos,12-pos)} 0")
    else:lines.append("Ropen w p1 1e12")
    lines.append(f".ends {name}_{pos}")
    return "\n".join(lines)+"\n"

def eq_cap(c,a,b,value,profile,temp):
    if profile=="nominal":return f"{c} {a} {b} {value}"
    from film_loss import candidate
    return candidate(c,a,b,value,temp)

def physical_cap_bank(name,index,overrides,profile="nominal",temp=25):
    bank=(LF_BANKS|HF_BANKS)[name]
    lines=[f".subckt {name}_{index} rail w"]
    for i,(c,value) in enumerate(bank):
        value=overrides.get(c,value)
        lines.append(eq_cap(c,"rail",f"p{i}",value,profile,temp))
        if i>=index:lines.append(f"Vcontact{i} w p{i} 0")
        else:lines.append(f"Ropen{i} rail p{i} 1e12")
    lines.append(f".ends {name}_{index}")
    return "\n".join(lines)+"\n"

def mid_bank(index,overrides,profile="nominal",temp=25):
    lines=[f".subckt S11_{index} aw bw rail"]
    for i,(ca,cb,val) in enumerate(MF_BANK):
        lines.extend([eq_cap(ca,"rail",f"a{i}",overrides.get(ca,val),profile,temp),eq_cap(cb,"rail",f"b{i}",overrides.get(cb,val),profile,temp)])
        if i>=index:lines.extend([f"Va{i} aw a{i} 0",f"Vb{i} bw b{i} 0"])
        else:lines.extend([f"Ropa{i} rail a{i} 1e12",f"Ropb{i} rail b{i} 1e12"])
    return "\n".join(lines+[".ends S11_"+str(index)])+"\n"

def wire_de(name,pos,bus,cut,boost):
    # Rotary shorting segments D/E (MF C/D) select one source depending on
    # which half of the gain rotation is selected. Center is gap. These are
    # fixed switches for analysis; no invented gain interpolation.
    return f"V{name} {bus} {cut if pos<6 else boost} 0\n" if pos!=6 else f"R{name}open {bus} 0 1e12\n"

def render(settings=Settings(), vin_expression="dc 0 ac 1", include_controls=True):
    s=settings;s.validate();ov=dict(s.cap_overrides)
    lp,mp,hp=[GAIN_POS[x] for x in [s.lo,s.mid,s.hi]]
    libs=[library(s.magnetic,s.temp),INPUT_PAD,bandpass(s.filter_in,ov),doa_stage("A1"),doa_stage("A2"),
          a_deck("S6A",lp),a_deck("S8A",hp),a_deck("S10A",mp),b_deck("S6B",lp),b_deck("S8B",hp),b_deck("S10B",mp),
          folded_deck("S6C",lp),folded_deck("S8C",hp),
          *[physical_cap_bank(n,s.lf,ov,s.passive_profile,s.temp) for n in ("S7A","S7B","S7C")],
          *[physical_cap_bank(n,s.hf,ov,s.passive_profile,s.temp) for n in ("S9A","S9B","S9C")],mid_bank(s.mf,ov,s.passive_profile,s.temp),RECTIFIER_CARD]
    net=["550A 613-759 connected trace (research)",*libs,
         f".temp {s.temp}",f".options reltol=1e-6 abstol=1e-12 vntol=1e-8 trtol=3 method={s.method}",
         f"Vpos vpe 0 {s.external_rail}",f"Vneg vne 0 {-s.external_rail}"]
    if s.supply_diodes:net.extend(["DCR1 vpe vp EQ_GI1N4001","DCR2 vn vne EQ_GI1N4001"])
    else:net.extend(["Vrailp vpe vp 0","Vrailn vn vne 0"])
    net.extend(["C36 vp 0 10u","C35 0 vn 10u",
      f"Vin src 0 {vin_expression}",f"Rsrc src {'high' if s.input_high else 'low'} {s.source_ohm}",
      "Xpad high low 0 EQ_INPUT_PAD",
      "XA1 low hf11 a1out vp vn 0 EQ_A1",
      "XBPF a1out a6out vp vn 0 EQ_BANDPASS",
      # HF: A deck p1 to A4 input, p11 to A1 inverse summing input.
      "R8 hf5 a6out 6980","R7 hf7 a1out 6980","R48 hf6 hbus 10k",
      f"XS8A hf1 hf5 hf6 hf7 hf11 haw S8A_{hp}",
      f"XS8B hb1 hb5 hbr S8B_{hp}",f"XS8C hc1 hc5 hcr S8C_{hp}",
      "R42 hb1 hreturn 3920","R47 hc1 hreturn 6650",
      f"XS9A hbr hbus S9A_{s.hf}",f"XS9B hbr hpkw S9B_{s.hf}",f"XS9C hcr hshw S9C_{s.hf}",
      f"VS5 haw {'hshw' if s.high_shelf else 'hpkw'} 0",
      wire_de("S8DE",hp,"hbus","a6out","a1out"),
      "XA4 hf1 a4out vp vn 0 EQ_BUFFER",
      # MF: A4 is cut source. A2's feedback node after R106||C47 is boost source.
      "R59 mf5 a4out 6980","R58 mf7 fbout 6980",
      f"Rmid_neutral mf6 mbus {s.MF_neutral_R}",
      "C56 mf1 a4out 47p","C43 mf11 fbout 47p",
      f"XS10A mf1 mf5 mf6 mf7 mf11 maw S10A_{mp}",
      f"XS10B mb1 mb5 mbr S10B_{mp}","R68 mb1 mreturn 3920",
      f"XS11 maw mbus mbr S11_{s.mf}",
      wire_de("S10CD",mp,"mbus","a4out","fbout"),
      "XA3 mf1 a3out vp vn 0 EQ_BUFFER","XA5 mf11 a5out vp vn 0 EQ_BUFFER",
      # LF: A3 feeds A2 noninverting, A5 returns from output feedback.
      "R33 lf5 a3out 6980","R32 lf7 a5out 6980","R50 lf6 lbus 10k",
      "R83 lf1 a2plus 1k","R79 a2plus 0 2.2meg","C40 a2plus 0 47p",
      "C39 lf11 a5out 47p",
      f"XS6A lf1 lf5 lf6 lf7 lf11 law S6A_{lp}",
      f"XS6B lb1 lb5 lbr S6B_{lp}",f"XS6C lc1 lc5 lcr S6C_{lp}",
      "R22 lb1 lreturn 3920",f"R27 lc1 lc14 {s.R27_Ohm}",f"C14 lc14 lreturn {ov.get('C14',12.5e-6)}",
      f"XS7A lbr lbus S7A_{s.lf}",f"XS7B lbr lpkw S7B_{s.lf}",f"XS7C lcr lbus S7C_{s.lf}",
      f"VS4 law {'lcr' if s.low_shelf else 'lpkw'} 0",
      wire_de("S6DE",lp,"lbus","a3out","a5out"),
      "XA2 a2plus lf11 drive vp vn 0 EQ_A2",
      "R106 drive fbout 200","Cfb47 drive fbout .047u","R76 fbout trim11 56"])
    # S1 contacts open to defeat all shunt branches, leaving the physical
    # bandpass independent. Former shunt terminal now grounded via C38 in HF.
    if s.eq_in:net.extend(["C38 hreturn 0 250u","VS1l lreturn 0 0","VS1m mreturn 0 0"])
    else:net.extend(["Ropenh hreturn 0 1e12","Ropenl lreturn 0 1e12","Ropenm mreturn 0 1e12"])
    # No physical leakage assumed; 1e12 references on nodes which otherwise
    # have no DC path at a disconnected contact.
    for n in ("hbr","hcr","lbr","lcr","mbr","hpkw","hshw","lpkw","lc14"):
        net.append(f"Rref_{n} {n} 0 1e12")
    if s.trim_R is None:net.append("Rtrimopen trim11 0 1e12")
    elif s.trim_R==0:net.append("Vtrim trim11 0 0")
    else:net.append(f"Rtrim trim11 0 {s.trim_R}")
    net.append(installed_output(s.C41_F,s.output_high,s.load,s.C41_ESR_Ohm,s.C41_leakage_Ohm,s.C41_profile))
    return "\n".join(net)+"\n"

if __name__=="__main__":
    from bench import control
    print(render()+control("op\nac dec 100 10 100000\nwrdata ac.dat v(pin2) v(drive) v(a1out) v(a4out) v(a3out) v(a5out)\n"))
