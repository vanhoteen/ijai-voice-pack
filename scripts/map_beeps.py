#!/usr/bin/env python3
"""Reparte una carpeta de clips de audio entre las frases de un pack base, por sentido
(cuando los nombres de tus clips incluyen palabras como happy/sad/scream/gen/chat/whis).

Útil para packs de dróide (R2-D2, etc.): errores -> sad/scream, fin/éxito -> happy,
resto -> neutros. Copia a REEMPLAZOS un <frase>.mp3 por cada frase del pack base.
Después pásalo por build_pack.py.

Uso: python3 map_beeps.py BASE.zip CARPETA_CLIPS CARPETA_REEMPLAZOS

NOTA LEGAL: usa solo clips que tengas derecho a usar. No incluyas audio con copyright
en un repositorio público.
"""
import os, random, re, shutil, sys, zipfile

DON, CLIPS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]

cat = {"happy": [], "sad": [], "scream": [], "chat": [], "gen": [], "whis": []}
patron = {"happy": "happy", "sad": "sad", "scream": "screa",
          "chat": "chat", "gen": "gen", "whis": "whis"}
for f in sorted(os.listdir(CLIPS)):
    if not f.lower().endswith((".mp3", ".wav", ".ogg", ".flac", ".m4a")):
        continue
    low = f.lower()
    for c, p in patron.items():
        if p in low:
            cat[c].append(os.path.join(CLIPS, f))
            break
    else:
        cat["gen"].append(os.path.join(CLIPS, f))  # sin categoría -> neutro

for c in cat:
    random.Random("orden-" + c).shuffle(cat[c])
print("clips por categoría:", {c: len(v) for c, v in cat.items()})

ERR = cat["sad"] + cat["scream"]
OKF = cat["happy"]
NEU = cat["gen"] + cat["chat"] + cat["whis"]
random.Random("neu").shuffle(NEU)
if not NEU:
    sys.exit("No hay clips neutros; añade clips a la carpeta.")

RE_ERR = re.compile(r"error|exception|trapped|stuck|broken|lost|fail|could_not|"
                    r"uncomplet|abnormal|cliff|collision|wheel|hang|low|dust|full|"
                    r"detach|reinstall|move|forbidden")
RE_OK = re.compile(r"finish|complet|success|succeed|done")

z = zipfile.ZipFile(DON)
frases = sorted(n for n in z.namelist() if n.lower().endswith(".mp3"))
os.makedirs(OUT, exist_ok=True)
for x in os.listdir(OUT):
    os.remove(os.path.join(OUT, x))

idx = {"err": 0, "ok": 0, "neu": 0}


def coger(pool, clave):
    c = pool[idx[clave] % len(pool)]
    idx[clave] += 1
    return c


n_ok = n_err = n_neu = 0
for n in frases:
    low = n.lower()
    if RE_OK.search(low) and OKF:
        src = coger(OKF, "ok"); n_ok += 1
    elif RE_ERR.search(low) and ERR:
        src = coger(ERR, "err"); n_err += 1
    else:
        src = coger(NEU, "neu"); n_neu += 1
    # mantener la extensión de origen; build_pack.py reconvierte
    ext = os.path.splitext(src)[1]
    shutil.copy2(src, os.path.join(OUT, os.path.splitext(n)[0] + ext))

print(f"Asignados: {len(frases)} (happy={n_ok}, error={n_err}, neutro={n_neu})")
