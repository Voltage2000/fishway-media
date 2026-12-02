"""Original audio for 'Finally got my dream rod' (all synthesized here, no samples, no licences needed).

voice_note(music=True)  -> the 8 s voice message: river, centerpin clicks, the reel taking off, music
reel_mix(note, music)   -> the full 12 s reel soundtrack (soft UI pops + the voice note at 3.0 s)
Stems are written to stems/ so the mix can be rebuilt or re-balanced in any editor.
"""
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve

SR = 48000
RNG = np.random.default_rng(7)


def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], "bandpass", fs=SR, output="sos"), x)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, "lowpass", fs=SR, output="sos"), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, "highpass", fs=SR, output="sos"), x)


def t_(d):
    return np.arange(int(SR * d)) / SR


def reverb(x, secs=1.6, mix=0.25, seed=3):
    n = int(SR * secs)
    r = np.random.default_rng(seed).standard_normal(n) * np.exp(-np.arange(n) / (SR * secs / 5))
    r = lp(r, 7000)
    wet = fftconvolve(x, r)[: len(x)]
    wet *= np.abs(x).max() / (np.abs(wet).max() + 1e-9)
    return x * (1 - mix) + wet * mix


# ------------------------------------------------------------------ river
def river(d, seed=1):
    """A fast riffle close to the phone mic: broadband rush + many small gurgles."""
    rng = np.random.default_rng(seed)
    n = int(SR * d)
    w = rng.standard_normal(n)
    rush = bp(w, 180, 2600) * 0.5 + bp(w, 2600, 7000) * 0.12
    slow = lp(rng.standard_normal(n), 3)
    rush *= 0.75 + 0.25 * slow / (np.abs(slow).max() + 1e-9)
    gurgle = np.zeros(n)
    for _ in range(int(d * 26)):                                   # bubbles: short rising chirps
        i = rng.integers(0, n - 4000)
        L = int(rng.integers(500, 2200))
        tt = np.arange(L) / SR
        f0 = rng.uniform(380, 1300)
        g = np.sin(2 * np.pi * (f0 * tt + 900 * tt * tt * rng.uniform(1, 6))) * np.hanning(L)
        gurgle[i:i + L] += g * rng.uniform(0.05, 0.22)
    return rush + gurgle


# ------------------------------------------------------------------ centerpin
def _click(seed, bright=1.0):
    """One pawl click on a machined aluminium drum: a tick plus the spool's metallic ring."""
    rng = np.random.default_rng(seed)
    L = int(SR * 0.018)
    tt = np.arange(L) / SR
    tick = rng.standard_normal(L) * np.exp(-tt * 1400)
    ring = (np.sin(2 * np.pi * 3150 * tt) * 0.5 + np.sin(2 * np.pi * 4720 * tt) * 0.3
            + np.sin(2 * np.pi * 1890 * tt) * 0.35) * np.exp(-tt * 380)
    return hp(tick, 1500) * 0.8 * bright + ring * 0.6


def centerpin(d, rate_fn, seed=11):
    """Clicks placed at an instantaneous rate (clicks/s), plus the free-spinning drum's hum
    (a smooth whirr that rises with the speed - the sound that makes a centerpin, not a drag)."""
    n = int(SR * d)
    out = np.zeros(n)
    t = 0.0
    k = 0
    rng = np.random.default_rng(seed)
    while t < d - 0.03:
        r = max(0.5, rate_fn(t))
        i = int(t * SR)
        c = _click(seed + k, 0.8 + 0.4 * rng.random())
        out[i:i + len(c)] += c * (0.7 + 0.3 * rng.random())
        t += (1.0 / r) * (0.9 + 0.2 * rng.random())
        k += 1
    tt = t_(d)
    rate = np.array([rate_fn(x) for x in tt[::240]])
    rate = np.interp(np.arange(n), np.arange(0, n, 240)[: len(rate)], rate)
    rot = rate / 16.0                                                # 16 pawl teeth per turn
    ph = np.cumsum(2 * np.pi * rot / SR)
    hum = (np.sin(ph * 16) * 0.35 + np.sin(ph * 32) * 0.15) * np.clip((rate - 30) / 200, 0, 1)
    whirr = bp(np.random.default_rng(seed + 99).standard_normal(n), 900, 5000) * np.clip((rate - 40) / 250, 0, 1) * 0.25
    return out + hum * 0.25 + whirr


def rate_curve(t):
    """0-2.3 s: the float trots down, spool ticking slowly. 2.3 s: float goes under, hook set.
    Then the steelhead runs: the reel accelerates to a scream and holds, with surges."""
    if t < 2.3:
        return 3.0 + 2.0 * np.sin(t * 2.1) ** 2
    u = t - 2.3
    base = 6 + 340 * (1 - np.exp(-u / 0.55))
    surge = 40 * np.sin(u * 5.3) + 25 * np.sin(u * 2.1 + 1)
    tail = 1 - 0.35 * np.clip((t - 6.8) / 1.2, 0, 1)
    return (base + surge * min(1, u)) * tail


def hookset(seed=5):
    """The rod whipping up through the air on the hook set."""
    L = int(SR * 0.28)
    tt = np.arange(L) / SR
    w = np.random.default_rng(seed).standard_normal(L)
    env = np.sin(np.pi * tt / tt[-1]) ** 2
    return bp(w, 300, 2500) * env * 0.6


# ------------------------------------------------------------------ music (original)
def _note(f, d, vel=1.0):
    tt = t_(d)
    env = np.exp(-tt * 2.2) * (1 - np.exp(-tt * 400))
    x = sum(np.sin(2 * np.pi * f * h * tt) * a * np.exp(-tt * 1.2 * h) for h, a in ((1, 1), (2, .45), (3, .18), (4, .08)))
    return x * env * vel


def _pad(freqs, d):
    tt = t_(d)
    x = sum(np.sin(2 * np.pi * f * tt + 0.3 * np.sin(2 * np.pi * 0.25 * tt)) +
            0.5 * np.sin(2 * np.pi * f * 1.003 * tt) for f in freqs)
    att = np.clip(tt / 0.9, 0, 1)
    rel = np.clip((d - tt) / 0.6, 0, 1)
    return lp(x, 2200) * att * rel * 0.08


def music(d=8.0):
    """A warm, nostalgic progression (D - A - Bm - G, 84 bpm): soft piano arpeggios over a pad,
    starting thin and opening up when the reel takes off."""
    n = int(SR * d)
    out = np.zeros(n)
    beat = 60 / 84
    D, A, Bm, G = [146.83, 220.0, 293.66, 369.99], [110.0, 164.81, 220.0, 277.18], \
        [123.47, 185.0, 246.94, 293.66], [98.0, 146.83, 196.0, 246.94]
    prog = [D, A, Bm, G, D, A]
    for ci, ch in enumerate(prog):
        t0 = ci * beat * 2
        if t0 >= d:
            break
        pd = _pad([f * 2 for f in ch[1:]], min(beat * 2 + 0.8, d - t0))
        i = int(t0 * SR)
        out[i:i + len(pd)] += pd[: n - i] * (0.6 if t0 < 2.3 else 1.0)
        arp = [ch[0] * 2, ch[1] * 2, ch[2] * 2, ch[3] * 2, ch[2] * 4, ch[3] * 2, ch[1] * 4, ch[2] * 2]
        for k, f in enumerate(arp):
            tn = t0 + k * beat / 4
            if tn >= d - 0.05:
                break
            v = 0.12 if tn < 2.3 else 0.2
            nt = _note(f, min(1.6, d - tn), v)
            j = int(tn * SR)
            out[j:j + len(nt)] += nt[: n - j]
    tt = t_(d)
    out *= np.clip(tt / 0.8, 0, 1) * np.clip((d - tt) / 0.9, 0, 1)
    return reverb(out, 2.2, 0.35, 9)


# ------------------------------------------------------------------ the voice note + the reel
def phone_mic(x):
    """A phone voice memo: band-limited, a little compression, faint handling noise."""
    y = bp(x, 90, 12500)
    y = np.tanh(y * 1.6) / 1.6
    return y + lp(RNG.standard_normal(len(y)), 120) * 0.01


def voice_note(with_music=True, d=8.0):
    n = int(SR * d)
    riv = river(d) * 0.45
    pin = centerpin(d, rate_curve) * 0.55
    hs = np.zeros(n)
    h = hookset()
    i = int(2.25 * SR)
    hs[i:i + len(h)] = h
    stems = {"river": riv, "centerpin": pin, "hookset": hs * 0.6}
    mix = phone_mic(riv + pin + hs * 0.6)
    if with_music:
        mu = music(d) * 0.9
        stems["music"] = mu
        mix = mix + mu
    tt = t_(d)
    mix *= np.clip(tt / 0.04, 0, 1) * np.clip((d - tt) / 0.35, 0, 1)
    return mix, stems


def ui_pop(f=880, d=0.09, vol=0.12):
    tt = t_(d)
    return np.sin(2 * np.pi * f * tt * (1 + 0.6 * np.exp(-tt * 60))) * np.exp(-tt * 45) * vol


def reel_mix(note, total=12.0, note_at=3.0):
    n = int(SR * total)
    out = np.zeros(n)
    for t0, f, v in ((0.05, 980, 0.09), (1.5, 640, 0.10), (2.5, 980, 0.09)):   # sent / received / sent
        p = ui_pop(f, vol=v)
        i = int(t0 * SR)
        out[i:i + len(p)] += p
    i = int(note_at * SR)
    out[i:i + len(note)] += note[: n - i]
    tt = t_(total)
    out *= np.clip((total - 0.15 - tt) / 0.6, 0, 1) ** 0.5 if False else 1.0
    return out
