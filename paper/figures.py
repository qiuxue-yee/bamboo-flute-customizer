"""Figures of the paper at their printed size, drawn with the acoustics code and its stored results.

Run with the environment of acoustics/:
    ../acoustics/.venv/Scripts/python figures.py        (bin/python on Linux or macOS)
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "acoustics"))
import numpy as np
from dizi_acoustics import figures as base            # sets the style and gives J(), colours, names
from dizi_acoustics.instruments import FIRST, KEYS
from numbers_tex import estimate, results_stamp

plt, RED, INK, MID, PALE, SH, J = base.plt, base.RED, base.INK, base.MID, base.PALE, base.SH, base.J
from matplotlib.patches import Circle, Ellipse, Rectangle

OUT = HERE / "figures"
COL, FULL = 3.375, 7.0                                # column and text width of paper.tex, inches
plt.rcParams.update({"font.size": 9, "axes.labelsize": 9, "axes.titlesize": 9, "legend.fontsize": 8,
                     "xtick.labelsize": 8.5, "ytick.labelsize": 8.5, "savefig.pad_inches": 0.02})
MARK = dict(zip(KEYS, ("o", "s", "D", "^", "v")))
MINUS = "\u2212"


def save(fig, name):
    """Keep the exact figure size, so that the type is printed at the size set here."""
    fig.savefig(OUT / f"{name}.pdf", metadata={"CreationDate": None})
    plt.close(fig)


def degrees(ax):
    ax.set_xticks(range(8), SH); ax.set_xlabel("Scale degree")


def instrument(key="D"):
    """The tube with every hole named, a cross-section, and the fingerings."""
    g = J(f"geometry_{key}.json"); H = {h["name"]: h for h in g["holes"]}
    R, a = g["outer_diameter"] / 2, g["bore_diameter"] / 2
    fig = plt.figure(figsize=(FULL, 3.05))
    ax = fig.add_axes([0.005, 0.53, 0.99, 0.47]); ax.set_aspect("equal"); ax.axis("off")
    x0, x1 = -36.0, g["open_end_x"]
    ax.add_patch(Rectangle((x0, -R), x1 - x0, 2 * R, fc="white", ec="none"))
    ax.plot([x0, x1, x1, x0], [R, R, -R, -R], color=INK, lw=0.9)
    zig = np.array([[0, R], [2.5, R * .45], [-2.5, R * .1], [2.5, -R * .3], [0, -R]])
    ax.plot(x0 + zig[:, 0], zig[:, 1], color=INK, lw=0.7)
    for s in (1, -1):
        ax.plot([g["plug_face_x"], x1], [s * a] * 2, color=MID, lw=0.6, ls=(0, (4, 2.5)))
    ax.add_patch(Rectangle((g["plug_face_x"] - 13, -a), 13, 2 * a, fc="#dddddd", ec=INK, lw=0.7))
    for h in g["holes"]:
        if h["angle_deg"] == 0:
            ax.add_patch(Ellipse((h["x"], 0), h["size_axial"], h["size_around"], fc=RED if h["kind"] == "embouchure" else "white",
                                 ec=RED if h["kind"] == "embouchure" else INK, lw=1.0))
    b = H["back_a"]; r = b["size_axial"] / 2
    for s in (1, -1):       # rims of the two holes in the back, seen edge-on
        y = s * R * np.sin(np.radians(180 - b["angle_deg"]))
        ax.add_patch(Ellipse((b["x"], y), 2 * r, 2 * r * np.cos(np.radians(180 - b["angle_deg"])), fc="none", ec=INK, lw=0.7, ls=(0, (2, 1.5))))
    def lab(x, t, up=True, dx=0.0, c=INK):
        y = R + 1 if up else -R - 1; s = 1 if up else -1
        ax.plot([x, x + dx], [y, y + 6 * s], color=MID, lw=0.5)
        ax.text(x + dx, y + 7.5 * s, t, ha="center", va="bottom" if up else "top", color=c, linespacing=1.05)
    lab(0, "embouchure\nhole", c=RED); lab(H["membrane"]["x"], "membrane\nhole")
    for i in range(6, 0, -1):
        lab(H[f"h{i}"]["x"], f"hole {i}", dx={3: -4, 2: 5}.get(i, 0))
    lab(H["front2"]["x"] + 10, "two front\nend holes", dx=6); lab(g["plug_face_x"] - 8, "plug", dx=-10)
    lab(b["x"], "two back\nend holes", dx=-9)
    ax.plot([H["front2"]["x"], H["front2"]["x"] + 10, H["front1"]["x"]], [5.5, R + 1, 5.5], color=MID, lw=0.5)
    # distances from the embouchure hole
    y = -R - 9
    ax.plot([0, x1], [y, y], color=INK, lw=0.6)
    xs = [0, H["membrane"]["x"]] + [H[f"h{i}"]["x"] for i in range(6, 0, -1)] + [b["x"], H["front2"]["x"], H["front1"]["x"], x1]
    for i, x in enumerate(xs):
        ax.plot([x, x], [y - 1.6, y + 1.6], color=INK, lw=0.6)
        ax.text(x + {5: -3, 6: 3, 8: -2, 11: 0}.get(i, 0), y - 3.5, f"{x:g}", ha="center", va="top", fontsize=8)
    ax.text(x0 - 4, y, "mm", ha="left", va="center", fontsize=8.5)
    ax.text(x0 - 4, R + 29, f"(a) The {key} design seen from the front, to scale", ha="left", va="bottom")
    ax.set_xlim(x0 - 5, x1 + 6); ax.set_ylim(-R - 16, R + 35)

    ax = fig.add_axes([0.0, 0.0, 0.40, 0.50]); ax.set_aspect("equal"); ax.axis("off")
    for cx, ang, name in ((0, [0], "at a finger hole"), (36, [b["angle_deg"], 360 - b["angle_deg"]], "at the back end holes")):
        ax.add_patch(Circle((cx, 0), R, fc="#e4e4e4", ec=INK, lw=0.8)); ax.add_patch(Circle((cx, 0), a, fc="white", ec=INK, lw=0.8))
        rad = (H["h4"]["size_around"] if ang == [0] else b["size_around"]) / 2
        for t in ang:
            th = np.radians(t); d = np.array([np.sin(th), np.cos(th)]); n = np.array([d[1], -d[0]])
            q = [np.sqrt(a * a - rad * rad), np.sqrt(R * R - rad * rad)]
            P = [np.array([cx, 0]) + d * u + n * s * rad for u, s in ((q[0] - .9, -1), (R + .6, -1), (R + .6, 1), (q[0] - .9, 1))]
            ax.fill(*np.array(P).T, fc="white", ec="none", zorder=3)
            for s in (1, -1):
                e = np.array([np.array([cx, 0]) + d * u + n * s * rad for u in q]); ax.plot(*e.T, color=INK, lw=0.8, zorder=4)
        ax.text(cx, -R - 2.5, name, ha="center", va="top", fontsize=8.5)
    ax.annotate("", (-a * .94, -a * .34), (0, 0), arrowprops=dict(arrowstyle="-|>", lw=0.7, color=INK, shrinkA=0, shrinkB=0, mutation_scale=6), zorder=5)
    ax.text(-a * .40, -a * .42, "$a$", ha="center", va="center")
    rb = H["h4"]["size_around"] / 2
    ax.annotate("", (rb, R + 1.8), (0, R + 1.8), arrowprops=dict(arrowstyle="<|-|>", lw=0.7, color=INK, shrinkA=0, shrinkB=0, mutation_scale=5))
    ax.text(rb / 2, R + 2.4, "$b$", ha="center", va="bottom")
    u = np.array([np.cos(np.radians(-20)), np.sin(np.radians(-20))])
    ax.annotate("", u * a, u * R, arrowprops=dict(arrowstyle="<|-|>", lw=0.7, color=INK, shrinkA=0, shrinkB=0, mutation_scale=5), zorder=5)
    ax.text(*(u * (R + 1.6)), "$t$", ha="left", va="center")
    ax.text(-R - 5.5, R + 6.5, "(b) Cross-sections", ha="left", va="bottom")
    ax.set_xlim(-R - 6, 36 + R + 3); ax.set_ylim(-R - 8, R + 11)

    ax = fig.add_axes([0.42, 0.0, 0.58, 0.50]); ax.axis("off")
    N = [r for r in J(f"notes_{key}.json")["notes"] if r["octave"] == "first"]
    for j, r in enumerate(N):
        for i, c in enumerate(r["fingering"]):
            ax.plot(j, -i, "o", ms=6.2, mfc=INK if c == "X" else "white", mec=INK, mew=0.8)
        ax.text(j, 0.95, SH[j], ha="center", va="center", fontsize=10, color=RED if r["degree"] == "4" else INK)
        ax.text(j, -5.95, r["note"].replace("Ab", "G#").replace("#", "\u266f"), ha="center", va="center", fontsize=8.5)
    for i in range(6):
        ax.text(-0.62, -i, f"hole {6 - i}", ha="right", va="center", fontsize=8.5)
    ax.text(-0.62, 0.95, "degree", ha="right", va="center", fontsize=8.5); ax.text(-0.62, -5.95, "note", ha="right", va="center", fontsize=8.5)
    ax.text(-1.75, 2.05, "(c) Fingerings of the first octave; filled = closed", ha="left", va="center")
    ax.set_xlim(-1.8, 7.5); ax.set_ylim(-6.4, 2.5)
    save(fig, "instrument")


def pressure(key="D", show=("5", "1", "#4", "4")):
    """Four of the standing waves of acoustics/figures/standing_waves.pdf at column width."""
    from dizi_acoustics.notes import standing_waves
    fl, out = standing_waves(key)
    fig, axs = plt.subplots(len(show), 1, figsize=(COL, 2.75), sharex=True)
    fig.subplots_adjust(0.075, 0.152, 0.86, 0.995, hspace=0.10)
    for ax, d in zip(axs, show):
        f, x, p, pat = out[d]
        ax.fill_between(x * 1e3, -np.abs(p), np.abs(p), color=RED, alpha=0.13, lw=0)
        ax.plot(x * 1e3, p, color=RED, lw=1.1); ax.plot(x * 1e3, -p, color=RED, lw=0.6, alpha=0.7); ax.axhline(0, color=PALE, lw=0.5, zorder=0)
        for h, c in zip(fl.fingers, pat):
            ax.plot(h.x * 1e3, 0, "o", ms=4.8, mfc=INK if c == "X" else "white", mec=INK, mew=0.8, zorder=5)
        for h in fl.vents:
            ax.plot(h.x * 1e3, 0, "o", ms=3.0, mfc="white", mec=MID, mew=0.7, zorder=5)
        ax.plot(fl.membrane.x * 1e3, 0, "s", ms=3.4, mfc="white", mec=MID, mew=0.7, zorder=5)
        ax.set_ylim(-1.15, 1.15); ax.set_yticks([]); ax.spines["left"].set_visible(False)
        last = ax is axs[-1]; ax.spines["bottom"].set_visible(last)
        if not last: ax.tick_params(bottom=False)
        ax.text(-0.02, 0.5, d.replace("#", "\u266f"), transform=ax.transAxes, ha="right", va="center", fontsize=10)
        ax.text(1.015, 0.5, f"{f:.0f} Hz", transform=ax.transAxes, ha="left", va="center", fontsize=8.5)
    axs[-1].set_xlabel("Distance from the embouchure hole (mm)"); axs[-1].set_xlim(0, fl.end * 1e3)
    save(fig, "pressure")


def validation():
    v = J("validation.json"); fe = J("fem3d_check.json"); b = v["bangdi"]
    fig, axs = plt.subplots(1, 3, figsize=(FULL, 2.5)); fig.subplots_adjust(0.082, 0.17, 0.99, 0.91, wspace=0.42)
    ax = axs[0]; x = np.arange(7)
    for st, c, m in (("sealed", INK, "o"), ("membrane", RED, "s")):
        for tag, face, lb in (("with_published_embouchure_term", c, " *"), ("as_dimensioned", "white", "")):
            ax.plot(x, np.array(b[f"{st}_{tag}"]["error_cents"])[:, 0], m + "-", color=c, mfc=face, ms=3.6, lw=0.7, label=st + lb)
    ax.axhline(0, color=PALE, lw=.6, zorder=0); ax.set_xticks(x, b["note"]); ax.set_ylim(-137, 8); ax.set_ylabel(f"Model {MINUS} measurement (cents)")
    h, l = ax.get_legend_handles_labels()
    ax.legend([h[i] for i in (1, 0, 3, 2)], [l[i] for i in (1, 0, 3, 2)], loc="lower left", ncol=2, fontsize=8, columnspacing=0.5, handletextpad=0.3, handlelength=1.2, borderaxespad=0.0, bbox_to_anchor=(-0.02, 0))
    ax.set_title("(a) Measured F bangdi"); ax.set_xlabel("Nominal note of the fingering")
    ax = axs[1]; ticks = []
    for i, k in enumerate(["bangdi", *KEYS]):
        r = [-z["cents"] for z in fe if z["instrument"] == k]; xx = i * 1.1 + np.arange(len(r)) * .1; ticks.append(xx.mean())
        ax.plot(xx, r, "o", color=RED if i else INK, ms=3.2, mfc=RED if i else "white")
    ax.axhline(0, color=PALE, lw=.6, zorder=0); ax.set_xticks(ticks, ["bangdi", *KEYS]); ax.set_ylim(-12, 8)
    ax.set_ylabel(f"3-D elements {MINUS} matrix (cents)"); ax.set_title("(b) Two methods"); ax.set_xlabel("Instrument")
    ax = axs[2]; pi = v["published_instruments"]; A = np.array([pi[k]["membrane"]["first"] for k in KEYS])
    ax.fill_between(range(8), A.min(0), A.max(0), color=RED, alpha=.13, lw=0)
    for r in A: ax.plot(range(8), r, "-", color="#bbbbbb", lw=.7)
    ax.plot(range(8), A.mean(0), "o-", color=RED, ms=3.6); ax.axhline(0, color=INK, lw=.5); degrees(ax); ax.set_ylim(-45, 55)
    ax.set_title("(c) Published dimensions"); ax.set_ylabel(f"Model {MINUS} equal temperament (cents)")
    save(fig, "validation")


def intonation():
    fig, axs = plt.subplots(2, 1, figsize=(COL, 3.25), gridspec_kw=dict(height_ratios=[1, 2.1])); fig.subplots_adjust(0.15, 0.12, 0.99, 0.937, hspace=0.55)
    for ax, o, t in zip(axs, ("first", "second"), ("(a) First octave", "(b) Second octave, not a design target")):
        for k in KEYS:
            q = [r for r in J(f"notes_{k}.json")["notes"] if r["octave"] == o]
            ax.plot(range(len(q)), [r["cents"] for r in q], MARK[k] + "-", color=RED if k == "D" else INK, ms=3.6, lw=0.6,
                    mfc="white" if k != "D" else RED, label=k)
        ax.set_xticks(range(len(q)), [r["degree"].replace("#", "\u266f").replace("'", "\u2032") for r in q])
        ax.axhspan(-10, 10, color="#eeeeee", zorder=0, lw=0); ax.axhline(0, color=MID, lw=0.5); ax.set_title(t); ax.set_ylabel("Error (cents)")
    axs[0].set_ylim(-13, 13); axs[1].set_ylim(-42, 30); axs[1].set_xlabel("Scale degree")
    axs[1].legend(ncol=5, loc="upper left", handletextpad=0.2, columnspacing=0.9, handlelength=1.4, borderaxespad=0.1)
    save(fig, "intonation")


def scaling():
    s = J("scaling.json"); e = s["D_to_G"]; b = s["bore_exponent"]
    fig, axs = plt.subplots(1, 2, figsize=(FULL, 2.75)); fig.subplots_adjust(0.082, 0.155, 0.98, 0.92, wspace=0.24)
    ax = axs[0]
    ax.plot(range(8), estimate(s), "x", color=INK, ms=5, mew=1.0, label="the same, simple estimate")
    for n, c, st, lb in (("scale_axial", INK, "o-", "lengths \u00d7 0.749"), ("scale_axial_tuned", MID, "s-", "lengths \u00d7 0.711"),
                         ("scale_all", INK, "^--", "everything \u00d7 0.749"), ("target", RED, "o-", "G design")):
        ax.plot(range(8), e[n]["cents"], st, color=c, ms=3.8, mfc="white" if c != RED else RED, label=lb)
    ax.axhline(0, color=PALE, lw=0.6, zorder=0); degrees(ax); ax.set_ylabel("Error in the key of G (cents)"); ax.set_ylim(-275, 45)
    ax.set_title("(a) A D dizi turned into a G dizi")
    h, l = ax.get_legend_handles_labels(); o = [1, 0, 2, 3, 4]
    ax.legend([h[i] for i in o], [l[i] for i in o], loc="lower left", handlelength=1.7, handletextpad=0.5, ncol=2, columnspacing=0.8, borderaxespad=0.2)
    ax = axs[1]; p = np.array(b["exponents"]); C = np.array(b["cents"])
    ax.fill_between(p, C.min(1), C.max(1), color=RED, alpha=0.15, lw=0); ax.plot(p, b["mean"], color=RED)
    ax.axhline(0, color=PALE, lw=0.6, zorder=0); ax.set_xlabel(r"Exponent $p$ in $a\propto\lambda^{\,p}$"); ax.set_ylabel("Pitch change against D (cents)")
    r = b["exponent_of_published_bores"]; ax.set_ylim(-180, 160); ax.set_xlim(0, 1.5)
    for q, t, ha, dx in ((0.5, "similarity\nrule", "right", -.02), (r, "published\nbores", "left", .02)):
        ax.axvline(q, color=INK, lw=0.7, ls=":"); ax.text(q + dx, 152, t, va="top", ha=ha)
    ax.text(1.48, -62, "line: mean of eight notes\nband: their range", color=RED, va="top", ha="right"); ax.set_title("(b) Lengths and bore scaled, holes and wall unchanged")
    save(fig, "scaling")


def positions():
    s = J("scaling.json")["positions"]; f1 = np.array([[r["target_hz"] for r in J(f"notes_{k}.json")["notes"] if r["degree"] == "1"][0] for k in KEYS]); lam = 347e3 / 2 / f1
    fig, ax = plt.subplots(figsize=(COL, 3.0)); fig.subplots_adjust(0.15, 0.134, 0.83, 0.995)
    A, B = s["this work"]["positions_mm"], s["CN203480822U mid-range"]["positions_mm"]
    names = ["h6", "h5", "h4", "h3", "h2", "h1", "back"]; lb = [f"hole {i}" for i in range(6, 0, -1)] + ["back holes"]
    L = np.array([lam.min() - 8, lam.max() + 6])
    for i, n in enumerate(names):
        q = s["this work"][n]; ax.plot(L, q["alpha"] * L - q["beta_mm"], color=RED, lw=0.7)
        ax.plot(lam, [A[k][i] for k in KEYS], "o", color=RED, ms=3.4, label="this work" if i == 0 else None)
        ax.plot(lam, [B[k][i] for k in KEYS], "s", mfc="none", mec=INK, ms=4.6, mew=0.7, label="patent mid-range" if i == 0 else None)
        ax.text(L[1] + 4, q["alpha"] * L[1] - q["beta_mm"], lb[i], va="center", fontsize=8.5)
    for l, k in zip(lam, KEYS): ax.text(l, 84, k, ha="center", va="bottom")
    ax.set_xlim(L[0], L[1] + 2); ax.set_ylim(80, 405); ax.set_xlabel("Half wavelength of degree 1 (mm)"); ax.set_ylabel("Distance from the embouchure hole (mm)")
    ax.legend(loc="upper left", handletextpad=0.3, borderaxespad=0.1); save(fig, "positions")


def uncertainty(key="D"):
    u = J("uncertainty.json")[key]["summary"]; x = np.arange(8)
    fig, axs = plt.subplots(1, 3, figsize=(FULL, 2.3), gridspec_kw=dict(width_ratios=[1, 1, 1.0])); fig.subplots_adjust(0.082, 0.18, 0.99, 0.90, wspace=0.36)
    for ax, n, t in ((axs[0], "total", "(a) Everything varies"), (axs[1], "total_relative", "(b) Common shift removed")):
        q = np.array(u[n]); ax.fill_between(x, q[0], q[4], color=RED, alpha=0.13, lw=0, label="95 %"); ax.fill_between(x, q[1], q[3], color=RED, alpha=0.28, lw=0, label="68 %")
        ax.plot(x, q[2], color=RED, lw=1); ax.axhline(0, color=INK, lw=0.5); degrees(ax); ax.set_title(t); ax.set_ylim(-85, 100)
    axs[0].set_ylabel("Error (cents)"); axs[0].legend(loc="upper left", ncol=2, borderaxespad=0.1)
    ax = axs[2]; c = u["by_cause"]; order = ["blowing", "temperature", "printing", "membrane", "finger and loss"]; y = np.arange(5)[::-1]
    rms = lambda k: [np.sqrt(np.mean(np.square(c[o][k]))) for o in order]; A, B = rms("sd"), rms("sd_relative")
    ax.barh(y + .19, A, .34, color=PALE, label="absolute pitch"); ax.barh(y - .19, B, .34, color=RED, label="between notes")
    for yy, p, q in zip(y, A, B):
        ax.text(p + .5, yy + .19, f"{p:.1f}", va="center", fontsize=7.5); ax.text(q + .5, yy - .19, f"{q:.1f}", va="center", fontsize=7.5)
    ax.set_yticks(y, ["blowing", "room", "dimensions", "membrane", "pads, losses"]); ax.tick_params(axis="y", length=0); ax.set_xlim(0, 31)
    ax.set_xlabel("Standard deviation (cents)"); ax.legend(loc="lower right", borderaxespad=0.1, handlelength=1.2); ax.set_title("(c) Causes")
    save(fig, "uncertainty")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for f in (instrument, pressure, validation, intonation, scaling, positions, uncertainty):
        f(); print("figure", f.__name__, flush=True)
    (OUT / "results.sha256").write_text(results_stamp() + "\n")
