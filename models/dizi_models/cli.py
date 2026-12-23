"""python -m dizi_models [build] [display] [tables] [release] [slice] [render] [--keys C,D] [--jobs 5]

Without a step name: build, display, tables, release. slice needs PrusaSlicer, render needs Blender;
both are looked for on PATH or in the variables PRUSASLICER and BLENDER.
"""
import argparse, json, os, shutil, subprocess, time, zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from .layout import KEYS, PATTERNS, ROOT, layout

OUT, RES, SHOW, PICS = ROOT / "out", ROOT / "results", ROOT / "display", ROOT / "renders"


def do_build(key):
    from . import asbuilt, export, solid as S
    from .layout import layout
    P = export.parts(key); export.write(key, OUT / key, P); L = layout(key)
    sec = {n: S.section(L, n, "plain") for n in L.sections}; r = asbuilt.report(key, sec)
    (RES / f"asbuilt_{key}.json").write_text(json.dumps(r, indent=1)); c = r["cents"]["as built, spacer ring fitted"]
    return f"{key}: {len(P)} parts, change of pitch first octave {min(c['change_first']):+.1f} to {max(c['change_first']):+.1f} cents"


def do_display(key):
    from . import display, export
    SHOW.mkdir(exist_ok=True); size, tris = display.build(key, "plain", SHOW / f"dizi_{key}.glb"); display.engraving(key, SHOW); L = layout(key)
    info = dict(key=key, usual_engraving=export.DECOR[key], file=f"dizi_{key}.glb", units="metres; +X to the open end, +Y out of the front holes, origin on the bore axis under the embouchure",
                head_x=L.head / 1e3, end_x=L.end / 1e3, radius=L.R / 1e3, joints_x=dict(head=L.j0 / 1e3, tuning=L.j1 / 1e3, middle=L.j2 / 1e3), holes=display.hole_table(L))
    (SHOW / f"holes_{key}.json").write_text(json.dumps(info, indent=1)); return f"{key}: GLB {size / 1e6:.2f} MB, {tris} triangles"


def tool(name, var, *guess):
    for c in (os.environ.get(var), shutil.which(name), *guess):
        if c and Path(c).exists(): return str(c)
    raise SystemExit(f"{name} not found; set {var}")


def do_render(key):
    from . import display, export
    d = OUT / "render"; d.mkdir(parents=True, exist_ok=True); PICS.mkdir(exist_ok=True); L = layout(key); g = d / f"{key}.glb"
    code = max(p.stat().st_mtime for p in (ROOT / "dizi_models").glob("*.py") if p.name not in ("cli.py", "tables.py", "render_blender.py"))
    if not g.exists() or g.stat().st_mtime < code: display.build(key, export.DECOR[key], g, detailed=True)
    (d / f"{key}.json").write_text(json.dumps(dict(head=L.head, end=L.end, R=L.R, mem=L.hole("membrane").x, canvas=L.canvas, turn=dict(plum=78, cloud=70, bamboo=72).get(export.DECOR[key], 62))))
    subprocess.run([tool("blender", "BLENDER", r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"), "-b", "-P", str(ROOT / "dizi_models" / "render_blender.py"), "--",
                    str(g), str(d / f"{key}.json"), str(d / key), "128", "hero,close,exploded"], check=True, stdout=subprocess.DEVNULL)
    import numpy as np
    from PIL import Image
    for v in ("hero", "close", "exploded"):
        p = np.asarray(Image.open(d / f"{key}-{v}.png").convert("RGBA"), float) / 255; c, al = p[..., :3], p[..., 3:]
        al = np.where(al < .999, np.clip((al - .05) / .95, 0, 1) ** 1.15, al)                  # let the soft shadow end in pure white
        Image.fromarray((255 * (c * al + 1 - al) + .5).astype(np.uint8)).save(PICS / f"dizi-{key}-{v}.jpg", quality=90)
    return f"{key}: pictures"


def do_slice(key):
    from . import export
    exe = tool("prusa-slicer-console", "PRUSASLICER"); d = OUT / "gcode"; d.mkdir(parents=True, exist_ok=True); rows = {}
    pat = export.DECOR[key]; jobs = [f"1-head-{pat}", "2-mouth", "3-upper", "4-lower", "5-plug", "6-spacer-rings-2-4-6mm", "0-test-a-holes-and-tenon", "0-test-b-socket"]
    jobs = [(n, f"dizi-{key}-{n}.stl") for n in jobs] + [("all parts on one plate", f"dizi-{key}-all-parts-{pat}.3mf")]
    for n, f in jobs:
        g = d / (Path(f).stem + ".gcode")
        r = subprocess.run([exe, "--load", str(ROOT / "slicer" / "dizi-0.4mm-pla.ini"), "--export-gcode", "--output", str(g), str(OUT / key / f)], capture_output=True, text=True, encoding="utf8", errors="replace")
        if r.returncode or not g.exists():
            rows[n] = dict(ok=False, message=(r.stdout + r.stderr)[-600:]); continue
        t = g.read_text(errors="replace"); q = lambda s: next((l.split("=", 1)[1].strip() for l in t.splitlines()[::-1] if l.startswith("; " + s)), "")
        z = max(float(l.split(":")[1]) for l in t.splitlines() if l.startswith(";Z:"))
        rows[n] = dict(ok=True, warnings=[l.strip() for l in (r.stdout + r.stderr).splitlines() if "warning" in l.lower()], filament_g=q("total filament used [g]") or q("filament used [g]"), time=q("estimated printing time (normal mode)"), top_layer_z=z)
    return key, rows


def release(keys):
    d = OUT / "release"; d.mkdir(parents=True, exist_ok=True); s = {}
    for k in keys:
        z = d / f"dizi-{k}.zip"
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as f:
            for p in sorted((OUT / k).glob("dizi-*")): f.write(p, f"dizi-{k}/{p.name}", zipfile.ZIP_STORED if p.suffix == ".3mf" else zipfile.ZIP_DEFLATED)
            for p in ("PRINTING.md", "PRINTING.zh.md", "tuning-table.pdf", "slicer/dizi-0.4mm-pla.ini"):
                if (ROOT / p).exists(): f.write(ROOT / p, f"dizi-{k}/{Path(p).name}")
            f.write(ROOT.parent / "LICENSE", f"dizi-{k}/LICENSE"); f.write(ROOT / "fonts" / "OFL.txt", f"dizi-{k}/FONT-LICENSE-OFL.txt")
        s[k] = round(z.stat().st_size / 1e6, 1)
    print("release zips, MB:", s)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("steps", nargs="*"); a.add_argument("--keys", default=",".join(KEYS)); a.add_argument("--jobs", type=int, default=5); a = a.parse_args()
    steps = a.steps or ["build", "display", "tables", "release"]; keys = a.keys.split(","); RES.mkdir(exist_ok=True)
    for s in steps:
        t = time.time()
        if s in ("build", "display"):
            with ProcessPoolExecutor(min(a.jobs, len(keys))) as ex:
                for m in ex.map({"build": do_build, "display": do_display}[s], keys): print(m, flush=True)
        elif s == "render":
            for k in keys: print(do_render(k), flush=True)
        elif s == "slice":
            with ProcessPoolExecutor(min(a.jobs, 3)) as ex: r = dict(ex.map(do_slice, keys))
            f = RES / "slicing.json"; old = json.loads(f.read_text()) if f.exists() else {}; f.write_text(json.dumps({**old, **r}, indent=1))
        elif s == "tables":
            from . import tables; tables.fill(); tables.sheet()
        elif s == "release": release(keys)
        else: raise SystemExit(f"unknown step {s}")
        print(f"{s}: {time.time() - t:.0f} s", flush=True)


