#!/usr/bin/env python3
"""Genera un sonido astromecánico (estilo dróide) y lo guarda como WAV mono 48 kHz.

Todo sintetizado (ondas con glissandos, vibrato y trinos): es contenido ORIGINAL,
sin audio con copyright. Pensado para crear packs de demo que se puedan compartir.

Uso: python3 beep_gen.py SALIDA.wav SEMILLA [DURACION_APROX_SEG]
"""
import math, random, struct, sys, wave

SR = 48000


def env(n, total):
    a = max(1, int(0.008 * SR))
    if n < a:
        return n / a
    if n > total - a:
        return max(0.0, (total - n) / a)
    return 1.0


def segmento(tipo, dur, muestras):
    n = int(dur * SR)
    f0 = random.uniform(380, 2600)
    f1 = random.uniform(380, 2600)
    vib_r = random.uniform(18, 42)
    vib_d = random.uniform(0.04, 0.22)
    trino = random.uniform(22, 40)
    f_alt = random.uniform(380, 2600)
    fase = 0.0
    for i in range(n):
        t = i / SR
        if tipo == "beep":
            f = f0
        elif tipo == "sweep":
            f = f0 + (f1 - f0) * (i / n)
        elif tipo == "warble":
            f = f0 * (1 + vib_d * math.sin(2 * math.pi * vib_r * t))
        else:  # trino
            f = f0 if int(t * trino) % 2 == 0 else f_alt
        fase += 2 * math.pi * f / SR
        s = 0.8 * math.sin(fase) + 0.2 * math.sin(2 * fase)
        muestras.append(s * env(i, n) * 0.6)
    for _ in range(int(random.uniform(0.01, 0.06) * SR)):
        muestras.append(0.0)


def main():
    salida, semilla = sys.argv[1], sys.argv[2]
    objetivo = float(sys.argv[3]) if len(sys.argv) > 3 else random.uniform(0.9, 1.8)
    random.seed(semilla)
    muestras = []
    tipos = ["beep", "sweep", "warble", "trino"]
    while len(muestras) / SR < objetivo:
        segmento(random.choice(tipos), random.uniform(0.08, 0.34), muestras)
    with wave.open(salida, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(b"".join(
            struct.pack("<h", max(-32767, min(32767, int(s * 32767)))) for s in muestras))


if __name__ == "__main__":
    main()
