"""Música instrumental y efectos de sonido sintetizados desde cero (sin muestras externas,
por lo tanto sin derechos de autor de terceros).

Uso: python musica.py <duracion_s> <inicio_ritmo_s>
Salida: audio/musica.wav y audio/sfx_*.wav (44.1 kHz)
"""
import sys
import wave
from pathlib import Path

import numpy as np

SR = 44100
AQUI = Path(__file__).parent / "audio"
rng = np.random.default_rng(7)


def guardar(nombre, x):
    x = np.asarray(x, dtype=np.float64)
    if x.ndim == 1:
        x = np.stack([x, x], axis=1)
    pico = np.max(np.abs(x)) or 1
    x = x / pico * 0.89
    with wave.open(str(AQUI / nombre), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def nota(n):  # número MIDI -> Hz
    return 440.0 * 2 ** ((n - 69) / 12)


def paso_bajo(x, corte):
    a = np.exp(-2 * np.pi * corte / SR)
    y = np.empty_like(x); acc = 0.0
    for i, v in enumerate(x):
        acc = (1 - a) * v + a * acc
        y[i] = acc
    return y


def env(n, ataque, caida):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(ataque, 1e-4))
    return e * np.exp(-t / caida) if caida else e


def sierra(f, n, desafinar=0.0):
    t = np.arange(n) / SR
    s = 0
    for d in (-desafinar, 0, desafinar):
        s = s + 2 * ((t * f * (1 + d)) % 1) - 1
    return s / 3


def musica(dur, inicio_ritmo):
    bpm = 100
    pulso = 60 / bpm
    compas = pulso * 4
    n = int(dur * SR)
    L = np.zeros(n); R = np.zeros(n)
    # La menor: Am - F - C - G
    acordes = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]
    bajos = [45, 41, 48, 43]
    num_compases = int(dur / compas) + 1
    for c in range(num_compases):
        t0 = c * compas
        i0 = int(t0 * SR)
        largo = int(compas * SR)
        if i0 >= n:
            break
        ac = acordes[c % 4]
        # Pad suave
        pad = sum(sierra(nota(m), largo, 0.004) for m in ac) / 3
        pad = pad * env(largo, 0.6, 0) * (1 - 0.3 * np.linspace(0, 1, largo))
        seg = slice(i0, min(n, i0 + largo))
        k = seg.stop - seg.start
        L[seg] += pad[:k] * 0.22; R[seg] += np.roll(pad, 300)[:k] * 0.22
        ritmo = t0 >= inicio_ritmo - 0.01
        # Bajo: corcheas suaves
        for b in range(8):
            ib = i0 + int(b * pulso / 2 * SR)
            lb = int(pulso / 2 * SR * 0.9)
            if ib + lb >= n:
                continue
            f = nota(bajos[c % 4])
            tt = np.arange(lb) / SR
            s = np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)
            s *= env(lb, 0.005, 0.18) * (0.55 if ritmo else 0.3)
            L[ib:ib + lb] += s; R[ib:ib + lb] += s
        if not ritmo:
            continue
        # Arpegio (pluck) en corcheas
        patron = [0, 1, 2, 1, 0, 2, 1, 2]
        for b, idx in enumerate(patron):
            ib = i0 + int(b * pulso / 2 * SR)
            lb = int(0.35 * SR)
            if ib + lb >= n:
                continue
            f = nota(ac[idx] + 12)
            tt = np.arange(lb) / SR
            s = (2 * np.abs(2 * ((tt * f) % 1) - 1) - 1) * env(lb, 0.002, 0.09) * 0.16
            pan = 0.5 + 0.35 * np.sin(b)
            L[ib:ib + lb] += s * (1 - pan); R[ib:ib + lb] += s * pan
        # Batería
        for b in range(4):
            ib = i0 + int(b * pulso * SR)
            if b in (0, 2):  # bombo
                lb = int(0.25 * SR)
                if ib + lb < n:
                    tt = np.arange(lb) / SR
                    fr = 45 + 90 * np.exp(-tt * 35)
                    s = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-tt * 14) * 0.7
                    L[ib:ib + lb] += s; R[ib:ib + lb] += s
            else:  # palmas suaves
                lb = int(0.18 * SR)
                if ib + lb < n:
                    s = rng.standard_normal(lb) * env(lb, 0.001, 0.05) * 0.13
                    s = s - paso_bajo(s, 900)
                    L[ib:ib + lb] += s; R[ib:ib + lb] += s
            for h in (0, 1):  # platillo cerrado
                ih = ib + int(h * pulso / 2 * SR)
                lh = int(0.05 * SR)
                if ih + lh < n:
                    s = rng.standard_normal(lh) * env(lh, 0.0005, 0.012) * 0.06
                    L[ih:ih + lh] += s; R[ih:ih + lh] += s * 0.8
    mezcla = np.stack([L, R], axis=1)
    # entrada y salida suaves
    fi, fo = int(1.0 * SR), int(3.0 * SR)
    mezcla[:fi] *= np.linspace(0, 1, fi)[:, None]
    mezcla[-fo:] *= np.linspace(1, 0, fo)[:, None]
    return mezcla


def sfx():
    # whoosh: ruido con barrido de filtro
    lb = int(0.45 * SR)
    ruido = rng.standard_normal(lb)
    t = np.linspace(0, 1, lb)
    corte = 300 + 5000 * np.sin(np.pi * t) ** 2
    y = np.empty(lb); acc = 0.0
    for i in range(lb):
        a = np.exp(-2 * np.pi * corte[i] / SR)
        acc = (1 - a) * ruido[i] + a * acc
        y[i] = acc
    guardar("sfx_whoosh.wav", y * np.sin(np.pi * t) ** 1.5)
    # toque (pop)
    lb = int(0.08 * SR); tt = np.arange(lb) / SR
    fr = 1400 * np.exp(-tt * 25) + 500
    guardar("sfx_toque.wav", np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-tt * 45))
    # error: dos tonos graves
    partes = []
    for _ in range(2):
        lb = int(0.12 * SR); tt = np.arange(lb) / SR
        s = np.sign(np.sin(2 * np.pi * 185 * tt)) * 0.5 + np.sin(2 * np.pi * 370 * tt) * 0.3
        partes += [paso_bajo(s * env(lb, 0.003, 0.08), 1800), np.zeros(int(0.05 * SR))]
    guardar("sfx_error.wav", np.concatenate(partes))
    # éxito: dos notas
    salida = np.zeros(int(0.7 * SR))
    for k, m in enumerate((76, 83)):
        i0 = int(k * 0.11 * SR); lb = len(salida) - i0; tt = np.arange(lb) / SR
        salida[i0:] += np.sin(2 * np.pi * nota(m) * tt) * np.exp(-tt * 5) * 0.6
    guardar("sfx_exito.wav", salida)
    # impacto suave para el gancho
    lb = int(1.2 * SR); tt = np.arange(lb) / SR
    fr = 40 + 80 * np.exp(-tt * 8)
    s = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-tt * 3)
    s += paso_bajo(rng.standard_normal(lb), 600) * np.exp(-tt * 6) * 0.5
    guardar("sfx_impacto.wav", s)


if __name__ == "__main__":
    AQUI.mkdir(exist_ok=True)
    dur, inicio = float(sys.argv[1]), float(sys.argv[2])
    guardar("musica.wav", musica(dur, inicio))
    sfx()
    print("listo")
