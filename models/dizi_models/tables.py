"""Numbers for the printing guide, taken from the design, the notes and the measured meshes."""
import json
from .layout import ACOUSTICS, KEYS, ORING, PLUG_LEN, ROOT, layout

MARK = ("<!-- {}: made by dizi_models tables -->", "<!-- end {} -->")


def notes(key): return json.loads((ACOUSTICS / "results" / f"notes_{key}.json").read_text(encoding="utf8"))


def spelled(key, degree, name):
    """The note under the name it has in this key: G#5 in D, where the results write Ab5."""
    tone = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11); pitch = lambda n: (tone[n[0]] + n.count("#") - n[1:].count("b")) % 12
    letter = "CDEFGAB"["CDEFGAB".index(key) + int(degree.strip("#'")) - 1 - 7]
    return next(letter + s + name[-1] for s in ("", "#", "b") if pitch(letter + s) == pitch(name))
def built(key): return json.loads((ROOT / "results" / f"asbuilt_{key}.json").read_text())


def tuning_rows(key):
    N = notes(key)["notes"]; B = built(key)["cents"]["as built, spacer ring fitted"]; first = [n for n in N if n["octave"] == "first"]
    add = B["change_first"] + B["change_second"]
    return [dict(degree=n["degree"], note=spelled(key, n["degree"], n["note"]), fingering=n["fingering"].replace("X", "●").replace("O", "○"), hz=n["target_hz"], cents=round(n["cents"] + d)) for n, d in zip(N, add)]


def tuning(lang):
    en = lang == "en"; out = []
    head = "| Note | Holes 6 5 4 3 2 1 | " + " | ".join(f"{k}: note, Hz (cents)" if en else f"{k} 调：音名、Hz（cents）" for k in KEYS) + " |"
    R = {k: tuning_rows(k) for k in KEYS}; out += [head if en else head.replace("Note", "唱名").replace("Holes 6 5 4 3 2 1", "孔 6 5 4 3 2 1"), "|" + "---|" * 7]
    for i, r in enumerate(R["D"]):
        out.append(f"| {r['degree']} | {r['fingering']} | " + " | ".join(f"{R[k][i]['note']} {R[k][i]['hz']:.1f} ({R[k][i]['cents']:+d})" for k in KEYS) + " |")
    return "\n".join(out)


def sizes(lang):
    en = lang == "en"; L = {k: layout(k) for k in KEYS}
    rows = [("Total length" if en else "总长", lambda l: f"{l.end - l.head + 0:.0f}"), ("Bore" if en else "内径", lambda l: f"{2 * l.a:.2f}"),
            ("Outside, at the holes" if en else "外径（孔边）", lambda l: f"{2 * l.R:.2f}"), ("Wall at the holes" if en else "孔边壁厚", lambda l: f"{l.wall:.2f}")]
    names = dict(head="1 head", mouth="2 mouth", upper="3 upper", lower="4 lower") if en else dict(head="1 笛头 head", mouth="2 吹口 mouth", upper="3 上段 upper", lower="4 下段 lower")
    ten = lambda l, n: dict(head=l.d0, mouth=l.d1, upper=l.d2, lower=0)[n]
    for n in names:
        rows.append((("Height of " if en else "打印高度：") + names[n], lambda l, n=n: f"{l.sections[n][1] - l.sections[n][0] + ten(l, n):.0f}"))
    rows += [("Filament change, part 1: bone below z" if en else "换色高度，部件 1：此高度以下用骨白色", lambda l: f"{l.caps[0] - l.head:.1f}"),
             ("Filament change, part 4: bone below z" if en else "换色高度，部件 4：此高度以下用骨白色", lambda l: f"{l.end - l.caps[1]:.1f}"),
             ("Plug O-rings, two (inner diameter × cord)" if en else "笛塞 O 形圈，两个（内径×线径）", lambda l: f"{l.a * 2 - 4.25:.0f} × {ORING:.0f}"),
             ("Plug face to embouchure centre" if en else "塞面到吹孔中心", lambda l: f"{-l.plug:.1f}")]
    out = ["| mm | " + " | ".join(KEYS) + " |", "|" + "---|" * 6]
    return "\n".join(out + [f"| {n} | " + " | ".join(f(L[k]) for k in KEYS) + " |" for n, f in rows])


def joint(lang):
    en = lang == "en"; out = ["| " + ("Opening, mm" if en else "拉开，mm") + " | " + " | ".join(KEYS) + " |", "|" + "---|" * 6]
    T = {k: notes(k)["tuning_joint_opening_mm_to_cents"] for k in KEYS}
    for e in ("0", "2", "4", "6", "8", "10", "12"):
        c = []
        for k in KEYS:
            d = [a - b for a, b in zip(T[k][e], T[k]["4"])]; c.append(f"{min(d):+.0f} … {max(d):+.0f}" if e != "4" else "0")
        out.append(f"| {e} | " + " | ".join(c) + " |")
    return "\n".join(out)


def change(lang="en"):
    names = [r["degree"] for r in tuning_rows("D")]; out = ["| Key | " + " | ".join(names[:8]) + " | second octave |", "|" + "---|" * 10]
    for k in KEYS:
        c = built(k)["cents"]["as built, spacer ring fitted"]; s = c["change_second"]
        out.append(f"| {k} | " + " | ".join(f"{v:+.1f}" for v in c["change_first"]) + f" | {min(s):+.1f} to {max(s):+.1f} |")
    return "\n".join(out)


def fill():
    guide = (("sizes", sizes), ("joint", joint), ("tuning", tuning))
    for lang, f, tabs in (("en", "PRINTING.md", guide), ("zh", "PRINTING.zh.md", guide), ("en", "README.md", (("built", change),))):
        p = ROOT / f; s = p.read_text(encoding="utf8")
        for name, fn in tabs:
            a, b = MARK[0].format(name), MARK[1].format(name); i, j = s.index(a) + len(a), s.index(b); s = s[:i] + "\n" + fn(lang) + "\n" + s[j:]
        p.write_text(s, encoding="utf8", newline="\n")


def sheet():
    """One A4 page with fingerings and target frequencies, printed to PDF by a headless Edge or Chrome."""
    import os, shutil, subprocess, tempfile, time
    from pathlib import Path
    R = {k: tuning_rows(k) for k in KEYS}
    dots = lambda p: '<svg width="100" height="13">' + "".join(f'<circle cx="{8 + i * 15 + (6 if i > 2 else 0)}" cy="6.5" r="4.6" fill="{"#000" if c == "●" else "#fff"}" stroke="#000" stroke-width="1"/>' for i, c in enumerate(p)) + "</svg>"
    body = ""
    for i, r in enumerate(R["D"]):
        body += f'<tr{" class=o" if i == 8 else ""}><td class=d>{r["degree"].replace("#", "♯")}</td><td>{dots(r["fingering"])}</td>' + "".join(
            f'<td class=n>{R[k][i]["note"].replace("#", "♯").replace("b", "<span style=\"margin:0 -.22em\">♭</span>")}</td><td class=h>{R[k][i]["hz"]:.1f}</td><td class=c>{R[k][i]["cents"]:+d}</td>'.replace("-", "−") for k in KEYS) + "</tr>"
    html = f'''<!doctype html><html lang="en"><meta charset="utf-8"><title>Dizi tuning table</title><style>
@page{{size:A4 landscape;margin:13mm 15mm}}body{{font:11pt/1.4 "Times New Roman","Cambria Math",SimSun,serif;color:#000}}h1{{font-size:18pt;font-weight:normal;margin:0 0 2mm}}
table{{border-collapse:collapse;width:100%;margin:3.5mm 0}}th{{font-weight:normal;border-bottom:.8pt solid #000;padding:1mm;text-align:center}}td{{padding:.72mm 1mm;border-bottom:.3pt solid #bbb}}
.d{{font-size:13pt;text-align:center}}.n{{padding-left:4mm}}.h{{text-align:right}}.c{{text-align:right;color:#666;font-size:9pt}}.o td{{border-top:.8pt solid #000}}p{{margin:1mm 0}}</style>
<h1>Dizi tuning table 竹笛测音表</h1><p>A4 = 440 Hz. Frequencies in Hz are the targets. Small grey numbers are the computed deviation in cents at the nominal 4 mm opening, membrane fitted.</p>
<p>频率单位 Hz，是目标音高。灰色小字是插口拉开 4 mm、贴好笛膜时算出的偏差，单位 cents。</p>
<table><tr><th>Note 唱名</th><th style="text-align:left">Holes 孔 6 5 4 &nbsp; 3 2 1</th>{"".join(f"<th colspan=3>{k}</th>" for k in KEYS)}</tr>{body}</table>
<p>Hole 6 is nearest the mouth. ● closed, ○ open. Notes from 5' on are the second octave, blown harder.</p><p>第 6 孔离嘴最近。● 按住，○ 放开。5' 起是第二个八度，要吹得更急。</p></html>'''
    exe = next((c for c in (os.environ.get("BROWSER_PDF"), shutil.which("msedge"), shutil.which("google-chrome"), shutil.which("chromium"),
                            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe") if c and Path(c).exists()), None)
    if exe is None:
        print("no Edge or Chrome found, tuning-table.pdf left as it is"); return
    out = ROOT / "tuning-table.pdf"; out.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        f = Path(t) / "t.html"; f.write_text(html, encoding="utf8")
        subprocess.run([exe, "--headless=new", "--disable-gpu", f"--user-data-dir={t}\\p", "--no-pdf-header-footer", f"--print-to-pdf={ROOT / 'tuning-table.pdf'}", f.as_uri()], check=True, capture_output=True, timeout=90)
        for _ in range(60):                                          # Edge returns before the file is written
            if out.exists() and out.stat().st_size: break
            time.sleep(.5)
        time.sleep(1)
