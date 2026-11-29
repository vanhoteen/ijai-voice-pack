#!/usr/bin/env python3
"""Crea un pack base DE EJEMPLO 100 % original (sin audio con copyright): genera un bip
sintético para cada frase de la lista y empaqueta un .zip válido para el robot.

Así cualquiera tiene un pack base funcional sin tener que buscar uno oficial. El pack
resultante ya suena a dróide; luego se pueden sustituir las frases que se quiera.

Uso: python3 make_base_template.py LISTA_FRASES.txt SALIDA.zip

LISTA_FRASES: un nombre de archivo .mp3 por línea (ver phrases_ijai_vacuum_v19.txt).
Requiere ffmpeg y zip (Info-ZIP). Reutiliza beep_gen.py.
"""
import hashlib, os, subprocess, sys, tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
LISTA, SALIDA = sys.argv[1], sys.argv[2]


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()


frases = []
for linea in open(LISTA):
    linea = linea.strip()
    if not linea or linea.startswith("#"):
        continue
    nombre = linea.split("\t")[0].strip()   # vale .txt (solo nombre) y .tsv (nombre<TAB>desc)
    if nombre.lower().endswith(".mp3"):
        frases.append(nombre)
tmp = tempfile.mkdtemp(prefix="base_")
try:
    for n in frases:
        wav = os.path.join(tmp, n + ".wav")
        subprocess.run([sys.executable, os.path.join(AQUI, "beep_gen.py"), wav, n, "1.1"],
                       check=True)
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", wav,
             "-ac", "1", "-ar", "48000", "-sample_fmt", "fltp",
             "-c:a", "libmp3lame", "-b:a", "128k",
             "-map_metadata", "-1", "-id3v2_version", "0", "-f", "mp3",
             os.path.join(tmp, n)], check=True)
        os.remove(wav)

    with open(os.path.join(tmp, "md5.ini"), "w") as ini:
        for n in frases:
            ini.write(f"[{n}]\nMD5={md5(os.path.join(tmp, n))}\n\n")

    salida_abs = os.path.abspath(SALIDA)
    if os.path.exists(salida_abs):
        os.remove(salida_abs)
    # Empaquetar con Info-ZIP desde dentro del tmp (rutas en la raíz, sin carpetas)
    subprocess.run(["zip", "-jq", salida_abs] +
                   [os.path.join(tmp, n) for n in frases] +
                   [os.path.join(tmp, "md5.ini")], check=True)
    print(f"Pack base creado: {SALIDA}")
    print(f"  frases = {len(frases)}")
    print(f"  md5    = {md5(salida_abs)}")
    print(f"  size   = {os.path.getsize(salida_abs)}")
finally:
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)
