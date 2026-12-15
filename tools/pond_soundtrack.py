"""Original ambient soundtrack for koi-pond.html (synthesized, no samples): water lapping,
a small trickle, koi plops, a few soft chime notes, crickets toward dusk and a warm pad.
The 20 s loop matches the light cycle: day -> golden -> dusk (12-17 s) -> day.

  python tools/pond_soundtrack.py out/pond.wav
"""
import sys
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile

SR, DUR = 48000, 20.0
N = int(SR * DUR); t = np.arange(N) / SR
rng = np.random.default_rng(11)
def bp(x, lo, hi): return sosfilt(butter(2, [lo, hi], "bandpass", fs=SR, output="sos"), x)
def lp(x, f): return sosfilt(butter(2, f, "lowpass", fs=SR, output="sos"), x)
def pan(x, p): a = (p + 1) * np.pi / 4; return np.stack([x * np.cos(a), x * np.sin(a)], 1)
def place(buf, x, at, p=0.):
    i = int(at * SR); x = x[: max(0, N - i)]; buf[i:i + len(x)] += pan(x, p)
ph = t / DUR
dusk = np.clip((ph - .42) / .26, 0, 1); dusk = dusk * dusk * (3 - 2 * dusk) * (1 - np.clip((ph - .84) / .16, 0, 1))
mix = np.zeros((N, 2))

# water lapping: slow swells of low-mid noise, decorrelated per side
for c, p in ((0, -.5), (1, .5)):
    swell = .55 + .45 * np.sin(2 * np.pi * (.21 + .03 * c) * t + c) * np.sin(2 * np.pi * .07 * t + 1)
    mix[:, c] += bp(rng.standard_normal(N), 180, 900) * swell * .05
# trickle: bubbly band-passed noise with fast amplitude flutter
flutter = np.abs(lp(rng.standard_normal(N), 18)) * 6
mix += pan(bp(rng.standard_normal(N), 1800, 5200) * np.clip(flutter, 0, 1.5) * .02, .35)
# koi plops: a short pitched drop (falling sine) plus splash noise
for at, p in ((2.3, -.3), (7.9, .4), (13.6, -.1), (18.2, .5)):
    n = int(.35 * SR); k = np.arange(n) / SR
    f = 900 * np.exp(-k * 18) + 260
    drop = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-k * 14)
    splash = bp(rng.standard_normal(n), 1200, 6000) * np.exp(-k * 30) * .5
    place(mix, (drop * .5 + splash) * .14, at, p)
# crickets come in with the dusk
chirp_n = int(.016 * SR); env = np.sin(np.linspace(0, np.pi, chirp_n)) ** 2
for f0, per, p in ((4400, .7, -.6), (4900, .9, .6)):
    pulse = np.sin(2 * np.pi * f0 * np.arange(chirp_n) / SR) * env
    ch = np.concatenate([np.concatenate([pulse, np.zeros(int(.012 * SR))]) for _ in range(3)])
    at = .3
    while at < DUR:
        place(mix, ch * .045 * dusk[min(N - 1, int(at * SR))], at, p); at += per * rng.uniform(.9, 1.1)
# chimes: a few soft bell notes (pentatonic, inharmonic partials, long decay)
notes = [(1.0, 659.3), (3.4, 783.99), (6.0, 587.3), (9.2, 880.0), (11.5, 659.3), (14.8, 523.25), (17.0, 783.99)]
for at, f in notes:
    n = int(3.5 * SR); k = np.arange(n) / SR
    bell = sum(a * np.sin(2 * np.pi * f * m * k) * np.exp(-k * d) for a, m, d in ((1, 1, 1.4), (.45, 2.76, 2.6), (.25, 5.4, 4.)))
    place(mix, bell * np.minimum(1, k / .004) * .035, at, rng.uniform(-.5, .5))
# warm pad: major 7th chords, slow swells, darker at dusk
chords = [[130.8, 196.0, 246.9, 329.6], [110.0, 164.8, 220.0, 277.2], [146.8, 220.0, 261.6, 349.2], [130.8, 196.0, 246.9, 329.6]]
pad = np.zeros(N); seg = DUR / len(chords)
for ci, chd in enumerate(chords):
    e = np.clip(1 - np.abs((t - (ci + .5) * seg) / (seg * .8)), 0, 1) ** 1.3
    for f in chd: pad += e * (np.sin(2 * np.pi * f * t) + .3 * np.sin(2 * np.pi * 2 * f * t + .7))
pad = lp(pad, 1400 - 700 * dusk.mean()) * .02
mix += np.stack([pad, np.roll(pad, int(.013 * SR))], 1)
# space: long soft reverb, seamless-ish fade at the loop ends
ir_n = int(2.2 * SR); ir = lp(rng.standard_normal(ir_n) * np.exp(-np.arange(ir_n) / (SR * .55)), 4000); ir /= np.abs(ir).sum() / 5
mix = mix + np.stack([fftconvolve(mix[:, c], ir)[:N] for c in range(2)], 1) * .45
fade = np.clip(t / .5, 0, 1) * np.clip((DUR - t) / .8, 0, 1)
mix *= fade[:, None]; mix /= np.abs(mix).max() / .89
wavfile.write(sys.argv[1], SR, (mix * 32767).astype(np.int16)); print(sys.argv[1])
