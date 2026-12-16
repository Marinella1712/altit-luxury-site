#!/usr/bin/env python3
"""Compose une petite berceuse originale « boîte à musique + piano » de la durée voulue.
Usage : python3 music.py <durée_en_s> <sortie.wav>
"""
import sys, wave
import numpy as np

SR = 44100
dur_total = float(sys.argv[1]); out = sys.argv[2]
rng = np.random.default_rng(7)

def hz(n):  # nom de note -> fréquence
    names = {'C': 0, 'Db': 1, 'D': 2, 'Eb': 3, 'E': 4, 'F': 5, 'Gb': 6, 'G': 7, 'Ab': 8, 'A': 9, 'Bb': 10, 'B': 11}
    return 440 * 2 ** ((names[n[:-1]] + 12 * (int(n[-1]) + 1) - 69) / 12)

def tone(f, length, partials, decay, attack=0.004):
    t = np.arange(int(SR * length)) / SR
    s = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * decay * (1 + 0.6 * i))
            for i, (r, a) in enumerate(partials))
    env = np.minimum(1, t / attack)
    return s * env

def musicbox(f, length):
    return tone(f, length, [(1, 1), (2, .28), (3, .10), (4.18, .05), (5.43, .03)], 1.6)

def piano(f, length):
    return tone(f, length, [(1, 1), (2, .45), (3, .2), (4, .1), (5, .05)], 2.2, 0.008)

def pad(fs, length):
    t = np.arange(int(SR * length)) / SR
    env = np.minimum(1, t / 0.8) * np.minimum(1, (length - t) / 0.8).clip(0)
    return env * sum(np.sin(2 * np.pi * f * t) + .3 * np.sin(2 * np.pi * 2 * f * t) for f in fs) / len(fs)

CHORDS = {  # basse, accord
    'F': ('F2', ['F3', 'C4', 'A4', 'C5']), 'C': ('C3', ['C3', 'G3', 'E4', 'G4']),
    'Dm': ('D3', ['D3', 'A3', 'F4', 'A4']), 'Bb': ('Bb2', ['Bb2', 'F3', 'D4', 'F4']),
}
PROG = ['F', 'C', 'Dm', 'Bb']
PHRASE = [  # 8 mesures de mélodie (note, temps)
    [('C6', 1), ('A5', 1), ('F5', 1), ('A5', 1)],
    [('G5', 1.5), ('E5', .5), ('G5', 1), ('C6', 1)],
    [('D6', 1), ('C6', 1), ('A5', 1), ('F5', 1)],
    [('G5', 2), ('F5', 1), ('G5', 1)],
    [('A5', 1), ('C6', 1), ('F6', 1.5), ('E6', .5)],
    [('D6', 1), ('C6', 1), ('G5', 2)],
    [('A5', 1), ('Bb5', 1), ('C6', 1), ('D6', 1)],
    [('C6', 2), ('Bb5', 1), ('A5', .5), ('G5', .5)],
]

n_bars = max(8, round(dur_total / 3.5))
bar = dur_total / n_bars
beat = bar / 4
L = np.zeros(int(SR * (dur_total + 4))); R = np.zeros_like(L)

def add(sig, start, pan=0.0, gain=1.0):
    i = int(start * SR)
    if i < 0: sig, i = sig[-i:], 0
    sig = sig[:len(L) - i]
    L[i:i + len(sig)] += sig * gain * (1 - pan) / 2 * 2
    R[i:i + len(sig)] += sig * gain * (1 + pan) / 2 * 2

melody_bars = n_bars - 3          # 2 mesures d'intro, 1 de fin
for b in range(n_bars):
    t0 = b * bar
    last = b == n_bars - 1
    chord = 'F' if last else PROG[b % 4]
    bass, notes = CHORDS[chord]
    # piano : basse + arpège en croches
    add(piano(hz(bass), bar * 1.5), t0, -.2, .35)
    arp = notes + notes[2:0:-1] if not last else notes
    for k, n in enumerate(arp[:8]):
        add(piano(hz(n), beat * 3), t0 + k * beat / 2, -.25 + .07 * k, .13)
    add(pad([hz(n) for n in notes[1:]], bar + .6), t0 - .3, 0, .035)
    # boîte à musique : mélodie (à partir de la mesure 3)
    if 2 <= b < 2 + melody_bars:
        m = (b - 2) % 8
        octave_up = ((b - 2) // 8) % 2 == 1   # 2e passage : doublé à l'octave pour monter
        t = t0
        for n, d in PHRASE[m]:
            add(musicbox(hz(n), 3.5), t, .25, .32)
            if octave_up:
                up = n[:-1] + str(int(n[-1]) + 1)
                add(musicbox(hz(up), 3.0), t + .012, -.3, .12)
            t += d * beat
    if last:  # arpège final qui monte jusqu'au fa aigu
        for k, n in enumerate(['F5', 'A5', 'C6', 'F6']):
            add(musicbox(hz(n), 5), t0 + k * beat * .5, .2 - .1 * k, .3)

# réverbération douce (convolution avec un bruit décroissant)
ir_len = int(SR * 2.4); t = np.arange(ir_len) / SR
def reverb(x, seed):
    ir = np.random.default_rng(seed).standard_normal(ir_len) * np.exp(-t * 2.6)
    ir[0] = 0; n = len(x) + ir_len
    y = np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(ir, n), n)[:len(x)]
    return x + .9 * y / np.abs(ir).sum() * 18

L, R = reverb(L, 1), reverb(R, 2)
end = int(SR * dur_total)
L, R = L[:end], R[:end]
fade = np.ones(end); fl = int(SR * 2.5); fade[-fl:] = np.linspace(1, 0, fl) ** 2
fi = int(SR * .5); fade[:fi] = np.linspace(0, 1, fi)
st = np.stack([L * fade, R * fade], 1)
st = st / np.abs(st).max() * 0.7
with wave.open(out, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype('<i2').tobytes())
print(f'musique : {n_bars} mesures, {60 / beat:.0f} bpm, {dur_total:.1f} s -> {out}')
