"""All figures, drawn only from the files in results/ and data/ (plus quick model curves)."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from .design import RES, ROOT, load
from .instruments import FIRST, SECOND, KEYS, DATA, patent, target
from .player import played, z_face
from .tmm import Membrane, input_impedance

RED, INK, MID, PALE = "#a32a1f", "#111111", "#777777", "#cccccc"
FIG = ROOT / "figures"
plt.rcParams.update({
    "font.family": "STIXGeneral", "mathtext.fontset": "stix", "font.size": 10, "axes.labelsize": 10,
    "axes.titlesize": 10, "axes.titlelocation": "left", "legend.fontsize": 9, "xtick.labelsize": 9, "ytick.labelsize": 9,
    "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.7, "lines.linewidth": 1.2,
    "xtick.major.width": 0.7, "ytick.major.width": 0.7, "legend.frameon": False, "pdf.fonttype": 42,
    "axes.edgecolor": INK, "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
    "axes.unicode_minus": True, "savefig.dpi": 200, "figure.dpi": 100})
DEG = [r[0] for r in FIRST]
SH = [d.replace("#", "\u266f") for d in DEG]
J = lambda n: json.loads((RES / n).read_text())


def save(fig, name):
    FIG.mkdir(exist_ok=True)
    fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight", metadata={"CreationDate": None})
    fig.savefig(FIG / f"{name}.png", bbox_inches="tight")
    plt.close(fig)


def instruments():
    """Five designs drawn to scale."""
    fig, ax = plt.subplots(figsize=(6.8, 3.4))
    for i, k in enumerate(KEYS):
        g = J(f"geometry_{k}.json"); y = -i * 40.0; R, a = g["outer_diameter"] / 2, g["bore_diameter"] / 2
        x0, x1 = g["head_end_x_suggested"], g["open_end_x"]
        ax.add_patch(plt.Rectangle((x0, y - R), x1 - x0, 2 * R, fc="white", ec=INK, lw=0.8))
        ax.plot([g["plug_face_x"]] * 2, [y - a, y + a], color=INK, lw=1.4)
        ax.plot([g["plug_face_x"], x1], [y + a] * 2, color=PALE, lw=0.6); ax.plot([g["plug_face_x"], x1], [y - a] * 2, color=PALE, lw=0.6)
        for h in g["holes"]:
            if h["angle_deg"] == 0:
                fill = {"finger": INK, "embouchure": RED, "membrane": "white", "vent": "white"}[h["kind"]]
                ax.add_patch(matplotlib.patches.Ellipse((h["x"], y), h["size_axial"], h["size_around"], fc=fill,
                                                        ec=RED if h["kind"] == "embouchure" else INK, lw=0.8))
        b = [h for h in g["holes"] if h["name"] == "back_a"][0]
        ax.plot([b["x"] - 4.3, b["x"] + 4.3], [y - R * 0.77] * 2, color=INK, lw=2.2, solid_capstyle="butt")
        ax.plot([b["x"] - 4.3, b["x"] + 4.3], [y + R * 0.77] * 2, color=INK, lw=2.2, solid_capstyle="butt")
        ax.text(x0 - 12, y, k, ha="right", va="center", fontsize=11)
    ax.set_xlim(-275, 460); ax.set_ylim(-4 * 40 - 22, 24); ax.set_aspect("equal")
    ax.set_yticks([]); ax.spines["left"].set_visible(False)
    ax.set_xlabel("Distance from the embouchure hole (mm)")
    y0 = 19
    g = J("geometry_C.json"); X = {h["name"]: h["x"] for h in g["holes"]}
    for t, x in (("embouchure", -18), ("membrane", X["membrane"]), ("six finger holes", (X["h6"] + X["h1"]) / 2), ("end holes", X["front2"] + 4)):
        ax.text(x, y0, t, ha="center", va="bottom", fontsize=9)
    save(fig, "instruments")


def standing_waves(key="D"):
    from .notes import standing_waves as sw
    fl, out = sw(key)
    fig, axs = plt.subplots(8, 1, figsize=(6.6, 7.4), sharex=True, gridspec_kw=dict(hspace=0.25))
    for ax, (d, (f, x, p, pat)), s in zip(axs, out.items(), SH):
        ax.fill_between(x * 1e3, -np.abs(p), np.abs(p), color=RED, alpha=0.13, lw=0)
        ax.plot(x * 1e3, p, color=RED); ax.plot(x * 1e3, -p, color=RED, lw=0.6, alpha=0.7)
        ax.axhline(0, color=PALE, lw=0.5, zorder=0)
        for h, c in zip(fl.fingers, pat):
            ax.plot(h.x * 1e3, 0, "o", ms=6.5, mfc=INK if c == "X" else "white", mec=INK, mew=0.9, zorder=5)
        for h in fl.vents:
            ax.plot(h.x * 1e3, 0, "o", ms=4.2, mfc="white", mec=MID, mew=0.8, zorder=5)
        ax.plot(fl.membrane.x * 1e3, 0, "s", ms=4.5, mfc="white", mec=MID, mew=0.8, zorder=5)
        ax.set_ylim(-1.18, 1.18); ax.set_yticks([]); ax.spines["left"].set_visible(False); ax.spines["bottom"].set_visible(ax is axs[-1])
        if ax is not axs[-1]: ax.tick_params(bottom=False)
        ax.text(-0.012, 0.5, s, transform=ax.transAxes, ha="right", va="center", fontsize=12)
        ax.text(1.01, 0.5, f"{f:.0f} Hz", transform=ax.transAxes, ha="left", va="center")
    axs[-1].set_xlabel("Distance from the embouchure hole (mm)"); axs[-1].set_xlim(0, fl.end * 1e3)
    axs[0].set_title(f"Acoustic pressure along the bore of the {key} dizi, first octave (normalised)", pad=8)
    save(fig, "standing_waves")


def admittance(key="D"):
    fl = load(key); f = np.arange(200, 5001, 2.5)
    fig, axs = plt.subplots(3, 1, figsize=(6.6, 5.6), sharex=True, gridspec_kw=dict(hspace=0.28))
    for ax, (pat, t) in zip(axs, (("XXXXXX", "All holes closed (5)"), ("XXXOOO", "Three holes open (1)"), ("OXXOOO", "Cross-fingering (4)"))):
        for mem, c, lab in ((None, INK, "membrane hole sealed"), (Membrane(), RED, "membrane fitted")):
            o = played(mem); y = 1 / (input_impedance(f, fl, pat, o) + z_face(f))
            ax.plot(f, 20 * np.log10(np.abs(y) / 1e-6), color=c, lw=1.1, label=lab)
        ax.text(0.99, 0.93, t, transform=ax.transAxes, ha="right", va="top"); ax.set_ylim(-52, 22)
    axs[1].set_ylabel(r"Admittance of the played flute (dB re $10^{-6}$ m$^3$ s$^{-1}$ Pa$^{-1}$)")
    axs[0].legend(loc="lower left", ncol=2, bbox_to_anchor=(0, 1.0)); axs[-1].set_xlabel("Frequency (Hz)"); axs[-1].set_xlim(200, 5000)
    save(fig, "admittance")


def intonation():
    fig, axs = plt.subplots(1, 2, figsize=(6.8, 2.9), gridspec_kw=dict(width_ratios=[8, 7], wspace=0.25), sharey=True)
    mk = dict(zip(KEYS, ("o", "s", "D", "^", "v")))
    for k in KEYS:
        n = J(f"notes_{k}.json")["notes"]
        for ax, o in zip(axs, ("first", "second")):
            q = [r for r in n if r["octave"] == o]
            ax.plot(range(len(q)), [r["cents"] for r in q], mk[k] + "-", color=RED if k == "D" else INK, ms=4, lw=0.6,
                    mfc="white" if k != "D" else RED, label=k)
            ax.set_xticks(range(len(q)), [r["degree"].replace("#", "\u266f").replace("'", "\u2032") for r in q])
    for ax, t in zip(axs, ("First octave (design target)", "Second octave (reported only)")):
        ax.axhspan(-10, 10, color="#eeeeee", zorder=0, lw=0); ax.axhline(0, color=MID, lw=0.5); ax.set_title(t); ax.set_xlabel("Scale degree")
    axs[0].set_ylabel("Error (cents)"); axs[0].legend(ncol=5, loc="lower left", title="Key", handletextpad=0.3, columnspacing=1.0)
    axs[0].set_ylim(-45, 30)
    save(fig, "intonation")


def scaling():
    s = J("scaling.json"); e = s["D_to_G"]; b = s["bore_exponent"]
    fig, axs = plt.subplots(1, 2, figsize=(6.8, 3.2), gridspec_kw=dict(wspace=0.32))
    ax = axs[0]
    for n, c, st, lab, dy in (("scale_axial", INK, "o-", "lengths \u00d7 0.749", 0), ("scale_axial_tuned", MID, "s-", "lengths \u00d7 0.711", 0),
                          ("scale_all", INK, "^--", "all dimensions \u00d7 0.749", 0), ("target", RED, "o-", "redesigned", 0)):
        ax.plot(range(8), e[n]["cents"], st, color=c, ms=4, mfc="white" if c != RED else RED, label=lab)
    ax.axhline(0, color=PALE, lw=0.6, zorder=0); ax.set_xticks(range(8), SH); ax.set_xlabel("Scale degree"); ax.set_ylabel("Error in the key of G (cents)")
    ax.set_title("(a) A D dizi turned into a G dizi"); ax.legend(loc="lower left", handlelength=2.2); ax.set_ylim(-255, 45)
    ax = axs[1]; p = np.array(b["exponents"]); C = np.array(b["cents"])
    ax.fill_between(p, C.min(1), C.max(1), color=RED, alpha=0.15, lw=0); ax.plot(p, b["mean"], color=RED, label="mean of eight notes")
    ax.axhline(0, color=PALE, lw=0.6, zorder=0); ax.set_xlabel(r"Exponent $p$ in bore $\propto$ (1/frequency)$^p$"); ax.set_ylabel("Error in the key of G (cents)")
    r = b["exponent_of_published_bores"]; ax.axvline(r, color=INK, lw=0.7, ls=":"); ax.text(r + 0.03, -160, "published\ninstruments", va="bottom")
    ax.text(0.04, 95, "band: range over\neight notes", color=RED); ax.set_title("(b) Bore also scaled, holes unchanged"); ax.set_xlim(0, 1.5)
    save(fig, "scaling")


def positions():
    s = J("scaling.json")["positions"]; f1 = np.array([target(k, 0) for k in KEYS]); lam = 347e3 / 2 / f1
    fig, ax = plt.subplots(figsize=(4.9, 4.1)); A = s["this work"]["positions_mm"]; B = s["CN203480822U mid-range"]["positions_mm"]
    names = ["h6", "h5", "h4", "h3", "h2", "h1", "back"]; lab = ["hole 6", "hole 5", "hole 4", "hole 3", "hole 2", "hole 1", "back end holes"]
    L = np.array([lam.min() - 8, lam.max() + 6])
    for i, n in enumerate(names):
        q = s["this work"][n]; ax.plot(L, q["alpha"] * L - q["beta_mm"], color=RED, lw=0.8)
        ax.plot(lam, [A[k][i] for k in KEYS], "o", color=RED, ms=4, label="this work" if i == 0 else None)
        ax.plot(lam, [B[k][i] for k in KEYS], "s", mfc="none", mec=INK, ms=5, mew=0.8, label="CN203480822U (2014)" if i == 0 else None)
        ax.text(L[1] + 4, q["alpha"] * L[1] - q["beta_mm"], lab[i], va="center", fontsize=9)
    for l, k in zip(lam, KEYS): ax.text(l, 88, k, ha="center", fontsize=10)
    ax.set_xlim(L[0], L[1] + 2); ax.set_ylim(80, 410); ax.set_xlabel("Half wavelength of degree 1 (mm)"); ax.set_ylabel("Distance from the embouchure hole (mm)")
    ax.legend(loc="upper left"); save(fig, "positions")


def sensitivity(key="D"):
    u = J("uncertainty.json")[key]; Jm = np.array(u["jacobian"]["J"]) * 0.2; nm = u["jacobian"]["names"]
    pick = ["d_embouchure", "d_membrane", "d_h6", "d_h5", "d_h4", "d_h3", "d_h2", "d_h1", "d_vents", "bore", "wall",
            "x_h6", "x_h5", "x_h4", "x_h3", "x_h2", "x_h1", "x_back", "plug"]
    lab = ["embouchure hole", "membrane hole"] + [f"hole {i}" for i in range(6, 0, -1)] + ["end holes", "bore diameter", "wall thickness"] + \
          [f"hole {i}" for i in range(6, 0, -1)] + ["back end holes", "plug"]
    M = Jm[[nm.index(p) for p in pick]]
    fig, ax = plt.subplots(figsize=(5.6, 5.6)); cm = matplotlib.colors.LinearSegmentedColormap.from_list("r", ["white", RED])
    ax.imshow(np.abs(M), cmap=cm, vmin=0, vmax=10, aspect="auto")
    for i in range(M.shape[0]):
        for j in range(8):
            v = M[i, j]
            ax.text(j, i, "0" if abs(v) < .05 else f"{v:+.1f}".replace("-", "\u2212"), ha="center", va="center", fontsize=8.5,
                    color="white" if abs(v) > 5.5 else (INK if abs(v) >= .5 else MID))
    ax.set_xticks(range(8), SH); ax.set_yticks(range(len(lab)), lab); ax.tick_params(length=0)
    for s in ax.spines.values(): s.set_visible(False)
    for y in (8.5, 10.5): ax.axhline(y, color=INK, lw=0.7)
    for y, t in ((4, "diameter"), (9.5, "tube"), (14.5, "position")):
        ax.text(7.75, y, t, rotation=270, va="center", ha="left", fontsize=9)
    ax.set_xlabel("Scale degree"); ax.set_title(f"Pitch change in cents when one dimension is 0.2 mm larger ({key} dizi)", x=-0.25, pad=8)
    save(fig, "sensitivity")


def uncertainty(key="D"):
    u = J("uncertainty.json")[key]["summary"]; x = np.arange(8)
    fig, axs = plt.subplots(1, 2, figsize=(6.8, 3.0), gridspec_kw=dict(wspace=0.3))
    for ax, n, t in ((axs[0], "total", "(a) Everything varies"), (axs[1], "total_relative", "(b) After tuning the whole flute")):
        q = np.array(u[n]); ax.fill_between(x, q[0], q[4], color=RED, alpha=0.13, lw=0, label="95 %"); ax.fill_between(x, q[1], q[3], color=RED, alpha=0.28, lw=0, label="68 %")
        ax.plot(x, q[2], color=RED, lw=1); ax.axhline(0, color=INK, lw=0.5); ax.set_xticks(x, SH); ax.set_title(t); ax.set_xlabel("Scale degree"); ax.set_ylim(-85, 105)
    axs[0].set_ylabel("Error (cents)"); axs[0].legend(loc="upper left", ncol=2)
    save(fig, "uncertainty")


def causes(key="D"):
    c = J("uncertainty.json")[key]["summary"]["by_cause"]; order = ["blowing", "temperature", "printing", "membrane", "finger and loss"]
    fig, ax = plt.subplots(figsize=(5.4, 2.5)); y = np.arange(len(order))[::-1]
    a = [np.sqrt(np.mean(np.square(c[o]["sd"]))) for o in order]; b = [np.sqrt(np.mean(np.square(c[o]["sd_relative"]))) for o in order]
    ax.barh(y + .19, a, .34, color=PALE, label="absolute pitch"); ax.barh(y - .19, b, .34, color=RED, label="between notes")
    for yy, u, v in zip(y, a, b):
        ax.text(u + .4, yy + .19, f"{u:.1f}", va="center", fontsize=8.5); ax.text(v + .4, yy - .19, f"{v:.1f}", va="center", fontsize=8.5)
    ax.set_yticks(y, ["blowing (lips, breath)", "room 15 to 30 \u00b0C", "printing errors", "membrane tension", "finger pads, roughness"]); ax.tick_params(axis="y", length=0)
    ax.set_xlabel("Standard deviation (cents)"); ax.legend(loc="lower right"); save(fig, "uncertainty_causes")


def validation():
    v = J("validation.json"); fe = J("fem3d_check.json"); d = json.loads((DATA / "luan2025_bangdi_f.json").read_text())
    fig, axs = plt.subplots(2, 2, figsize=(6.9, 6.0), gridspec_kw=dict(hspace=0.45, wspace=0.32)); ax = axs[0, 0]
    x = np.arange(7); b = v["bangdi"]
    for st, c, m in (("sealed", INK, "o"), ("membrane", RED, "s")):
        for tag, face, lb in (("with_published_embouchure_term", c, ", \u22121.7 mm"), ("as_dimensioned", "white", "")):
            E = np.array(b[f"{st}_{tag}"]["error_cents"])[:, 0]
            ax.plot(x, E, m + "-", color=c, mfc=face, ms=4, lw=0.7, label=st + lb)
    ax.axhline(0, color=PALE, lw=.6, zorder=0); ax.set_xticks(x, d["notes"]); ax.set_ylim(-135, 12); ax.set_ylabel("Model \u2212 measurement (cents)")
    ax.legend(loc="lower left", ncol=2, fontsize=8, columnspacing=0.8, handletextpad=0.4); ax.set_title("(a) First resonance, F bangdi"); ax.set_xlabel("Fingering of")
    ax = axs[0, 1]; q = v["single_holes"]; D = json.loads((DATA / "dickens2007_hole_outer_correction.json").read_text())
    for s, c, m in zip(D["sets"], (PALE, MID, INK), ("^", "o", "s")):
        t = s["t_mm"]; ax.plot(np.array(s["b_mm"]) / (7.5 + t), s["delta_over_b"], m, mfc="none", mec=c if c != PALE else "#aaaaaa", ms=4.5, label=f"measured, {t:g} mm wall")
    F = [r for r in q if r["t"] in (1.0, 2.5, 5.0)]
    ax.plot([r["b"] / (7.5 + r["t"]) for r in F], [r["fem_delta_over_b"] for r in F], "x", color=RED, ms=5.5, mew=1.3, label="3-D finite elements")
    r = np.linspace(0.05, .9, 60); ax.plot(r, .8216 - .47 * r ** .8, color=RED, lw=.9, label="formula used"); ax.set_ylim(0.3, 1.2)
    ax.legend(loc="upper right", fontsize=8); ax.set_xlabel("Hole radius / outer tube radius"); ax.set_ylabel("Outer correction / hole radius"); ax.set_title("(b) One open finger hole")
    ax = axs[1, 0]; pos = 0; ticks = []
    for k in ["bangdi", *KEYS]:
        r = [z for z in fe if z["instrument"] == k]; xx = pos + np.arange(len(r)) * .1
        ax.plot(xx, [-z["cents"] for z in r], "o", color=RED if k != "bangdi" else INK, ms=3.5, mfc=RED if k != "bangdi" else "white"); ticks.append(xx.mean()); pos += 1.1
    ax.axhline(0, color=PALE, lw=.6, zorder=0); ax.set_xticks(ticks, ["bangdi", *KEYS]); ax.set_ylim(-12, 12)
    ax.set_ylabel("3-D finite elements \u2212 matrix (cents)"); ax.set_title("(c) Two independent methods"); ax.set_xlabel("Instrument (one dot per fingering)")
    ax = axs[1, 1]; pi = v["published_instruments"]; A = np.array([pi[k]["membrane"]["first"] for k in KEYS])
    ax.fill_between(range(8), A.min(0), A.max(0), color=RED, alpha=.13, lw=0)
    for r in A: ax.plot(range(8), r, "-", color=PALE, lw=.7)
    ax.plot(range(8), A.mean(0), "o-", color=RED, ms=4); ax.axhline(0, color=INK, lw=.5); ax.set_xticks(range(8), SH); ax.set_ylim(-60, 80)
    ax.set_title("(d) Published dimensions, five keys"); ax.set_ylabel("Predicted \u2212 equal temperament (cents)"); ax.set_xlabel("Scale degree")
    save(fig, "validation")


ALL = [instruments, standing_waves, admittance, intonation, scaling, positions, sensitivity, uncertainty, causes, validation]


def run():
    for f in ALL:
        f(); print("figure", f.__name__, flush=True)


if __name__ == "__main__":
    run()
