"""Limiting cases with known answers. Whole file runs in about a minute."""
import numpy as np
import pytest
from dataclasses import replace
from scipy.optimize import brentq
from dizi_acoustics import fem1d, fem3d, tmm
from dizi_acoustics.air import Column, PLAYED, air, lab
from dizi_acoustics.instruments import FIRST, KEYS, bangdi, patent, target
from dizi_acoustics.player import pitch, played
from dizi_acoustics.tmm import (Flute, Hole, Membrane, Options, admittance_peaks, cents, cyl, input_impedance, line, resonance)

G20 = air(20.0)


def test_speed_of_sound_and_gas():
    assert air(0.0).c == pytest.approx(331.4, abs=0.2)                 # textbook value for dry air
    assert G20.c == pytest.approx(343.2, abs=0.2)
    assert G20.rho == pytest.approx(1.204, abs=0.002)
    # Coltman (1966), quoted by Dickens: 2.5 % CO2 flattens a flute by 12 cents
    assert cents(air(27, 0, 0.025).c, air(27).c) == pytest.approx(-12, abs=2)


def test_wall_loss_matches_kirchhoff_wide_tube():
    f, a = np.array([500.0]), 0.008
    G, _ = line(f, a, G20); w = 2 * np.pi * f
    alpha = np.sqrt(w * G20.mu / (2 * G20.rho)) / (a * G20.c) * (1 + (G20.gamma - 1) / np.sqrt(G20.Pr))
    assert G.real[0] == pytest.approx(alpha[0], rel=0.03)
    assert G.real[0] == pytest.approx(3e-5 * np.sqrt(500) / a, rel=0.04)   # Fletcher & Rossing rule of thumb


def test_wall_loss_narrow_tube_is_poiseuille():
    a = 5e-5; G, Z = line(np.array([20.0]), a, G20)
    assert (G * Z).real[0] == pytest.approx(8 * G20.mu / (np.pi * a ** 4), rel=0.01)


def test_line_matrix_is_reciprocal_and_composes():
    f = np.array([300.0, 1200.0]); m = cyl(f, .007, .3, G20)
    assert np.allclose(np.linalg.det(m), 1)
    assert np.allclose(m, cyl(f, .007, .1, G20) @ cyl(f, .007, .2, G20))


def test_ideal_open_and_closed_pipe(monkeypatch):
    monkeypatch.setattr(tmm, "line", lambda f, a, g, r=1.0: (2j * np.pi * f / g.c, np.full(len(f), g.rho * g.c / (np.pi * a * a), complex)))
    L = 0.4; fo = G20.c / (2 * L)
    m = lambda f: tmm.cyl(f, .008, L, G20)
    assert abs(m(np.array([fo]))[0, 0, 1]) < 1e-6 * abs(m(np.array([fo / 2]))[0, 0, 1])     # open-open: B = 0
    assert abs(m(np.array([fo / 2]))[0, 0, 0]) < 1e-9                                       # stopped pipe: A = 0


def test_open_end_correction_limits():
    a = 0.007
    assert tmm.end_correction(a, 1e-9) / a == pytest.approx(0.6133, abs=1e-3)        # Levine & Schwinger
    assert tmm.end_correction(a, 1e3) / a == pytest.approx(0.8216, abs=1e-3)         # infinite flange
    assert tmm.t_radiation(1e-6, .007, .004) / 1e-6 == pytest.approx(0.8216, abs=1e-3)
    assert tmm.t_inner(1e-6, .007) / 1e-6 == pytest.approx(0.822, abs=1e-3)


def test_matching_volume_against_integral():
    a, b, t = .007, .0045, .004; y = np.linspace(-b, b, 20001)
    v = 2 * np.sqrt(b * b - y * y) * ((a - np.sqrt(a * a - y * y)) - (a + t - np.sqrt((a + t) ** 2 - y * y)))
    assert tmm.t_match_drilled(b, a, t) == pytest.approx(np.trapezoid(v, y) / (np.pi * b * b), rel=0.12)


def plain(L=.35, a=.007, holes=(), vents=()):
    return Flute(((-.008, a), (L, a)), .004, .0047, Hole(.08, 1e-5, "membrane"), holes, vents)


def test_vanishing_hole_does_nothing_and_huge_hole_ends_the_tube():
    o = Options(closure="flat"); f0 = resonance(lambda f: input_impedance(f, plain(), "", o), 440)
    tiny = (Hole(.2, 1e-6, "h"),)
    assert abs(cents(resonance(lambda f: input_impedance(f, plain(holes=tiny), "O", o), 440), f0)) < 0.01
    big = [resonance(lambda f: input_impedance(f, plain(holes=(Hole(.2, b, "h"),)), "O", o), 700, .35, 81) for b in (.003, .0045, .0065)]
    assert f0 < big[0] < big[1] < big[2] < G20.c / (2 * .2)


def test_closed_hole_flattens_like_its_volume():
    a, b, L = .007, .003, .35; o = Options(closure="flat"); x = .16
    f0 = resonance(lambda f: input_impedance(f, plain(L), "", o), 440)
    f1 = resonance(lambda f: input_impedance(f, plain(L, holes=(Hole(x, b, "h"),)), "X", o), 440)
    # first-order perturbation at a pressure antinode: -dV / (S L_eff)
    Leff = G20.c / (2 * f0); V = np.pi * b * b * (.004 + tmm.t_match_drilled(b, a, .004))
    assert (f1 - f0) / f0 == pytest.approx(-V / (np.pi * a * a * Leff), rel=0.25)


def test_temperature_scaling():
    fl = patent("D"); o = Options(air=lab(15, 0), closure="flat")
    a = resonance(lambda f: input_impedance(f, fl, "XXXXXX", o), 430)
    b = resonance(lambda f: input_impedance(f, fl, "XXXXXX", replace(o, air=lab(30, 0))), 440)
    assert cents(b, a) == pytest.approx(cents(air(30.).c, air(15.).c), abs=0.6)


def test_membrane_limits():
    fl, _ = bangdi(); o = Options(closure="flat"); f = np.array([700.0])
    stiff = input_impedance(f, fl, "XXXXXX", replace(o, membrane=Membrane(fm=4e5)))
    assert np.allclose(stiff, input_impedance(f, fl, "XXXXXX", o), rtol=1e-3)


def test_wide_tube_loss_expansion_used_by_fem1d():
    for r in (.004, .008):
        zv, yt = fem1d.coeffs(500.0, r, G20); G, Z = line(np.array([500.0]), r, G20)
        assert np.sqrt(zv * yt) == pytest.approx(G[0], rel=2e-4)


def test_fem1d_uniform_pipe():
    f = 437.0; a, L = .007, .37
    Ze = tmm._pipe_end_Z(np.array([f]), a, .004, G20)[0]
    z = fem1d.solve(f, lambda x: a, lab(20, 0), 0.0, L, [], Ze)
    G, Zc = line(np.array([f]), a, air(20.0, 0.0)); T = np.tanh(G * L)
    assert z == pytest.approx((Zc * (Ze + Zc * T) / (Zc + Ze * T))[0], rel=2e-3)


def test_fem3d_plain_open_pipe():
    """3-D solution against the 1-D line plus the published end correction, in cents."""
    g = air(20., .4); m = fem3d.Model([(0, 7), (150, 7)], 4.0, [], g, mouth_end=True, h_bore=3.5, h_hole=2.0)
    assert m.area == pytest.approx(np.pi * 49e-6, rel=1e-3)
    def z(f):
        G, Zc = line(f, .007, g); T = np.tanh(G * .15); E = tmm._pipe_end_Z(f, .007, .004, g)
        return Zc * (E + Zc * T) / (Zc + E * T)
    f1 = resonance(z, 1100)
    assert abs(cents(m.resonance(f1), f1)) < 1.5


def test_fem3d_measured_dizi_one_fingering():
    fl, _ = bangdi(); o = Options(air=lab(20, .4), closure="flat", closure_t=-1e-3)
    f = resonance(lambda q: input_impedance(q, fl, "OOOOOO", o), 1050)
    m = fem3d.from_flute(fl, "OOOOOO", 1.0, air(20., .4), h_hole=2.2, h_bore=3.8)
    assert abs(cents(f, m.resonance(f))) < 6


@pytest.mark.parametrize("key", KEYS)
def test_design_in_tune(key):
    from dizi_acoustics.design import load
    fl = load(key); o = played()
    e = [cents(pitch(fl, p, target(key, s), o, span=.05, n=11), target(key, s)) for _, p, s in FIRST]
    assert np.max(np.abs(e)) < 10


@pytest.mark.parametrize("key", KEYS)
def test_geometry_file_is_buildable(key):
    import json
    from dizi_acoustics.design import RES
    g = json.loads((RES / f"geometry_{key}.json").read_text()); H = [h for h in g["holes"] if h["angle_deg"] == 0]
    H.sort(key=lambda h: h["x"])
    for a, b in zip(H[:-1], H[1:]):
        assert b["x"] - a["x"] - (a["size_axial"] + b["size_axial"]) / 2 > 4.0       # solid web between holes
    assert g["open_end_x"] - H[-1]["x"] > 10 and g["wall"] >= 3.5
    assert g["plug_face_x"] < -H[0]["size_axial"] / 2 - 1


@pytest.mark.parametrize("pattern,f", [("OXXOOO", 786.0), ("XXXOOO", 588.0), ("XXXXXX", 440.0)])
def test_drawn_pressure_profile_matches_solved_nodes(pattern, f):
    """The curve in standing_waves.pdf must pass through the pressures of the nodal solution."""
    from dizi_acoustics.design import load
    from dizi_acoustics.notes import pressure_profile
    fl, o = load("D"), played(); p0, P, pos = tmm.downstream_Z(np.array([f]), fl, pattern, o, want_profile=True)
    x = np.sort(np.concatenate([np.linspace(0, fl.end * .9995, 400), np.array(pos[:-1]) - 1e-7]))
    v = pressure_profile(fl, pattern, f, o, x); n = (P[0][1:-1] / P[0][0]).real
    assert np.allclose(np.interp(np.array(pos[:-1]) - 1e-7, x, v) / v[0], n, atol=0.01)


def test_rebuilt_authors_model_reproduces_their_plotted_main_duct():
    """Independent code, their table, no free number: extrema of the main duct in their Fig. 10."""
    from dizi_acoustics.offset import authors_model, curves
    e = curves()["fig10_XXXOOO_sealed_main_duct_only_extrema_hz"]
    for kind, sign in (("peaks", 1), ("dips", -1)):
        for f0 in e[kind]:
            g = np.linspace(f0 * .985, f0 * 1.015, 241); y = sign * np.log(np.abs(1 / authors_model(g, "XXXOOO", duct_only=True)))
            assert abs(cents(g[np.argmax(y)], f0)) < 8


def test_embouchure_correction_moves_peaks_but_not_dips():
    """Why the dips separate an embouchure error from an error in the bore or the air."""
    from dizi_acoustics.offset import _six
    fl, _ = bangdi(); o = Options(air=lab(20, .4), closure="flat")
    a, b = (_six(lambda f: input_impedance(f, fl, "XXXXOO", replace(o, emb_t_extra=t))) for t in (0., -1.7e-3))
    c = cents(b, a)
    assert np.all(np.abs(c[[0, 2, 4]]) < 1) and np.all(c[[1, 3, 5]] > 20)
