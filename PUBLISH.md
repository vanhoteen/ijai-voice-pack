# Datos para publicar el repo en GitHub

Para quien cree el repositorio (p. ej. otra IA). Nada de esto es sensible.

## Descripción (campo "Description")

> Pon voces/sonidos personalizados en robots aspiradores Xiaomi/Mijia (chipset ijai.vacuum, p. ej. Robot Vacuum-Mop 2S) sin rootear. Manda la acción oficial download-voice por la nube y sirve el pack desde un servidor HTTP local. Incluye interfaz web y demo de bips originales.

Versión corta (EN):

> Flash custom voice/sound packs onto Xiaomi/Mijia *ijai.vacuum* robot vacuums without root. Local web UI included.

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
