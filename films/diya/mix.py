"""Synthesized score + foley for एक दीया (no sample downloads). → out/mix.wav"""
import os, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
SR = 48000; DUR = 10.6; N = int(SR * DUR); HERE = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(7); L = np.zeros(N); R = np.zeros(N)
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def add(sig, t0, g=1.0, pan=0.0):
    i = int(t0 * SR); n = min(len(sig), N - i)
    L[i:i + n] += sig[:n] * g * np.sqrt((1 - pan) / 2); R[i:i + n] += sig[:n] * g * np.sqrt((1 + pan) / 2)
def env(n, a, d):
    t = np.arange(n) / SR; return np.minimum(1, t / a) * np.exp(-t / d)
def bell(m, d=2.5):          # glass / hand-chime: inharmonic partials
    n = int(SR * d * 2); t = np.arange(n) / SR; f = hz(m)
    s = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / (d / r ** .5)) for r, a in ((1, 1), (2.76, .35), (5.4, .15), (8.93, .06)))
    return s * np.minimum(1, t / .004)
def pluck(m, d=1.8):         # Karplus-Strong harp
    f = hz(m); p = int(SR / f); n = int(SR * d); buf = rng.uniform(-1, 1, p); out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % p]; buf[i % p] = .5 * (buf[i % p] + buf[(i + 1) % p]) * .996
    return out * np.exp(-np.arange(n) / SR / d * 2)
def pad(ms, t0, t1, g):
    n = int((t1 - t0) * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for m in ms:
        for dt in (-.12, .12): s += np.sin(2 * np.pi * hz(m + dt / 1) * t + rng.random() * 6) + .25 * np.sin(4 * np.pi * hz(m) * t)
    e = np.minimum(1, t / 1.8) * np.minimum(1, (t1 - t0 - t) / 1.2)
    add(s * e / len(ms), t0, g, 0)
# room tone (brown noise, low)
bn = np.cumsum(rng.normal(0, 1, N)); bn = sosfilt(butter(2, [30, 300], 'band', fs=SR, output='sos'), bn); bn /= np.abs(bn).max()
L += bn * .02; R += np.roll(bn, 900) * .02
# 0.3 guiding light: one glass note; question motif before ignition
add(bell(81, 2.8), .30, .22, .05)
add(bell(76, 1.6), 1.55, .12, .1); add(bell(81, 1.6), 1.85, .14, .1)
# 2.2 ignition: a soft whoomp (filtered noise + low thump)
n = int(.9 * SR); t = np.arange(n) / SR
w = sosfilt(butter(2, [80, 1400], 'band', fs=SR, output='sos'), rng.normal(0, 1, n)) * np.minimum(1, t / .05) * np.exp(-t / .25)
th = np.sin(2 * np.pi * 70 * t * (1 - .3 * t)) * np.exp(-t / .2) * np.minimum(1, t / .01)
add(w / np.abs(w).max() * .5 + th * .6, 2.15, .55)
# warm pad from ignition (D, A, E, F#: D add9) to the end
pad([50, 57, 64, 66], 2.3, 10.6, .10)
# flame crackle
for tc in np.sort(rng.uniform(2.4, 10.2, 46)):
    m = int(.012 * SR); c = rng.normal(0, 1, m) * np.exp(-np.arange(m) / SR / .002)
    add(sosfilt(butter(2, 1800, 'high', fs=SR, output='sos'), c), tc, .05 + .06 * rng.random(), rng.uniform(.1, .5))
# 4.0 light spreads: rising harp arpeggio
for i, m in enumerate([62, 66, 69, 73, 74, 78]): add(pluck(m, 2.2), 4.0 + .28 * i, .22, -.3 + .12 * i)
# 6.0 → 7.6 motes gather: shimmering rising arpeggio + swell; landing chord + chimes
for i, m in enumerate([69, 71, 73, 74, 76, 78, 80, 81]): add(bell(m + 12, .9), 6.1 + .19 * i, .05, -.5 + .14 * i)
sw = rng.normal(0, 1, int(1.6 * SR)); sw = sosfilt(butter(2, [3000, 9000], 'band', fs=SR, output='sos'), sw) * np.linspace(0, 1, len(sw)) ** 2
add(sw / np.abs(sw).max(), 6.0, .05)
for m in (50, 57, 62, 66, 69, 74): add(pluck(m, 3.2), 7.6, .2)
add(bell(86, 3.0), 7.6, .16, -.4); add(bell(81, 3.0), 8.15, .14, -.4)
# fade with the picture
fade = np.ones(N); i0, i1 = int(9.25 * SR), int(10.4 * SR); fade[i0:i1] = np.linspace(1, 0, i1 - i0) ** 1.5; fade[i1:] = 0
mix = np.stack([L, R], 1) * fade[:, None]; mix /= np.abs(mix).max() / .7
os.makedirs(os.path.join(HERE, 'out'), exist_ok=True); sf.write(os.path.join(HERE, 'out', 'mix.wav'), mix[:int(10.0 * SR)].astype(np.float32), SR, subtype='PCM_24')
print('mix ok')
