"""Regenerate everything:  python -m dizi_acoustics            (about 40 minutes, 5 processes)
Reuse part of it:         python -m dizi_acoustics notes figures
Steps, in order: design fem mesh notes validate offset scaling uncertainty figures
"""
import json, sys, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from .design import RES
from .instruments import KEYS

STEPS = ["design", "fem", "mesh", "notes", "validate", "offset", "scaling", "uncertainty", "figures"]


def dump(name, obj):
    def conv(o):
        if isinstance(o, np.ndarray): return o.tolist()
        if isinstance(o, np.generic): return o.item()
        raise TypeError(type(o))
    (RES / name).write_text(json.dumps(obj, indent=1, default=conv, allow_nan=False))


def _notes(k):
    from .notes import key_notes
    return k, key_notes(k)


def _unc(k):
    from . import uncertainty as U
    j = U.jacobian(k)
    return k, dict(jacobian=dict(names=j["names"], unit=j["unit"], degrees=j["degrees"], J=np.round(j["J"], 3), base=np.round(j["base"], 2)),
                   summary=U.summarise(j), linearisation=U.check_linear(k, j, 6))


def step(n):
    if n == "design":
        from . import design; design.run()
    elif n == "fem":
        from . import validate; dump("fem3d_check.json", validate.fem_rows(["bangdi", *KEYS]))
    elif n == "mesh":
        from . import validate; dump("fem3d_convergence.json", validate.mesh_convergence())
    elif n == "offset":
        from . import offset; dump("offset_study.json", offset.run())
    elif n == "notes":
        with ProcessPoolExecutor(5) as ex:
            for k, r in ex.map(_notes, KEYS): dump(f"notes_{k}.json", r)
    elif n == "validate":
        from . import validate as V
        dump("validation.json", dict(bangdi=V.bangdi_peaks(), membrane_refit=V.membrane_refit(), one_d_finite_elements=V.one_d(),
                                     single_holes=V.single_holes(), oval_holes=V.oval_holes(), published_instruments=V.published_instruments()))
    elif n == "scaling":
        from . import scaling as S
        dump("scaling.json", dict(D_to_G=S.experiments(), similarity=S.lossless_similarity(), corrections={k: S.corrections(k) for k in KEYS},
                                  bore_exponent=S.bore_exponent_scan(), bore_exponent_membrane_sealed=S.bore_exponent_scan(sealed=True), positions=S.position_laws(), maker_ratios=S.maker_ratios()))
    elif n == "uncertainty":
        with ProcessPoolExecutor(5) as ex: dump("uncertainty.json", dict(ex.map(_unc, KEYS)))
    elif n == "figures":
        from . import figures; figures.run()


def main():
    want = sys.argv[1:] or STEPS
    for n in STEPS:
        if n in want:
            t = time.time(); step(n); print(f"{n}: {time.time() - t:.0f} s", flush=True)
