"""Source-traced physical rotary switch decks, vintage 613-759.
User-level EQ controls must not be exposed until the full net trace is done.
No ideal filter design equations; every resistor/capacitor is a physical branch.
The contact position is the schematic contact number, NOT a dB or Hz label.
"""
# A decks: 1..5 and 7..11 are separate ladders, contact 6 is external.
# Values shown between neighboring contacts; labels differ by band.
A_DECKS={
    "S6A":([("R37",4870),("R36",4530),("R35",3320),("R34",3480)],
           [("R31",3480),("R30",3320),("R29",4530),("R28",4870)]),
    "S8A":([("R12",4870),("R11",4530),("R10",3320),("R9",3480)],
           [("R6",3480),("R5",3320),("R4",4530),("R3",4870)]),
    "S10A":([("R63",4870),("R62",4530),("R61",3320),("R60",3480)],
            [("R57",3480),("R56",3320),("R55",4530),("R54",4870)]),
}
# B decks: single left-hand ladder and physically wired mirror contacts.
B_DECKS={
    "S6B":[("R21",1180),("R20",1780),("R19",2100),("R18",4530)],
    "S8B":[("R41",1180),("R40",1780),("R39",2100),("R38",4530)],
    "S10B":[("R67",1180),("R66",1780),("R65",2100),("R64",4530)],
}
# LF selection banks from readable drawing, ordered top to bottom in print.
# A/B each have a dedicated common bus on the non-switched side.
LF_BANKS={
    "S7A":[("C6",.15e-6),("C8",.082e-6),("C10",.027e-6),("C17",.015e-6),("C18",.039e-6)],
    "S7B":[("C5",.15e-6),("C7",.082e-6),("C9",.027e-6),("C19",.015e-6),("C20",.039e-6)],
    "S7C":[("C11",.047e-6),("C12",.022e-6),("C13",.0068e-6),("C15",.0047e-6),("C16",.01e-6)],
}
def a_deck(name,position):
    """Physical ladder terminals 1,5,6,7,11 and rotating contact (12).
    Endpoint series resistors R7/R8 etc belong to enclosing circuit.
    Fixed ideal closed contact: actual measured contact loss not available.
    """
    if position not in range(1,12): raise ValueError(position)
    left,right=A_DECKS[name]
    lines=[f".subckt {name}_{position} p1 p5 p6 p7 p11 w"]
    for offset,lst in ((1,left),(7,right)):
        for j,(r,val) in enumerate(lst,offset):
            lines.append(f"{r} p{j} p{j+1} {val}")
    lines+= [f"Vcontact w p{position} 0",f".ends {name}_{position}"]
    return "\n".join(lines)+"\n"
def b_deck(name,position):
    """Physical folded resistor ladder; contact 6 open, 1/11 etc tied."""
    if position not in range(1,12): raise ValueError(position)
    lines=[f".subckt {name}_{position} p1 p5 w"]
    for j,(r,val) in enumerate(B_DECKS[name],1):
        lines.append(f"{r} p{j} p{j+1} {val}")
    if position!=6: lines.append(f"Vcontact w p{min(position,12-position)} 0")
    lines.append(f".ends {name}_{position}")
    return "\n".join(lines)+"\n"
def lf_bank(name,printed_index):
    """Topology only: all physical capacitors retained, one selected.
    Open contacts have a 1e12-ohm numerical reference, not a measured leakage.
    The mapping from top-to-bottom print index to Hz still requires verification.
    Nominal C is not yet a qualified dielectric model.
    """
    if printed_index not in range(5): raise ValueError(printed_index)
    lines=[f".subckt {name}_{printed_index} rail w"]
    for i,(c,value) in enumerate(LF_BANKS[name]):
        lines.append(f"{c} rail p{i} {value}")
        if i==printed_index:lines.append(f"Vcontact w p{i} 0")
        else:lines.append(f"Rref{i} rail p{i} 1e12")
    lines.append(f".ends {name}_{printed_index}")
    return "\n".join(lines)+"\n"
