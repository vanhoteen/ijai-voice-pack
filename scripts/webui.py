#!/usr/bin/env python3
"""Interfaz web LOCAL para ijai-voice-pack.

Todo se queda en tu PC: los audios que subas NO se comparten ni salen de tu equipo.

SEGURIDAD: el panel (sesión, enviar, cerrar sesión) escucha SOLO en 127.0.0.1, así que
nadie más en tu red puede abrirlo ni usar tu sesión de Xiaomi. Aparte, un segundo servidor
escucha en la red pero sirve ÚNICAMENTE /pack.zip (lo único que el robot necesita descargar).

Arranque:
    pip install flask
    export TOKEN_EXTRACTOR_DIR=/ruta/a/Xiaomi-cloud-tokens-extractor   # para enviar
    python3 scripts/webui.py                 # abre http://localhost:8000

Login en la nube (una vez, en otra terminal, evita el 2FA por correo):
    python3 scripts/cloud_send.py --login-qr
"""
import json, os, random, shutil, socket, stat, subprocess, sys, tempfile, threading, zipfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from flask import Flask, request, redirect, send_file, Response

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(RAIZ, "base")
REEMP = os.path.join(RAIZ, "replacements")
OUT = os.path.join(RAIZ, "out")
SCR = os.path.join(RAIZ, "scripts")
for d in (BASE, REEMP, OUT):
    os.makedirs(d, exist_ok=True)

TSV_FRASES = os.path.join(RAIZ, "phrases_ijai_vacuum_v19.tsv")
PUERTO = int(os.environ.get("PORT", "8000"))          # panel: SOLO localhost
PUERTO_PACK = int(os.environ.get("PACK_PORT", str(PUERTO + 1)))  # pack.zip: a la red


def descripciones():
    d = {}
    if os.path.exists(TSV_FRASES):
        for linea in open(TSV_FRASES):
            linea = linea.rstrip("\n")
            if not linea or linea.startswith("#") or "\t" not in linea:
                continue
            nombre, desc = linea.split("\t", 1)
            d[os.path.splitext(nombre.strip())[0]] = desc.strip()
    return d
app = Flask(__name__)
_estado = {"build": "", "send": "", "devices": [], "devmsg": ""}
_login = {"state": "idle", "qr": None, "msg": ""}
SESION = os.environ.get("SESSION_FILE", os.path.expanduser("~/.ijai_cloud_session.json"))


def sesion_activa():
    return os.path.exists(SESION)


def _import_te():
    extractor = os.environ.get("TOKEN_EXTRACTOR_DIR")
    if not extractor or not os.path.isdir(extractor):
        return None
    guardado = sys.argv
    sys.argv = ["token_extractor"]
    if extractor not in sys.path:
        sys.path.insert(0, extractor)
    try:
        import token_extractor as te
        return te
    finally:
        sys.argv = guardado


def guardar_sesion(c):
    with open(SESION, "w") as f:
        json.dump({"userId": c.userId, "serviceToken": c._serviceToken,
                   "ssecurity": c._ssecurity}, f)
    os.chmod(SESION, stat.S_IRUSR | stat.S_IWUSR)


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
.lang{text-align:right;font-size:14px}.lang a{color:#9ad;margin-left:12px}
button{background:#3b82f6;color:#fff;border:0;border-radius:7px;padding:9px 14px;cursor:pointer;font-size:14px}
button.sec{background:#374151}input,select{background:#0f1115;color:#e6e6e6;border:1px solid #333;border-radius:6px;padding:7px}
code{background:#0b0d11;padding:2px 6px;border-radius:4px}
.pill{display:inline-block;background:#222;border-radius:12px;padding:2px 9px;margin:2px;font-size:12px}
.pill.m{background:#14361f;color:#7dd787}table{width:100%;border-collapse:collapse;font-size:13px}
td{border-bottom:1px solid #222;padding:4px}</style>"""


TR_EN = {
    "Ponle la voz que quieras a tu aspirador Xiaomi": "Make your Xiaomi vacuum speak with your own sounds",
    "Probado con Xiaomi Robot Vacuum-Mop 2S (`ijai.vacuum.v19`). ": "Tested with the Xiaomi Robot Vacuum-Mop 2S (`ijai.vacuum.v19`). ",
    "Todo se queda en tu PC: los audios que subas ": "Your files stay on your computer. Audio you upload ",
    "no se comparten": "is not shared",
    " ni salen de tu equipo.": " or sent anywhere.",
    "0 · Cuenta Xiaomi (login)": "0 · Xiaomi account (sign-in)",
    "🔒 El login se ejecuta ": "🔒 Sign-in runs ",
    "en tu ordenador": "on your computer",
    ". Tus credenciales ": ". Your password ",
    "no se guardan ni se envían a nadie": "is not saved or sent to anyone",
    ": solo hablan con los servidores oficiales ": ". The app only talks to Xiaomi's official servers ",
    "de Xiaomi para entrar. En tu equipo queda únicamente un token de sesión local ": "to sign you in. A local session token stays on your computer ",
    "que puedes borrar desde aquí cuando quieras.": "and you can delete it here at any time.",
    "1 · Pack base": "1 · Base pack", "2 · Tus sonidos": "2 · Your sounds",
    "3 · Construir pack": "3 · Build pack", "4 · Enviar al robot": "4 · Send to robot",
    "5 · Probar voz": "5 · Try the voice",
    "Falta el pack base.": "The base pack is missing.",
    " Puedes crear uno de ejemplo ": " You can make an example pack ",
    "(bips sintéticos originales, sin copyright) con un clic:": "(original beeps made with code) with one click:",
    "Crear pack base de ejemplo": "Create example base pack", "o subir el tuyo": "or upload yours",
    "Cargado:": "Loaded:", "frases": "sounds", "Pack base de ejemplo creado ✓": "Example base pack created ✓",
    "Flujo fácil: 1) inicia sesión, 2) añade sonidos, ": "Quick steps: 1) sign in, 2) add sounds, ",
    "3) construye ": "3) build ", " y 4) envíalo al robot.": " and 4) send it to your robot.",
    "A) Usar un ZIP de sonidos (lo más fácil)": "A) Use a sound ZIP (the easiest way)",
    "reparte automáticamente sus audios entre las 91 frases. Después ve a ": "spreads its audio across the 91 sounds. Then go to ",
    "Como ejemplos externos puedes consultar los ": "For examples, see the ",
    "sonidos de R2-D2 de Printed Droid": "Printed Droid R2-D2 sounds", " y su ": " and its ",
    "repositorio en GitHub": "GitHub repository",
    "La página indica que quien los publica no tiene los derechos ": "The site says it does not own the rights to ",
    "de los MP3: comprueba los derechos y consigue permiso antes de usarlos. No se incluyen ": "the MP3 files. Check the rights and get permission before using them. They are not included ",
    "ni se descargan desde esta herramienta.": "or downloaded by this app.",
    "Subir ZIP y repartir": "Upload ZIP and spread sounds",
    "B) Sustituir sonidos concretos": "B) Replace specific sounds",
    "sube archivos sueltos ": "upload individual files ",
    "con el nombre EXACTO de cada frase (de las 91) para personalizar solo esas frases.": "with the EXACT name of each sound (out of 91) to replace only those sounds.",
    "C) Probar sin buscar audios": "C) Try it without finding audio",
    "genera bips sintéticos originales con ": "make original beeps with ",
    "Añadir sueltos": "Add files", "Reemplazadas:": "Replaced:",
    "(pasa el ratón para ver qué dice cada una)": "(hover to see what each sound says)",
    "frase (nombre de archivo)": "sound (file name)", "cuándo suena": "when it plays",
    "Vaciar mis audios": "Remove my audio", "Construir pack.zip": "Build pack.zip", "Listo: ": "Ready: ",
    "Sesión iniciada (paso 0) ✓": "Signed in (step 0) ✓", "Primero inicia sesión en el paso 0.": "Sign in in step 0 first.",
    "Buscar mis robots": "Find my robots", "pulsa «Buscar mis robots»": "click “Find my robots”",
    "Idioma a sustituir ": "Language to replace ",
    "Tu pack ocupa el ": "Your pack replaces the official voice for that ",
    "hueco de ese idioma": "language", " oficial. Elige uno ": ". Choose one ",
    "que <b>no uses</b> (p. ej. Ruso) para no perder el tuyo; luego, para oír tu voz, ": "you do <b>not use</b> (for example, Russian) so you keep your current voice. To hear your sounds, ",
    "cambia el robot a ese idioma en la app Mi Home.": "choose that language for your robot in the Mi Home app.",
    " (Si eliges el que ya usas, la oyes directamente pero pierdes la voz oficial, recuperable.) Debe ser un idioma real, no inventado.": " (If you choose your current language, you hear the new sounds right away, but lose the official voice until you restore it.) Use a real language, not a made-up one.",
    "IP de este PC (detectada; cámbiala solo si el robot ": "This computer's IP address (detected; change it only if the robot ",
    "no la alcanza): ": "cannot reach it): ", "→ el robot descargará de ": "→ the robot will download from ",
    " El PC y el robot deben estar en la misma red.": " Your computer and robot must be on the same network.",
    "«Localizar» hace que el robot diga ": "“Locate” makes the robot say ",
    " sin limpiar ni moverse (es el único sonido que se puede disparar a demanda). ": " without cleaning or moving. This is the only sound you can play on demand. ",
    "El resto de frases solo suenan en su evento.": "Other sounds only play when their event happens.",
    "🔊 Localizar (probar voz)": "🔊 Locate (try the voice)", "Robot ": "Robot ", "DID robot ": "Robot DID ",
    "Falta TOKEN_EXTRACTOR_DIR para el login.": "TOKEN_EXTRACTOR_DIR is missing. The app needs it to sign in.",
    "Falta TOKEN_EXTRACTOR_DIR": "TOKEN_EXTRACTOR_DIR is missing",
    "Falta <code>TOKEN_EXTRACTOR_DIR</code> (ruta del tokens-extractor) para poder enviar. Arranca con esa variable de entorno.": "<code>TOKEN_EXTRACTOR_DIR</code> (tokens extractor folder) is missing. Set it before starting the app to send a pack.",
    "No se pudo generar el QR.": "Could not create the QR code.", "Esperando a que escanees el QR…": "Waiting for you to scan the QR code…",
    "Sesión activa ✓": "Signed in ✓", "Volver a iniciar sesión": "Sign in again",
    "Cerrar sesión (borra el token)": "Sign out (delete token)", "Iniciar sesión con QR": "Sign in with QR code",
    "Escanea este QR con la app ": "Scan this QR code with the ",
    " (perfil → escanear):": " app (Profile → Scan):",
    "Login no completado (caducó el QR).": "Sign-in failed. The QR code expired.",
    "Empieza limpieza programada": "Scheduled cleaning starts",
    "Empieza limpieza de zona programada": "Scheduled area cleaning starts",
    "Empieza barrido y fregado programado": "Scheduled vacuuming and mopping starts",
    "Empieza barrido y fregado de zona programado": "Scheduled area vacuuming and mopping starts",
    "Empieza barrido y fregado": "Vacuuming and mopping starts",
    "Empieza barrido y fregado de esquinas": "Corner vacuuming and mopping starts",
    "Empieza barrido y fregado de zona": "Area vacuuming and mopping starts",
    "Empieza barrido y fregado de un punto": "Spot vacuuming and mopping starts",
    "Empieza a limpiar": "Cleaning starts",
    "Empieza limpieza de esquinas": "Corner cleaning starts",
    "Empieza limpieza de zona": "Area cleaning starts",
    "Empieza limpieza de un punto": "Spot cleaning starts",
    "Empieza a crear el mapa": "Mapping starts",
    "Mapa creado, vuelvo a la base": "Map created. Returning to the dock",
    "Reanudo el barrido": "Resuming vacuuming",
    "Reanudo barrido y fregado": "Resuming vacuuming and mopping",
    "En pausa": "Paused",
    "Limpieza terminada, vuelvo a la base": "Cleaning done. Returning to the dock",
    "Barrido y fregado terminado, vuelvo a la base": "Vacuuming and mopping done. Returning to the dock",
    "Batería baja, vuelvo a cargar": "Battery low. Returning to charge",
    "Vuelvo a la base a cargar": "Returning to the dock to charge",
    "Cancelo la vuelta a la base": "Canceling return to the dock",
    "Cargando": "Charging",
    "Batería cargada, reanudo la limpieza": "Battery charged. Resuming cleaning",
    "Batería cargada, reanudo barrido y fregado": "Battery charged. Resuming vacuuming and mopping",
    "Apagando": "Shutting down", "Encendiendo": "Starting up",
    "Depósito de polvo retirado": "Dust bin removed", "Depósito de agua retirado": "Water tank removed",
    "Depósito de polvo colocado": "Dust bin installed", "Depósito de agua colocado": "Water tank installed",
    "Restableciendo de fábrica": "Resetting to factory settings",
    "Ajustes de fábrica restaurados": "Factory settings restored",
    "Restaurando ajustes de fábrica": "Restoring factory settings",
    "Reiniciando ajustes de red": "Resetting network settings",
    "Conectando a la red": "Connecting to the network", "Conectado a la red": "Connected to the network",
    "¡Estoy aquí!": "I'm here!",
    "Mantén el botón para reiniciar tras calibrar": "Hold the button to restart after setup",
    "Asegura el depósito de agua": "Secure the water tank",
    "Coloca el depósito de polvo o de agua": "Install the dust bin or water tank",
    "Batería baja, llévame a la base": "Battery low. Send me to the dock",
    "Ponme en suelo llano para empezar": "Place me on a flat floor to start",
    "Batería baja, cárgame": "Battery low. Please charge me",
    "Sácame de la base para apagar": "Remove me from the dock to turn me off",
    "Batería baja, necesito cargar más": "Battery low. I need more charge",
    "Actualizando, prueba más tarde": "Updating. Try again later",
    "Reubicación correcta, sigo limpiando": "Location found. Resuming cleaning",
    "Limpia el sensor del radar": "Clean the radar sensor",
    "Limpia los sensores anticaída": "Clean the cliff sensors",
    "Revisa y limpia el parachoques": "Check and clean the bumper",
    "Estoy atascado, muéveme de sitio": "I'm stuck. Move me somewhere else",
    "Cargando, recuerda limpiar el depósito": "Charging. Remember to clean the bin",
    "Llévame a la base a cargar": "Send me to the dock to charge",
    "Demasiado tiempo en espera, me apago": "Idle too long. Shutting down",
    "Batería baja, me apago": "Battery low. Shutting down",
    "Pauso la creación del mapa": "Pausing map creation",
    "Reanudo la creación del mapa": "Resuming map creation",
    "Creando el mapa": "Creating the map",
    "Empieza fregado programado": "Scheduled mopping starts",
    "Empieza fregado de zona programado": "Scheduled area mopping starts",
    "Empieza a fregar": "Mopping starts",
    "Empieza fregado de esquinas": "Corner mopping starts",
    "Empieza fregado de zona": "Area mopping starts",
    "Empieza fregado de un punto": "Spot mopping starts",
    "Reanudo el fregado": "Resuming mopping", "Fregado en pausa": "Mopping paused",
    "Fregado terminado, vuelvo a la base": "Mopping done. Returning to the dock",
    "Batería cargada, reanudo el fregado": "Battery charged. Resuming mopping",
    "Actualiza con al menos 30% de batería": "Charge the battery to at least 30% before updating",
    "Actualización correcta": "Update complete",
    "Empieza limpieza personalizada programada": "Scheduled custom cleaning starts",
    "Empieza limpieza personalizada": "Custom cleaning starts",
    "Saliendo del modo de actualización": "Leaving update mode",
    "Actualizando firmware, 5-10 minutos": "Updating firmware. This takes 5–10 minutes",
    "Saliendo de la configuración de red": "Leaving network setup",
    "Batería cargada, reanudo el mapa": "Battery charged. Resuming the map",
    "Cargando, limpia el depósito de polvo y agua": "Charging. Clean the dust bin and water tank",
    "Ubicándome, espera": "Finding my location. Please wait",
    "Ubicación correcta": "Location found",
    "Depósito de agua suelto, recolócalo": "Water tank is loose. Refit it",
    "Zona prohibida detectada, muéveme y reinicia": "No-go zone found. Move me and restart",
    "Primera limpieza: empieza desde la base": "First clean: start from the dock",
    "No llegué al punto, limpieza incompleta": "Could not reach the spot. Cleaning incomplete",
    "No alcancé algunas zonas, limpieza incompleta": "Could not reach some areas. Cleaning incomplete",
    "Fallo al ubicarme": "Could not find my location",
    "El mapa cambió, rehago el mapa": "Map changed. Rebuilding it",
    "Fallo al actualizar, reinténtalo": "Update failed. Try again",
    "Restablecer de fábrica": "Reset to factory settings",
}


def pagina(lang="es"):
    bz = base_zip()
    frases = frases_base()
    reemp = set(os.path.splitext(f)[0] for f in os.listdir(REEMP)
                if not f.startswith("."))
    po = pack_out()
    ip = ip_local()
    h = [CSS, "<nav class='lang'><a href='/?lang=es'>🇪🇸 Español</a><a href='/?lang=en'>🇬🇧 English</a></nav>",
         "<h1>Ponle la voz que quieras a tu aspirador Xiaomi</h1>",
         "<p class='muted'>Probado con Xiaomi Robot Vacuum-Mop 2S (`ijai.vacuum.v19`). "
         "Todo se queda en tu PC: los audios que subas <b>no se comparten</b> ni salen de tu equipo.</p>"]

    # 0. Cuenta / login
    extractor0 = os.environ.get("TOKEN_EXTRACTOR_DIR", "")
    h.append("<div class='card'><h2>0 · Cuenta Xiaomi (login)</h2>")
    h.append("<p class='muted'>🔒 El login se ejecuta <b>en tu ordenador</b>. Tus credenciales "
             "<b>no se guardan ni se envían a nadie</b>: solo hablan con los servidores oficiales "
             "de Xiaomi para entrar. En tu equipo queda únicamente un token de sesión local "
             "que puedes borrar desde aquí cuando quieras.</p>")
    if not extractor0:
        h.append("<p class='warn'>Falta <code>TOKEN_EXTRACTOR_DIR</code> para el login.</p>")
    elif _login["state"] == "pending":
        h.append("<p>Escanea este QR con la app <b>Mi Home</b> (perfil → escanear):</p>")
        h.append("<img src='/qr.png' width=220 style='background:#fff;padding:8px;border-radius:8px'>")
        h.append("<meta http-equiv=refresh content=3>")
        h.append(f"<p class='muted'>{_login['msg']}</p>")
    elif sesion_activa():
        h.append("<p class='ok'>Sesión activa ✓</p>"
                 "<form method=post action=/login_start style='display:inline'>"
                 "<button class=sec>Volver a iniciar sesión</button></form> "
                 "<form method=post action=/logout style='display:inline'>"
                 "<button class=sec>Cerrar sesión (borra el token)</button></form>")
    else:
        h.append("<form method=post action=/login_start>"
                 "<button>Iniciar sesión con QR</button></form>")
        if _login["state"] == "error":
            h.append(f"<p class='warn'>{_login['msg']}</p>")
    h.append("</div>")

    # 1. Pack base
    h.append("<div class='card'><h2>1 · Pack base</h2>")
    if bz:
        h.append(f"Cargado: <code>{os.path.basename(bz)}</code> · {len(frases)} frases <span class='ok'>✓</span>")
    else:
        h.append("<span class='warn'>Falta el pack base.</span> Puedes crear uno de ejemplo "
                 "(bips sintéticos originales, sin copyright) con un clic:")
    h.append("<div style='margin-top:8px'>"
             "<form method=post action=/make_base style='display:inline'>"
             "<button>✨ Crear pack base de ejemplo</button></form> "
             "<form method=post action=/upload_base enctype=multipart/form-data style='display:inline'>"
             "<input type=file name=f accept=.zip required> <button class=sec>o subir el tuyo</button></form></div>")
    if _estado.get("basemsg"):
        h.append(f"<p class='muted'>{_estado['basemsg']}</p>")
    h.append("</div>")

    # 2. Audios
    h.append("<div class='card'><h2>2 · Tus sonidos</h2>")
    h.append("<p class='muted'>Flujo fácil: 1) inicia sesión, 2) añade sonidos, "
             "3) construye <code>pack.zip</code> y 4) envíalo al robot.</p>")
    h.append("<p><b>A) Usar un ZIP de sonidos (lo más fácil)</b>: elige un ZIP y la herramienta "
             "reparte automáticamente sus audios entre las 91 frases. Después ve a "
             "<b>3 · Construir pack</b> y luego a <b>4 · Enviar al robot</b>. "
             "Como ejemplos externos puedes consultar los <a href='https://printed-droid.com/kb/r2d2-sounds/' "
             "target='_blank' rel='noopener'>sonidos de R2-D2 de Printed Droid</a> y su "
             "<a href='https://github.com/PrintedDroid/Astromech-Sounds' target='_blank' rel='noopener'>" 
             "repositorio en GitHub</a>. La página indica que quien los publica no tiene los derechos "
             "de los MP3: comprueba los derechos y consigue permiso antes de usarlos. No se incluyen "
             "ni se descargan desde esta herramienta.</p>"
             "<form method=post action=/upload_zip enctype=multipart/form-data>"
             "<input type=file name=f accept=.zip required> <button class=sec>Subir ZIP y repartir</button></form>")
    h.append("<p style='margin-top:10px'><b>B) Sustituir sonidos concretos</b>: sube archivos sueltos "
             "con el nombre EXACTO de cada frase (de las 91) para personalizar solo esas frases.</p>"
             "<p><b>C) Probar sin buscar audios</b>: genera bips sintéticos originales con "
             "<code>beep_gen.py</code>.</p>"
             "<form method=post action=/upload_audio enctype=multipart/form-data>"
             "<input type=file name=f multiple required> <button class=sec>Añadir sueltos</button></form>")
    if frases:
        desc = descripciones()
        hechas = sum(1 for n in frases if os.path.splitext(n)[0] in reemp)
        h.append(f"<p style='margin-top:10px'>Reemplazadas: <b>{hechas}</b> / {len(frases)} "
                 "<span class='muted'>(pasa el ratón para ver qué dice cada una)</span></p>")
        h.append("<table><tr><td><b>frase (nombre de archivo)</b></td><td><b>cuándo suena</b></td></tr>")
        for n in frases:
            base = os.path.splitext(n)[0]
            marca = "✅ " if base in reemp else ""
            h.append(f"<tr><td title='{n}'>{marca}<code>{base}</code></td>"
                     f"<td class='muted'>{desc.get(base, '')}</td></tr>")
        h.append("</table>")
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
    extractor = os.environ.get("TOKEN_EXTRACTOR_DIR", "")
    h.append("<div class='card'><h2>4 · Enviar al robot</h2>")
    if not extractor:
        h.append("<p class='warn'>Falta <code>TOKEN_EXTRACTOR_DIR</code> (ruta del tokens-extractor) "
                 "para poder enviar. Arranca con esa variable de entorno.</p>")
    if sesion_activa():
        h.append("<p class='muted'>Sesión iniciada (paso 0) ✓</p>")
    else:
        h.append("<p class='warn'>Primero inicia sesión en el paso 0.</p>")
    # Elegir robot de una lista (DID automático)
    h.append("<form method=post action=/devices style='display:inline'>"
             "<button class=sec " + ("" if extractor else "disabled") + ">🔄 Buscar mis robots</button></form>")
    if _estado["devmsg"]:
        h.append(f" <span class='muted'>{_estado['devmsg']}</span>")
    devs = _estado["devices"]
    h.append("<form method=post action=/send style='margin-top:10px'>")
    if devs:
        h.append("Robot <select name=did>")
        for d in devs:
            h.append(f"<option value='{d['did']}'>{d.get('name','?')} · {d.get('model','')} "
                     f"(DID {d['did']})</option>")
        h.append("</select> ")
    else:
        h.append("DID robot <input name=did placeholder='pulsa «Buscar mis robots»' required> ")
    h.append("Idioma a sustituir <select name=vid>"
             "<option>ru_RU</option><option>es_ES</option><option>en_US</option>"
             "<option>it_IT</option><option>fr_FR</option><option>de_DE</option></select> "
             + (f"<button " + ("" if (po and extractor) else "disabled") + ">Enviar al robot</button>"))
    h.append("<p class='muted'>Tu pack ocupa el <b>hueco de ese idioma</b> oficial. Elige uno "
             "que <b>no uses</b> (p. ej. Ruso) para no perder el tuyo; luego, para oír tu voz, "
             "cambia el robot a ese idioma en la app Mi Home. (Si eliges el que ya usas, la oyes "
             "directamente pero pierdes la voz oficial, recuperable.) Debe ser un idioma real, "
             "no inventado.</p>")
    h.append(f"<p style='margin-top:8px'>IP de este PC (detectada; cámbiala solo si el robot "
             f"no la alcanza): <input name=ip value='{ip}' size=15> "
             f"<span class='muted'>→ el robot descargará de <code>http://{ip}:{PUERTO_PACK}/pack.zip</code>. "
             "El PC y el robot deben estar en la misma red.</span></p></form>")
    if _estado["send"]:
        h.append(f"<pre class='muted'>{_estado['send']}</pre>")
    h.append("</div>")

    # 5. Probar voz (sin limpiar)
    h.append("<div class='card'><h2>5 · Probar voz</h2>")
    h.append("<p class='muted'>«Localizar» hace que el robot diga <b>«¡Estoy aquí!»</b> sin "
             "limpiar ni moverse (es el único sonido que se puede disparar a demanda). "
             "El resto de frases solo suenan en su evento.</p>")
    h.append("<form method=post action=/test>")
    if devs:
        h.append("Robot <select name=did>")
        for d in devs:
            h.append(f"<option value='{d['did']}'>{d.get('name','?')} (DID {d['did']})</option>")
        h.append("</select> ")
    else:
        h.append("DID <input name=did placeholder='pulsa «Buscar mis robots»' required> ")
    h.append("<button " + ("" if extractor else "disabled") + ">🔊 Localizar (probar voz)</button></form>")
    if _estado.get("testmsg"):
        h.append(f"<pre class='muted'>{_estado['testmsg']}</pre>")
    h.append("</div>")
    page = "\n".join(h)
    if lang == "en":
        for es, en in TR_EN.items():
            page = page.replace(es, en)
    return page


@app.route("/")
def index():
    lang = request.args.get("lang", request.cookies.get("ijai_lang", "es"))
    if lang not in ("es", "en"):
        lang = "es"
    response = Response(pagina(lang), mimetype="text/html")
    response.set_cookie("ijai_lang", lang, samesite="Lax")
    return response


@app.route("/test", methods=["POST"])
def test():
    did = request.form.get("did", "").strip()
    if did:
        r = subprocess.run([sys.executable, os.path.join(SCR, "cloud_send.py"),
                            "--setprop", did, "4", "1", "true"],
                           capture_output=True, text=True, env=os.environ.copy())
        _estado["testmsg"] = (r.stdout + r.stderr).strip()
    return redirect("/")


@app.route("/make_base", methods=["POST"])
def make_base():
    r = subprocess.run([sys.executable, os.path.join(SCR, "make_base_template.py"),
                        TSV_FRASES, os.path.join(BASE, "base.zip")],
                       capture_output=True, text=True)
    _estado["basemsg"] = ("Pack base de ejemplo creado ✓"
                          if os.path.exists(os.path.join(BASE, "base.zip"))
                          else "Error: " + (r.stdout + r.stderr)[-200:])
    return redirect("/")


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


class SoloPack(BaseHTTPRequestHandler):
    """Servidor mínimo expuesto a la red: solo entrega /pack.zip, nada más."""
    def do_GET(self):
        ruta = self.path.split("?", 1)[0]
        if ruta == "/pack.zip":
            po = pack_out()
            if po:
                self.send_response(200)
                self.send_header("Content-Type", "application/zip")
                self.send_header("Content-Length", str(os.path.getsize(po)))
                self.end_headers()
                with open(po, "rb") as fh:
                    shutil.copyfileobj(fh, self.wfile)
                return
        self.send_response(404)
        self.end_headers()

    def log_message(self, *a):
        pass


def arrancar_servidor_pack():
    srv = HTTPServer(("0.0.0.0", PUERTO_PACK), SoloPack)
    threading.Thread(target=srv.serve_forever, daemon=True).start()


@app.route("/login_start", methods=["POST"])
def login_start():
    te = _import_te()
    if te is None:
        _login.update(state="error", msg="Falta TOKEN_EXTRACTOR_DIR")
        return redirect("/")
    c = te.QrCodeXiaomiCloudConnector()
    try:
        if not c.login_step_1():
            _login.update(state="error", msg="No se pudo generar el QR.")
            return redirect("/")
        img = c._session.get(c._qr_image_url).content
    except Exception as e:
        _login.update(state="error", msg=f"{type(e).__name__}: {e}")
        return redirect("/")
    _login.update(state="pending", qr=img, msg="Esperando a que escanees el QR…")

    def run():
        try:
            if c.login_step_3() and c.login_step_4():
                guardar_sesion(c)
                _login.update(state="done", qr=None, msg="Sesión iniciada ✓")
            else:
                _login.update(state="error", qr=None, msg="Login no completado (caducó el QR).")
        except Exception as e:
            _login.update(state="error", qr=None, msg=f"{type(e).__name__}: {e}")

    threading.Thread(target=run, daemon=True).start()
    return redirect("/")


@app.route("/qr.png")
def qr_png():
    if _login["qr"]:
        return Response(_login["qr"], mimetype="image/png")
    return ("", 404)


@app.route("/logout", methods=["POST"])
def logout():
    if os.path.exists(SESION):
        os.remove(SESION)
    _login.update(state="idle", qr=None, msg="")
    _estado["devices"] = []
    return redirect("/")


@app.route("/devices", methods=["POST"])
def devices():
    r = subprocess.run([sys.executable, os.path.join(SCR, "cloud_send.py"),
                        "--list", "--vacuums"], capture_output=True, text=True,
                       env=os.environ.copy())
    try:
        d = json.loads((r.stdout or "").strip().splitlines()[-1])
    except Exception:
        d = {"error": (r.stdout + r.stderr)[:200]}
    if isinstance(d, list):
        _estado["devices"] = d
        _estado["devmsg"] = f"{len(d)} robot(s) encontrados." if d else "sin aspiradores."
    else:
        _estado["devices"] = []
        _estado["devmsg"] = d.get("error", "error") + " (¿has hecho --login-qr?)"
    return redirect("/")


@app.route("/upload_zip", methods=["POST"])
def upload_zip():
    """Reparte los audios de un ZIP entre las frases del pack base (round-robin).
    Si aún no hay pack base, crea uno de ejemplo automáticamente."""
    if not base_zip():
        subprocess.run([sys.executable, os.path.join(SCR, "make_base_template.py"),
                        TSV_FRASES, os.path.join(BASE, "base.zip")],
                       capture_output=True, text=True)
        _estado["basemsg"] = "Pack base de ejemplo creado automáticamente ✓"
    frases = frases_base()
    if not frases:
        _estado["build"] = "No se pudo preparar el pack base."
        return redirect("/")
    f = request.files["f"]
    tmp = tempfile.mkdtemp(prefix="zip_")
    try:
        zp = os.path.join(tmp, "in.zip")
        f.save(zp)
        ex = os.path.join(tmp, "ex")
        with zipfile.ZipFile(zp) as z:
            z.extractall(ex)
        clips = []
        for raiz, _, files in os.walk(ex):
            for n in files:
                if n.lower().endswith((".mp3", ".wav", ".ogg", ".flac", ".m4a", ".aac", ".aiff")):
                    clips.append(os.path.join(raiz, n))
        clips.sort()
        random.Random("reparto").shuffle(clips)
        if not clips:
            _estado["build"] = "El ZIP no tenía audios reconocibles."
            return redirect("/")
        for f2 in os.listdir(REEMP):
            if not f2.startswith("."):
                os.remove(os.path.join(REEMP, f2))
        for i, frase in enumerate(frases):
            src = clips[i % len(clips)]
            ext = os.path.splitext(src)[1]
            shutil.copy2(src, os.path.join(REEMP, os.path.splitext(frase)[0] + ext))
        _estado["build"] = f"Repartidos {len(clips)} sonidos entre {len(frases)} frases."
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return redirect("/")


@app.route("/send", methods=["POST"])
def send():
    po = pack_out()
    if not po:
        return redirect("/")
    url = f"http://{request.form['ip']}:{PUERTO_PACK}/pack.zip"
    r = subprocess.run([sys.executable, os.path.join(SCR, "cloud_send.py"),
                        request.form["did"], request.form["vid"], url, md5_de(po)],
                       capture_output=True, text=True, env=os.environ.copy())
    _estado["send"] = (r.stdout + r.stderr).strip()
    return redirect("/")


if __name__ == "__main__":
    arrancar_servidor_pack()
    print(f"Panel (solo este PC):  http://localhost:{PUERTO}")
    print(f"El robot descargará:   http://{ip_local()}:{PUERTO_PACK}/pack.zip  (solo sirve el pack)")
    app.run(host="127.0.0.1", port=PUERTO, debug=False)
