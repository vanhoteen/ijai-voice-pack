#!/usr/bin/env python3
"""Vigila el estado de la voz del robot (siid 14, aiid 2) y muestra los cambios: idioma
objetivo/actual, estado de descarga y progreso. Útil para ver si la instalación funciona.

Uso: python3 watch_voice.py IP TOKEN [SEGUNDOS]   (por defecto 600 s)

IP y TOKEN del robot: sácalos con el Xiaomi-cloud-tokens-extractor / python-miio.
Requiere python-miio instalado.
"""
import datetime, sys, time
from miio import Device

ip, token = sys.argv[1], sys.argv[2]
dur = int(sys.argv[3]) if len(sys.argv) > 3 else 600
d = Device(ip, token, timeout=10)
d.retry_count = 2
ultimo = None
fin = time.time() + dur
while time.time() < fin:
    try:
        o = {x["piid"]: x["value"]
             for x in d.send("action", {"did": "s", "siid": 14, "aiid": 2, "in": []})["out"]}
        estado = f"target={o[1]} cur={o[2]} status={o[3]} progreso={o[4]}%"
        if estado != ultimo:
            print(f"[{datetime.datetime.now():%H:%M:%S}] {estado}", flush=True)
            ultimo = estado
    except Exception as e:
        print(f"[{datetime.datetime.now():%H:%M:%S}] (sin respuesta: {type(e).__name__})",
              flush=True)
    time.sleep(3)
