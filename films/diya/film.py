"""एक दीया — a 10 s Firefly Pointillism film. One pool of particles: guiding light, flame, clay diya, room, motes→title.
python film.py still 1 3 8   |   python film.py render out/video.mp4"""
import math, os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter
from engine import (W, H, c01, sstep, e_io, e_out, key, grid_sample, splat, up2, background, tiles, tile_full,
                    LV_SIG, LV_RES, LV_GAIN, EXPO, HALO)

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 60; DUR = 10.0
FONT = os.path.join(HERE, 'fonts', 'kalam-devanagari-700-normal.woff')
FX, FY = 1150.0, 660.0           # wick / flame base
T_IGN = 2.2                      # ignition
T_TITLE = 7.6; T_LINE = 8.15     # title / line land

C_FLAME = np.array([1.0, .74, .34]); C_CORE = np.array([1.0, .86, .58]); C_CLAY = np.array([.80, .46, .22])
C_ROOM = np.array([.66, .56, .40]); C_WIN = np.array([.40, .54, .50]); C_TITLE = np.array([1.0, .90, .58])


def text_mask(s, size, x0, yc):
    img = Image.new('L', (W, H), 0); d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, size, layout_engine=ImageFont.Layout.RAQM)
    bb = d.textbbox((0, 0), s, font=f)
    d.text((x0 - bb[0], yc - (bb[1] + bb[3]) / 2), s, font=f, fill=255)
    return np.array(img) > 110


def flicker(t):
    return 1 + .07 * math.sin(7.3 * t) + .05 * math.sin(12.9 * t + 1.1) + .03 * math.sin(23.7 * t + 2.3)


class Model:
    def __init__(self):
        rng = np.random.default_rng(20261128)
        # flame: teardrop, s=0 base → 1 tip
        n = 1000; s = rng.random(n) ** .8; out = rng.random(n) < .62
        side = np.where(rng.random(n) < .5, -1., 1.)
        hw = 30 * np.sin(np.pi * np.clip(s * .82 + .18, 0, 1)) ** .9 * (1 - s) ** .35
        u = np.where(out, side * (1 + rng.normal(0, .05, n)), rng.uniform(-1, 1, n))
        self.fl = dict(s=s, u=u, out=out, hw=hw, ph=rng.random(n) * 6.28, w=rng.uniform(1, 4, n))
        # diya: side view, shallow bowl with a spout on the right (rim, front lip, belly, spout)
        pts = []
        def seg(f, m, w):
            a = rng.random(m); P = np.array([f(x) for x in a]); pts.append((P + rng.normal(0, 1.4, P.shape), np.full(m, w)))
        cx, cy = 960.0, 690.0
        seg(lambda a: (cx - 190 + 330 * a, cy - 10 * math.sin(math.pi * a)), 360, 1.0)              # back rim
        seg(lambda a: (cx - 190 + 330 * a, cy + 16 * math.sin(math.pi * a)), 420, 1.2)              # front lip
        seg(lambda a: (cx - 190 + 330 * a, cy + 16 * math.sin(math.pi * a) + 96 * math.sin(math.pi * a) ** .7), 520, .8)  # belly
        seg(lambda a: (cx + 140 + 52 * a, cy - 4 * a - 26 * a * a + 6 * math.sin(math.pi * a)), 140, 1.1)   # spout top
        seg(lambda a: (cx + 140 + 52 * a, cy + 30 - 52 * a ** .8), 160, 1.0)                        # spout under
        seg(lambda a: (cx - 70 + 140 * a, cy + 118 + 3 * math.sin(math.pi * a)), 160, .7)           # foot
        P = np.concatenate([p for p, _ in pts]); wgt = np.concatenate([w for _, w in pts])
        fill = np.stack([rng.uniform(cx - 170, cx + 130, 500), np.zeros(500)], 1)
        fx_ = (fill[:, 0] - (cx - 190)) / 330; fill[:, 1] = cy + 16 * np.sin(np.pi * fx_) + rng.random(500) * 88 * np.sin(np.pi * fx_) ** .7
        self.bowl = dict(p=np.concatenate([P, fill]), lum=np.concatenate([.5 * wgt, np.full(500, .13)]))
        self.bowl['d'] = np.linalg.norm(self.bowl['p'] - [FX, FY], axis=1)
        # room: floor line + floor depth, window frame on the right wall
        nf = 1500; fxs = rng.uniform(-80, 2000, nf); dy = 250 * rng.random(nf) ** 2.6
        line = rng.random(nf) < .45; fys = np.where(line, 812 + rng.normal(0, 1.5, nf), 818 + dy)
        flum = np.where(line, .38, .10 * np.exp(-dy / 120))
        wx0, wx1, wy0, wy1 = 1440, 1720, 170, 520
        def rect_pts(m):
            per = 2 * (wx1 - wx0) + 2 * (wy1 - wy0) + (wx1 - wx0) + (wy1 - wy0); a = rng.random(m) * per; q = np.zeros((m, 2))
            L1, L2, L3, L4, L5 = wx1 - wx0, wy1 - wy0, wx1 - wx0, wy1 - wy0, wx1 - wx0
            for i, aa in enumerate(a):
                if aa < L1: q[i] = (wx0 + aa, wy0)
                elif aa < L1 + L2: q[i] = (wx1, wy0 + aa - L1)
                elif aa < L1 + L2 + L3: q[i] = (wx1 - (aa - L1 - L2), wy1)
                elif aa < L1 + L2 + L3 + L4: q[i] = (wx0, wy1 - (aa - L1 - L2 - L3))
                elif aa < L1 + L2 + L3 + L4 + L5: q[i] = (wx0 + aa - L1 - L2 - L3 - L4, (wy0 + wy1) / 2)
                else: q[i] = ((wx0 + wx1) / 2, wy0 + aa - L1 - L2 - L3 - L4 - L5)
            return q + rng.normal(0, 1.3, (m, 2))
        nw = 900; wp = rect_pts(nw)
        self.room = dict(p=np.concatenate([np.stack([fxs, fys], 1), wp]),
                         lum=np.concatenate([flum, np.full(nw, .22)]),
                         col=np.concatenate([np.tile(C_ROOM, (nf, 1)), np.tile(C_WIN, (nw, 1))]))
        self.room['d'] = np.linalg.norm(self.room['p'] - [FX, FY], axis=1)
        # motes → title (identity swap)
        self.ttl = grid_sample(text_mask('एक दीया', 150, 200, 300), 3400, rng)
        self.lin = grid_sample(text_mask('अँधेरे कमरे में जलता है', 56, 206, 440), 1400, rng)
        T = np.concatenate([self.ttl, self.lin]); nt = len(T)
        self.mote = dict(T=T, home=np.stack([rng.uniform(150, 1350, nt), 140 + 640 * rng.random(nt) ** 1.4], 1),
                         ph=rng.random((nt, 2)) * 6.28, fr=rng.uniform(.3, 1.1, (nt, 2)), lvl=rng.uniform(1.6, 3.4, nt),
                         lum=np.where(rng.random(nt) < .14, .05 + .12 * rng.random(nt) ** 2, .002), dl=rng.random(nt) * .55, line=np.arange(nt) >= len(self.ttl),
                         sp=rng.random(nt) < .04)
        self.glw = dict(o=rng.normal(0, 1, (160, 2)) * [40, 60], lvl=rng.uniform(3.3, 3.95, 160), lum=rng.uniform(.04, .09, 160))
        self.rng_swirl = rng.uniform(1.2, 2.6, 6000)

    def gather(self, tgt, C, t, t0, dur, dl, spin, scale=1.9, l0=3.9, l1=.2):
        """bokeh around C → sharp target; returns pos, lvl, progress"""
        u = e_io(c01((t - t0 - dl) / dur))[:, None]
        a = (1 - u[:, 0]) * spin; r = (tgt - C) * (1 + (scale - 1) * (1 - u))
        ca, sa = np.cos(a), np.sin(a)
        pos = C + np.stack([ca * r[:, 0] - sa * r[:, 1], sa * r[:, 0] + ca * r[:, 1]], 1)
        return pos, l0 * (1 - u[:, 0]) + l1 * u[:, 0], u[:, 0]

    def evaluate(self, t):
        P, LV, LM, CO = [], [], [], []
        fk = flicker(t); glow = sstep(T_IGN, T_IGN + 1.4, t)
        # guiding light: breathes, then descends to the wick and becomes the flame's heart
        d = sstep(1.5, T_IGN, t)
        gx = 1000 + 14 * math.sin(.7 * t) + (FX - 1000) * d; gy = 470 + 10 * math.sin(.9 * t + 1) + (FY - 22 - 470) * e_io(d)
        P.append([[gx, gy]]); LV.append([.05]); LM.append([(2.2 + .5 * math.sin(2.6 * t)) * sstep(0, .6, t) * (1 - .45 * glow)]); CO.append([C_CORE])
        # flame
        f = self.fl; hgt = 128 * (1 + .06 * math.sin(9.1 * t) + .04 * math.sin(15.3 * t + .4))
        sway = (8 * math.sin(3.1 * t) + 4 * math.sin(7.7 * t + 1)) * f['s'] ** 1.6
        tgt = np.stack([FX + f['u'] * f['hw'] + sway, FY - f['s'] * hgt], 1)
        pos, lvl, u = self.gather(tgt, np.array([FX, FY - 40]), t, T_IGN, .9, f['s'] * .35, 5.0, 2.4, 3.6, .15)
        core = np.exp(-((f['s'] - .25) / .25) ** 2) * (1 - np.abs(f['u']) * .6)
        lum = np.where(f['out'], .60, .30 + .5 * core) * (.85 + .3 * np.sin(f['w'] * 6 * t + f['ph'])) * fk
        lum = lum * (.15 + .85 * u) * sstep(T_IGN - .1, T_IGN + .2, t)
        col = C_FLAME[None] * (1 - core[:, None] * .7) + C_CORE[None] * core[:, None] * .7
        P.append(pos); LV.append(lvl); LM.append(lum); CO.append(col)
        # warm glow: a few large soft discs around the flame
        g = self.glw; gp = np.array([FX, FY - 50]) + g['o'] * (1 + .05 * math.sin(4 * t))
        P.append(gp); LV.append(g['lvl']); LM.append(g['lum'] * glow * fk); CO.append(np.tile(C_FLAME, (len(gp), 1)))
        # diya, lit by the flame
        b = self.bowl; dl = c01(b['d'] / 420) * .9
        pos, lvl, u = self.gather(b['p'], np.array([FX, FY]), t, T_IGN + .3, 1.6, dl, .5, 1.35, 3.4, .25)
        lit = .25 + .75 * np.exp(-b['d'] / 260)
        P.append(pos); LV.append(lvl); LM.append(b['lum'] * lit * u * glow * fk); CO.append(np.tile(C_CLAY, (len(pos), 1)))
        # room: light spreads outward (delay by distance)
        r = self.room; dl = r['d'] / 1100 * 1.8
        pos, lvl, u = self.gather(r['p'], np.array([FX, FY]), t, 3.9, 1.6, dl, .08, 1.12, 3.2, .45)
        lit = np.exp(-r['d'] / 650)
        P.append(pos); LV.append(lvl); LM.append(r['lum'] * lit * u * fk); CO.append(r['col'])
        # motes drift in the glow, then gather into the title (two waves)
        m = self.mote
        dr = np.stack([22 * np.sin(m['fr'][:, 0] * t + m['ph'][:, 0]), 16 * np.sin(m['fr'][:, 1] * t + m['ph'][:, 1]) - 4 * t], 1)
        free = m['home'] + dr
        t0 = np.where(m['line'], T_LINE - 1.3, T_TITLE - 1.6); dur = np.where(m['line'], 1.3, 1.6) - .45
        uu = e_io(c01((t - t0 - m['dl'] * .8) / dur))
        a = (1 - uu) * 1.4; rel = free - m['T']
        ca, sa = np.cos(a), np.sin(a)
        pos = m['T'] + np.stack([ca * rel[:, 0] - sa * rel[:, 1], sa * rel[:, 0] + ca * rel[:, 1]], 1) * (1 - uu)[:, None]
        land = np.where(m['line'], T_LINE, T_TITLE)
        flash = 1 + 1.6 * np.exp(-((t - land) / .09) ** 2)
        shimmer = .9 + .1 * np.sin(5 * t + m['ph'][:, 0])
        tl = np.where(m['line'], .40, .50) * np.where(m['sp'], 2.2, 1.0)
        lum = (m['lum'] * sstep(3.6, 5.2, t) * (1 - uu) + tl * uu ** 2.2 * shimmer) * flash
        lvl = m['lvl'] * (1 - uu) + .12 * uu
        P.append(pos); LV.append(lvl); LM.append(lum); CO.append(np.tile(C_TITLE, (len(pos), 1)))
        fade = 1 - sstep(9.25, 10.0, t)
        return dict(pos=np.concatenate(P), lvl=np.concatenate(LV), lum=np.concatenate(LM) * fade, col=np.concatenate(CO))


def cam(t):
    z = key(t, [(0, 1.0), (2.0, 1.0), (7.2, 1.07), (DUR, 1.075)])
    return z


def to_screen(pos, t):
    z = cam(t); C = np.array([FX - 120, FY - 60])
    return C + (pos - C) * z


MODEL = None
def get_model():
    global MODEL
    if MODEL is None: MODEL = Model()
    return MODEL


def render(t, fi=0):
    M = get_model(); sh = .25 / FPS
    a = M.evaluate(t - sh); b = M.evaluate(t + sh)
    p0 = to_screen(a['pos'], t - sh); p1 = to_screen(b['pos'], t + sh)
    lvl = np.clip((a['lvl'] + b['lvl']) * .5, 0, 3.999); lum = np.maximum(0, (a['lum'] + b['lum']) * .5); col = (a['col'] + b['col']) * .5
    keep = lum > 1e-4
    p0, p1, lvl, lum, col = p0[keep], p1[keep], lvl[keep], lum[keep], col[keep]
    L0 = np.floor(lvl).astype(int); fr = lvl - L0
    bufs = []
    for k in range(5):
        res = LV_RES[k]; h, w = H // res, W // res
        wk = np.where(L0 == k, 1 - fr, 0) + np.where(L0 + 1 == k, fr, 0)
        wk = wk + HALO * (np.where(np.minimum(L0 + 2, 4) == k, 1 - fr, 0) + np.where(np.minimum(L0 + 3, 4) == k, fr, 0))
        m = wk > 1e-5
        if not m.any(): bufs.append(None); continue
        q0, q1, ww, cc = p0[m] / res, p1[m] / res, (wk * lum)[m] * LV_GAIN[k] / (res * res), col[m]
        ln = np.linalg.norm(q1 - q0, axis=1); ns = np.clip(np.ceil(ln / 1.1), 1, 40).astype(int)
        rep = np.repeat(np.arange(len(ns)), ns); start = np.repeat(np.cumsum(ns) - ns, ns); j = np.arange(rep.size) - start
        f = (j + .5) / ns[rep]; q = q0[rep] + (q1[rep] - q0[rep]) * f[:, None]
        bufs.append(splat(h, w, q[:, 0], q[:, 1], ww[rep] / ns[rep], cc[rep]))
    acc = None
    for k in (4, 3, 2):
        res = LV_RES[k]; s = LV_SIG[k] / res
        cur = gaussian_filter(bufs[k], (s, s, 0), truncate=2.6) if bufs[k] is not None else np.zeros((H // res, W // res, 3), np.float32)
        acc = cur if acc is None else cur + up2(acc)
    acc = up2(acc)
    if bufs[1] is not None: acc += gaussian_filter(bufs[1], (LV_SIG[1], LV_SIG[1], 0), truncate=2.6)
    if bufs[0] is not None: acc += gaussian_filter(bufs[0], (LV_SIG[0], LV_SIG[0], 0), truncate=2.8)
    img = 1 - np.exp(-(background() + acc * EXPO))
    img = np.power(np.clip(img, 0, 1), 1 / 2.2).astype(np.float32)
    G_, U = tiles(); rg = np.random.default_rng(fi * 31 + 5); k = fi % 4; ox, oy = int(rg.integers(0, 512)), int(rg.integers(0, 512))
    grain = tile_full(G_, k, ox, oy); dith = tile_full(U, (k + 1) % 4, oy, ox); l_ = img.mean(2, keepdims=True)
    img = img + grain[..., None] * .0045 * (.35 + .65 * (1 - l_)) + (dith[..., None] - .5) / 255.0 * 1.3
    return (np.clip(img, 0, 1) * 255 + .5).astype(np.uint8)


def _work(fi): return fi, render(fi / FPS, fi).tobytes()


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'still':
        os.makedirs(os.path.join(HERE, 'out', 'stills'), exist_ok=True)
        for ts in sys.argv[2:]:
            t = float(ts); Image.fromarray(render(t, int(t * FPS))).save(os.path.join(HERE, 'out', 'stills', 's_%05.2f.jpg' % t), quality=90)
    else:
        out = sys.argv[2]; nfr = int(DUR * FPS)
        ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS),
                               '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
        import multiprocessing as mp
        with mp.get_context('fork').Pool(int(os.environ.get('WORKERS', '4')), initializer=get_model) as pool:
            for fi, buf in pool.imap(_work, range(nfr), chunksize=4):
                ff.stdin.write(buf)
                if fi % 120 == 0: print('frame', fi, '/', nfr, flush=True)
        ff.stdin.close(); ff.wait(); print('wrote', out)
