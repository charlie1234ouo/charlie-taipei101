"""Taipei 101 in code characters, with New Year fireworks.

A new episode written for the FORM//FLUX engine (MIT, see LICENSE):
eight bamboo-like segments that flare outward as they rise and step
in at every joint, a podium, a spire, warm windows, and waves of
firework sparks that finish by spelling out the year.
"""
import numpy as np

from engine import particles, renderer, sampling
from engine.episode import Episode
from engine.geometry import Part, lerp, smooth, tube, unit
from engine.lighting import Lights
from engine.timeline import Cue

SEGMENTS = 8
SEG_H = 0.385          # height of one bamboo segment
SEG_GAP = 0.032        # the ledge where the next segment steps in
TOWER_Y = -1.32        # base of the first segment
PODIUM_Y = -2.02

# pixel fonts for the finale banner (rows top to bottom)
FONT_5x7 = {
    "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
}
FONT_3x5 = {
    "H": ["101", "101", "111", "101", "101"],
    "A": ["010", "101", "111", "101", "101"],
    "P": ["110", "101", "110", "100", "100"],
    "Y": ["101", "101", "010", "010", "010"],
    "N": ["101", "111", "111", "101", "101"],
    "E": ["111", "100", "110", "100", "111"],
    "W": ["101", "101", "101", "111", "101"],
    "R": ["110", "101", "110", "101", "101"],
    " ": ["000", "000", "000", "000", "000"],
}

# (start, centre, radius, colour part) for every firework burst
BURSTS = [
    (5.0, (-0.95, 1.55, -0.35), 0.52, "gold"),
    (5.5, (1.00, 2.05, -0.45), 0.55, "pink"),
    (6.3, (-1.05, 2.45, -0.55), 0.60, "cyan"),
    (7.0, (0.95, 1.15, -0.30), 0.50, "violet"),
    (7.8, (-0.90, 0.75, -0.25), 0.48, "pink"),
    (8.5, (1.05, 2.60, -0.60), 0.62, "gold"),
    (9.2, (-1.10, 1.95, -0.50), 0.58, "violet"),
    (9.9, (0.90, 0.55, -0.20), 0.46, "cyan"),
    (10.6, (-0.95, 2.70, -0.65), 0.64, "gold"),
    (11.2, (1.10, 1.70, -0.40), 0.56, "pink"),
    (11.8, (-1.05, 1.20, -0.35), 0.54, "cyan"),
    (12.3, (0.95, 2.85, -0.70), 0.66, "violet"),
    (12.7, (-1.00, 2.30, -0.55), 0.62, "pink"),
    (13.0, (1.05, 1.35, -0.35), 0.58, "gold"),
    (13.3, (0.00, 3.05, -0.85), 0.72, "gold"),
]
SPARKS = 260           # sparks per burst


def segment_widths(i):
    """Half-widths (bottom, top) of segment i: flare out, step in."""
    bottom = lerp(0.340, 0.215, i / (SEGMENTS - 1))
    return bottom, bottom * 1.12


def frustum_faces(y0, height, w_bottom, w_top, nu=30, nv=16):
    """The four faces of a square frustum, as text sheets."""
    u = np.linspace(-1, 1, nu)[None, :, None]
    v = np.linspace(0, 1, nv)[None, None, :]
    width = lerp(w_bottom, w_top, v)
    bulge = 0.010 * (1 - u ** 2)          # faces bow out a touch
    faces = []
    for k in range(4):
        a = k * np.pi / 2
        out = np.array([np.sin(a), 0.0, np.cos(a)])
        side = np.array([np.cos(a), 0.0, -np.sin(a)])
        pos = (out * (width + bulge)[..., None]
               + side * (u * width)[..., None]
               + np.array([0.0, y0, 0.0])
               + v[..., None] * np.array([0.0, height, 0.0]))
        faces.append(np.broadcast_to(pos[0], (nu, nv, 3)).copy())
    return faces


def ledge_faces(y, w_outer, w_inner, nu=30, nv=5):
    """The flat ring on top of a segment, where the next steps in."""
    u = np.linspace(-1, 1, nu)[None, :, None]
    v = np.linspace(0, 1, nv)[None, None, :]
    reach = lerp(w_outer, w_inner, v)
    faces = []
    for k in range(4):
        a = k * np.pi / 2
        out = np.array([np.sin(a), 0.0, np.cos(a)])
        side = np.array([np.cos(a), 0.0, -np.sin(a)])
        pos = (out * reach[..., None] + side * (u * reach)[..., None]
               + np.array([0.0, y, 0.0]))
        faces.append(np.broadcast_to(pos[0], (nu, nv, 3)).copy())
    return faces


def build_tower():
    """Podium, eight bamboo segments with ledges, crown and spire."""
    podium = frustum_faces(PODIUM_Y, 0.58, 0.63, 0.44, nu=44, nv=18)
    podium += ledge_faces(PODIUM_Y + 0.58, 0.44, 0.36, nu=44, nv=18)
    tower = []
    for i in range(SEGMENTS):
        y0 = TOWER_Y + i * (SEG_H + SEG_GAP)
        wb, wt = segment_widths(i)
        tower += frustum_faces(y0, SEG_H, wb, wt)
        inner = segment_widths(i + 1)[0] if i + 1 < SEGMENTS else 0.15
        tower += ledge_faces(y0 + SEG_H, wt, inner, nv=16)
    top = TOWER_Y + SEGMENTS * (SEG_H + SEG_GAP)
    crown = frustum_faces(top - SEG_GAP, 0.20, 0.185, 0.205, nu=24, nv=10)
    crown += frustum_faces(top + 0.17, 0.16, 0.13, 0.10, nu=24, nv=10)
    path_y = np.linspace(top + 0.30, top + 0.86, 34)
    path = np.stack([0 * path_y, path_y, 0 * path_y], -1)
    radius = lerp(0.034, 0.006, np.linspace(0, 1, 34))
    spire = [tube(path, radius, sides=12)]
    return {"podium": np.stack(podium), "tower": np.stack(tower),
            "crown": np.stack(crown), "spire": np.stack(spire)}


def light_segments():
    """When each storey of the tower switches on, bottom to top."""
    births = {}
    podium = np.zeros((8, 44, 18))
    podium[:4] = np.linspace(0.0, 0.7, 18)[None, None, :]
    podium[4:] = 0.75
    births["podium"] = podium
    tower = np.zeros((SEGMENTS * 8, 30, 16))
    for i in range(SEGMENTS):
        start = 0.55 + i * 0.42
        rise = np.linspace(0, 0.34, 16)[None, None, :]
        tower[i * 8:i * 8 + 4] = start + rise
        tower[i * 8 + 4:(i + 1) * 8] = start + 0.36   # ledge lights last
    births["tower"] = tower
    births["crown"] = 4.05 + np.linspace(0, 0.3, 10)[None, None, :] \
        + np.zeros((8, 24, 10))
    births["crown"][4:] = 4.35 + np.linspace(0, 0.25, 10)[None, None, :]
    births["spire"] = 4.45 + np.linspace(0, 0.55, 34)[:, None] \
        + np.zeros((1, 34, 12))
    return births


def window_lights(rng, count=520):
    """Warm lit windows scattered over the tower and podium faces."""
    spots, born = [], []
    for _ in range(count):
        seg = rng.integers(0, SEGMENTS + 1)
        face = rng.integers(0, 4)
        u, v = rng.uniform(-0.88, 0.88), rng.uniform(0.06, 0.94)
        a = face * np.pi / 2
        out = np.array([np.sin(a), 0.0, np.cos(a)])
        side = np.array([np.cos(a), 0.0, -np.sin(a)])
        if seg < SEGMENTS:
            wb, wt = segment_widths(seg)
            y0, height = TOWER_Y + seg * (SEG_H + SEG_GAP), SEG_H
            start = 0.55 + seg * 0.42
        else:
            wb, wt, y0, height, start = 0.63, 0.44, PODIUM_Y, 0.58, 0.0
        width = lerp(wb, wt, v)
        pos = out * (width + 0.016) + side * (u * width)
        pos[1] = y0 + v * height
        spots.append(pos)
        born.append(start + 0.35 * v + rng.uniform(0, 0.25))
    return np.array(spots), np.array(born)


def launch_fireworks(rng):
    """Sparks for every burst: direction, speed and birth per colour."""
    data = {}
    for start, centre, radius, colour in BURSTS:
        dirs = unit(rng.normal(size=(SPARKS, 3)) * [1.0, 0.92, 0.55])
        speed = radius * rng.uniform(0.55, 1.25, SPARKS)
        size = rng.uniform(0.045, 0.088, SPARKS)
        item = (np.array(centre), dirs, speed, size, start)
        data.setdefault(colour, []).append(item)
    return data


def firework_pose(bursts, t):
    """Sparks burst outward, slow down, then droop and fall."""
    sheets = []
    for centre, dirs, speed, size, start in bursts:
        age = max(t - start, 0.0)
        reach = speed * (1 - np.exp(-2.1 * age)) / 2.1 * 2.1
        pos = centre + dirs * (reach * 0.85)[:, None]
        pos[:, 1] -= 0.30 * age ** 2 * smooth(0.25, 1.4, age)
        pos[:, 0] += 0.05 * age * np.sin(age * 3 + speed * 9)
        sheets.append(spark_sheets(pos, size))
    return np.concatenate(sheets)


def spark_sheets(pos, size):
    """Tiny square sheets, one spark character each."""
    half = (size / 2)[:, None]
    across = np.array([1.0, 0.0, 0.35]) * half
    along = np.array([0.0, 1.0, 0.0]) * half
    row = np.stack([pos - across, pos + across], 1)[:, :, None]
    return row + np.stack([-along, along], 1)[:, None]


def celebrate():
    """The finale banner: 2027 over HAPPY NEW YEAR, in sparks."""
    points, born = [], []

    def write(word, font, cell, y_top, start):
        cols = sum(len(font[c][0]) + 1 for c in word) - 1
        x = -cols * cell / 2
        for c in word:
            glyph = font[c]
            for r, line in enumerate(glyph):
                for j, bit in enumerate(line):
                    if bit == "1":
                        points.append([x + j * cell, y_top - r * cell, 0.0])
                        born.append(start + 0.012 * len(points) % 0.5)
            x += (len(glyph[0]) + 1) * cell

    write("2027", FONT_5x7, 0.082, 3.18, 12.15)
    points = np.array(points)
    turn = 0.42                       # face the camera's resting angle
    rot = np.array([[np.cos(turn), 0, np.sin(turn)],
                    [0, 1, 0],
                    [-np.sin(turn), 0, np.cos(turn)]])
    return points @ rot.T + np.array([0.0, 0.0, -0.55]), np.array(born)


class Taipei101(Episode):
    title = "taipei101"
    duration = 15.0
    rest_time = 6.0
    drift_share = 0.0
    fill, glow, halo = 0.10, 0.24, 0.96
    parts = [Part("podium", "glass", glyph=0.030, density=1.05),
             Part("tower", "glass", glyph=0.025, density=1.10),
             Part("crown", "glass", glyph=0.023, density=1.10),
             Part("spire", "glass", glyph=0.021, thin=True, lift=1.25),
             Part("windows", "warm", single=True, chars="█"),
             Part("gold", "gold", single=True, chars="*+*x", lift=1.5),
             Part("pink", "pink", single=True, chars="*+*x", lift=1.5),
             Part("cyan", "cyan", single=True, chars="*+*x", lift=1.5),
             Part("violet", "violet", single=True, chars="*+*x", lift=1.5),
             Part("banner", "gold", single=True, chars="*", lift=1.6),
             Part("stars", "star", single=True, chars="*+*."),
             Part("plaza", "plaza", glyph=0.042, density=0.55, lift=0.6)]
    palette = {
        "glass": ((0.00, 0.05, 0.08), (0.01, 0.31, 0.38),
                  (0.72, 1.00, 0.94)),
        "warm": ((0.25, 0.12, 0.00), (1.00, 0.62, 0.16),
                 (1.00, 0.88, 0.55)),
        "gold": ((0.30, 0.16, 0.00), (1.00, 0.72, 0.14),
                 (1.00, 0.95, 0.70)),
        "pink": ((0.30, 0.02, 0.14), (1.00, 0.25, 0.55),
                 (1.00, 0.75, 0.88)),
        "cyan": ((0.00, 0.14, 0.22), (0.10, 0.75, 1.00),
                 (0.75, 0.97, 1.00)),
        "violet": ((0.14, 0.04, 0.30), (0.55, 0.32, 1.00),
                   (0.86, 0.78, 1.00)),
        "star": ((0.00, 0.00, 0.00), (0.55, 0.62, 0.85),
                 (1.00, 0.99, 0.95)),
        "plaza": ((0.01, 0.02, 0.05), (0.05, 0.14, 0.24),
                  (0.35, 0.55, 0.72)),
    }
    lights = Lights(key=(-0.45, 0.85, 0.75), ambient=0.38, rim=0.5)
    light_target = (0.0, 0.4, 0.0)

    def setup(self):
        if getattr(self, "ready", False):
            return
        self.ready = True
        rng = np.random.default_rng(101)
        self.building = build_tower()
        self.win_pos, self.win_born = window_lights(rng)
        self.bursts = launch_fireworks(rng)
        self.banner_pos, self.banner_born = celebrate()
        stars = rng.uniform([-3.2, -0.5, -4.5], [3.2, 4.2, -2.5], (260, 3))
        self.star_pos = stars
        self.star_size = rng.uniform(0.018, 0.045, 260)
        self.part_index = {p.name: i for i, p in enumerate(self.parts)}

    def cues(self):
        return [Cue(0.0, build_tower, "building tower"),
                Cue(2.2, light_segments, "lighting segments"),
                Cue(4.6, window_lights, "windows glowing"),
                Cue(5.6, sampling.lay_text, "typesetting surface"),
                Cue(6.8, launch_fireworks, "launching fireworks"),
                Cue(9.6, firework_pose, "fireworks bursting"),
                Cue(12.1, celebrate, "happy new year 2027"),
                Cue(13.6, renderer.Studio.render_frame, "rendering")]

    def plaza(self):
        a = np.linspace(0, 2 * np.pi, 110)[:, None]
        reach = np.linspace(0.55, 2.05, 26)[None, :]
        x, z = reach * np.sin(a), reach * np.cos(a) * 0.82
        y = np.full_like(x, PODIUM_Y - 0.02)
        return np.stack([x, y, z], -1)[None]

    def pose(self, t):
        self.setup()
        pose = dict(self.building)
        pose["windows"] = spark_sheets(
            self.win_pos, np.full(len(self.win_pos), 0.019))
        for colour in ("gold", "pink", "cyan", "violet"):
            pose[colour] = firework_pose(self.bursts[colour], t)
        pose["banner"] = spark_sheets(
            self.banner_pos, np.full(len(self.banner_pos), 0.058))
        pose["stars"] = spark_sheets(self.star_pos, self.star_size)
        pose["plaza"] = self.plaza()
        return pose

    def births(self):
        self.setup()
        births = light_segments()
        births["windows"] = np.broadcast_to(
            self.win_born[:, None, None],
            (len(self.win_born), 2, 2)).copy()
        for colour in ("gold", "pink", "cyan", "violet"):
            starts = np.concatenate(
                [np.full(SPARKS, b[4]) for b in self.bursts[colour]])
            births[colour] = np.broadcast_to(
                starts[:, None, None], (len(starts), 2, 2)).copy()
        births["banner"] = np.broadcast_to(
            self.banner_born[:, None, None],
            (len(self.banner_born), 2, 2)).copy()
        births["stars"] = np.full((260, 2, 2), -30.0)
        births["plaza"] = np.full((1, 110, 26), -5.0)
        return births

    def tones(self):
        self.setup()
        rng = np.random.default_rng(7)
        tones = {}
        for name in ("podium", "tower", "crown"):
            shape = self.building[name].shape[:3]
            u = np.linspace(-1, 1, shape[1])[None, :, None]
            v = np.linspace(0, 1, shape[2])[None, None, :]
            edge = smooth(0.82, 1.0, np.abs(u))       # corner light strips
            band = smooth(0.86, 1.0, v)               # lit ledge line
            base = 0.30 + 0.22 * v + 0.55 * edge + 0.35 * band
            if name == "podium":
                base = base * 0.55
            tones[name] = np.clip(
                base + rng.uniform(-0.10, 0.10, shape), 0, 1)
        tones["spire"] = np.full(self.building["spire"].shape[:3], 0.85)
        for name, count in (("windows", len(self.win_pos)),
                            ("banner", len(self.banner_pos)),
                            ("stars", 260)):
            tones[name] = np.full((count, 2, 2), 0.8)
        for colour in ("gold", "pink", "cyan", "violet"):
            count = SPARKS * len(self.bursts[colour])
            tones[colour] = np.clip(
                rng.uniform(0.45, 1.0, (count, 2, 2)), 0, 1)
        reach = np.linspace(0, 1, 26)[None, None, :]
        tones["plaza"] = np.clip(0.55 - 0.55 * reach, 0, 1) \
            + np.zeros((1, 110, 26))
        return tones

    def tint(self, t, tone, text):
        self.text_birth = text.birth
        self.text_part = text.part
        return tone

    def finish(self, t, gain, loose):
        gain, loose = gain.copy(), loose.copy()
        part, birth = self.text_part, self.text_birth
        age = t - birth
        for colour in ("gold", "pink", "cyan", "violet"):
            mask = part == self.part_index[colour]
            fade = smooth(0.0, 0.12, age) * smooth(2.6, 1.15, age)
            twinkle = 0.75 + 0.45 * np.sin(17 * age + birth * 31)
            gain[mask] = 2.9 * fade[mask] * twinkle[mask]
            loose[mask] = 1.0
        mask = part == self.part_index["banner"]
        pulse = 0.85 + 0.30 * np.sin(2.4 * t)
        gain[mask] = 1.9 * pulse * smooth(0.0, 0.35, age[mask])
        loose[mask] = 0.9
        mask = part == self.part_index["windows"]
        gain[mask] = 0.85 + 0.25 * np.sin(1.7 * t + birth[mask] * 23)
        mask = part == self.part_index["stars"]
        gain[mask] = 0.35 + 0.30 * np.sin(1.3 * t + birth[mask] * 7
                                          + np.arange(mask.sum()) * 1.7)
        loose[mask] = 1.0
        return gain, loose

    def camera(self, t):
        turn = lerp(0.62, 0.34, smooth(0.0, 13.0, t))
        dist = lerp(10.6, 12.4, smooth(4.5, 12.5, t))
        aim = np.array([0.0, lerp(0.02, 0.52, smooth(3.0, 12.0, t)), 0.0])
        way = unit(np.array([np.sin(turn), 0.10, np.cos(turn)]))
        return aim + way * dist, aim, 0.0
