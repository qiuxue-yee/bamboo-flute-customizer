"""Collects what the web page needs from the computed results into data/dizi.json.

Run from the repository root:  acoustics/.venv/Scripts/python site/build_data.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "acoustics"))
from dizi_acoustics.notes import standing_waves  # noqa: E402

RES = ROOT / "acoustics" / "results"
KEYS, POINTS = "CDEFG", 201


def spelled(key, degree, name):
    """The note under the name it has in this key: G#5 in D, where the results write Ab5."""
    tone = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
    pitch = lambda n: (tone[n[0]] + n.count("#") - n[1:].count("b")) % 12
    letter = "CDEFGAB"[("CDEFGAB".index(key) + int(degree[-1]) - 1) % 7]
    for sign in ("", "#", "b"):
        if pitch(letter + sign) == pitch(name):
            return letter + sign + name[-1]
    raise ValueError((key, degree, name))


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def key_data(key):
    g, n = read(RES / f"geometry_{key}.json"), read(RES / f"notes_{key}.json")
    _, waves = standing_waves(key, POINTS)
    notes = []
    for r in n["notes"]:
        if r["octave"] == "first":
            f, x, p, pattern = waves[r["degree"]]
            assert pattern == r["fingering"] and abs(f - r["model_hz"]) < 0.02, (key, r["degree"], f)
            notes.append(dict(
                degree=r["degree"], name=spelled(key, r["degree"], r["note"]), fingering=pattern, target=r["target_hz"], hz=r["model_hz"], cents=r["cents"],
                peaks=[[q["hz"], q["Q"], q["relative_admittance"]] for q in r["resonances"]],
                wave=[round(float(v), 3) for v in p]))
    return dict(
        length=g["total_length_suggested"], head=g["head_end_x_suggested"], end=g["open_end_x"],
        bore=g["bore_diameter"], outer=g["outer_diameter"], plug=g["plug_face_x"],
        holes=[dict(name=h["name"], kind=h["kind"], x=h["x"], along=h["size_axial"], across=h["size_around"], angle=h["angle_deg"])
               for h in g["holes"]],
        notes=notes, second=[[r["degree"], r["cents"]] for r in n["notes"] if r["octave"] == "second"])


scaling = read(RES / "scaling.json")["D_to_G"]
bangdi = read(RES / "validation.json")["bangdi"]
spread = read(RES / "uncertainty.json")


def causes(key):
    """Standard deviation in cents by cause, root mean square over the eight notes: of the pitch, and between the notes."""
    rms = lambda v: round((sum(x * x for x in v) / len(v)) ** 0.5, 1)
    c = spread[key]["summary"]["by_cause"]
    return {n: [rms(c[n]["sd"]), rms(c[n]["sd_relative"])] for n in ("blowing", "temperature", "printing", "membrane", "finger and loss")}


out = dict(
    keys={k: dict(key_data(k), causes=causes(k)) for k in KEYS},
    shortened=dict(ratio=round(scaling["ratio"], 3), cents=scaling["scale_axial"]["cents"], redesigned=scaling["target"]["cents"]),
    measured=dict(notes=bangdi["note"], cents=[row[0] for row in bangdi["sealed_as_dimensioned"]["error_cents"]]))
path = ROOT / "site" / "data" / "dizi.json"
path.write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
print(path, path.stat().st_size)
