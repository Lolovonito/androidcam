# Changelog

Todos los cambios relevantes de **AndroidCam** se documentan en este archivo.

## [1.1.0] - 2026-11-27

### Añadido
- **Salida dual simultánea en Linux (V4L2 `YUYV` + PipeWire nativo):**
  - `scrcpy` envía el video sin latencia al nodo interno `/dev/video11`.
  - Un puente GStreamer (`gst-launch-1.0`) distribuye simultáneamente:
    - **`/dev/video10` (`AndroidCam`) en formato `YUYV` (4:2:2):** máxima compatibilidad con Zoom (nativo y Flatpak), Chromium, Brave, OBS y apps V4L2.
    - **Fuente nativa PipeWire (`media.class=Video/Source`, `media.role=Camera`, `mode=provide`):** detección directa mediante `xdg-desktop-portal` en Cámara de GNOME (`Snapshot`), Firefox Wayland y Chrome Flatpak, con soporte multi-cliente y reconexiones ilimitadas.
- Script automatizado [`linux/setup-linux-camera.sh`](linux/setup-linux-camera.sh) y regla [`linux/wireplumber/50-androidcam.conf`](linux/wireplumber/50-androidcam.conf) para configurar `v4l2loopback` persistente (`devices=2`, `max_buffers=8`, `exclusive_caps=1,1`) y evitar bloqueos `EBUSY` de WirePlumber.
- Detección automática vía `VIDIOC_QUERYCAP` (`ioctl` en Python puro) del estado de captura antes de lanzar el puente GStreamer.
- Documentación completa para Linux, Windows, arquitectura técnica y contribución.

### Corregido
- Error `target not found` y `streaming stopped, reason not-negotiated (-4)` en Cámara de GNOME (`Snapshot`) y navegadores sobre PipeWire.
- Bloqueo `EBUSY` (`Dispositivo o recurso ocupado`) al abrir `/dev/video10` desde Zoom/Chromium mientras PipeWire intentaba sondear el dispositivo.
- Rutas portables en `androidcam.py`, `androidcam.desktop` y `PKGBUILD` sin rutas absolutas de usuario.

## [1.0.0] - 2026-10-03

### Añadido
- Primera versión con interfaz gráfica Tkinter / `ttkbootstrap` (tema Catppuccin Light).
- Soporte de cambio rápido entre cámara trasera y frontal, giro de 90°, resoluciones automáticas, FPS, codec (`h264`/`h265`), zoom digital y linterna (`torch`).
- Empaquetados portables para Linux (`x86_64`) y Windows (`x64`) con `scrcpy 4.1` y `adb`.
