# Datos para publicar el repo en GitHub

Para quien cree el repositorio (p. ej. otra IA). Nada de esto es sensible.

## Descripción (campo "Description")

> Ponle la voz que quieras a tu aspirador Xiaomi. Probado con el Robot Vacuum-Mop 2S (`ijai.vacuum.v19`). Prepara y envía el pack desde una interfaz local, sin root.

Versión corta (EN):

> Give your Xiaomi robot vacuum a new voice. Tested with the Robot Vacuum-Mop 2S (`ijai.vacuum.v19`). Prepare and send voice packs through a local web interface, without root.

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
