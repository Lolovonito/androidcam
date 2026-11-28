# Contribuir a AndroidCam

¡Gracias por tu interés en mejorar **AndroidCam**!

## Cómo empezar

1. Haz un fork del repositorio y clona tu copia:
   ```bash
   git clone https://github.com/Lolovonito/androidcam.git
   cd androidcam
   ```
2. Crea un entorno virtual e instala las dependencias de desarrollo:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. Ejecuta la aplicación directamente desde el código fuente:
   ```bash
   python androidcam.py
   ```

## Convenciones

- Mantén `androidcam.py` compatible con **Linux** y **Windows** (protege imports específicos de plataforma como `fcntl` con `if os.name != "nt":`).
- No agregues binarios compilados (`scrcpy`, `adb`, `.exe`, `.tar.gz`, `.zip`) al historial de Git; estos pertenecen a los artefactos de GitHub Releases.
- Mantén sincronizadas las copias en `linux/AndroidCam.py` y `windows/AndroidCam.py` cuando modifiques `androidcam.py`.
- Antes de abrir un Pull Request, verifica sintaxis y flujo básico:
  ```bash
  python -m py_compile androidcam.py
  ```

## Reportar errores

Al abrir un Issue incluye:
- Sistema operativo, versión del kernel (en Linux: `uname -r`) y entorno gráfico (Wayland/X11).
- Versión de Android y modelo del teléfono.
- Aplicación donde falla (Zoom, Firefox, Chromium, Cámara GNOME, OBS, etc.).
- El registro copiado desde el panel **Registro** de AndroidCam (y en Linux la salida de `v4l2-ctl --list-devices` y `wpctl status`).
