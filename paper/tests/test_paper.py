"""The paper must agree with acoustics/results. Run in paper/ with

    ../acoustics/.venv/Scripts/python -m pytest        (bin/python on Linux or macOS)
"""
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE), str(HERE.parent / "acoustics")]
import numbers_tex as nt
from dizi_acoustics import design, player, tmm, uncertainty
from dizi_acoustics.air import PLAYED, lab



def test_numbers_file_matches_results():
    assert (HERE / "numbers.tex").read_text(encoding="utf-8") == nt.render(), "run python numbers_tex.py and rebuild"


def test_figures_were_drawn_from_these_results():
    assert (HERE / "figures" / "results.sha256").read_text().strip() == nt.results_stamp(), "run figures.py and rebuild"


def test_pdf_was_built_from_these_results():
    assert nt.results_stamp().encode() in (HERE / "paper.pdf").read_bytes(), "rebuild paper.pdf"


# Inputs, model constants and definitions may be typed in the text. Everything else must be a macro.
INPUTS = {
    "0.822 0.095 1.566 2.138 1.640 0.502 0.8216 0.47 0.8 0.35 0.06 2.7 0.12 0.17 2.4 0.76",   # tone holes
    "0.6133 0.82", "2.937 11.628 3.9", "30.3 7.7 2.5 20 40", "12", "3.5", "1.7 1.5 100",       # end, mouth, air, slices, film, data of Luan et al.
    "0.15 8.6 7.0 9.6 7 15 39 4 10.25 8.75 8", "347 440", "10 0.2 68 95",                          # design limits, wave speed of the fits, display
    "0.1 0.5 0.3 350 25 15 30", "0.01",                                                        # spreads, bound tested below
}
ALLOWED = {float(x) for s in INPUTS for x in s.split()}


def test_no_result_is_typed_by_hand():
    t = (HERE / "paper.tex").read_text(encoding="utf-8").split(r"\begin{document}")[1]
    t = re.sub(r"(?<!\\)%.*", "", t)
    t = re.sub(r"\\(includegraphics|cite|url|setlength|vspace|begin|\\\[)[^\n]*?[}\]]", " ", t)
    t = re.sub(r"[\d.]+(pt|in|ex|em|\\textwidth|\\linewidth)", " ", t)
    unit = r"(?=(?:~|\\,|\s)*(?:cents?\b|mm\b|Hz\b|\\%|\$\^\\circ))"
    found = re.findall(r"(?<![\w.\\-])(\d+\.\d+|\d+" + unit + ")", t)
    typed = [x for x in found if float(x) not in ALLOWED]
    assert not typed, f"typed numbers: {typed}"


def test_every_macro_exists():
    used = set(re.findall(r"\\n([A-Z][A-Za-z]*)", (HERE / "paper.tex").read_text(encoding="utf-8"))) - {"Stamp"}
    assert used <= set(nt.macros())


def te_paper(a, b, t):
    """Equations for t_m, t_i and t_r as printed."""
    d = b / a
    return (t * b ** 2 / (8 * a * (a + t)),
            (0.822 - 0.095 * d - 1.566 * d ** 2 + 2.138 * d ** 3 - 1.640 * d ** 4 + 0.502 * d ** 5) * b,
            0.8216 * b - 0.47 * b * (b / (a + t)) ** 0.8)


def test_printed_hole_equations_are_those_of_the_code():
    a, b, t = 8.125e-3, 4.4e-3, 4e-3
    assert te_paper(a, b, t) == pytest.approx((tmm.t_match_drilled(b, a, t), tmm.t_inner(b, a), tmm.t_radiation(b, a, t)))
    assert tmm.t_finger(b, a) == pytest.approx(-0.76 * b * b / a)
    d = b / a
    assert tmm.t_series(b, a, t, True) == pytest.approx((-0.35 + 0.06 * math.tanh(2.7 * t / b)) * b * d * d)
    assert tmm.t_series(b, a, t, False) == pytest.approx((-0.12 - 0.17 * math.tanh(2.4 * t / b)) * b * d * d)
    assert tmm.end_correction(a, 1e-9) == pytest.approx(0.6133 * a, rel=1e-3) and tmm.end_correction(a, 1e3) == pytest.approx(0.8216 * a, rel=1e-3)


def test_correction_lengths_follow_from_the_printed_equations():
    """Table of L_h, L_e, L_m."""
    c = nt.load("scaling")["corrections"]
    for k in nt.KEYS:
        g = nt.load(f"geometry_{k}"); H = {h["name"]: h for h in g["holes"]}
        a, t = g["bore_diameter"] / 2, g["wall"]
        b = H["h4"]["size_axial"] / 2; tm, ti, tr = te_paper(a, b, t)
        assert (t + tm + ti + tr) * (a / b) ** 2 == pytest.approx(c[k]["hole_te_as_bore_mm"], abs=0.06)
        b = math.sqrt(H["embouchure"]["size_axial"] * H["embouchure"]["size_around"]) / 2; tm, ti, _ = te_paper(a, b, t)
        assert (t + tm + ti) * (a / b) ** 2 == pytest.approx(c[k]["mouth_chimney_as_bore_mm"], abs=0.06)
        f = [r for r in nt.load(f"notes_{k}")["notes"] if r["degree"] == "1"][0]["target_hz"]
        assert 0.82 * player.corr(f) * a * a / 3.9 == pytest.approx(c[k]["mouth_player_as_bore_mm"], rel=0.05)


def test_parallel_formula_against_direct_impedances():
    """Delta from the printed equation gives the impedance of hole and remaining bore in parallel."""
    k, Lh, Ld = 2 * math.pi / 600, 30.0, 35.0
    x = 1 / (1 / (k * Lh) + 1 / math.tan(k * Ld)); D = math.atan(x) / k
    assert 0 < D < min(Lh, Ld) and D == pytest.approx(Lh * Ld / (Lh + Ld), rel=0.1)


def test_model_constants_quoted_in_the_text():
    assert player.R_FACE == 3.9e-3
    m = 69 + 12 * math.log2(600 / 440); assert player.corr(600.0) == pytest.approx(2.937 * math.log(m) - 11.628)
    assert (PLAYED.T0, PLAYED.G, PLAYED.co2, PLAYED.rh) == (30.3, 7.7, 0.025, 1.0)
    o = tmm.Options(); assert (o.dx, o.eps, o.pair_angle) == (0.012, 4.0, 100.0)
    f = tmm.Membrane(); assert (f.m, f.R, f.fm) == (8e-7, 3.5e-3, nt.load("validation")["membrane_refit"]["adopted_fm_hz"])
    assert (design.D_MIN, design.D_MAX, design.D_PREF, design.GAP_MIN, design.GAP_MAX, design.EXTENSION) == (7e-3, 9.6e-3, 8.6e-3, 15e-3, 39e-3, 4e-3)
    s = uncertainty.SIGMA
    assert (s["x_h1"], s["d_h1"], s["bore"], s["wall"], s["plug"]) == (0.1, 0.1, 0.1, 0.1, 0.5)
    assert (s["kappa"], s["co2"], 100 * s["membrane_fm"], s["finger"], s["loss"]) == (0.3, 0.5, 350, 0.25, 0.25)
    assert uncertainty.monte_carlo.__defaults__ == (20000, 1, (15.0, 30.0), (0.5, 1.0))
    for k in nt.KEYS:
        H = {h["name"]: h for h in nt.load(f"geometry_{k}")["holes"]}
        assert (H["embouchure"]["size_axial"], H["embouchure"]["size_around"], H["membrane"]["size_axial"], H["membrane"]["size_around"]) == (10.25, 8.75, 8.0, 7.0)


def test_statements_made_in_words():
    s, v = nt.load("scaling"), nt.load("validation")
    assert max(map(abs, s["similarity"]["cents_departure_from_exact_transposition"]["lossless"])) < 0.01
    e = nt.estimate(s); f = s["D_to_G"]["scale_axial"]["cents"]
    assert np.corrcoef(e, f)[0, 1] > 0.98                                   # "follows the full model from note to note"
    assert all(abs(a) >= abs(b) for a, b in list(zip(e, f))[1:])            # "too large for the high notes"
    assert all(x < 0 for r in v["bangdi"]["sealed_as_dimensioned"]["error_cents"] for x in r[:2])   # "too low for every fingering"
    fe = nt.load("fem3d_check")
    for k in nt.KEYS:                                                       # "the largest belong to the cross-fingering"
        r = {q["fingering"]: abs(q["cents"]) for q in fe if q["instrument"] == k}
        assert max(r, key=r.get) == "OXXOOO"
    c = nt.load("uncertainty")["D"]["summary"]["by_cause"]
    assert max(c, key=lambda k: nt.rms(c[k]["sd"])) == "blowing" == max(c, key=lambda k: nt.rms(c[k]["sd_relative"]))
    assert -min(s["bore_exponent"]["cents"][0]) > 0 and max(s["bore_exponent"]["cents"][0]) < 0


def test_statements_about_the_measured_dizi():
    o = nt.load("offset_study"); sw = {r["model"]: r for r in o["switches"]["rows"]}
    ref, own = sw["authors' model as printed"], sw["this work (tmm.py) with -1.7 mm"]
    assert all(a > b for a, b in zip(own["hz"], ref["hz"]))                 # "our peaks and minima are ... higher"
    assert ref["minus_authors_curve_peaks"] < 0 and ref["minus_authors_curve_dips"] < 0
    m = {k: abs(r["change_dips"]) for k, r in sw.items() if "embouchure correction" in k or "length" in k and "embouchure" in k}
    assert len(m) == 4 and max(m.values()) < 0.3                            # "hardly moves them"
    p = o["authors_plotted_curve"]                                          # "reproduces both plotted curves"
    rms = p["rms_db_at_fixed_correction_mm"]
    assert p["printed_mm"] == -1.7 and rms["-3.4"] < 1 < 2 < rms["-1.7"] and abs(p["best_embouchure_correction_mm"] + 3.4) < 0.05
    z = json.loads((HERE.parent / "acoustics" / "data" / "luan2025_curves.json").read_text(encoding="utf-8"))["fig6_XXXXOO_sealed_zero_phase_hz"]
    assert z["measured"][0] < own["hz"][0] and z["measured"][2] > own["hz"][2] and z["measured"][4] is None      # the three minima
    c = nt.load("validation")["bangdi"]["sealed_with_published_embouchure_term"]["mean_error"]
    assert max(c[:2]) < -20                                                 # "some tens of cents"


def test_statements_about_mesh_and_exponents():
    c = nt.load("fem3d_convergence"); high = {r["fingering"]: r["used_mesh_reads_high_by_cents"] for r in c["extrapolation"]}
    assert len(high) == 3 and len({r["element_size_factor"] for r in c["rows"]}) == 4 and min(high.values()) > 0
    assert max(high, key=high.get) == "OXXOOO"                              # "most for the cross-fingering"
    e = [(r["cents"] + r["fem3d_minus_matrix_cents"] - max(high.values()), k, r["degree"]) for k in nt.KEYS
         for r in nt.load(f"notes_{k}")["notes"] if r["octave"] == "first"]
    assert min(e)[1:] == ("C", "4") and abs(min(e)[0]) == max(abs(x[0]) for x in e) < 10     # the worst note
    s = nt.load("scaling"); f, m = s["bore_exponent"], s["bore_exponent_membrane_sealed"]     # "most of the excess"
    for q in ("best_even_scale_exponent", "zero_mean_exponent"):
        assert 0 <= m[q] - 0.5 < 0.5 * (f[q] - 0.5)
