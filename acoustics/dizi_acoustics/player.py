"""The player: impedance of the partly covered embouchure hole, and playing pitch.

The jet drives the air column where the total reactance vanishes,
    Im[ Z_in(f) + Z_face(f) ] = 0 .
Z_face is taken from Dickens (2007, ch. 7): the radiation impedance of a flanged pipe of
3.9 mm radius, multiplied by Corr = 2.937 ln(m) - 11.628, m = MIDI number of the note. He
fitted it to three flutists on a Boehm flute and found it within about 10 cents on a
classical flute played by two others. `kappa` scales it: kappa > 1 means more lip cover or a
face closer to the hole, which flattens the note. For a dizi it is an assumption, not a measurement.
"""
from dataclasses import dataclass, field, replace
import numpy as np
from .air import PLAYED, Column
from .tmm import Options, Membrane, input_impedance, resonance, cents, downstream_Z, bore_to_mouth

R_FACE = 3.9e-3


def corr(f, a4=440.0):
    m = 69 + 12 * np.log2(np.maximum(f, 50.0) / a4)
    return np.maximum(2.937 * np.log(m) - 11.628, 0.05)


def z_face(f, kappa=1.0, column=PLAYED):
    g = column.at(0.0)
    k = 2 * np.pi * f / g.c; ka = k * R_FACE
    d = 0.8216 * R_FACE / (1 + (0.77 * ka) ** 2 / (1 + 0.77 * ka))
    Z0 = g.rho * g.c / (np.pi * R_FACE ** 2)
    return kappa * corr(f) * Z0 * (1j * np.tan(k * d) + ka ** 2 / 2)


def played(membrane=Membrane(), **kw):
    """Model options for a played instrument."""
    return Options(air=kw.pop("air", PLAYED), membrane=membrane, closure="finger", **kw)


def pitch(fl, pattern, guess, opt, kappa=1.0, span=0.14, n=29):
    """Playing frequency (Hz) of the resonance nearest to guess."""
    fun = lambda f: input_impedance(f, fl, pattern, opt) + z_face(f, kappa, opt.air)
    return resonance(fun, guess, span, n)


def scale(fl, key, opt, kappa=1.0, rows=None):
    """Cents from equal temperament for a list of (degree, pattern, semitones)."""
    from .instruments import FIRST, target
    rows = rows or FIRST
    return np.array([cents(pitch(fl, p, target(key, s), opt, kappa), target(key, s)) for _, p, s in rows])
