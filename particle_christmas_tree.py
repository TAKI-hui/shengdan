import argparse
import math
import os
import random
import sys

import pygame

if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.kernel32.SetConsoleOutputCP(65001)
        ctypes.windll.kernel32.SetConsoleCP(65001)
    except Exception:
        pass
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

DESIGN_H = 720.0

PALETTE = [
    (255, 240, 208),
    (255, 202, 128),
    (255, 168, 78),
    (255, 138, 48),
    (176, 214, 255),
    (198, 126, 62),
    (112, 62, 28),
]

RADIUS_BUCKETS = [2, 3, 4, 5, 6, 7, 8, 10, 12, 14, 17, 20, 24, 28, 33, 38, 44, 52]

LEVELS = 8
_MASTER = None
_SPRITES = []


def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def _build_master(size=128):
    surf = pygame.Surface((size, size))
    surf.fill((0, 0, 0))
    c = size / 2.0
    for r in range(int(c), 0, -1):
        t = 1.0 - (r - 0.5) / c
        v = 255.0 * (0.55 * t ** 9 + 0.45 * t ** 3.4)
        v = int(clamp(v, 0, 255))
        pygame.draw.circle(surf, (v, v, v), (int(c), int(c)), r)
    return surf


def _radius_index(rad):
    best, best_d = 0, 1e9
    for i, b in enumerate(RADIUS_BUCKETS):
        d = abs(b - rad)
        if d < best_d:
            best, best_d = i, d
    return best

_RIDX = [0] * (RADIUS_BUCKETS[-1] + 2)
for _r in range(len(_RIDX)):
    _RIDX[_r] = _radius_index(float(_r))

_SPRITES = [None] * (len(RADIUS_BUCKETS) * 64)


def _make_sprite(ri, ci, li):
    d = max(3, RADIUS_BUCKETS[ri] * 2)
    s = pygame.transform.smoothscale(_MASTER, (d, d))
    s.fill(PALETTE[ci], special_flags=pygame.BLEND_RGB_MULT)
    k = int(255 * li / (LEVELS - 1))
    s.fill((k, k, k), special_flags=pygame.BLEND_RGB_MULT)
    item = (s, d // 2, d // 2)
    _SPRITES[(ri << 6) | (ci << 3) | li] = item
    return item

_TW = 1024
_SIN = [math.sin(i * math.tau / _TW) for i in range(_TW)]
_SIN_UNIT = _TW / math.tau

_ADD = pygame.BLEND_RGB_ADD


def _flake_sprite(r, rnd):
    size = int(r * 2.6 + 6)
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    c = size / 2.0
    wide = max(1, int(r / 5))
    arm = r * rnd.uniform(0.86, 1.0)
    style = rnd.random()

    hexagon = [(c + math.cos(i * math.pi / 3) * r * 0.20,
                c + math.sin(i * math.pi / 3) * r * 0.20) for i in range(6)]
    pygame.draw.polygon(surf, (238, 247, 255, 210), hexagon, 1)

    for i in range(6):
        a = i * math.pi / 3 + (0.0 if style < 0.7 else rnd.uniform(-0.05, 0.05))
        ex, ey = c + math.cos(a) * arm, c + math.sin(a) * arm
        pygame.draw.line(surf, (240, 248, 255, 255), (c, c), (ex, ey), wide)

        pairs = ((0.48, 0.34), (0.72, 0.26)) if style < 0.5 else ((0.55, 0.30),)
        for f, blen in pairs:
            bx, by = c + math.cos(a) * arm * f, c + math.sin(a) * arm * f
            for da in (-0.72, 0.72):
                pygame.draw.line(surf, (228, 241, 255, 235), (bx, by),
                                 (bx + math.cos(a + da) * arm * blen,
                                  by + math.sin(a + da) * arm * blen), 1)

    if style > 0.82:
        pygame.draw.circle(surf, (255, 255, 255, 255), (int(c), int(c)), max(1, wide))
    return surf


def _star_sprite(r):
    size = int(r * 4)
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    c = size / 2.0

    for w, ln, al in ((3, 1.7, 26), (7, 1.15, 12)):
        for ang in (0.0, math.pi / 2):
            dx, dy = math.cos(ang), math.sin(ang)
            pts = [(c - dy * w, c + dx * w), (c + dy * w, c - dx * w),
                   (c + dx * r * ln, c + dy * r * ln)]
            pygame.draw.polygon(surf, (255, 240, 200, al), pts)

    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.42
        pts.append((c + math.cos(ang) * rr, c + math.sin(ang) * rr))
    pygame.draw.polygon(surf, (255, 228, 150, 255), pts)
    pygame.draw.polygon(surf, (255, 252, 235, 255), pts, max(1, int(r / 8)))
    return surf


class Snowflake:
    __slots__ = ("x", "y", "vy", "amp", "freq", "ph", "size", "rot", "spin", "spr", "alpha", "frames")

    def __init__(self, w, h, s, rnd):
        self.size = rnd.uniform(5.0, 13.0) * s
        self.spr = _flake_sprite(self.size, rnd)
        self.x = rnd.uniform(-20, w + 20)
        self.y = rnd.uniform(-h * 0.2, h)
        self.vy = (12.0 + self.size * 2.4) * s
        self.amp = rnd.uniform(6, 22) * s
        self.freq = rnd.uniform(0.3, 0.9)
        self.ph = rnd.uniform(0, math.tau)
        self.rot = rnd.uniform(0, 360)
        self.spin = rnd.uniform(-26, 26)
        self.alpha = int(min(245, 120 + self.size * 9))
        self.frames = {}


def set_birth(parts, start, mode, t0, dur, extent):
    for i in range(start, len(parts)):
        p = parts[i]
        if mode == "r":
            d = math.hypot(p.x, p.z) / extent if extent else 0.0
        elif mode == "x":
            d = random.random()
        else:
            d = p.y / extent if extent else 0.0
        if d < 0.0:
            d = 0.0
        elif d > 1.0:
            d = 1.0
        b = t0 + dur * d + random.uniform(-0.10, 0.10)
        p.birth = b if b > 0.0 else 0.0


class Particle:
    __slots__ = ("x", "y", "z", "ci", "rad", "base", "ph", "sp", "vy", "ri", "phs", "sps", "birth")

    def __init__(self, x, y, z, ci, rad, base, ph=None, sp=None, vy=0.0):
        self.x, self.y, self.z = x, y, z
        self.ci = ci
        self.rad = rad
        self.base = base
        self.ph = random.random() * math.tau if ph is None else ph
        self.sp = random.uniform(1.6, 4.6) if sp is None else sp
        self.vy = vy
        self.ri = _RIDX[min(len(_RIDX) - 1, int(rad))]
        self.phs = self.ph * _SIN_UNIT
        self.sps = self.sp * _SIN_UNIT
        self.birth = 0.0


class ChristmasTree:
    def __init__(self, w, h, seed=20241224, density=1.0):
        self.w, self.h = w, h
        self.seed = seed
        self.density = density

        self.rot = 0.0
        self.rot_vel = 0.22
        self.auto_rotate = True
        self.paused = False
        self.zoom = 1.0
        self.elev = 0.30
        self.dist = 2100.0
        self.focal = 2100.0
        self.t = 0.0
        self.star_sx = self.star_sy = 0.0
        self.star_rad = 0.0
        self.star_boost = 0.0

        self.parts = []
        self.build()

    def build(self):
        w, h = self.w, self.h
        self.s = s = h / DESIGN_H
        rnd = random.Random(self.seed)
        random.seed(self.seed)

        den = self.density * max(1.0, (h / DESIGN_H) ** 0.8)

        tree_h = 400.0 * s
        disc_r = 242.0 * s
        top_r = 20.0 * s
        bot_r = disc_r * 0.50
        turns = 6.8
        self.cx = w * 0.585
        self.cy = h * 0.845
        self.dist = 2100.0 * s
        self.focal = 2100.0 * s
        self.tree_h = tree_h
        self.disc_r = disc_r

        parts = []
        P = Particle

        c = len(parts)
        n = int(4200 * den)
        for i in range(n):
            u = (i + rnd.random()) / n
            ang = u * turns * math.tau
            hr = top_r + (bot_r - top_r) * (u ** 1.15)
            tube = (2.6 + 8.0 * u) * s
            x = math.cos(ang) * hr + rnd.gauss(0, tube)
            z = math.sin(ang) * hr + rnd.gauss(0, tube)
            y = tree_h * (1.0 - u) + rnd.gauss(0, tube * 0.55)

            ci = 0 if rnd.random() < 0.6 else 1
            rad = (4.6 + rnd.random() * 3.4) * s * (0.85 + 0.30 * u)
            base = 0.09 + 0.20 * rnd.random()
            parts.append(P(x, y, z, ci, rad, base))

        set_birth(parts, c, "h", 0.25, 2.90, tree_h)
        c = len(parts)
        m = int(600 * den)
        for i in range(m):
            u = (i + rnd.random()) / m
            ang = u * turns * math.tau
            hr = top_r + (bot_r - top_r) * (u ** 1.15)
            tube = (6.0 + 16.0 * u) * s
            x = math.cos(ang) * hr + rnd.gauss(0, tube)
            z = math.sin(ang) * hr + rnd.gauss(0, tube)
            y = tree_h * (1.0 - u) + rnd.gauss(0, tube * 0.6)
            parts.append(P(x, y, z, 1, (6.0 + rnd.random() * 6.0) * s,
                           0.016 + 0.026 * rnd.random()))

        set_birth(parts, c, "h", 0.30, 2.85, tree_h)
        c = len(parts)
        core_n = int(900 * den)
        for i in range(core_n):
            u = (i + rnd.random()) / core_n
            ang = u * turns * math.tau
            hr = top_r + (bot_r - top_r) * (u ** 1.15)
            tube = (2.0 + 4.0 * u) * s
            x = math.cos(ang) * hr + rnd.gauss(0, tube * 0.35)
            z = math.sin(ang) * hr + rnd.gauss(0, tube * 0.35)
            y = tree_h * (1.0 - u) + rnd.gauss(0, tube * 0.3)
            parts.append(P(x, y, z, 0, (5.0 + 3.0 * rnd.random()) * s,
                           0.045 + 0.045 * rnd.random()))

        set_birth(parts, c, "h", 0.32, 2.82, tree_h)
        c = len(parts)
        for _ in range(int(1050 * den)):
            u = rnd.random() ** 0.9
            ang = u * turns * math.tau + rnd.gauss(0, 2.4)
            hr = top_r + (bot_r - top_r) * (u ** 1.15)
            spread = (1.5 + 24.0 * u) * s
            rr = max(0.0, hr + rnd.gauss(0, spread))
            x, z = math.cos(ang) * rr, math.sin(ang) * rr
            y = tree_h * (1.0 - u) + rnd.gauss(0, spread * 0.55)
            parts.append(P(x, y, z, 1, (1.2 + rnd.random() * 1.8) * s,
                           0.030 + 0.075 * rnd.random()))

        set_birth(parts, c, "h", 0.36, 2.78, tree_h)
        c = len(parts)
        for a in range(3):
            off = math.tau * a / 3 + rnd.uniform(-0.25, 0.25)
            m = int(2100 * den)
            for i in range(m):
                u = (i + rnd.random()) / m
                rr = disc_r * (0.10 + 0.90 * (u ** 1.05)) * rnd.uniform(0.94, 1.06)
                ang = off + u * 3.2 * math.pi + rnd.gauss(0, 0.11)
                x, z = math.cos(ang) * rr, math.sin(ang) * rr
                y = rnd.gauss(0, 1.6 * s)
                ci = 1 if rnd.random() < 0.72 else 2
                rad = (1.5 + rnd.random() * 2.2) * s
                prof = 0.85 + 0.95 * math.exp(-((u - 0.42) / 0.26) ** 2)
                base = (0.15 + 0.24 * rnd.random()) * prof
                parts.append(P(x, y, z, ci, rad, base))

        set_birth(parts, c, "r", 0.05, 1.05, disc_r)
        c = len(parts)
        for _ in range(int(300 * den)):
            ang = rnd.random() * math.tau
            rr = disc_r * (0.15 + 0.85 * math.sqrt(rnd.random()))
            parts.append(P(math.cos(ang) * rr, rnd.gauss(0, 1.5 * s), math.sin(ang) * rr,
                           0 if rnd.random() < 0.38 else 1,
                           (2.0 + rnd.random() * 2.4) * s, 0.28 + 0.42 * rnd.random()))

        set_birth(parts, c, "r", 0.20, 0.90, disc_r)
        c = len(parts)
        for _ in range(int(55 * den)):
            ang = rnd.random() * math.tau
            rr = disc_r * (0.30 + 1.55 * math.sqrt(rnd.random()))
            x, z = math.cos(ang) * rr, math.sin(ang) * rr
            y = rnd.uniform(-8.0 * s, tree_h * 1.15)
            parts.append(P(x, y, z, 0 if rnd.random() < 0.55 else 4,
                           (2.4 + rnd.random() * 3.0) * s, 0.40 + 0.45 * rnd.random(),
                           sp=1.2 + rnd.random() * 2.0))

        set_birth(parts, c, "x", 1.15, 1.90, 1.0)
        c = len(parts)
        risers = []
        for _ in range(int(70 * den)):
            ang = rnd.random() * math.tau
            rr = disc_r * (0.2 + 1.5 * math.sqrt(rnd.random()))
            x, z = math.cos(ang) * rr, math.sin(ang) * rr
            p = P(x, rnd.uniform(0.0, tree_h * 1.25), z, 4 if rnd.random() < 0.15 else 1,
                  (1.6 + rnd.random() * 2.0) * s, 0.08 + 0.16 * rnd.random(),
                  vy=rnd.uniform(3.0, 8.0) * s)
            risers.append(p)
            parts.append(p)

        set_birth(parts, c, "x", 1.45, 1.45, 1.0)
        c = len(parts)
        trunk_h = 116.0 * s
        for _ in range(int(1050 * den)):
            u = rnd.random() ** 0.9
            a = rnd.random() * math.tau
            trunk_r = (16.0 - 6.5 * u) * s
            rr = trunk_r * (0.40 + 0.60 * math.sqrt(rnd.random()))
            x, z = math.cos(a) * rr, math.sin(a) * rr
            y = u * trunk_h
            ci = 5 if rnd.random() < 0.7 else 6
            rad = (1.6 + rnd.random() * 1.8) * s
            base = (0.40 + 0.40 * rnd.random()) * (0.70 + 0.50 * max(0.0, math.cos(a)))
            base *= min(1.0, (1.0 - u) / 0.16)
            parts.append(P(x, y, z, ci, rad, base))
        for _ in range(int(160 * den)):
            u = rnd.random()
            a = rnd.random() * math.tau
            trunk_r = (16.0 - 6.5 * u) * s
            rr = trunk_r * rnd.uniform(0.75, 1.0)
            parts.append(P(math.cos(a) * rr, u * trunk_h, math.sin(a) * rr,
                           5, (3.0 + rnd.random() * 2.4) * s, 0.55 + 0.4 * rnd.random()))

        set_birth(parts, c, "h", 0.06, 0.86, 116.0 * s)
        self.star_t0 = 3.15
        self.star_r = 21.0 * s
        base_star = _star_sprite(self.star_r)
        base_glow = pygame.transform.smoothscale(_MASTER, (int(self.star_r * 13), int(self.star_r * 13)))
        base_glow.fill((255, 214, 130), special_flags=pygame.BLEND_RGB_MULT)
        self.star_imgs, self.star_glows = [], []
        for p in (0.90, 0.955, 1.0, 1.045, 1.09):
            sw, sh = int(base_star.get_width() * p), int(base_star.get_height() * p)
            self.star_imgs.append(pygame.transform.smoothscale(base_star, (sw, sh)))
            gw, gh = int(base_glow.get_width() * p), int(base_glow.get_height() * p)
            self.star_glows.append(pygame.transform.smoothscale(base_glow, (gw, gh)))
        self.star_y = tree_h + 14.0 * s

        n_flake = 30
        self.flakes = []
        for i in range(n_flake):
            fl = Snowflake(w, h, s, rnd)
            fl.x = (i + rnd.random()) * (w / n_flake) + rnd.uniform(-26, 26)
            fl.y = rnd.uniform(-h * 0.25, h)
            self.flakes.append(fl)

        self.parts = parts
        self.risers = risers
        self.tree_h = tree_h
        self.build_background()
        self.build_text()

    def build_background(self):
        w, h = self.w, self.h
        bw, bh = max(80, w // 4), max(80, h // 4)
        small = pygame.Surface((bw, bh))
        fx0, fy0 = self.cx / w, self.cy / h

        for y in range(bh):
            fy = y / (bh - 1)
            for x in range(bw):
                fx = x / (bw - 1)

                r = 4 + 6 * (1 - fy) + 3 * fy
                g = 8 + 9 * (1 - fy) + 5 * fy
                b = 14 + 13 * (1 - fy) + 8 * fy

                dx = (fx - fx0) * 1.35
                dy = (fy - (fy0 - 0.24)) * 1.0
                fog = math.exp(-(dx * dx + dy * dy) * 4.2)
                r += 14 * fog
                g += 38 * fog
                b += 52 * fog

                dy2 = (fy - fy0) * 1.5
                dx2 = (fx - fx0) * 1.15
                warm = math.exp(-(dx2 * dx2 + dy2 * dy2) * 26.0)
                r += 16 * warm
                g += 9 * warm
                b += 3 * warm

                vx, vy = fx - 0.5, fy - 0.5
                vig = 1.0 - 0.62 * (vx * vx * 1.15 + vy * vy * 1.05)
                r *= vig
                g *= vig
                b *= vig

                small.set_at((x, y), (int(clamp(r, 0, 255)),
                                      int(clamp(g, 0, 255)),
                                      int(clamp(b, 0, 255))))

        self.bg = pygame.transform.smoothscale(small, (w, h))

    def _load_font(self, names, size):
        win = os.environ.get("WINDIR", r"C:\Windows")
        for name in names:
            for base in (os.path.join(win, "Fonts") + os.sep, ""):
                path = base + name
                if os.path.exists(path):
                    try:
                        return pygame.font.Font(path, size)
                    except Exception:
                        pass
        try:
            return pygame.font.SysFont("segoeui,arial", size, bold=True)
        except Exception:
            return pygame.font.Font(None, int(size * 1.1))

    @staticmethod
    def _blur(surf, factor=5, passes=3, pad=0):
        w, h = surf.get_size()
        pw, ph = w + 2 * pad, h + 2 * pad
        big = pygame.Surface((pw, ph))
        big.fill((0, 0, 0))
        big.blit(surf, (pad, pad))

        sw, sh = max(1, pw // factor), max(1, ph // factor)
        s = big
        for _ in range(passes):
            s = pygame.transform.smoothscale(s, (sw, sh))
            s = pygame.transform.smoothscale(s, (pw, ph))
        return s

    def _text_surface(self, pieces, fonts):
        rendered = []
        for txt, f in zip(pieces, fonts):
            glyph = f.render(txt, True, (255, 255, 255))
            rendered.append((glyph, f.get_ascent()))

        base = max(a for _, a in rendered)
        width = sum(g.get_width() for g, _ in rendered)
        height = max(base - a + g.get_height() for g, a in rendered)

        surf = pygame.Surface((max(1, width), max(1, height)))
        surf.fill((0, 0, 0))
        x = 0
        for glyph, a in rendered:
            surf.blit(glyph, (x, base - a))
            x += glyph.get_width()
        return surf

    def build_text(self):
        w, h = self.w, self.h
        s = h / DESIGN_H

        script = ["segoesc.ttf", "Inkfree.ttf", "LHANDW.TTF", "BRUSHSCI.TTF"]

        f1 = self._load_font(script, max(12, int(46 * s)))

        line1 = self._text_surface(["Merry Christmas"], [f1])

        x0 = int(w * 0.125)
        y0 = int(h * 0.425)
        padx = 34
        bw = line1.get_width() + padx * 2
        bh = line1.get_height() + padx * 2

        layer = pygame.Surface((bw, bh))
        layer.fill((0, 0, 0))

        lx, ly = padx, padx

        pad1 = 10
        h1 = self._blur(line1, factor=3, passes=2, pad=pad1)
        h1.fill((150, 108, 58), special_flags=pygame.BLEND_RGB_MULT)
        layer.blit(h1, (lx - pad1, ly - pad1), special_flags=pygame.BLEND_RGB_ADD)

        pad2 = 26
        h2 = self._blur(line1, factor=7, passes=2, pad=pad2)
        h2.fill((52, 36, 20), special_flags=pygame.BLEND_RGB_MULT)
        layer.blit(h2, (lx - pad2, ly - pad2), special_flags=pygame.BLEND_RGB_ADD)

        layer.blit(line1, (lx, ly), special_flags=pygame.BLEND_RGB_ADD)

        self.text_steps = []
        for k in range(9):
            cp = layer.copy()
            v = int(255 * k / 8)
            cp.fill((v, v, v), special_flags=pygame.BLEND_RGB_MULT)
            self.text_steps.append(cp)
        self.text_pos = (x0 - padx, y0 - padx)
        self.text_t0 = 3.55
        self.text_dur = 0.95

    def update(self, dt):
        self.t += dt
        if self.star_boost > 0.0:
            self.star_boost = max(0.0, self.star_boost - dt * 2.4)
        if self.auto_rotate and not self.paused:
            self.rot += self.rot_vel * dt

        top = self.tree_h * 1.3
        for p in self.risers:
            p.y += p.vy * dt
            if p.y > top:
                p.y = 0.0
                p.ph = random.random() * math.tau
                p.phs = p.ph * _SIN_UNIT

        for fl in self.flakes:
            fl.y += fl.vy * dt
            fl.rot += fl.spin * dt
            if fl.y > self.h + 24:
                fl.y = -24.0
                fl.x = random.uniform(-20, self.w + 20)

    def draw(self, screen):
        screen.blit(self.bg, (0, 0))

        t = self.t
        ca, sa = math.cos(self.rot), math.sin(self.rot)
        ce, se = math.cos(self.elev), math.sin(self.elev)
        D, f = self.dist, self.focal * self.zoom
        cx, cy = self.cx, self.cy
        W, H = self.w, self.h
        sin_tbl = _SIN
        sprites = _SPRITES
        ops = []
        push = ops.append

        for p in self.parts:
            x1 = p.x * ca + p.z * sa
            z1 = -p.x * sa + p.z * ca
            yv = p.y * ce + z1 * se
            zv = -p.y * se + z1 * ce

            d = zv + D
            if d < 200.0:
                continue
            k = f / d

            sx = cx + x1 * k
            sy = cy - yv * k
            if sx < -80 or sx > W + 80 or sy < -80 or sy > H + 80:
                continue

            age = t - p.birth
            if age < 0.0:
                continue
            if age < 1.2:
                grow = age * 2.4
                if grow > 1.0:
                    grow = 1.0
                grow = grow * grow * (3.0 - 2.0 * grow)
                flash = 1.0 + 0.9 * math.exp(-age * 4.0)
            else:
                grow = 1.0
                flash = 1.0

            tw = sin_tbl[int(t * p.sps + p.phs) & 1023]
            lvl = p.base * (0.62 + 0.38 * tw * tw) * (0.72 + 0.34 * min(1.6, k)) * grow * flash
            if lvl <= 0.015:
                continue

            li = int(lvl * LEVELS + 0.5)
            if li < 1:
                li = 1
            elif li > LEVELS - 1:
                li = LEVELS - 1
            ri = p.ri
            if grow < 0.999:
                ri = int(ri * (0.55 + 0.45 * grow))
                if ri < 1:
                    ri = 1
            key = (ri << 6) | (p.ci << 3) | li
            item = sprites[key]
            if item is None:
                item = _make_sprite(ri, p.ci, li)
            spr, hw, hh = item
            push((spr, (int(sx) - hw, int(sy) - hh), None, _ADD))

        screen.blits(ops, 0)

        self.star_rad = 0.0
        star_age = t - self.star_t0
        if star_age > 0.0:
            sc = star_age / 0.55
            if sc > 1.0:
                sc = 1.0
            sc = 0.15 + 0.85 * (sc * sc * (3.0 - 2.0 * sc))

            sy_world = self.star_y
            yv_s = sy_world * ce
            zv_s = -sy_world * se
            k_s = f / (zv_s + D)
            stx, sty = cx, cy - yv_s * k_s
            self.star_sx, self.star_sy = stx, sty
            self.star_rad = self.star_r * k_s

            pulse = int((math.sin(t * 2.3) * 0.5 + 0.5) * 4.999)
            g = self.star_glows[pulse]
            if sc >= 0.999:
                gw, gh = g.get_width(), g.get_height()
            else:
                gw, gh = int(g.get_width() * sc), int(g.get_height() * sc)
                g = pygame.transform.smoothscale(g, (gw, gh))
            if self.star_boost > 0.01:
                bs = 1.0 + 0.5 * self.star_boost
                gw, gh = int(gw * bs), int(gh * bs)
                g = pygame.transform.smoothscale(g, (gw, gh))
            screen.blit(g, (int(stx - gw / 2), int(sty - gh / 2)), special_flags=_ADD)

            img = self.star_imgs[pulse]
            if sc >= 0.999:
                sw, sh = img.get_width(), img.get_height()
            else:
                sw, sh = int(img.get_width() * sc), int(img.get_height() * sc)
                img = pygame.transform.smoothscale(img, (sw, sh))
            if self.star_boost > 0.01:
                bs = 1.0 + 0.25 * self.star_boost
                sw, sh = int(sw * bs), int(sh * bs)
                img = pygame.transform.smoothscale(img, (sw, sh))
            screen.blit(img, (int(stx - sw / 2), int(sty - sh / 2)))

        for fl in self.flakes:
            fx = fl.x + math.sin(t * fl.freq + fl.ph) * fl.amp
            step = int(fl.rot / 15.0) % 24
            spr = fl.frames.get(step)
            if spr is None:
                spr = pygame.transform.rotate(fl.spr, step * 15.0)
                spr.set_alpha(fl.alpha)
                fl.frames[step] = spr
            screen.blit(spr, (int(fx - spr.get_width() / 2), int(fl.y - spr.get_height() / 2)))

        ta = t - self.text_t0
        if ta > 0.0:
            fv = ta / self.text_dur
            if fv > 1.0:
                fv = 1.0
            idx = int(fv * 8 + 0.5)
            ty = self.text_pos[1] + int((1.0 - fv) * 14 * self.s)
            screen.blit(self.text_steps[idx], (self.text_pos[0], ty), special_flags=_ADD)


    def star_hit(self, pos):
        if self.star_rad <= 0.0:
            return False
        dx = pos[0] - self.star_sx
        dy = pos[1] - self.star_sy
        r = self.star_rad * 2.0 + 14.0 * (self.h / DESIGN_H)
        return dx * dx + dy * dy <= r * r


def _load_any_font(names, size):
    win = os.environ.get("WINDIR", r"C:\Windows")
    for name in names:
        p = os.path.join(win, "Fonts", name)
        if os.path.exists(p):
            try:
                return pygame.font.Font(p, size)
            except Exception:
                pass
    try:
        return pygame.font.SysFont("segoeui,arial", size, bold=True)
    except Exception:
        return pygame.font.Font(None, int(size * 1.1))


# ============================================================================
#  粒子圣诞老人雪橇（开场） + 转场 + 树顶星星祝福
# ============================================================================

# ============================================================================
#  圣诞音乐（纯代码合成，循环播放《铃儿响叮当》(Jingle Bells)）
# ============================================================================

_MUSIC_RATE = 22050
_MUSIC_BEAT = 0.45

_XMAS_NOTES = {
    "C3": 48, "G3": 55, "C4": 60, "D4": 62, "E4": 64, "F4": 65,
    "G4": 67, "A4": 69, "B4": 71, "C5": 72, "D5": 74, "E5": 76,
    "F5": 77, "G5": 79,
}

_XMAS_MELODY = [
    ("E4", 1), ("E4", 1), ("E4", 2), ("E4", 1), ("E4", 1), ("E4", 2),
    ("E4", 1), ("G4", 1), ("C5", 1), ("D5", 1), ("E5", 4),
    ("E4", 1), ("E4", 1), ("E4", 2), ("E4", 1), ("E4", 1), ("E4", 2),
    ("E4", 1), ("G4", 1), ("C5", 1), ("D5", 1), ("E5", 4),
    ("F5", 1), ("F5", 1), ("F5", 1), ("F5", 1), ("F5", 1), ("E5", 1), ("E5", 1), ("E5", 1),
    ("E5", 1), ("D5", 1), ("D5", 1), ("E5", 1), ("D5", 2), ("G4", 2),
    ("E4", 1), ("E4", 1), ("E4", 2), ("E4", 1), ("E4", 1), ("E4", 2),
    ("E4", 1), ("G4", 1), ("C5", 1), ("D5", 1), ("E5", 4),
    ("F5", 1), ("F5", 1), ("F5", 1), ("F5", 1), ("F5", 1), ("E5", 1), ("E5", 1), ("E5", 1),
    ("G5", 1), ("G5", 1), ("F5", 1), ("D5", 1), ("C5", 4),
]


def _music_freq(midi):
    return 440.0 * (2.0 ** ((midi - 69) / 12.0))


def _mix_note(buf, start, freq, dur, amp, rate):
    n = int(dur * rate)
    attack = max(1, int(0.006 * rate))
    two_pi = math.tau
    for i in range(n):
        idx = start + i
        if idx >= len(buf):
            break
        t = i / rate
        env = math.exp(-t * 2.6)
        if i < attack:
            env *= i / attack
        v = math.sin(two_pi * freq * t)
        v += 0.32 * math.sin(two_pi * freq * 2.0 * t + 0.4) * math.exp(-t * 3.0)
        v += 0.12 * math.sin(two_pi * freq * 3.0 * t + 0.9) * math.exp(-t * 5.0)
        buf[idx] += v * env * amp


def _mix_bell(buf, start, amp, rate, rnd):
    n = int(0.16 * rate)
    two_pi = math.tau
    f1 = 2600.0
    f2 = 3400.0
    f3 = 4500.0
    for i in range(n):
        idx = start + i
        if idx >= len(buf):
            break
        t = i / rate
        env = math.exp(-t * 26.0)
        v = (0.5 * math.sin(two_pi * f1 * t)
             + 0.32 * math.sin(two_pi * f2 * t + 1.0)
             + 0.2 * math.sin(two_pi * f3 * t + 2.0))
        v *= 1.0 + 0.25 * math.sin(two_pi * 7.0 * t)
        buf[idx] += v * env * amp


def _add_bass(buf, start, freq, dur, amp, rate):
    n = int(dur * rate)
    two_pi = math.tau
    for i in range(n):
        idx = start + i
        if idx >= len(buf):
            break
        t = i / rate
        env = math.exp(-t * 1.4)
        a = min(1.0, t / 0.02)
        v = math.sin(two_pi * freq * t) + 0.25 * math.sin(two_pi * freq * 2.0 * t)
        buf[idx] += v * env * a * amp


def _build_music_bytes():
    rate = _MUSIC_RATE
    beat = _MUSIC_BEAT
    total_beats = 0.0
    for _, b in _XMAS_MELODY:
        total_beats += b
    n = int(total_beats * beat * rate) + int(0.6 * rate)
    buf = [0.0] * n

    pos = 0.0
    for name, b in _XMAS_MELODY:
        dur = b * beat
        _mix_note(buf, int(pos * rate), _music_freq(_XMAS_NOTES[name]), dur, 0.28, rate)
        pos += dur

    for i in range(int(total_beats)):
        _mix_bell(buf, int(i * beat * rate), 0.09 if i % 2 == 0 else 0.14, rate, None)

    total = total_beats * beat
    bar = beat * 4
    k = 0
    while k * bar < total:
        start = int(k * bar * rate)
        _add_bass(buf, start, _music_freq(48 if k % 2 == 0 else 43), bar, 0.10, rate)
        k += 1

    from array import array
    out = array("h")
    for v in buf:
        x = int(v * 30000.0)
        if x > 32767:
            x = 32767
        elif x < -32768:
            x = -32768
        out.append(x)
    return out.tobytes()


WISHES = [
    "Merry Christmas!", "圣诞快乐", "平安喜乐", "万事顺意", "心想事成",
    "岁岁平安", "喜乐长安", "好运连连", "阖家幸福", "所愿皆所得",
    "新的一年闪闪发光", "温暖过冬", "星光满载", "得偿所愿", "一路有光",
    "天天开心", "圣诞快乐呀", "许个愿吧", "Peace & Joy", "Dreams Come True",
    "Ho Ho Ho!", "Winter Magic", "Merry & Bright", "愿你被世界温柔以待",
    "所有美好如约而至", "一切都会好起来的", "晚安，圣诞夜",
]


def _ease_out_cubic(t):
    if t < 0.0:
        t = 0.0
    elif t > 1.0:
        t = 1.0
    u = 1.0 - t
    return 1.0 - u * u * u


_DOT_CACHE = {}


def _dot(color, d):
    key = (color, d)
    s = _DOT_CACHE.get(key)
    if s is None:
        s = pygame.transform.smoothscale(_MASTER, (d, d))
        s.fill(color, special_flags=pygame.BLEND_RGB_MULT)
        _DOT_CACHE[key] = s
    return s


def _opaque_glyph(glyph):
    s = pygame.Surface(glyph.get_size())
    s.fill((0, 0, 0))
    s.blit(glyph, (0, 0))
    return s


def _to_alpha(surf):
    w, h = surf.get_size()
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(h):
        for x in range(w):
            r, g, b = surf.get_at((x, y))[:3]
            m = r if r > g else g
            if b > m:
                m = b
            if m > 0:
                out.set_at((x, y), (r, g, b, m))
    return out


def _pt_in_poly(x, y, pts):
    inside = False
    n = len(pts)
    j = n - 1
    for i in range(n):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def _poly_fill(rnd, pts, n, out, color, rad):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    made = 0
    guard = 0
    while made < n and guard < n * 50:
        guard += 1
        x = rnd.uniform(x0, x1)
        y = rnd.uniform(y0, y1)
        if _pt_in_poly(x, y, pts):
            out.append((x, y, color, rad * rnd.uniform(0.7, 1.35), rnd.random()))
            made += 1


def _poly_line(rnd, pts, n, out, color, rad, thick=0.0):
    segs = []
    total = 0.0
    for i in range(len(pts) - 1):
        dx = pts[i + 1][0] - pts[i][0]
        dy = pts[i + 1][1] - pts[i][1]
        L = math.hypot(dx, dy)
        segs.append((pts[i], pts[i + 1], L))
        total += L
    if total <= 0.0:
        return
    for _ in range(n):
        u = rnd.random() * total
        for a, b, L in segs:
            if u <= L or L == 0.0:
                f = (u / L) if L else 0.0
                x = a[0] + (b[0] - a[0]) * f
                y = a[1] + (b[1] - a[1]) * f
                if thick:
                    x += rnd.uniform(-thick, thick)
                    y += rnd.uniform(-thick, thick)
                out.append((x, y, color, rad * rnd.uniform(0.6, 1.3), rnd.random()))
                break
            u -= L


def _ellipse_pts(cx, cy, rx, ry, n=26):
    return [(cx + math.cos(i * math.tau / n) * rx,
             cy + math.sin(i * math.tau / n) * ry) for i in range(n)]


class SleighIntro:
    def __init__(self, w, h, seed=20241224):
        self.w, self.h = w, h
        self.seed = seed
        self.s = h / DESIGN_H
        self.k = 1.34 * self.s
        self.t = 0.0
        self.travel = 3.1
        self.arrived = False
        self.parts = []
        self.legs = []
        self.trail = []
        self.explosion = []
        self.stars = []
        self.drops = []
        self.rnd = random.Random(seed ^ 0x5A17)
        self.hint_t0 = self.travel + 0.35
        self._build()
        self._build_bg()
        self.flakes = [Snowflake(w, h, self.s, self.rnd) for _ in range(24)]
        self._build_hint()

    # ---------------------------------------------------------------- build
    def _build(self):
        rnd = self.rnd
        P = self.parts
        sc = self.k

        red = (208, 62, 50)
        gold = (250, 206, 128)
        white = (250, 248, 252)
        skin = (250, 214, 176)
        brown = (206, 140, 94)
        brown_d = (150, 96, 58)
        antler = (242, 222, 182)
        nose = (255, 80, 60)

        body = [(-152, -12), (-146, -46), (-128, -66), (-96, -74), (-62, -72),
                (-42, -56), (-32, -28), (-30, -12)]
        _poly_fill(rnd, body, 520, P, red, 2.4)
        _poly_line(rnd, body + [body[0]], 340, P, gold, 2.2, 0.9)
        runner = [(-162, 8), (-158, -8), (-146, -16), (-36, -16), (-22, -26), (-14, -44)]
        _poly_line(rnd, runner, 340, P, gold, 2.4, 1.0)

        for (gx, gy, gw, gh, col) in [(-140, -58, 20, 16, (56, 148, 108)),
                                      (-116, -54, 16, 14, (64, 104, 196))]:
            box = [(gx, gy), (gx + gw, gy), (gx + gw, gy + gh), (gx, gy + gh)]
            _poly_fill(rnd, box, 80, P, col, 2.0)
            _poly_line(rnd, box + [box[0]], 50, P, gold, 1.6, 0.6)

        _poly_fill(rnd, _ellipse_pts(-100, -92, 20, 22), 170, P, red, 2.3)
        _poly_fill(rnd, _ellipse_pts(-100, -122, 12, 12), 80, P, skin, 2.0)
        _poly_fill(rnd, _ellipse_pts(-101, -108, 11, 9), 70, P, white, 1.9)
        hat = [(-114, -128), (-86, -128), (-100, -154)]
        _poly_fill(rnd, hat, 110, P, red, 2.2)
        _poly_line(rnd, [(-115, -128), (-85, -128)], 60, P, white, 2.2, 1.0)
        _poly_fill(rnd, _ellipse_pts(-100, -156, 4.5, 4.5, 12), 30, P, white, 2.0)
        _poly_line(rnd, [(-92, -92), (-70, -86)], 40, P, red, 2.0, 1.2)
        _poly_line(rnd, [(-88, -100), (-80, -104)], 8, P, (60, 40, 30), 1.6, 0.6)
        boots = [(-112, -78), (-90, -78), (-90, -70), (-112, -70)]
        _poly_fill(rnd, boots, 60, P, (60, 46, 34), 2.0)

        for (cx, cy, lead) in [(14, -58, False), (96, -60, True)]:
            self._add_reindeer(cx, cy, lead, brown, brown_d, antler, nose, gold)

        # 缰绳
        _poly_line(rnd, [(-62, -84), (14, -52)], 80, P, gold, 1.5, 0.5)
        _poly_line(rnd, [(44, -50), (96, -50)], 60, P, gold, 1.5, 0.5)

        # 星星
        for _ in range(90):
            self.stars.append((rnd.uniform(0, self.w), rnd.uniform(0, self.h * 0.82),
                               rnd.uniform(0.6, 2.2) * self.s, rnd.random(),
                               rnd.uniform(0.6, 2.6)))

    def _add_reindeer(self, cx, cy, lead, brown, brown_d, antler, nose, gold):
        rnd = self.rnd
        P = self.parts
        _poly_fill(rnd, _ellipse_pts(cx, cy - 10, 26, 14), 260, P, brown, 2.2)
        neck = [(cx + 8, cy - 20), (cx + 18, cy - 38), (cx + 30, cy - 40),
                (cx + 32, cy - 20), (cx + 20, cy - 4)]
        _poly_fill(rnd, neck, 120, P, brown, 2.1)
        _poly_fill(rnd, _ellipse_pts(cx + 36, cy - 42, 11, 7), 80, P, brown, 2.0)
        _poly_line(rnd, [(cx + 30, cy - 46), (cx + 20, cy - 64), (cx + 14, cy - 74)],
                   90, P, antler, 1.7, 0.8)
        _poly_line(rnd, [(cx + 20, cy - 64), (cx + 28, cy - 76)], 40, P, antler, 1.5, 0.6)
        _poly_line(rnd, [(cx + 14, cy - 74), (cx + 5, cy - 78)], 30, P, antler, 1.5, 0.6)
        _poly_line(rnd, [(cx + 36, cy - 46), (cx + 44, cy - 66), (cx + 40, cy - 80)],
                   70, P, antler, 1.7, 0.8)
        _poly_line(rnd, [(cx + 44, cy - 66), (cx + 54, cy - 70)], 30, P, antler, 1.5, 0.6)
        _poly_line(rnd, [(cx - 26, cy - 14), (cx - 38, cy - 24)], 30, P, brown_d, 1.8, 0.8)
        if lead:
            _poly_line(rnd, [(cx + 44, cy - 42), (cx + 48, cy - 40)], 30, P, nose, 2.6, 1.2)
        for (hx, hy, ph) in [(cx + 16, cy + 2, 0.0), (cx + 8, cy + 2, 0.9),
                             (cx - 12, cy + 2, 1.8), (cx - 20, cy + 2, 2.7)]:
            self.legs.append((hx, hy, ph, brown_d))

    def _build_bg(self):
        w, h = self.w, self.h
        bw, bh = max(120, w // 3), max(90, h // 3)
        small = pygame.Surface((bw, bh))
        for y in range(bh):
            fy = y / (bh - 1)
            for x in range(bw):
                fx = x / (bw - 1)
                r = 3 + 9 * fy
                g = 6 + 14 * fy
                b = 18 + 30 * fy
                dx = fx - 0.5
                dy = fy - 0.88
                glow = math.exp(-(dx * dx * 2.2 + dy * dy * 16.0) * 7.0)
                r += 46 * glow
                g += 30 * glow
                b += 12 * glow
                dm = math.exp(-((fx - 0.76) ** 2 + (fy - 0.22) ** 2) * 80.0)
                r += 26 * dm
                g += 30 * dm
                b += 38 * dm
                vig = 1.0 - 0.55 * ((fx - 0.5) ** 2 + (fy - 0.5) ** 2)
                small.set_at((x, y), (int(clamp(r * vig, 0, 255)),
                                      int(clamp(g * vig, 0, 255)),
                                      int(clamp(b * vig, 0, 255))))
        self.bg = pygame.transform.smoothscale(small, (w, h))

        hills = pygame.Surface((w, h), pygame.SRCALPHA)
        for layer, (base, amp, col) in enumerate([(0.80, 0.045, (10, 18, 34)),
                                                  (0.88, 0.030, (14, 24, 42)),
                                                  (0.95, 0.020, (22, 34, 56))]):
            pts = [(0, h)]
            for i in range(0, 65):
                fx = i / 64.0
                yy = h * (base + amp * math.sin(fx * 6.2 + layer * 1.7)
                          + amp * 0.5 * math.sin(fx * 13.0 + layer))
                pts.append((fx * w, yy))
            pts.append((w, h))
            pygame.draw.polygon(hills, col, pts)
        self.hills = hills

    def _build_hint(self):
        s = self.s
        f = _load_any_font(["msyh.ttc", "simhei.ttf", "simsun.ttc", "arial.ttf"],
                                         max(12, int(25 * s)))
        glyph = _opaque_glyph(f.render("点击画面 · 开启圣诞树", True, (255, 244, 220)))
        pad = 16
        surf = pygame.Surface((glyph.get_width() + pad * 2, glyph.get_height() + pad * 2))
        surf.fill((0, 0, 0))
        glow = ChristmasTree._blur(glyph, factor=5, passes=3, pad=pad)
        glow.fill((110, 84, 50), special_flags=pygame.BLEND_RGB_MULT)
        surf.blit(glow, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        surf.blit(glyph, (pad, pad), special_flags=pygame.BLEND_RGB_ADD)
        self.hint_surf = _to_alpha(surf)

    # ---------------------------------------------------------------- update
    def _group_pos(self):
        t = self.t
        p = _ease_out_cubic(t / self.travel)
        gx = -self.w * 0.42 + (self.w * 0.5 + self.w * 0.42) * p
        gy = self.h * 0.46 + math.sin(t * 2.6) * 4.0 * self.s
        return gx, gy

    def update(self, dt):
        self.t += dt
        if not self.arrived and self.t >= self.travel:
            self.arrived = True
        rnd = random
        for fl in self.flakes:
            fl.y += fl.vy * dt
            fl.rot += fl.spin * dt
            if fl.y > self.h + 24:
                fl.y = -24.0
                fl.x = rnd.uniform(-20, self.w + 20)
        # 拖尾星火
        if not self.arrived:
            gx, gy = self._group_pos()
            for _ in range(3):
                self.trail.append({
                    "x": gx + rnd.uniform(-150, 30) * self.k,
                    "y": gy + rnd.uniform(-40, 16) * self.k,
                    "vx": rnd.uniform(-40, 12) * self.s,
                    "vy": rnd.uniform(-26, 18) * self.s,
                    "age": 0.0, "life": rnd.uniform(0.5, 1.2),
                    "col": rnd.choice([(255, 236, 190), (255, 210, 140), (200, 226, 255)]),
                    "d": max(4, int(rnd.uniform(2.0, 5.0) * self.s * 2)),
                })
        for tr in self.trail:
            tr["age"] += dt
            tr["x"] += tr["vx"] * dt
            tr["y"] += tr["vy"] * dt
            tr["vy"] += 26 * self.s * dt
        self.trail = [tr for tr in self.trail if tr["age"] < tr["life"]]

    # ---------------------------------------------------------------- draw
    def _leg_points(self):
        pts = []
        t = self.t
        for (hx, hy, ph, col) in self.legs:
            sw = math.sin(t * 10.0 + ph)
            sw2 = math.sin(t * 10.0 + ph + 0.8)
            a1 = sw * 0.95
            a2 = a1 - 0.75 * sw2
            kx = hx + math.sin(a1) * 13.0
            ky = hy + math.cos(a1) * 13.0
            fx_ = kx + math.sin(a2) * 13.0
            fy_ = ky + math.cos(a2) * 13.0
            for i in range(5):
                f = i / 5.0
                pts.append((hx + (kx - hx) * f, hy + (ky - hy) * f, col, 1.9, ph + f))
            for i in range(6):
                f = i / 5.0
                pts.append((kx + (fx_ - kx) * f, ky + (fy_ - ky) * f, col, 2.0, ph + 2.0 + f))
        return pts

    def draw(self, screen, show_sleigh=True):
        t = self.t
        screen.blit(self.bg, (0, 0))
        screen.blit(self.hills, (0, 0))

        # 月亮
        ms = max(20, int(30 * self.s))
        moon = _dot((210, 222, 255), ms * 2)
        screen.blit(moon, (int(self.w * 0.76 - ms), int(self.h * 0.22 - ms)), special_flags=_ADD)
        core = _dot((250, 250, 255), ms)
        screen.blit(core, (int(self.w * 0.76 - ms / 2), int(self.h * 0.22 - ms / 2)), special_flags=_ADD)

        # 星空
        ops = []
        for (x, y, r, ph, sp) in self.stars:
            tw = 0.55 + 0.45 * math.sin(t * sp + ph * 6.28)
            d = max(4, int(r * (2.0 + 2.0 * tw)))
            c = (int(190 * tw + 40), int(205 * tw + 44), 255)
            ops.append((_dot(c, d), (int(x - d / 2), int(y - d / 2)), None, _ADD))
        screen.blits(ops, 0)

        # 雪
        for fl in self.flakes:
            fx = fl.x + math.sin(t * fl.freq + fl.ph) * fl.amp
            step = int(fl.rot / 15.0) % 24
            spr = fl.frames.get(step)
            if spr is None:
                spr = pygame.transform.rotate(fl.spr, step * 15.0)
                spr.set_alpha(fl.alpha)
                fl.frames[step] = spr
            screen.blit(spr, (int(fx - spr.get_width() / 2), int(fl.y - spr.get_height() / 2)))

        if show_sleigh:
            gx, gy = self._group_pos()
            k = self.k
            ops = []
            dim = 0.62
            for (x, y, col, rad, ph) in self.parts:
                sx = gx + x * k
                sy = gy + y * k
                tw = math.sin(t * (2.4 + ph * 3.0) + ph * 6.28)
                c = col if tw > -0.3 else (int(col[0] * dim), int(col[1] * dim), int(col[2] * dim))
                d = max(4, int(rad * k * 2.7 + 1.5))
                ops.append((_dot(c, d), (int(sx - d / 2), int(sy - d / 2)), None, _ADD))
            for (x, y, col, rad, ph) in self._leg_points():
                sx = gx + x * k
                sy = gy + y * k
                d = max(4, int(rad * k * 2.6 + 1))
                ops.append((_dot(col, d), (int(sx - d / 2), int(sy - d / 2)), None, _ADD))
            screen.blits(ops, 0)

        # 拖尾
        ops = []
        for tr in self.trail:
            kf = tr["age"] / tr["life"]
            c = tr["col"]
            c = (int(c[0] * (1.0 - kf)), int(c[1] * (1.0 - kf)), int(c[2] * (1.0 - kf)))
            d = max(3, int(tr["d"] * (1.0 - 0.5 * kf)))
            ops.append((_dot(c, d), (int(tr["x"] - d / 2), int(tr["y"] - d / 2)), None, _ADD))
        screen.blits(ops, 0)

        self.draw_explosion(screen)

        # 提示
        if self.arrived and show_sleigh:
            k = 0.55 + 0.45 * math.sin(t * 2.4)
            self.hint_surf.set_alpha(int(255 * k))
            screen.blit(self.hint_surf, ((self.w - self.hint_surf.get_width()) // 2,
                                         int(self.h * 0.845)))

    def draw_explosion(self, screen):
        ops = []
        for ex in self.explosion:
            kf = ex["age"] / ex["life"]
            if kf >= 1.0 or kf < 0.0:
                continue
            c = ex["col"]
            c = (int(c[0] * (1.0 - kf)), int(c[1] * (1.0 - kf)), int(c[2] * (1.0 - kf)))
            d = max(3, int(ex["d"] * (1.0 - 0.4 * kf)))
            ops.append((_dot(c, d), (int(ex["x"] - d / 2), int(ex["y"] - d / 2)), None, _ADD))
        screen.blits(ops, 0)

    def explode_snapshot(self):
        rnd = self.rnd
        gx, gy = self._group_pos()
        k = self.k
        out = []
        for i, (x, y, col, rad, ph) in enumerate(self.parts):
            if i % 2:
                continue
            sx = gx + x * k
            sy = gy + y * k
            dx = sx - self.w * 0.5
            dy = sy - self.h * 0.46
            dist = math.hypot(dx, dy) + 1e-3
            sp = (rnd.uniform(90, 300) * self.s + 80 * self.s) * (1.0 - 0.35 * min(1.0, dist / (self.w * 0.5)))
            out.append({
                "x": sx, "y": sy,
                "vx": dx / dist * sp + rnd.uniform(-25, 25) * self.s,
                "vy": dy / dist * sp - rnd.uniform(10, 70) * self.s,
                "age": 0.0, "life": rnd.uniform(0.55, 1.1),
                "col": col, "d": max(4, int(rad * k * 2.8 + 2)),
            })
        return out


class BlessingSystem:
    def __init__(self, w, h, seed=7):
        self.w, self.h = w, h
        self.s = h / DESIGN_H
        self.rnd = random.Random(seed)
        self.items = []
        self.sparks = []
        self.time = 0.0
        self.slots = []
        rows = [(0.100, [0.18, 0.42, 0.66, 0.90]),
                (0.165, [0.10, 0.34, 0.58, 0.83]),
                (0.235, [0.22, 0.46, 0.70, 0.94]),
                (0.305, [0.12, 0.34, 0.60, 0.86]),
                (0.375, [0.24, 0.52, 0.80]),
                (0.450, [0.86]),
                (0.530, [0.88]),
                (0.610, [0.10, 0.90])]
        for (fy, xs) in rows:
            for fx in xs:
                self.slots.append((fx * w, fy * h))
        self.slot_until = [0.0] * len(self.slots)
        self.cache = {}
        self.recent = []
        self.font_cache = {}
        self.cjk_path = self._find(["STKAITI.TTF", "simkai.ttf", "msyh.ttc", "simhei.ttf"])
        self.lat_path = self._find(["segoesc.ttf", "Inkfree.ttf", "segoeui.ttf", "arial.ttf"])

    @staticmethod
    def _find(names):
        win = os.environ.get("WINDIR", r"C:\Windows")
        for name in names:
            p = os.path.join(win, "Fonts", name)
            if os.path.exists(p):
                return p
        return None

    def _font(self, path, size):
        key = (path, size)
        f = self.font_cache.get(key)
        if f is None:
            if path:
                f = pygame.font.Font(path, size)
            else:
                f = pygame.font.SysFont("segoeui,arial", size)
            self.font_cache[key] = f
        return f

    def _surface(self, text, size, cjk):
        key = (text, size)
        s = self.cache.get(key)
        if s is not None:
            return s
        f = self._font(self.cjk_path if cjk else self.lat_path, size)
        glyph = _opaque_glyph(f.render(text, True, (255, 246, 222)))
        pad = max(8, size // 2)
        surf = pygame.Surface((glyph.get_width() + pad * 2, glyph.get_height() + pad * 2))
        surf.fill((0, 0, 0))
        glow = ChristmasTree._blur(glyph, factor=4, passes=2, pad=pad)
        glow.fill((128, 88, 42), special_flags=pygame.BLEND_RGB_MULT)
        surf.blit(glow, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        glow2 = ChristmasTree._blur(glyph, factor=9, passes=2, pad=pad)
        glow2.fill((48, 34, 18), special_flags=pygame.BLEND_RGB_MULT)
        surf.blit(glow2, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        surf.blit(glyph, (pad, pad), special_flags=pygame.BLEND_RGB_ADD)
        surf = _to_alpha(surf)
        self.cache[key] = surf
        return surf

    def burst(self, cx, cy, n=16):
        rnd = self.rnd
        s = self.s
        w, h = self.w, self.h
        pool = list(WISHES)
        for i in range(n):
            if not pool:
                pool = list(WISHES)
            active = set(it.get("text") for it in self.items)
            cand = [p for p in pool if p not in self.recent and p not in active]
            if not cand:
                cand = [p for p in pool if p not in self.recent] or pool
            text = cand[rnd.randrange(len(cand))]
            if text in pool:
                pool.remove(text)
            self.recent.append(text)
            if len(self.recent) > 12:
                self.recent.pop(0)
            size = int(rnd.uniform(16, 28) * s)
            cjk = any(ord(ch) > 127 for ch in text)
            surf = self._surface(text, size, cjk)
            free = [i for i, t in enumerate(self.slot_until) if t <= self.time]
            if free:
                si = free[rnd.randrange(len(free))]
                x, y = self.slots[si]
                self.slot_until[si] = self.time + rnd.uniform(1.6, 3.0)
                x += rnd.uniform(-18, 18) * s
                y += rnd.uniform(-14, 14) * s
            else:
                x = rnd.uniform(0.12, 0.88) * w
                y = rnd.uniform(0.08, 0.55) * h
            life = rnd.uniform(2.8, 4.4)
            self.items.append({
                "text": text,
                "surf": surf,
                "x": x, "y": y,
                "vx": rnd.uniform(-12, 12) * s,
                "vy": -rnd.uniform(10, 26) * s,
                "age": -rnd.uniform(0.0, 0.5),
                "life": life,
            })
        for i in range(70):
            ang = rnd.uniform(0, math.tau)
            sp = rnd.uniform(40, 260) * s
            self.sparks.append({
                "x": cx, "y": cy,
                "vx": math.cos(ang) * sp,
                "vy": math.sin(ang) * sp - 30 * s,
                "age": 0.0, "life": rnd.uniform(0.6, 1.5),
                "col": rnd.choice([(255, 236, 180), (255, 214, 130), (255, 250, 230), (180, 220, 255)]),
                "d": max(4, int(rnd.uniform(4, 9) * s)),
            })
        if len(self.items) > 200:
            self.items = self.items[-200:]

    def update(self, dt):
        self.time += dt
        for it in self.items:
            it["age"] += dt
            if it["age"] < 0.0:
                continue
            it["x"] += it["vx"] * dt
            it["y"] += it["vy"] * dt
            it["vx"] *= (1.0 - 0.9 * dt)
            it["vy"] *= (1.0 - 0.9 * dt)
        self.items = [it for it in self.items if it["age"] < it["life"]]
        for sp in self.sparks:
            sp["age"] += dt
            sp["x"] += sp["vx"] * dt
            sp["y"] += sp["vy"] * dt
            sp["vy"] += 150.0 * self.s * dt
            sp["vx"] *= (1.0 - 1.3 * dt)
        self.sparks = [sp for sp in self.sparks if sp["age"] < sp["life"]]

    def draw(self, screen):
        for it in self.items:
            a = it["age"]
            if a < 0.0:
                continue
            k = a / it["life"]
            if k < 0.12:
                al = k / 0.12
            elif k > 0.62:
                al = max(0.0, 1.0 - (k - 0.62) / 0.38)
            else:
                al = 1.0
            surf = it["surf"]
            surf.set_alpha(int(255 * al))
            screen.blit(surf, (int(it["x"] - surf.get_width() / 2),
                               int(it["y"] - surf.get_height() / 2)))
        ops = []
        for sp in self.sparks:
            k = sp["age"] / sp["life"]
            c = sp["col"]
            c = (int(c[0] * (1.0 - k)), int(c[1] * (1.0 - k)), int(c[2] * (1.0 - k)))
            d = max(3, int(sp["d"] * (1.0 - 0.4 * k)))
            ops.append((_dot(c, d), (int(sp["x"] - d / 2), int(sp["y"] - d / 2)), None, _ADD))
        screen.blits(ops, 0)


def main(argv=None):
    ap = argparse.ArgumentParser(description="粒子圣诞树 Particle Christmas Tree")
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=720)
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--seed", type=int, default=20241224)
    ap.add_argument("--density", type=float, default=1.0)
    ap.add_argument("--frames", type=int, default=0, help="渲染多少帧后退出（0 = 一直运行）")
    ap.add_argument("--save", default="", help="退出前把画面保存成 PNG")
    ap.add_argument("--headless", action="store_true", help="无窗口渲染（用于截图）")
    ap.add_argument("--no-rotate", action="store_true")
    ap.add_argument("--no-music", action="store_true", help="关闭背景音乐")
    ap.add_argument("--at", type=float, default=-1.0, help="直接从第 N 秒开始（用于预览开场动画）")
    ap.add_argument("--skip-intro", action="store_true", help="跳过开场，直接进入圣诞树")
    ap.add_argument("--demo", action="store_true", help="自动演示：自动点击进入圣诞树并点击星星")
    ap.add_argument("--shots", default="", help="按时间点(秒)保存截图，逗号分隔，如 1.5,3.6,5")
    ap.add_argument("--shot-dir", default="shots")
    args = ap.parse_args(argv)

    if args.headless:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

    pygame.init()
    pygame.display.set_caption("Particle Christmas Tree")
    screen = pygame.display.set_mode((args.width, args.height))

    global _MASTER
    _MASTER = _build_master()

    music_sound = None
    music_on = False
    if not args.no_music:
        try:
            if pygame.mixer.get_init():
                pygame.mixer.quit()
            pygame.mixer.init(frequency=_MUSIC_RATE, size=-16, channels=1, buffer=1024)
            data = _build_music_bytes()
            music_sound = pygame.mixer.Sound(buffer=data)
            music_sound.set_volume(0.55)
            music_sound.play(loops=-1)
            music_on = True
            print("music: Jingle Bells (loop)")
        except Exception as exc:
            music_sound = None
            print("music disabled:", exc)

    w, h = args.width, args.height
    blessings = BlessingSystem(w, h, seed=args.seed ^ 0x91)
    intro = None
    tree = None
    if args.skip_intro:
        tree = ChristmasTree(w, h, args.seed, args.density)
        tree.auto_rotate = not args.no_rotate
        state = "tree"
    else:
        intro = SleighIntro(w, h, args.seed)
        state = "intro"

    clock = pygame.time.Clock()
    show_fps = False
    fps_font = None
    running = True
    elapsed = 0.0
    flash = 0.0
    trans_t = 0.0
    frame = 0
    dragging = False
    last_mouse = (0, 0)
    hand_cursor = False

    shot_times = []
    if args.shots:
        for tok in args.shots.split(","):
            tok = tok.strip()
            if tok:
                try:
                    shot_times.append(float(tok))
                except ValueError:
                    pass
    shot_times.sort()
    shot_i = 0
    if args.shot_dir and shot_times:
        os.makedirs(args.shot_dir, exist_ok=True)
    quit_at = None
    if args.demo and shot_times:
        quit_at = shot_times[-1] + 0.6

    if args.at > 0 and tree is not None:
        tree.t = args.at

    demo_click = False
    demo_star = 0

    while running:
        dt = clock.tick(args.fps) / 1000.0
        dt = min(dt, 0.05)
        frame += 1
        elapsed += dt

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    running = False
                elif e.key == pygame.K_SPACE:
                    if state == "tree" and tree is not None:
                        tree.paused = not tree.paused
                elif e.key == pygame.K_s:
                    fname = "christmas_tree.png" if state == "tree" else "intro.png"
                    pygame.image.save(screen, fname)
                    print("saved:", fname)
                elif e.key == pygame.K_M:
                    if music_sound is not None:
                        if music_on:
                            pygame.mixer.pause()
                            music_on = False
                        else:
                            pygame.mixer.unpause()
                            music_on = True
                elif e.key == pygame.K_f:
                    show_fps = not show_fps
                elif e.key == pygame.K_r and state == "tree" and tree is not None:
                    args.seed = random.randrange(1, 10 ** 6)
                    tree.seed = args.seed
                    tree.t = 0.0
                    tree.build()
                elif e.key == pygame.K_b and state == "tree" and tree is not None:
                    cx, cy = getattr(tree, "star_sx", w * 0.5), getattr(tree, "star_sy", h * 0.3)
                    blessings.burst(cx, cy, 18)
                    tree.star_boost = 1.0
                elif e.key in (pygame.K_LEFT, pygame.K_RIGHT) and state == "tree" and tree is not None:
                    tree.rot += (-0.18 if e.key == pygame.K_LEFT else 0.18)
            elif e.type == pygame.MOUSEBUTTONDOWN:
                if e.button == 1:
                    if state == "intro" and intro is not None and intro.arrived:
                        state = "trans"
                        trans_t = 0.0
                        intro.explosion = intro.explode_snapshot()
                        print("transition started")
                    elif state == "tree" and tree is not None and tree.star_hit(e.pos):
                        cx, cy = tree.star_sx, tree.star_sy
                        blessings.burst(cx, cy, 18)
                        tree.star_boost = 1.0
                        demo_star += 1
                    else:
                        dragging = True
                        last_mouse = e.pos
                elif e.button == 4 and state == "tree" and tree is not None:
                    tree.zoom = clamp(tree.zoom * 1.06, 0.6, 2.4)
                elif e.button == 5 and state == "tree" and tree is not None:
                    tree.zoom = clamp(tree.zoom / 1.06, 0.6, 2.4)
            elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                dragging = False
            elif e.type == pygame.MOUSEMOTION and dragging and state == "tree" and tree is not None:
                tree.rot += (e.pos[0] - last_mouse[0]) * 0.006
                last_mouse = e.pos

        # ---------------- 自动演示 ----------------
        if args.demo:
            if state == "intro" and intro is not None and intro.arrived and intro.t >= intro.travel + 1.15:
                state = "trans"
                trans_t = 0.0
                intro.explosion = intro.explode_snapshot()
            elif state == "tree" and tree is not None:
                if tree.t >= 4.35 and demo_star == 0 and tree.star_rad > 0:
                    blessings.burst(tree.star_sx, tree.star_sy, 18)
                    tree.star_boost = 1.0
                    demo_star = 1
                elif tree.t >= 5.15 and demo_star == 1:
                    blessings.burst(tree.star_sx, tree.star_sy, 14)
                    tree.star_boost = 1.0
                    demo_star = 2

        # ---------------- 状态推进 ----------------
        if state == "intro":
            intro.update(dt)
        elif state == "trans":
            trans_t += dt
            intro.t += dt
            intro.update(dt)
            for ex in intro.explosion:
                ex["age"] += dt
                ex["x"] += ex["vx"] * dt
                ex["y"] += ex["vy"] * dt
                ex["vy"] += 40.0 * intro.s * dt
                ex["vx"] *= (1.0 - 0.8 * dt)
            flash = min(1.0, max(0.0, trans_t - 0.16) / 0.16)
            if trans_t >= 0.34 and tree is None:
                tree = ChristmasTree(w, h, args.seed, args.density)
                tree.auto_rotate = not args.no_rotate
                tree.t = 0.55
                state = "tree"
                flash = 1.0
        elif state == "tree":
            tree.update(dt)
            blessings.update(dt)
            if intro is not None:
                for ex in intro.explosion:
                    ex["age"] += dt
                    ex["x"] += ex["vx"] * dt
                    ex["y"] += ex["vy"] * dt
                    ex["vy"] += 40.0 * intro.s * dt
                    ex["vx"] *= (1.0 - 0.8 * dt)
                intro.explosion = [ex for ex in intro.explosion if ex["age"] < ex["life"]]
            if flash > 0.0:
                flash = max(0.0, flash - dt / 0.55)

        # ---------------- 绘制 ----------------
        if state == "intro":
            intro.draw(screen)
        elif state == "trans":
            intro.draw(screen, show_sleigh=False)
        else:
            tree.draw(screen)
            if intro is not None and intro.explosion:
                intro.draw_explosion(screen)
            blessings.draw(screen)
            if tree.t > 3.9:
                al = min(1.0, (tree.t - 3.9) / 0.6) * max(0.0, min(1.0, (8.6 - tree.t) / 1.6))
                if al > 0.0:
                    hs = blessings._surface("点击树顶的星星许愿", max(12, int(20 * h / DESIGN_H)), True)
                    kk = 0.72 + 0.28 * math.sin(elapsed * 2.2)
                    hs.set_alpha(int(255 * al * kk))
                    screen.blit(hs, ((w - hs.get_width()) // 2, int(h * 0.90)))

        if flash > 0.0:
            fl = pygame.Surface((w, h))
            fl.fill((255, 236, 200))
            fl.set_alpha(int(150 * flash))
            screen.blit(fl, (0, 0))

        if show_fps:
            if fps_font is None:
                try:
                    fps_font = pygame.font.SysFont("consolas,monospace", 16)
                except Exception:
                    fps_font = pygame.font.Font(None, 18)
            screen.blit(fps_font.render(f"{clock.get_fps():5.1f} FPS", True, (120, 200, 160)), (12, 10))

        # 鼠标指针
        want_hand = False
        if state == "tree" and tree is not None:
            want_hand = tree.star_hit(pygame.mouse.get_pos())
        elif state == "intro" and intro is not None:
            want_hand = intro.arrived
        if want_hand != hand_cursor:
            hand_cursor = want_hand
            try:
                pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND if want_hand else pygame.SYSTEM_CURSOR_ARROW)
            except Exception:
                pass

        pygame.display.flip()

        # 截图
        while shot_i < len(shot_times) and elapsed >= shot_times[shot_i]:
            name = os.path.join(args.shot_dir, "shot_%05.2f.png" % shot_times[shot_i])
            pygame.image.save(screen, name)
            print("shot:", name)
            shot_i += 1

        if quit_at is not None and elapsed >= quit_at:
            running = False
        if args.frames and frame >= args.frames:
            running = False

    if music_sound is not None:
        try:
            pygame.mixer.stop()
            pygame.mixer.quit()
        except Exception:
            pass
    if args.save:
        pygame.image.save(screen, args.save)
        print("saved:", args.save)
    pygame.quit()
    return 0


if __name__ == "__main__":
    sys.exit(main())
