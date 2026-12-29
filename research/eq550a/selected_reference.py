"""Tolerance-selected circuit realization, not a measured vintage BOM.
Original 613-759 and approved AP2503/2520 preserved in accepted_reference.
Selected capacitors stay within explicit sensitivity bounds: 10% EQ banks,
20% polar BPF, 15% unpolarized BPF. Actual vintage tolerance class unknown.
"""
from accepted_reference import accepted_ac
from dataclasses import replace
SELECTED = {
    'C18':42e-9,'C20':42e-9,'C6':157.5e-9,'C5':157.5e-9,
    'C45':1.065e-9,'C50':1.065e-9,'C32':297e-12,'C47':297e-12,
    'C33':351e-12,'C48':351e-12,'C34':646e-12,'C49':646e-12,
    'C31':.98e-9,'C46':.98e-9,
    'C1':7.68e-6,'C2':.768e-6,'C3':11.5e-9,'C4':1.15e-9,
}
def selected_ac(load=600):
    return replace(accepted_ac(load),cap_overrides=tuple(SELECTED.items()))
