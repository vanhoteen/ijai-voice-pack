#!/usr/bin/env python3
"""Construye un pack de voz para robots ijai.vacuum a partir de un pack BASE y de tus audios.

Método (importante): NO reconstruye el ZIP desde cero; el descompresor del robot rechaza
los ZIP recién creados por Python. Parte de una COPIA del pack base y sustituye SOLO los
archivos cambiados con la herramienta `zip` (Info-ZIP), conservando el formato original.

- replacements/: audios cuyo nombre (sin extensión) coincide con el del pack base.
  Ej: 11sound_global_clean_start.wav  ->  reemplaza 11sound_global_clean_start.mp3
- Convierte tus audios a MP3 mono, 32-bit float, 48000 Hz, 128 kbps, SIN etiquetas ID3
  (el robot espera el frame MP3 desde el primer byte).
- Regenera md5.ini (lista de checksums que el pack incluye) y actualiza solo lo cambiado.
- Imprime el md5 y el tamaño del ZIP final (los necesitarás para enviarlo).

Uso: python3 build_pack.py BASE.zip CARPETA_REEMPLAZOS SALIDA.zip
"""
import hashlib, os, shutil, subprocess, sys, tempfile, zipfile

AR, REEMP, SALIDA = sys.argv[1], sys.argv[2], sys.argv[3]
EXT_AUDIO = (".wav", ".mp3", ".m4a", ".ogg", ".flac", ".aac", ".opus", ".aiff", ".aif")


def md5(ruta):
    h = hashlib.md5()
    with open(ruta, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()


tmp = tempfile.mkdtemp(prefix="pack_")
try:
    with zipfile.ZipFile(AR) as z:
        oficiales = [n for n in z.namelist() if n.lower().endswith(".mp3")]
        z.extractall(tmp)

    reemplazos = {}
    for f in os.listdir(REEMP):
        base, ext = os.path.splitext(f)
        if ext.lower() in EXT_AUDIO:
            reemplazos[base] = os.path.join(REEMP, f)

    cambiados, sin_destino = [], []
    for base, origen in reemplazos.items():
        if base + ".mp3" not in oficiales:
            sin_destino.append(base)
            continue
        destino = os.path.join(tmp, base + ".mp3")
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", origen,
             "-ac", "1", "-ar", "48000", "-sample_fmt", "fltp",
             "-c:a", "libmp3lame", "-b:a", "128k",
             "-map_metadata", "-1", "-id3v2_version", "0", "-f", "mp3", destino],
            check=True)
        cambiados.append(base + ".mp3")

    with open(os.path.join(tmp, "md5.ini"), "w") as ini:
        for n in oficiales:
            ini.write(f"[{n}]\nMD5={md5(os.path.join(tmp, n))}\n\n")

    if os.path.exists(SALIDA):
        os.remove(SALIDA)
    shutil.copy2(AR, SALIDA)
    salida_abs = os.path.abspath(SALIDA)
    for n in cambiados + ["md5.ini"]:
        subprocess.run(["zip", "-jq", salida_abs, os.path.join(tmp, n)], check=True)

    print(f"Archivos en el pack base : {len(oficiales)}")
    print(f"Reemplazados por los tuyos: {len(cambiados)}")
    if sin_destino:
        print("AVISO: nombres que no existen en el pack base (ignorados):")
        for s in sorted(sin_destino):
            print("   ?", s)
    print(f"\nZIP creado: {SALIDA}")
    print(f"  md5  = {md5(SALIDA)}")
    print(f"  size = {os.path.getsize(SALIDA)}")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
