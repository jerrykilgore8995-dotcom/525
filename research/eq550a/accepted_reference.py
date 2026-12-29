"""User-approved working AP2503 reference, 2026-12-29.
AC linearization and nonlinear periodic reference are deliberately separate.
"""
from transformer_profiles import equivalent

def accepted_ac(load=600):
    """Complete native EQ with exact demagnetized AP2503 linearization."""
    return equivalent(load=load, candidate="vintage_linearized")
