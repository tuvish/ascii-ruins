"""Original soundtrack for the rain-gate cut, synthesized from scratch (no samples):
rain, wind gusts, crickets, wet footsteps synced to the hero, torch crackle by distance, and a soft pad.

  python tools/soundtrack.py out/motion.json out/soundtrack.wav
motion.json comes from tools/motionlog.mjs (one __dbg() row per 1/30 s).
"""
import json, sys
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile

SR = 48000
rows = json.load(open(sys.argv[1])); out = sys.argv[2]
N = int(len(rows) / 30 * SR); t = np.arange(N) / SR
rng = np.random.default_rng(7)
TORCH = np.array([2.9, -9.2])

def ctrl(key_fn):                                  # per-frame value -> per-sample, smoothly interpolated
    v = np.array([key_fn(r) for r in rows], float)
    return np.interp(t, np.arange(len(v)) / 30, v)
speed = ctrl(lambda r: r["speed"]); wind = ctrl(lambda r: r["wind"])
dist = ctrl(lambda r: float(np.hypot(r["pos"][0] - TORCH[0], r["pos"][2] - TORCH[1])))

def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], "bandpass", fs=SR, output="sos"), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, "lowpass", fs=SR, output="sos"), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, "highpass", fs=SR, output="sos"), x)
def noise(n=N): return rng.standard_normal(n)
def pan(x, p):                                     # p in [-1, 1]
    a = (p + 1) * np.pi / 4; return np.stack([x * np.cos(a), x * np.sin(a)], 1)
def place(buf, x, at, p=0.):
    i = int(at * SR); x = x[: max(0, len(buf) - i)]
    buf[i:i + len(x)] += pan(x, p)

mix = np.zeros((N, 2))

# rain: steady hiss (two decorrelated channels) + random drop ticks, louder in gusts
for ch in range(2):
    hiss = bp(noise(), 900, 9000) * (.55 + .5 * wind)
    mix[:, ch] += hiss * .03
    ticks = np.zeros(N); idx = rng.integers(0, N, int(len(rows) / 30 * 900)); ticks[idx] = rng.uniform(.3, 1, len(idx))
    mix[:, ch] += bp(ticks, 2500, 7000) * .09

# wind: low band, swells with the same gust curve the scene uses
w = bp(noise(), 120, 600) * wind ** 1.6
mix += pan(w * .11, -.2)

# crickets: chirp trains (pulsed sine), a few at different pitch / pan / tempo
def cricket(f0, period, pulses, p, lvl, phase):
    n = int(.016 * SR); env = np.sin(np.linspace(0, np.pi, n)) ** 2
    pulse = np.sin(2 * np.pi * f0 * np.arange(n) / SR) * env
    chirp = np.concatenate([np.concatenate([pulse, np.zeros(int(.012 * SR))]) for _ in range(pulses)])
    at = phase
    while at < N / SR:
        place(mix, chirp * lvl * rng.uniform(.7, 1), at, p); at += period * rng.uniform(.9, 1.1)
for f0, per, pu, p, lvl, ph in [(4300, .62, 3, -.7, .05, .1), (4750, .78, 4, .6, .04, .4), (3900, 1.1, 3, .1, .028, .7), (5200, .55, 2, -.3, .022, .2)]:
    cricket(f0, per, pu, p, lvl, ph)

# footsteps on wet grass: one per stride, cadence from the hero's speed
stride, acc, side = .85, 0., 1
step = np.zeros((N, 2))
for i in range(0, N, SR // 100):                  # 10 ms resolution
    s = speed[i]; acc += s * .01
    if acc >= stride and s > .25:
        acc -= stride; side = -side
        n = int(.22 * SR); k = np.arange(n) / SR
        thud = lp(noise(n), 420) * np.exp(-k * 38) * 1.4
        squelch = bp(noise(n), 900, 3200) * np.exp(-k * 22) * .5 * (1 + .3 * np.sin(k * 90))
        drip = bp(noise(n), 3000, 8000) * np.exp(-((k - .05) ** 2) / .0004) * .25
        place(step, (thud + squelch + drip) * min(1, s / 1.4) * .22 * rng.uniform(.8, 1.1), i / SR, side * .12)
mix += step

# torch: crackle pops + low roar, gain by distance to the fire (camera follows the hero)
near = 1 / (1 + (dist / 3.2) ** 2)
roar = lp(noise(), 380) * (.8 + .2 * np.sin(2 * np.pi * 3.1 * t))
mix += pan(roar * near * .08, .25)
pops = np.zeros(N)
for at in np.cumsum(rng.exponential(.06, 4000)):
    if at >= N / SR: break
    j = int(at * SR); pops[j] = rng.uniform(.2, 1) ** 2 * (2.5 if rng.random() < .07 else 1)
crack = hp(pops, 1500) + bp(pops, 400, 1500) * .6
mix += pan(fftconvolve(crack, np.exp(-np.arange(int(.01 * SR)) / 60))[:N] * near * .55, .25)

# pad: slow, quiet minor chord swells (D minor add9), soft and filtered
def voice(f, a): return a * (np.sin(2 * np.pi * f * t) + .35 * np.sin(2 * np.pi * 2 * f * t + 1) + .15 * np.sin(2 * np.pi * 3.01 * f * t))
chords = [[73.42, 146.8, 174.6, 220.0, 329.6], [58.27, 116.5, 174.6, 233.1, 293.7], [65.41, 130.8, 164.8, 196.0, 293.7], [73.42, 146.8, 174.6, 220.0, 329.6]]
pad = np.zeros(N); seg = N / SR / len(chords)
for ci, ch in enumerate(chords):
    env = np.clip(1 - np.abs((t - (ci + .5) * seg) / (seg * .75)), 0, 1) ** 1.5
    for f in ch: pad += voice(f * (1 + .002 * rng.standard_normal()), env * .5)
pad = lp(pad, 900) * (.35 + .65 * np.clip(t / 4, 0, 1))
mix += np.stack([pad, np.roll(pad, int(.011 * SR))], 1) * .022

# room: short dark reverb on everything, then fade in/out and normalise
ir_n = int(1.6 * SR); ir = noise(ir_n) * np.exp(-np.arange(ir_n) / (SR * .38)); ir = lp(ir, 3500)
ir /= np.abs(ir).sum() / 6
wet = np.stack([fftconvolve(mix[:, c], ir)[:N] for c in range(2)], 1)
mix = mix + wet * .35
fade = np.clip(t / .6, 0, 1) * np.clip((t[-1] - t) / 1.2, 0, 1)
mix *= fade[:, None]
mix /= np.abs(mix).max() / .89
wavfile.write(out, SR, (mix * 32767).astype(np.int16))
print(out, f"{N / SR:.1f}s")
