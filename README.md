# Ponle la voz que quieras a tu aspirador Xiaomi

[🇪🇸 Español](README.md) · [🇬🇧 English](README.en.md)

Cambia las voces del Xiaomi Robot Vacuum-Mop 2S (`ijai.vacuum.v19`) sin root.
También puede servir con otros robots Xiaomi/Mijia que usen el chipset `ijai.vacuum`.
Envía la acción oficial `download-voice` a través de la nube de Xiaomi y sirve el pack
`.zip` al robot desde un servidor HTTP local.

> **EN (TL;DR):** Flash custom voice/sound packs onto Xiaomi *ijai.vacuum* robots
> **without root**. It sends the official `download-voice` MIoT action through Xiaomi's
> cloud and serves your pack from a local HTTP server. Bring your own base pack and audio.

## Abrir la interfaz

Abre Terminal. En Mac puedes encontrarla con **⌘ Espacio** y escribiendo «Terminal».
Necesitas Python 3, `ffmpeg` y `zip`. Si usas Homebrew, instala lo que te falte con:

```bash
brew install python ffmpeg zip
```

En Debian o Ubuntu, puedes instalar esos requisitos con `sudo apt install python3 python3-venv ffmpeg zip`.

Copia y pega este bloque completo en Terminal. Descarga el proyecto y prepara el entorno
la primera vez:

```bash
git clone https://github.com/vanhoteen/ijai-voice-pack.git
cd ijai-voice-pack
git clone https://github.com/PiotrMachowski/Xiaomi-cloud-tokens-extractor
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export TOKEN_EXTRACTOR_DIR="$PWD/Xiaomi-cloud-tokens-extractor"
python3 scripts/webui.py
```

Cuando Terminal muestre `http://localhost:8000`, abre esa dirección en Safari o en tu
navegador. Deja Terminal abierta mientras uses la interfaz.

Cada vez que quieras volver a abrir la interfaz, abre Terminal y pega esto. No hace falta repetir la instalación. Si guardaste la carpeta en otro sitio, ajusta la primera línea:

```bash
cd ijai-voice-pack
source .venv/bin/activate
export TOKEN_EXTRACTOR_DIR="$PWD/Xiaomi-cloud-tokens-extractor"
python3 scripts/webui.py
```

## Vídeo y capturas

### Vídeo

[![Ver vídeo de demostración](https://img.youtube.com/vi/O13gwCj7Ff8/hqdefault.jpg)](https://youtu.be/O13gwCj7Ff8)

**Preparar sonidos**

![Pantalla de inicio de sesión y carga de sonidos](docs/screenshots/01-prepara-sonidos.png)

**Elegir las frases que quieres cambiar**

![Lista de frases del aspirador](docs/screenshots/02-frases.png)

**Construir el pack, enviarlo y probar la voz**

![Envío del pack y prueba de voz](docs/screenshots/03-envia-y-prueba.png)

Incluye una **demo 100 % original** (bips astromecánicos sintetizados, sin copyright) en
[`demo/`](demo/). Escúchalos para hacerte una idea del estilo.

---

## ⚠️ Aviso legal

- **No subas audio con copyright** a tu fork (voces de películas, packs de voz oficiales de
  Xiaomi, sonidos de juegos…). Usa solo audio **propio, con licencia o de dominio público**.
- Este proyecto **no incluye** ningún pack base de Xiaomi: tienes que conseguir el tuyo
  (ver más abajo). La demo incluida es generada por código, no contiene material de terceros.
- Úsalo bajo tu responsabilidad. Modificar la voz no toca el firmware, pero nadie te garantiza nada.

---

## Cómo funciona (el truco)

1. Por **Wi-Fi local** el robot **ignora** `download-voice` (devuelve `-9999`). Por la **nube**
   sí la acepta (`code: 0`) y descarga la URL que le pases, **por HTTP plano**, sin verificar
   dominio ni TLS.
2. El pack es un **`.zip`** con los `.mp3` en la raíz (sin carpetas) + un **`md5.ini`** que
   lista el MD5 de cada archivo. MP3 **mono, 48000 Hz, ~128 kbps, sin etiquetas ID3**.
3. El robot comprueba el **MD5 del zip** (se lo pasas tú) y los MD5 internos. **No hay firma.**
4. **Clave que cuesta descubrir:** el *id* de voz que mandas **debe ser un idioma reconocido**
   (`es_ES`, `en_US`, `ru_RU`…). Con un id inventado el robot descarga pero **lo rechaza al
   aplicar y revierte al chino**.
5. Otro detalle: **no reempaquetes el zip desde cero** (el descompresor del robot lo rechaza).
   Parte de una copia del pack base y sustituye solo lo cambiado con `zip`. `build_pack.py`
   ya lo hace así.

---

## Requisitos

- macOS o Linux con **Python 3**, **ffmpeg** y **zip** (Info-ZIP).
- `pip install -r requirements.txt`
- El **[Xiaomi-cloud-tokens-extractor](https://github.com/PiotrMachowski/Xiaomi-cloud-tokens-extractor)**
  (para el login en la nube y para sacar IP/token/DID de tu robot). Clónalo aparte.

```bash
pip install -r requirements.txt
git clone https://github.com/PiotrMachowski/Xiaomi-cloud-tokens-extractor
export TOKEN_EXTRACTOR_DIR="$PWD/Xiaomi-cloud-tokens-extractor"
```

## Datos que necesitas de tu robot

Ejecuta el tokens-extractor: te da la **IP**, el **TOKEN** (control local) y el **DID**
(id numérico en la nube) de tu aspirador, y el **servidor** (de/us/cn…).

## Pack base

Es la *plantilla* con las 91 frases (define los nombres y la estructura). Dos opciones:

- **Crear uno de ejemplo con un clic** (recomendado): botón "Crear pack base de ejemplo" en
  la web, o `python3 scripts/make_base_template.py phrases_ijai_vacuum_v19.tsv base/base.zip`.
  Son **bips sintéticos originales** (sin copyright) con los 91 nombres correctos: funciona
  tal cual y ya suena a dróide.
- **Usar uno oficial** de tu modelo si lo tienes. **No se distribuye aquí** (es audio de
  Xiaomi). Déjalo en `base/tu_pack.zip`.

La lista de frases (con descripción de cuándo suena cada una) está en
[`phrases_ijai_vacuum_v19.tsv`](phrases_ijai_vacuum_v19.tsv) y se ve también en la web.

## Fuentes de sonido

Pon **solo audio que tengas derecho a usar** (propio, con licencia o de dominio público):

- El **generador de bips** incluido (`beep_gen.py`): original, sin copyright.
- Bancos con licencia clara, p. ej. [freesound.org](https://freesound.org) (busca CC0).
- Existen sets de sonidos para dróides en la comunidad de montadores. Como ejemplo de ZIP
  compatible puedes consultar los [sonidos R2-D2 de Printed Droid](https://printed-droid.com/kb/r2d2-sounds/)
  y el [repositorio Astromech-Sounds en GitHub](https://github.com/PrintedDroid/Astromech-Sounds).
  Printed Droid indica que no tiene los derechos de esos MP3. Comprueba los derechos y consigue
  permiso de los titulares antes de usarlos. Este proyecto no incluye ni aloja esos audios.

---

## Interfaz web (recomendada)

Una app **local** en el navegador para hacerlo todo sin tocar la terminal: subir el pack
base, soltar tus audios, construir y enviar al robot. **Todo se queda en tu PC; los audios
que subas no se comparten.**

Usa las banderas de arriba para cambiar la interfaz entre español e inglés.

> **Seguridad:** el panel (sesión, enviar, cerrar sesión) escucha **solo en `127.0.0.1`**:
> nadie más de tu red puede abrirlo ni usar tu sesión. En paralelo, un segundo servidor
> escucha en la red pero sirve **únicamente `/pack.zip`** (puerto `PORT+1`, 8001 por defecto),
> que es lo único que el robot necesita descargar.

Si ya has preparado el proyecto con las instrucciones de arriba, abre la interfaz con:

```bash
cd ijai-voice-pack
source .venv/bin/activate
export TOKEN_EXTRACTOR_DIR="$PWD/Xiaomi-cloud-tokens-extractor"
python3 scripts/webui.py
```

Desde la web: **inicia sesión con QR** (escanea con la app Mi Home), luego elige cómo preparar
los sonidos: **A)** sube un ZIP y la herramienta reparte sus audios entre las 91 frases; **B)**
sube archivos sueltos con el nombre exacto de las frases que quieras sustituir; o **C)** genera
bips sintéticos originales para probar. Después pulsa **Construir pack.zip**, busca el robot,
elige un idioma y pulsa **Enviar al robot**. Para probarlo, usa **Localizar** (dice «¡Estoy aquí!»).

> **Privacidad:** el login se ejecuta **en tu ordenador**. Tus credenciales **no se guardan
> ni se envían a nadie**: solo hablan con los servidores oficiales de Xiaomi para entrar. En
> tu equipo queda solo un token de sesión local, que puedes borrar desde la propia web
> ("Cerrar sesión").

## Uso por terminal

```bash
# 0) Login en la nube una vez (QR evita el 2FA por correo)
python3 scripts/cloud_send.py --login-qr

# 1) Pon tus audios en replacements/ con el nombre EXACTO de cada frase del pack base
#    (cualquier formato). Ej: replacements/11sound_global_clean_start.wav
#    (opcional) reparte una carpeta de bips por sentido:
python3 scripts/map_beeps.py base/tu_pack.zip mis_clips/ replacements/

# 2) Construye el pack (convierte al formato del robot y calcula md5 + size)
python3 scripts/build_pack.py base/tu_pack.zip replacements/ out/pack.zip

# 3) Sírvelo por HTTP en tu PC (misma red que el robot)
python3 scripts/http_server.py out/ 8000

# 4) Envía la orden por la nube (¡usa un id de idioma real!)
python3 scripts/cloud_send.py <DID> es_ES http://<IP_DE_TU_PC>:8000/pack.zip <MD5>

# (opcional) vigila la instalación
python3 scripts/watch_voice.py <IP_ROBOT> <TOKEN>
```

Para **volver a la voz oficial**: cambia el idioma en la app Mi Home (reinstala el oficial).

---

## Generar tu propia demo de bips (sin copyright)

```bash
python3 scripts/beep_gen.py out/mi_beep.wav "una-semilla" 1.5
```

## Créditos

Método documentado a base de ingeniería inversa sobre `ijai.vacuum.v19`. Login en la nube
vía [Xiaomi-cloud-tokens-extractor](https://github.com/PiotrMachowski/Xiaomi-cloud-tokens-extractor).
Licencia [MIT](LICENSE).
