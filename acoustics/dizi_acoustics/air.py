"""Properties of (moist, CO2-enriched) air from ideal-gas mixing rules.

All functions accept scalars or numpy arrays. SI units, temperature in deg C.
"""
from dataclasses import dataclass
import numpy as np

R = 8.314462618
M_AIR, M_H2O, M_CO2 = 28.9647e-3, 18.01528e-3, 44.0095e-3   # kg/mol
CP_AIR, CP_H2O, CP_CO2 = 29.11, 33.6, 37.1                  # J/mol/K near 300 K
P0 = 101325.0
PRANDTL = 0.707


@dataclass(frozen=True)
class Air:
    """Local state of the gas. Fields may be arrays."""
    T: object            # deg C
    c: object            # m/s
    rho: object          # kg/m3
    mu: object           # Pa s
    gamma: object
    Pr: float = PRANDTL


def p_sat(T):
    """Saturation vapour pressure of water, Magnus form (Pa)."""
    return 610.94 * np.exp(17.625 * T / (T + 243.04))


def air(T=20.0, rh=0.0, co2=0.0004):
    """Gas state at T [deg C], relative humidity rh [0..1], CO2 mole fraction co2."""
    TK = np.asarray(T, float) + 273.15
    xw = rh * p_sat(np.asarray(T, float)) / P0
    xc = co2 - 0.0004                       # dry air already holds 0.04 % CO2
    xa = 1 - xw - xc
    M = xa * M_AIR + xw * M_H2O + xc * M_CO2
    cp = xa * CP_AIR + xw * CP_H2O + xc * CP_CO2
    g = cp / (cp - R)
    mu = 1.716e-5 * (TK / 273.15) ** 1.5 * (273.15 + 110.4) / (TK + 110.4)   # Sutherland
    return Air(T, np.sqrt(g * R * TK / M), P0 * M / (R * TK), mu, g)


@dataclass(frozen=True)
class Column:
    """Temperature and gas composition along the bore.

    T(x) = T0 - G * x, with x in metres from the embouchure hole. The default is
    Coltman's (1968) fit for a played flute, quoted by Dickens (2007, sec. 2.2.1):
    T = 30.3 - 7.7 x, with 2.5 % CO2, and we take the breath to be saturated.
    """
    T0: float = 30.3
    G: float = 7.7
    rh: float = 1.0
    co2: float = 0.025

    def at(self, x):
        return air(self.T0 - self.G * np.asarray(x, float), self.rh, self.co2)


PLAYED = Column()


def lab(T=20.0, rh=0.4):
    """Uniform room air, as in an impedance measurement."""
    return Column(T, 0.0, rh, 0.0004)
