"""Published instruments and the standard fingering, as model objects (SI units)."""
import json
from pathlib import Path
import numpy as np
from .tmm import Flute, Hole

DATA = Path(__file__).resolve().parent.parent / "data"
A4 = 440.0
KEYS = ("C", "D", "E", "F", "G")
# frequency of scale degree 1 (three finger holes open, all others closed)
SEMITONE_OF_1 = {"C": 3, "D": 5, "E": 7, "F": 8, "G": 10}      # above A4

# Standard fingering with all holes closed = 5. Holes listed from the mouth (hole 6 ... hole 1).
# Tsai & Auhagen (2005) Table 1 and an independent chart (thelaptop.info) agree on these.
FIRST = [("5", "XXXXXX", -5), ("6", "XXXXXO", -3), ("7", "XXXXOO", -1), ("1", "XXXOOO", 0),
         ("2", "XXOOOO", 2), ("3", "XOOOOO", 4), ("4", "OXXOOO", 5), ("#4", "OOOOOO", 6)]
SECOND = [("5'", "OXXXXX", 7), ("6'", "XXXXXO", 9), ("7'", "XXXXOO", 11), ("1'", "XXXOOO", 12),
          ("2'", "XXOOOO", 14), ("3'", "XOOOOO", 16), ("#4'", "OOOOOO", 18)]
NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]


def target(key, semis, a4=A4):
    return a4 * 2 ** ((SEMITONE_OF_1[key] + semis) / 12)


def note_name(key, semis):
    n = 69 + SEMITONE_OF_1[key] + semis
    return f"{NAMES[n % 12]}{n // 12 - 1}"


def bangdi():
    d = json.loads((DATA / "luan2025_bangdi_f.json").read_text())
    x = np.array(d["hole_x"]) / 1e3; b = np.array(d["hole_radius"]) / 1e3
    bore = [(u / 1e3, r / 1e3) for u, r in zip(d["bore_x"], d["bore_radius"])]
    # the table lists two radii at 334.3 mm (6.2 and 5.8, a small step); use their mean
    bore = bore[:13] + [(bore[13][0], (bore[13][1] + bore[14][1]) / 2), bore[15]]
    H = lambda i, name, n=1: Hole(x[i], b[i], name, n)
    fl = Flute(tuple(bore), d["hole_height"] / 1e3, b[0], H(1, "membrane"),
               tuple(H(i, f"h{8 - i}") for i in range(2, 8)),
               (H(8, "back", 2), H(9, "front2"), H(10, "front1")), "F bangdi (Luan et al. 2025)")
    return fl, d


def patent(key):
    """Mid-range dimensions of the five instruments in CN203480822U."""
    d = json.loads((DATA / "patent_cn203480822u.json").read_text())
    k = d["keys"][key]
    x = np.mean(k["x"], 1) / 1e3
    a = np.mean(k["bore"]) / 2e3; wall = (np.mean(k["outer"]) - np.mean(k["bore"])) / 2e3
    eq = lambda n: float(np.sqrt(np.mean(d["common"][n][0]) * np.mean(d["common"][n][1])) / 2e3)
    b, be, bm = eq("other_hole_axes"), eq("embouchure_axes"), eq("membrane_axes")
    H = lambda i, name, n=1: Hole(float(x[i]), b, name, n)
    return Flute(((-float(np.mean(k["cork"])) / 1e3, a), (float(x[10]), a)), wall, be,
                 Hole(float(x[0]), bm, "membrane"), tuple(H(i, f"h{7 - i}") for i in range(1, 7)),
                 (H(7, "back", 2), H(8, "front2"), H(9, "front1")), f"{key} (CN203480822U, mid-range)")
