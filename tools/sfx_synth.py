"""Crea i 10 suoni «gratis» del gioco, sintetizzati al computer (nessun file scaricato, nessuna licenza).
Uso: python3 tools/sfx_synth.py <cartella_wav>   poi i .wav si convertono in .m4a con afconvert (vedi in fondo)."""
import sys, os, wave
import numpy as np
SR = 44100
rng = np.random.default_rng(7)
T = lambda d: np.arange(int(SR * d)) / SR

def env(n, a=.005, r=.2, curve=4.0):
    """attacco lineare e coda esponenziale"""
    t = np.arange(n) / SR; e = np.exp(-t * curve / max(r, 1e-3)); k = max(1, int(a * SR)); e[:k] *= np.linspace(0, 1, k); return e

def filt(x, lo=None, hi=None, soft=.25):
    """filtro passa-banda morbido nel dominio delle frequenze"""
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); g = np.ones_like(f)
    if hi: g *= 1 / (1 + (f / hi) ** (2 / soft))
    if lo: g *= 1 - 1 / (1 + (f / lo) ** (2 / soft))
    return np.fft.irfft(X * g, len(x))

def reverb(x, secs=.7, mix=.22):
    n = int(SR * secs); ir = rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 7 / secs); ir = filt(ir, 300, 6000)
    y = np.concatenate([x, np.zeros(n)]); m = len(y) + n
    w = np.fft.irfft(np.fft.rfft(y, m) * np.fft.rfft(ir, m), m)[:len(y)]
    w /= max(1e-9, np.abs(w).max()); return y * (1 - mix) + w * mix * np.abs(y).max()

def mixat(buf, x, at):
    i = int(at * SR); need = i + len(x)
    if need > len(buf): buf = np.concatenate([buf, np.zeros(need - len(buf))])
    buf[i:i + len(x)] += x; return buf

def bell(f, d, parts=((1, 1), (2.76, .45), (5.4, .25), (8.93, .12)), curve=5):
    t = T(d); return sum(a * np.sin(2 * np.pi * f * m * t) * env(len(t), .002, d / (1 + i * .7), curve) for i, (m, a) in enumerate(parts))

def pluck(f, d):
    """nota d'arpa: armoniche che si spengono in fretta"""
    t = T(d); return sum(np.sin(2 * np.pi * f * k * t) / k ** 1.6 * env(len(t), .003, d / k ** .5, 5) for k in range(1, 7))

def brass(f, d, vib=5):
    t = T(d); ph = 2 * np.pi * f * t + .004 * f * np.sin(2 * np.pi * vib * t)
    x = sum(np.sin(k * ph) / k for k in range(1, 12)); e = np.minimum(1, t / .04) * np.minimum(1, (d - t) / .12).clip(0)
    return filt(x * e, None, 2600)

def click():
    t = T(.06); x = filt(rng.standard_normal(len(t)), 1200, 5000) * env(len(t), .001, .015, 5) * .9
    x += np.sin(2 * np.pi * (900 - 5000 * t).clip(500) * t) * env(len(t), .001, .03, 5) * .6; return x

def coin():
    b = np.zeros(1); b = mixat(b, bell(1976, .25, ((1, 1), (2.01, .5), (3.02, .25))), 0); b = mixat(b, bell(2637, .7, ((1, 1), (2.01, .5), (3.02, .3), (4.2, .15))), .075)
    return reverb(b, .5, .15)

def heal():
    b = np.zeros(1)
    for i, f in enumerate([523.25, 659.25, 783.99, 1046.5, 1318.5]): b = mixat(b, pluck(f, .9) * (.9 - i * .08), i * .085)
    t = T(1.1); b = mixat(b, filt(rng.standard_normal(len(t)), 5000, 11000) * np.sin(np.pi * t / 1.1) ** 2 * .05, .1)   # brillio
    return reverb(b, .9, .3)

def levelup():
    b = np.zeros(1)
    for i, f in enumerate([392, 523.25, 659.25, 783.99]): b = mixat(b, brass(f, .16) * .7, i * .11)
    for f in (523.25, 659.25, 783.99, 1046.5): b = mixat(b, brass(f, .85) * .42, .46)
    for i, f in enumerate([2093, 2637, 3136, 4186]): b = mixat(b, bell(f, .5, ((1, 1), (2, .3))) * .18, .5 + i * .07)
    return reverb(b, .9, .25)

def quiz_ok():
    b = np.zeros(1); P = ((1, 1), (4, .35), (10, .1))   # marimba
    b = mixat(b, bell(1318.5, .35, P, 6), 0); b = mixat(b, bell(1760, .6, P, 5), .12); b = mixat(b, bell(2637, .6, P, 5) * .5, .12)
    return reverb(b, .5, .18)

def quiz_no():
    b = np.zeros(1)
    for i, (f, d) in enumerate([(196, .16), (146.8, .38)]):
        t = T(d); x = np.sign(np.sin(2 * np.pi * f * t)) * .5 + np.sin(2 * np.pi * f * t); e = np.minimum(1, t / .01) * np.minimum(1, (d - t) / .06).clip(0)
        b = mixat(b, filt(x * e, None, 900), i * .19)
    return b

def perfect():
    b = np.zeros(1); b = mixat(b, bell(1320, .9, ((1, 1), (2.76, .6), (5.4, .4), (8.93, .25), (11.3, .12))), 0)
    t = T(.04); b = mixat(b, filt(rng.standard_normal(len(t)), 3500, None) * env(len(t), .001, .02, 5) * .8, 0)
    for i, f in enumerate([2093, 2637, 3136, 4186]): b = mixat(b, bell(f, .4, ((1, 1), (2, .3))) * .3, .09 + i * .055)
    return reverb(b, .7, .22)

def defeat():
    b = np.zeros(1)
    for i, (f, d) in enumerate([(392, .32), (349.2, .32), (311.1, .32), (261.6, 1.0)]):
        b = mixat(b, (brass(f, d, 4) + brass(f / 2, d, 4) * .7) * .45, i * .3)
    t = T(.6); b = mixat(b, np.sin(2 * np.pi * (70 - 40 * t) * t) * env(len(t), .004, .4, 5) * .8, .9)   # tamburo
    return reverb(filt(b, None, 1800), 1.1, .3)

def charge():
    d = .85; t = T(d); f = 140 * (780 / 140) ** (t / d); ph = 2 * np.pi * np.cumsum(f) / SR
    x = (np.sin(ph) + .4 * np.sin(2 * ph) + .2 * np.sin(3 * ph)) * (.5 + .5 * np.sin(2 * np.pi * (8 + 22 * t / d) * t)) * (t / d) ** 1.5
    n = rng.standard_normal(len(t)); N = np.zeros(len(t))
    for k in range(8):   # fruscio che sale: bande sempre più alte che entrano una dopo l'altra
        a, c = k / 8, (k + 1) / 8; w = np.clip((t / d - a) / (c - a), 0, 1) * np.clip((1.15 - t / d) / .3, 0, 1)
        N += filt(n, 300 * 1.5 ** k, 450 * 1.5 ** k) * w
    x = x * .5 + N * .35; x *= np.minimum(1, (d - t) / .05).clip(0)
    return reverb(x, .4, .15)

def roar():
    d = 1.5; t = T(d); f = 62 + 46 * np.exp(-((t - .35) / .22) ** 2) - 16 * (t / d) ** 2
    f = f * (1 + .03 * np.sin(2 * np.pi * 31 * t) + .02 * rng.standard_normal(len(t)).cumsum() / 40)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = sum(np.sin(k * ph) / k for k in range(1, 30))
    x *= .55 + .45 * np.abs(np.sin(2 * np.pi * 27 * t + np.sin(2 * np.pi * 3.1 * t)))        # raschio della gola
    n = rng.standard_normal(len(t))
    form = filt(x, 350, 900) * 1.6 + filt(x, 1100, 2200) * .7 + filt(x, None, 220) * 1.4       # «bocca» che risuona
    breath = (filt(n, 400, 1400) * .9 + filt(n, 1800, 4000) * .35) * (.4 + .6 * np.abs(np.sin(2 * np.pi * 23 * t)))
    y = form + breath * 1.3
    e = np.minimum(1, t / .12) * np.exp(-np.clip(t - .75, 0, None) * 3.2) * (1 + .5 * np.exp(-((t - .35) / .2) ** 2))
    y = np.tanh(y * e / np.abs(y).max() * 3.2)
    return reverb(filt(y, 45, 5000), 1.2, .28)

SOUNDS = dict(click=click, coin=coin, heal=heal, levelup=levelup, quiz_ok=quiz_ok, quiz_no=quiz_no, perfect=perfect, defeat=defeat, charge=charge, roar=roar)
if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for name, fn in SOUNDS.items():
        x = fn(); x = x / max(1e-9, np.abs(x).max()) * .89
        k = int(.004 * SR); x[-k:] *= np.linspace(1, 0, k)
        w = wave.open(os.path.join(out, name + '.wav'), 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes()); w.close(); print(name, round(len(x) / SR, 2), 's')
# conversione: afconvert -f m4af -d aac -b 80000 <wav> assets/sfx/<nome>.m4a
