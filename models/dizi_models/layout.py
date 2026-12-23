"""Where everything sits on one flute. Reads the acoustic design; every other length is derived here.

Frame: mm, x along the bore (0 = embouchure centre, + towards the open end), z up through the
front holes, angle measured from +z towards -y (clockwise seen from the head), as in the JSON.
"""
import json
from dataclasses import dataclass, field
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
ACOUSTICS = ROOT.parent / "acoustics"
KEYS = ("C", "D", "E", "F", "G")
PATTERNS = ("plain", "cloud", "plum", "bamboo", "fret")

# Shape of the outside. The design radius R is the lowest the surface ever goes.
SWELL = 0.42            # bamboo stands this far above R away from holes
PAD = 1.8               # flat margin at exactly R round a hole edge
BLEND = 6.5             # length over which a pad rises to the bamboo surface
BAND_DEPTH = 0.36       # thread groove below the bamboo surface
ENGRAVE = 0.6           # engraving depth
NEAR = 6.2              # bands and nodes keep this distance from hole edges where there is room

# Joints
CLEAR = 0.15            # radial gap between tenon and socket (0.30 on the diameter)
END_GAP = 0.2           # axial gap at the bottom of a socket
SLIDE = 28.0            # length of the tuning tenon
LAP = 0.5               # depth of the thread groove in a tenon

# Edges
ROUND = dict(embouchure=0.25, membrane=0.0, finger=0.3, vent=0.3)   # radius of the outer edge

PLUG_LEN = 21.0
PLUG_CLEAR = 0.15
ORING = 2.0             # cord of the plug O-rings


@dataclass
class Hole:
    name: str
    kind: str
    x: float
    angle: float         # degrees
    ax: float            # half axis along the tube
    ar: float            # half axis across the tube

    @property
    def r(self): return float(np.sqrt(self.ax * self.ar))


@dataclass
class Layout:
    key: str
    a: float                                   # bore radius
    R: float                                   # design outer radius
    plug: float
    end: float
    head: float
    holes: list
    nominal: float                             # nominal tuning opening
    j0: float = 0; j1: float = 0; j2: float = 0   # upstream shoulder of each joint
    d0: float = 20; d1: float = SLIDE; d2: float = 18
    tenon: float = 1.7                         # tenon wall
    bands: list = field(default_factory=list)  # (x0, x1) thread grooves
    rings: list = field(default_factory=list)  # (x0, x1) bone rings at the tuning joint
    nodes: list = field(default_factory=list)  # (x, height)
    caps: tuple = ()                           # (head cap end, tail cap start)
    canvas: tuple = ()                         # (x0, x1) free surface for engraving on the head
    letter_x: float = 0
    threaded: bool = False                     # True: thread grooves are drawn full of thread (display only)

    @property
    def wall(self): return self.R - self.a

    def hole(self, name): return next(h for h in self.holes if h.name == name)

    @property
    def tenon_r(self): return self.a + self.tenon

    @property
    def socket_r(self): return self.a + self.tenon + CLEAR

    @property
    def sections(self):
        """name -> (first, last) x of the visible outside, tenons not included."""
        return {"head": (self.head, self.j0), "mouth": (self.j0, self.j1),
                "upper": (self.j1 + self.nominal, self.j2), "lower": (self.j2, self.end)}


def design(key):
    return json.loads((ACOUSTICS / "results" / f"geometry_{key}.json").read_text(encoding="utf8"))


def layout(key):
    g = design(key)
    H = [Hole(h["name"], h["kind"], h["x"], h["angle_deg"], h["size_axial"] / 2, h["size_around"] / 2) for h in g["holes"]]
    a, R = g["bore_diameter"] / 2, g["bore_diameter"] / 2 + g["wall"]
    t = g["tuning_joint"]
    L = Layout(key, a, R, g["plug_face_x"], g["open_end_x"], g["head_end_x_suggested"], H, t["nominal_opening"])
    L.tenon = round(0.425 * L.wall, 2)
    h = L.hole; total = L.end - L.head
    k = total / 630                                    # proportions relative to the D flute

    # tuning joint: the socket must end before x_max, the shoulder must stay after x_min
    L.j1 = round(min(t["x_max"] - SLIDE - L.nominal, 0.42 * h("membrane").x), 1)
    assert L.j1 >= t["x_min"]
    # head joint, hidden in a bamboo node just above the embouchure
    L.j0 = -round(24 + 28 * k, 1)
    # middle joint between the hands: centred between holes 4 and 3
    lo, hi = h("h4").x + h("h4").ax + 2.5, h("h3").x - h("h3").ax - 2.5
    L.d2 = round(min(18, hi - lo), 1); L.j2 = round((lo + hi - L.d2) / 2, 1)

    # end caps, like the horn or bone tips of a concert dizi
    c0 = round(L.head + 21 * k, 1)
    c1 = round(max(L.end - 12 * k, h("front1").x + h("front1").ax + 4.2), 1)
    L.caps = (c0, c1)
    w = round(7.6 * k ** 0.5, 1); gap = round(4.4 * k, 1)

    B = [(c0 + 2.2, w), (c0 + 2.2 + w + gap, w)]                            # behind the head cap
    top = c0 + 2.2 + 2 * w + gap
    B += [(L.j0 - 5.5 - w, w), (L.j0 - 5.5 - 2 * w - gap, w)]               # above the head joint
    bot = L.j0 - 5.5 - 2 * w - gap
    L.canvas = (round(top + 3.5, 1), round(bot - 3.5, 1))
    # between head joint and embouchure
    room = (L.j0 + 5.5, -h("embouchure").ax - NEAR - 0.5)
    n = 2 if room[1] - room[0] > 2 * w + gap + 1 else 1
    m = (room[0] + room[1]) / 2
    B += [(m - (n * w + (n - 1) * gap) / 2 + i * (w + gap), w) for i in range(n)]
    # next to the rings of the tuning joint
    rw = 5.0
    L.rings = [(L.j1 - rw, L.j1), (L.j1 + L.nominal, L.j1 + L.nominal + rw)]
    if L.j1 - rw - 1.2 - w > h("embouchure").ax + NEAR:
        B.append((L.j1 - rw - 1.2 - w, w))
    x = L.j1 + L.nominal + rw + 1.2
    if x + w < h("membrane").x - 15:
        B.append((x, w))
    # membrane to hole 6: band, node, band
    p, q = h("membrane").x + 15.5, h("h6").x - h("h6").ax - NEAR
    node1 = round((p + q) / 2, 1)
    side = min(w, (q - p) / 2 - 5.0)
    if side > 2.5:
        B += [(node1 - 5.0 - side, side), (node1 + 5.0, side)]
    # playing area: between 5 and 4, over the middle joint, between 2 and 1
    def between(u, v, x0=None):
        s0, s1 = h(u).x + h(u).ax + 3.6, h(v).x - h(v).ax - 3.6
        ww = min(w, s1 - s0)
        if ww > 2.5:
            B.append(((s0 + s1 - ww) / 2, ww))
    between("h5", "h4"); between("h2", "h1")
    B.append((L.j2 + 1.0, round(min(w, h("h3").x - h("h3").ax - 3.6 - L.j2 - 1.0), 2)))
    # hole 1 to the back holes: band, node, key letter
    u, v = h("h1").x + h("h1").ax + 3.6, h("back_a").x
    B.append((u, w)); node2 = round(u + w + 6.5, 1)
    L.letter_x = round(node2 + 6 + 5.5, 1)
    L.nodes = [(L.j0, 0.95), (node1, 0.9), (node2, 0.9)]
    L.bands = sorted((round(x, 2), round(x + ww, 2)) for x, ww in B)
    return L
