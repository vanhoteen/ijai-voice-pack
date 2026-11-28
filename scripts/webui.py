#!/usr/bin/env python3
"""Interfaz web LOCAL para ijai-voice-pack.

Todo se queda en tu PC: los audios que subas NO se comparten ni salen de tu equipo.
Sirve también el pack al robot, así que el robot descarga de este mismo servidor.

Arranque:
    pip install flask
    export TOKEN_EXTRACTOR_DIR=/ruta/a/Xiaomi-cloud-tokens-extractor   # para enviar
    python3 scripts/webui.py                 # abre http://localhost:8000

Login en la nube (una vez, en otra terminal, evita el 2FA por correo):
    python3 scripts/cloud_send.py --login-qr
"""
import os, socket, subprocess, sys, zipfile
from flask import Flask, request, redirect, send_file, Response

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(RAIZ, "base")
REEMP = os.path.join(RAIZ, "replacements")
OUT = os.path.join(RAIZ, "out")
SCR = os.path.join(RAIZ, "scripts")
for d in (BASE, REEMP, OUT):
    os.makedirs(d, exist_ok=True)

PUERTO = int(os.environ.get("PORT", "8000"))
app = Flask(__name__)
_estado = {"build": "", "send": ""}


def ip_local():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()


def base_zip():
    z = [f for f in os.listdir(BASE) if f.lower().endswith(".zip")]
    return os.path.join(BASE, z[0]) if z else None


def frases_base():
    bz = base_zip()
    if not bz:
        return []
    with zipfile.ZipFile(bz) as z:
        return sorted(n for n in z.namelist() if n.lower().endswith(".mp3"))


def pack_out():
    p = os.path.join(OUT, "pack.zip")
    return p if os.path.exists(p) else None


def md5_de(p):
    import hashlib
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()


CSS = """<style>
body{font-family:system-ui,Arial;max-width:900px;margin:24px auto;padding:0 16px;
background:#0f1115;color:#e6e6e6}h1{font-size:22px}h2{font-size:16px;color:#9ad}
.card{background:#171a21;border:1px solid #262b36;border-radius:10px;padding:16px;margin:14px 0}
.ok{color:#7dd787}.warn{color:#e6b85c}.muted{color:#8a92a6;font-size:13px}
button{background:#3b82f6;color:#fff;border:0;border-radius:7px;padding:9px 14px;cursor:pointer;font-size:14px}
button.sec{background:#374151}input,select{background:#0f1115;color:#e6e6e6;border:1px solid #333;border-radius:6px;padding:7px}
code{background:#0b0d11;padding:2px 6px;border-radius:4px}
.pill{display:inline-block;background:#222;border-radius:12px;padding:2px 9px;margin:2px;font-size:12px}
.pill.m{background:#14361f;color:#7dd787}table{width:100%;border-collapse:collapse;font-size:13px}
td{border-bottom:1px solid #222;padding:4px}</style>"""


def pagina():
    bz = base_zip()
    frases = frases_base()
    reemp = set(os.path.splitext(f)[0] for f in os.listdir(REEMP)
                if not f.startswith("."))
    po = pack_out()
    ip = ip_local()
    h = [CSS, "<h1>🤖 ijai-voice-pack · interfaz local</h1>",
         "<p class='muted'>Todo se queda en tu PC. Los audios que subas "
         "<b>no se comparten</b> ni salen de tu equipo.</p>"]

    # 1. Pack base
    h.append("<div class='card'><h2>1 · Pack base</h2>")
    if bz:
        h.append(f"Cargado: <code>{os.path.basename(bz)}</code> · {len(frases)} frases <span class='ok'>✓</span>")
    else:
        h.append("<span class='warn'>Falta el pack base (.zip del idioma oficial de tu modelo).</span>")
    h.append("<form method=post action=/upload_base enctype=multipart/form-data style='margin-top:8px'>"
             "<input type=file name=f accept=.zip required> <button class=sec>Subir pack base</button></form></div>")

    # 2. Audios
    h.append("<div class='card'><h2>2 · Tus audios</h2>")
    h.append("<p class='muted'>Sube audios con el nombre EXACTO de la frase (cualquier formato). "
             "O genera bips sin copyright con <code>beep_gen.py</code>.</p>")
    h.append("<form method=post action=/upload_audio enctype=multipart/form-data>"
             "<input type=file name=f multiple required> <button class=sec>Añadir audios</button></form>")
    if frases:
        hechas = sum(1 for n in frases if os.path.splitext(n)[0] in reemp)
        h.append(f"<p style='margin-top:10px'>Reemplazadas: <b>{hechas}</b> / {len(frases)}</p>")
        h.append("<div style='max-height:180px;overflow:auto'>")
        for n in frases:
            base = os.path.splitext(n)[0]
            cls = "pill m" if base in reemp else "pill"
            h.append(f"<span class='{cls}'>{base}</span>")
        h.append("</div>")
    if reemp:
        h.append("<form method=post action=/clear_audio style='margin-top:8px'>"
                 "<button class=sec>Vaciar mis audios</button></form>")
    h.append("</div>")

    # 3. Construir
    h.append("<div class='card'><h2>3 · Construir pack</h2>")
    h.append("<form method=post action=/build><button "
             + ("" if bz else "disabled") + ">Construir pack.zip</button></form>")
    if _estado["build"]:
        h.append(f"<pre class='muted'>{_estado['build']}</pre>")
    if po:
        h.append(f"<p class='ok'>Listo: <code>out/pack.zip</code> · md5 <code>{md5_de(po)}</code> · "
                 f"{os.path.getsize(po)} bytes</p>")
    h.append("</div>")

    # 4. Enviar
    h.append("<div class='card'><h2>4 · Enviar al robot</h2>")
    h.append("<p class='muted'>Login una vez en terminal: "
             "<code>python3 scripts/cloud_send.py --login-qr</code></p>")
    extractor = os.environ.get("TOKEN_EXTRACTOR_DIR", "")
    if not extractor:
        h.append("<p class='warn'>Falta TOKEN_EXTRACTOR_DIR (ruta del tokens-extractor) para poder enviar.</p>")
    h.append("<form method=post action=/send>"
             "DID robot <input name=did placeholder='123456789' required> "
             "id idioma <input name=vid value=es_ES size=6 required> "
             "<input type=hidden name=ip value='" + ip + "'>"
             f"<button " + ("" if (po and extractor) else "disabled") + ">Enviar al robot</button>"
             f"<p class='muted'>El robot descargará de <code>http://{ip}:{PUERTO}/pack.zip</code></p>"
             "</form>")
    if _estado["send"]:
        h.append(f"<pre class='muted'>{_estado['send']}</pre>")
    h.append("</div>")
    return "\n".join(h)


@app.route("/")
def index():
    return Response(pagina(), mimetype="text/html")


@app.route("/upload_base", methods=["POST"])
def upload_base():
    for f in os.listdir(BASE):
        if f.lower().endswith(".zip"):
            os.remove(os.path.join(BASE, f))
    f = request.files["f"]
    f.save(os.path.join(BASE, "base.zip"))
    return redirect("/")


@app.route("/upload_audio", methods=["POST"])
def upload_audio():
    for f in request.files.getlist("f"):
        if f.filename:
            f.save(os.path.join(REEMP, os.path.basename(f.filename)))
    return redirect("/")


@app.route("/clear_audio", methods=["POST"])
def clear_audio():
    for f in os.listdir(REEMP):
        if not f.startswith("."):
            os.remove(os.path.join(REEMP, f))
    return redirect("/")


@app.route("/build", methods=["POST"])
def build():
    bz = base_zip()
    r = subprocess.run([sys.executable, os.path.join(SCR, "build_pack.py"),
                        bz, REEMP, os.path.join(OUT, "pack.zip")],
                       capture_output=True, text=True)
    _estado["build"] = (r.stdout + r.stderr).strip()
    return redirect("/")


@app.route("/pack.zip")
def servir_pack():
    po = pack_out()
    return send_file(po) if po else ("no hay pack", 404)


@app.route("/send", methods=["POST"])
def send():
    po = pack_out()
    if not po:
        return redirect("/")
    url = f"http://{request.form['ip']}:{PUERTO}/pack.zip"
    r = subprocess.run([sys.executable, os.path.join(SCR, "cloud_send.py"),
                        request.form["did"], request.form["vid"], url, md5_de(po)],
                       capture_output=True, text=True, env=os.environ.copy())
    _estado["send"] = (r.stdout + r.stderr).strip()
    return redirect("/")


if __name__ == "__main__":
    print(f"Abre http://localhost:{PUERTO}  (el robot usará http://{ip_local()}:{PUERTO}/pack.zip)")
    app.run(host="0.0.0.0", port=PUERTO, debug=False)
