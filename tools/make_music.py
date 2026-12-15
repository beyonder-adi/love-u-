"""Generates public/music/love-theme.mp3 — an original, seamlessly looping ambient piece
(warm pads + soft bells + deep reverb). Needs: numpy, ffmpeg.   Usage: python3 tools/make_music.py
Replace the mp3 with any track you like (keep the file name, or edit SRC in MusicPlayer.jsx)."""
import os, subprocess, wave
import numpy as np

SR = 32000
CH = 16.0                       # seconds per chord
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "public", "music")
os.makedirs(OUT, exist_ok=True)

# Cmaj9 - Am9 - Fmaj9 - Gsus/G6  (MIDI notes)
CHORDS = [
    [48, 55, 59, 62, 64, 67],
    [45, 52, 59, 60, 64, 67],
    [41, 48, 57, 60, 64, 67],
    [43, 50, 57, 59, 62, 66],
]
N = int(SR * CH * len(CHORDS))
rng = np.random.default_rng(7)
mtof = lambda m: 440.0 * 2 ** ((m - 69) / 12)
L = np.zeros(N); R = np.zeros(N)

def add(sig, start, pan):
    idx = (start + np.arange(len(sig))) % N          # wrap around => perfect loop
    L[idx] += sig * np.cos((pan + 1) * np.pi / 4)
    R[idx] += sig * np.sin((pan + 1) * np.pi / 4)

def smooth(x): return x * x * (3 - 2 * x)

# pads
for ci, chord in enumerate(CHORDS):
    start = int(ci * CH * SR)
    d = CH + 7.0
    t = np.arange(int(d * SR)) / SR
    env = smooth(np.clip(t / 5.0, 0, 1)) * smooth(np.clip((d - t) / 7.0, 0, 1))
    for m in chord:
        f = mtof(m)
        sig = np.zeros_like(t)
        for det in (-0.0035, 0.0, 0.0035):
            ph = rng.uniform(0, 6.28)
            for h in range(1, 7):
                sig += np.sin(2 * np.pi * f * (1 + det) * h * t + ph * h) / h ** 1.5
        sig *= env * (0.018 + 0.006 * (1 if m < 50 else 0))
        sig *= 1 + 0.12 * np.sin(2 * np.pi * rng.uniform(0.08, 0.2) * t + rng.uniform(0, 6))
        add(sig, start, rng.uniform(-0.7, 0.7))
    # soft sub bass
    b = np.sin(2 * np.pi * mtof(chord[0] - 12) * t) * env * 0.05
    add(b, start, 0)

# bells
for ci, chord in enumerate(CHORDS):
    tones = [m + 12 for m in chord] + [m + 24 for m in chord[2:]]
    for k in range(9):
        when = ci * CH + 1.0 + k * (CH - 2.0) / 9 + rng.uniform(-0.4, 0.4)
        f = mtof(int(rng.choice(tones)))
        t = np.arange(int(7 * SR)) / SR
        sig = (np.sin(2 * np.pi * f * t) * np.exp(-t / 2.2)
               + 0.28 * np.sin(2 * np.pi * f * 2.01 * t) * np.exp(-t / 1.1)
               + 0.10 * np.sin(2 * np.pi * f * 3.97 * t) * np.exp(-t / 0.6))
        sig *= np.clip(t / 0.006, 0, 1) * 0.05
        add(sig, int(when * SR), rng.uniform(-0.9, 0.9))

# big circular reverb (FFT) so the tail wraps into the start of the loop
def reverb(x, seconds=3.5):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    ir = rng.standard_normal(n) * np.exp(-t / 1.1)
    ir[:int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))
    ir /= np.sqrt((ir ** 2).sum())
    return np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(ir, n=len(x)), n=len(x))

wl, wr = reverb(L), reverb(R)
outL = 0.55 * L + 1.1 * wl
outR = 0.55 * R + 1.1 * wr
peak = max(np.abs(outL).max(), np.abs(outR).max())
st = np.stack([outL, outR], 1) / peak * 0.85
pcm = (st * 32767).astype("<i2")

wav = os.path.join(OUT, "_tmp.wav")
with wave.open(wav, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
mp3 = os.path.join(OUT, "love-theme.mp3")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-codec:a", "libmp3lame", "-b:a", "128k", mp3], check=True)
os.remove(wav)
print("wrote", mp3, os.path.getsize(mp3) // 1024, "KB,", N / SR, "s")
