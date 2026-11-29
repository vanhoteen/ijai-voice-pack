#!/usr/bin/env python3
"""Envía la acción download-voice (siid 14, aiid 1) a un robot ijai.vacuum A TRAVÉS DE
LA NUBE de Xiaomi (por LAN el robot la ignora; por nube la acepta).

Reutiliza el login de Xiaomi-cloud-tokens-extractor (soporta 2FA y QR). Debes clonarlo
y pasar su ruta con la variable de entorno TOKEN_EXTRACTOR_DIR o con --extractor.

Primero haz login (se guarda una sesión local):
    python3 cloud_send.py --login       # usuario/contraseña (+2FA por correo)
    python3 cloud_send.py --login-qr     # QR con la app Mi Home (evita el 2FA por correo)

Luego envía (login cacheado):
    python3 cloud_send.py DID ID URL MD5
      DID : id numérico del robot en la nube (sácalo con el tokens-extractor)
      ID  : ¡debe ser un idioma reconocido! p.ej. es_ES, en_US, ru_RU. Un id inventado
            se descarga pero el robot lo rechaza al aplicar y revierte al chino.
      URL : http://TU_IP:8000/pack.zip  (sírvelo con http_server.py)
      MD5 : el md5 del zip (lo imprime build_pack.py)

Opciones de entorno: XIAOMI_SERVER (por defecto 'de'), SESSION_FILE.
Credenciales: las escribes tú en el login; NO se guardan. La sesión sí (bórrala al acabar).
"""
import json, os, stat, sys

ARGS = sys.argv[1:]
EXTRACTOR = os.environ.get("TOKEN_EXTRACTOR_DIR")
if "--extractor" in ARGS:
    i = ARGS.index("--extractor")
    EXTRACTOR = ARGS[i + 1]
    del ARGS[i:i + 2]
if not EXTRACTOR or not os.path.isdir(EXTRACTOR):
    sys.exit("Falta el tokens-extractor. Clónalo y pasa su ruta con "
             "TOKEN_EXTRACTOR_DIR=... o --extractor <dir>.\n"
             "  git clone https://github.com/PiotrMachowski/Xiaomi-cloud-tokens-extractor")

sys.argv = ["token_extractor"]
sys.path.insert(0, EXTRACTOR)
import token_extractor as te  # noqa: E402

SERVIDOR = os.environ.get("XIAOMI_SERVER", "de")
SESION = os.environ.get("SESSION_FILE", os.path.expanduser("~/.ijai_cloud_session.json"))


def guardar(c):
    with open(SESION, "w") as f:
        json.dump({"userId": c.userId, "serviceToken": c._serviceToken,
                   "ssecurity": c._ssecurity}, f)
    os.chmod(SESION, stat.S_IRUSR | stat.S_IWUSR)


def cargar(c):
    if not os.path.exists(SESION):
        return False
    d = json.load(open(SESION))
    c.userId, c._serviceToken, c._ssecurity = d["userId"], d["serviceToken"], d["ssecurity"]
    return True


def login_nuevo(metodo):
    c = te.QrCodeXiaomiCloudConnector() if metodo == "qr" else te.PasswordXiaomiCloudConnector()
    print("== Login QR (escanéalo con Mi Home) ==" if metodo == "qr"
          else "== Login (escribe usuario y contraseña) ==")
    if not c.login():
        sys.exit("ERROR: login fallido.")
    guardar(c)
    print("Sesión guardada en", SESION)
    return c


if ARGS and ARGS[0] in ("--login", "--login-qr"):
    login_nuevo("qr" if ARGS[0] == "--login-qr" else "password")
    sys.exit(0)

if ARGS and ARGS[0] == "--setprop":
    # Fija una propiedad MIoT por la nube. Uso: --setprop DID SIID PIID VALOR
    # Ej. localizar/«¡estoy aquí!» (sin limpiar): --setprop DID 4 1 true
    did, siid, piid, val = ARGS[1], int(ARGS[2]), int(ARGS[3]), ARGS[4]
    if val.lower() in ("true", "false"):
        v = val.lower() == "true"
    else:
        try:
            v = int(val)
        except ValueError:
            v = val
    c = te.PasswordXiaomiCloudConnector()
    if not cargar(c):
        sys.exit("Sin sesión; haz --login-qr primero.")
    url = c.get_api_url(SERVIDOR) + "/miotspec/prop/set"
    params = {"data": json.dumps({"params": [{"did": did, "siid": siid,
                                              "piid": piid, "value": v}]})}
    print("Respuesta:", json.dumps(c.execute_api_call_encrypted(url, params), ensure_ascii=False))
    sys.exit(0)

if ARGS and ARGS[0] == "--list":
    # Lista tus dispositivos (DID, nombre, modelo, IP, token) usando la sesión cacheada.
    # Con --vacuums, solo los aspiradores. Imprime JSON.
    solo_vac = "--vacuums" in ARGS
    c = te.PasswordXiaomiCloudConnector()
    if not cargar(c):
        print(json.dumps({"error": "sin sesión; haz --login-qr primero"}))
        sys.exit(0)
    out = []
    try:
        homes = c.get_homes(SERVIDOR)["result"]["homelist"]
        for h in homes:
            devs = c.get_devices(SERVIDOR, h["id"], c.userId)["result"]["device_info"] or []
            for d in devs:
                if solo_vac and "vacuum" not in (d.get("model") or ""):
                    continue
                out.append({"did": d.get("did"), "name": d.get("name"),
                            "model": d.get("model"), "ip": d.get("localip"),
                            "token": d.get("token")})
    except Exception as e:
        print(json.dumps({"error": f"{type(e).__name__}: {e}"}))
        sys.exit(0)
    print(json.dumps(out, ensure_ascii=False))
    sys.exit(0)

if len(ARGS) < 4:
    sys.exit(__doc__)

did, voz_id, url_pack, md5_pack = ARGS[0], ARGS[1], ARGS[2], ARGS[3]
cuerpo = {"params": {"did": did, "siid": 14, "aiid": 1, "in": [voz_id, url_pack, md5_pack]}}
params = {"data": json.dumps(cuerpo)}

c = te.PasswordXiaomiCloudConnector()
if not cargar(c):
    c = login_nuevo("password")
url = c.get_api_url(SERVIDOR) + "/miotspec/action"
print("Enviando download-voice:", cuerpo["params"]["in"])
r = c.execute_api_call_encrypted(url, params)
if r is None:
    print("Sesión caducada, re-login...")
    c = login_nuevo("password")
    r = c.execute_api_call_encrypted(url, params)
print("Respuesta:", json.dumps(r, ensure_ascii=False))
