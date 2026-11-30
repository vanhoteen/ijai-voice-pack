# Datos para publicar el repo en GitHub

Para quien cree el repositorio (p. ej. otra IA). Nada de esto es sensible.

## Descripción (campo "Description")

> Cambia las voces del Xiaomi Robot Vacuum-Mop 2S (`ijai.vacuum.v19`) sin root. Prepara el pack desde una interfaz local y envíalo al robot por la nube de Xiaomi.

Versión corta (EN):

> Change the voice on the Xiaomi Robot Vacuum-Mop 2S (`ijai.vacuum.v19`) without root. Prepare and send the pack through a local web interface.

## Topics

```
xiaomi
mijia
robot-vacuum
vacuum
miio
miot
custom-voice
no-root
ijai
home-automation
```

## Notas al publicar

- NO renombra falta: `ijai-voice-pack` está bien. Con la descripción y los topics es
  localizable buscando "Xiaomi vacuum custom voice".
- Autor de los commits: `David Villarejo <43113270+vanhoteen@users.noreply.github.com>`
  (noreply personal de GitHub, ya aplicado a todo el historial).
- Antes de `git push`: confirmar que `base/`, `replacements/` y `out/` van vacías (solo
  `.gitkeep`) y que no se ha colado ningún `*session*.json` ni `tokens*.txt`.
