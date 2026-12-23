"""Write numbers.tex: every computed number of the paper, read from acoustics/results/*.json.

    python numbers_tex.py          write numbers.tex
    python numbers_tex.py --check  exit 1 if numbers.tex does not agree with the results

Standard library only. tests/test_paper.py runs the same check.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE.parent / "acoustics" / "results"
OUT = HERE / "numbers.tex"
KEYS = "CDEFG"
DEGREES = ["5", "6", "7", "1", "2", "3", "4", "#4"]
CAUSES = {"Blowing": "blowing", "Room": "temperature", "Dims": "printing", "Film": "membrane", "Pads": "finger and loss"}


def load(name):
    return json.loads((RES / f"{name}.json").read_text(encoding="utf-8"))


def estimate(s):
    """Cents error of every note when positions shrink by q and the missing length m stays:
    1200 log2 [ q (x + m) / (q x + m) ], x and m of the source flute."""
    q = s["D_to_G"]["ratio"]
    return [1200 * math.log2(q * r["half_wave_mm"] / (q * r["first_open_x_mm"] + r["missing_mm"]))
            for r in s["corrections"]["D"]["rows"]]


def results_stamp():
    """Hash of the results used here, rounded to 0.1 so that solver noise does not count."""
    def r(v):
        if isinstance(v, float): return f"{v + 0.0:.1f}"
        if isinstance(v, dict): return {k: r(x) for k, x in v.items()}
        return [r(x) for x in v] if isinstance(v, list) else v
    names = ["scaling", "validation", "uncertainty", "fem3d_check", "fem3d_convergence", "offset_study"] + [f"{a}_{k}" for a in ("geometry", "notes") for k in KEYS]
    return hashlib.sha256(json.dumps([r(load(n)) for n in names], sort_keys=True).encode()).hexdigest()


def tex(v, n=1, sign=False):
    t = f"{v:+.{n}f}" if sign else f"{v:.{n}f}"
    if float(t) == 0: t = f"{0:.{n}f}"
    return t.replace("-", "$-$").replace("+", "$+$")


def rms(x):
    return math.sqrt(sum(v * v for v in x) / len(x))


def macros():
    s, v, u, fe = load("scaling"), load("validation"), load("uncertainty"), load("fem3d_check")
    cv, off = load("fem3d_convergence"), load("offset_study")
    N, G = {k: load(f"notes_{k}") for k in KEYS}, {k: load(f"geometry_{k}") for k in KEYS}
    oct_ = lambda k, o: [r for r in N[k]["notes"] if r["octave"] == o]
    M = {}
    def put(name, value, n=1, sign=False):
        assert name.isalpha() and name not in M, name
        M[name] = tex(value, n, sign) if not isinstance(value, str) else value
    lohi = lambda name, x, n=1, sign=False: (put(name + "Lo", min(x), n, sign), put(name + "Hi", max(x), n, sign))

    # designs
    first = [r["cents"] for k in KEYS for r in oct_(k, "first")]
    put("FirstMax", max(map(abs, first)))
    put("FirstMaxFE", max(abs(r["cents"] + r["fem3d_minus_matrix_cents"]) for k in KEYS for r in oct_(k, "first")))
    high = [r["used_mesh_reads_high_by_cents"] for r in cv["extrapolation"]]
    put("FirstMaxMesh", max(max(abs(a), abs(a - max(high))) for k in KEYS for a in [r["cents"] + r["fem3d_minus_matrix_cents"] for r in oct_(k, "first")]), 0)
    lohi("Second", [r["cents"] for k in KEYS for r in oct_(k, "second")], 0, True)
    lohi("Half", [N[k]["half_hole_4"]["cents"] for k in KEYS], 0)
    for k in KEYS:
        g = G[k]; H = {h["name"]: h for h in g["holes"]}
        put(f"Bore{k}", g["bore_diameter"], 2); put(f"Wall{k}", g["wall"], 2); put(f"End{k}", g["open_end_x"]); put(f"Plug{k}", -g["plug_face_x"])
        for i, w in zip(range(6, 0, -1), ("Six", "Five", "Four", "Three", "Two", "One")):
            put(f"X{w}{k}", H[f"h{i}"]["x"]); put(f"D{w}{k}", H[f"h{i}"]["size_axial"], 2)
        put(f"XMem{k}", H["membrane"]["x"], 0); put(f"XBack{k}", H["back_a"]["x"])
    fingers = [h["size_axial"] for k in KEYS for h in G[k]["holes"] if h["kind"] == "finger"]
    lohi("Finger", fingers, 2)
    H = {h["name"]: h for h in G["D"]["holes"]}
    put("VentD", H["back_a"]["size_axial"])
    small = [h["size_axial"] * s["D_to_G"]["ratio"] for h in G["D"]["holes"] if h["kind"] == "finger"]
    lohi("SmallHole", small)
    for k in "DG":
        lohi(f"Tape{k}", [a - r["cents"] for a, r in zip(N[k]["same_flute_with_membrane_hole_taped_cents"], oct_(k, "first"))], 0)
    j = N["D"]["tuning_joint_opening_mm_to_cents"]
    lohi("JointIn", [a - b for a, b in zip(j["0"], j["4"])], 0); lohi("JointOut", [b - a for a, b in zip(j["12"], j["4"])], 0)
    gaps = [h2 - h1 for k in KEYS for h1, h2 in [[next(h["x"] for h in G[k]["holes"] if h["name"] == n) for n in ("h3", "h2")]]]
    lohi("GapSemi", gaps, 0)

    # comparisons
    d = [-r["cents"] for r in fe]
    put("FEcount", str(len(fe))); lohi("FE", d, 1, True); put("FEabs", sum(map(abs, d)) / len(d))
    lohi("FEbangdi", [-r["cents"] for r in fe if r["instrument"] == "bangdi"], 1, True)
    lohi("FEdof", [r["ndof"] / 1e3 for r in fe], 0)
    put("FEoneD", max(abs(r["cents"]) for r in v["one_d_finite_elements"]), 2)
    put("FEoval", max(r["oval_finger_holes_too_cents"] for r in v["oval_holes"]), 1)
    lohi("Mesh", high); lohi("MeshFinest", [r["minus_finest_cents"] for r in cv["rows"] if r["element_size_factor"] == 1.0 and r["outer_radius_mm"] == 60.0])
    put("MeshCases", str(len(cv["extrapolation"]))); put("MeshSizes", str(len({r["element_size_factor"] for r in cv["rows"]})))
    put("MeshRadius", math.ceil(10 * cv["largest_change_with_outer_radius_cents"]) / 10)                 # an upper bound
    b = v["bangdi"]
    for name, key in (("Raw", "sealed_as_dimensioned"), ("Term", "sealed_with_published_embouchure_term")):
        for i, w in enumerate(("One", "Two")):
            put(f"Bang{name}{w}", -b[key]["mean_error"][i], 0); put(f"Bang{name}Sd{w}", b[key]["sd"][i], 0)
    sw = {r["model"]: r for r in off["switches"]["rows"]}
    own, ref = sw["this work (tmm.py) with -1.7 mm"], sw["authors' model as printed"]
    put("OffOurs", (own["change_peaks"] + own["change_dips"]) / 2, 0); put("OffOursMax", max(abs(1200 * math.log2(a / c)) for a, c in zip(own["hz"], ref["hz"])), 0)
    put("OffPlot", -ref["minus_authors_curve_peaks"], 0); put("OffPlotDips", -ref["minus_authors_curve_dips"], 0)
    put("OffDip", -own["minus_measured_dip2"], 0); put("OffPeaks", -own["minus_measured_peaks"], 0)
    pc = off["authors_plotted_curve"]; duct = pc["main_duct_only_rebuilt_minus_plotted_cents"]
    put("OffDuct", abs(duct["mean"]), 0); put("OffDuctMax", duct["max_abs"], 0); put("OffFit", -pc["best_embouchure_correction_mm"])
    put("OffFitPeaks", abs(sw["embouchure correction -3.4 mm (twice the printed value)"]["minus_authors_curve_peaks"]))
    put("OffAir", sw["air at 25 C instead of 20 C"]["change_peaks"], 0); put("OffWall", sw["wall 3.5 mm instead of 4 mm at every hole"]["change_peaks"], 0)
    put("OffPutty", sw["putty 1 mm deep in every closed hole"]["change_peaks"], 0)
    split = [r["chimney and shift"] for r in off["measured_offset_split"].values()]
    lohi("OffHole", [-r["chimney_mm"] for r in split]); lohi("OffShift", [r["shift_cents"] for r in split], 0)
    fits = {r["fm_hz"]: r["rms_cents"] for r in v["membrane_refit"]["rows"]}
    put("FilmOld", v["membrane_refit"]["published_fm_hz"], 0); put("FilmNew", v["membrane_refit"]["adopted_fm_hz"], 0)
    put("FilmRmsOld", fits[v["membrane_refit"]["published_fm_hz"]]); put("FilmRmsNew", fits[v["membrane_refit"]["adopted_fm_hz"]])
    put("FilmCount", str(len(v["membrane_refit"]["measured_shift_f1"]) + len(v["membrane_refit"]["measured_shift_f2"])))
    p = v["published_instruments"]["summary"]
    put("TsaiModel", p["pitch_shift_sealed_minus_membrane_D_XOOOOO"], 0); lohi("Tsai", p["tsai_measured_D_XOOOOO"], 0)
    put("PubMean", p["overall_mean"], 0); lohi("PubKey", p["key_mean"], 0); lohi("PubSd", p["key_sd"], 0)

    # scaling
    e, c, x = s["D_to_G"], s["corrections"], s["bore_exponent"]
    put("Ratio", e["ratio"], 3)
    put("CutNeed", e["single_cut"]["needed_mm"], 0); put("CutHead", e["single_cut"]["room_between_mouth_and_membrane_mm"], 0)
    put("CutFoot", e["single_cut"]["room_between_hole1_and_back_hole_mm"], 0)
    lohi("Short", [-a for a in e["scale_axial"]["cents"]], 0); put("ShortSpread", max(e["scale_axial"]["cents"]) - min(e["scale_axial"]["cents"]), 0)
    lohi("Est", [-a for a in estimate(s)], 0)
    put("EstLow", -estimate(s)[0], 0); put("ShortLow", -e["scale_axial"]["cents"][0], 0)
    put("EstDiff", max(abs(a - b) for a, b in zip(estimate(s), e["scale_axial"]["cents"])), 0)
    put("TunedRatio", float(e["scale_axial_tuned"]["how"].split("times ")[1].split(",")[0]), 3); lohi("Tuned", [-a for a in e["scale_axial_tuned"]["cents"][-2:]], 0)
    lohi("All", e["scale_all"]["cents"], 0)
    sim = s["similarity"]["cents_departure_from_exact_transposition"]
    lohi("Loss", [-a for a in sim["with wall losses"]]); put("Lossless", max(map(abs, sim["lossless"])), 2)
    for k in KEYS:
        r = {q["degree"]: q for q in c[k]["rows"]}; h = r["1"]["half_wave_mm"]
        put(f"HalfWave{k}", h); put(f"Te{k}", c[k]["hole_te_mm"]); put(f"Lh{k}", c[k]["hole_te_as_bore_mm"])
        put(f"Lch{k}", c[k]["mouth_chimney_as_bore_mm"]); put(f"Lm{k}", c[k]["mouth_player_as_bore_mm"])
        tot = c[k]["hole_te_as_bore_mm"] + c[k]["mouth_chimney_as_bore_mm"] + c[k]["mouth_player_as_bore_mm"]
        put(f"Lsum{k}", tot); put(f"Share{k}", tot / h, 3); put(f"HShare{k}", c[k]["hole_te_as_bore_mm"] / h, 3)
    r = {q["degree"]: q for q in c["D"]["rows"]}
    lohi("Miss", [q["missing_mm"] for q in c["D"]["rows"]], 0)
    put("MissOne", r["1"]["missing_mm"]); put("MissFour", r["4"]["missing_mm"], 0); put("MissSharp", r["#4"]["missing_mm"], 0)
    put("MouthD", c["D"]["mouth_chimney_as_bore_mm"] + c["D"]["mouth_player_as_bore_mm"]); put("RestD", r["1"]["missing_mm"] - c["D"]["mouth_chimney_as_bore_mm"] - c["D"]["mouth_player_as_bore_mm"])
    put("LhNeedG", c["D"]["hole_te_as_bore_mm"] * e["ratio"]); put("HShareShort", c["D"]["hole_te_as_bore_mm"] / c["G"]["rows"][3]["half_wave_mm"], 3)
    put("PEven", x["best_even_scale_exponent"], 2); put("PMean", x["zero_mean_exponent"], 2); put("PPub", x["exponent_of_published_bores"], 2)
    at = {a: i for i, a in enumerate(x["exponents"])}
    put("SdZero", x["sd"][at[0.0]], 0); put("SdBest", min(x["sd"]), 0); put("MeanHalf", -x["mean"][at[0.5]], 0); put("SdHalf", x["sd"][at[0.5]], 0)
    y = s["bore_exponent_membrane_sealed"]; i = y["exponents"].index(0.5)
    put("PEvenSealed", y["best_even_scale_exponent"], 2); put("PMeanSealed", y["zero_mean_exponent"], 2)
    put("MeanHalfSealed", -y["mean"][i], 0); put("SdHalfSealed", y["sd"][i], 0)
    pos = s["positions"]
    put("BoreExp", -pos["this work"]["bore_diameter_exponent"], 2)
    names = ["h6", "h5", "h4", "h3", "h2", "h1", "back"]
    lohi("PosExp", [-pos["this work"][n]["exponent_of_frequency"] for n in names], 2)
    lohi("PatExp", [-pos["CN203480822U mid-range"][n]["exponent_of_frequency"] for n in names], 2)

    # uncertainty, D design
    q = u["D"]["summary"]; t, rel = q["total"], q["total_relative"]
    put("LowMinus", t[0][0], 0, True); put("LowPlus", t[4][0], 0, True); put("HighMinus", t[0][7], 0, True); put("HighPlus", t[4][7], 0, True)
    for w, i in (("Five", 0), ("One", 3), ("Sharp", 7)):
        put(f"Rel{w}Minus", rel[0][i], 0, True); put(f"Rel{w}Plus", rel[4][i], 0, True)
    for w, k in CAUSES.items():
        put(f"Sd{w}", rms(q["by_cause"][k]["sd"]), 0 if rms(q["by_cause"][k]["sd"]) > 9.95 else 1); put(f"Rel{w}", rms(q["by_cause"][k]["sd_relative"]))
    lohi("Yield", [100 * u[k]["summary"]["share_of_prints_with_all_8_notes_within_10_cents_after_tuning"] for k in KEYS], 0)
    put("LinRms", u["D"]["linearisation"]["rms_error_cents"], 1); put("LinMax", u["D"]["linearisation"]["max_abs_error_cents"], 0)
    dim = {r["dimension"]: r["max_abs"] for r in q["cents_for_0.2_mm"]}
    put("SensWall", dim["wall"], 0); put("SensSix", dim["d_h6"], 0); put("SensBore", dim["bore"], 0); put("SensMouth", dim["d_embouchure"], 0)
    put("SensPos", math.ceil(10 * max(a for n, a in dim.items() if n.startswith("x_"))) / 10, 1)      # an upper bound
    return M


def render():
    head = "% Generated by numbers_tex.py from acoustics/results/*.json. Do not edit.\n"
    return head + "".join(f"\\newcommand{{\\n{k}}}{{{v}}}\n" for k, v in macros().items()) + f"\\newcommand{{\\nStamp}}{{{results_stamp()}}}\n"


if __name__ == "__main__":
    new = render()
    if "--check" in sys.argv:
        same = OUT.exists() and OUT.read_text(encoding="utf-8") == new
        print("numbers.tex agrees with the results" if same else "numbers.tex is out of date: run python numbers_tex.py")
        sys.exit(not same)
    OUT.write_text(new, encoding="utf-8", newline="\n")
    print(f"{len(macros())} numbers written to {OUT.name}")
