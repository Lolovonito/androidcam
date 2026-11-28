# Arquitectura técnica de AndroidCam (Linux V4L2 + PipeWire)

Este documento explica por qué enviar `scrcpy --v4l2-sink=/dev/video10` directamente falla en escritorios Linux modernos con PipeWire/WirePlumber, y cómo **AndroidCam v1.1.0** resuelve todos los conflictos simultáneamente.

---

## El problema en Linux moderno (Wayland + PipeWire + WirePlumber + Zoom/Navegadores)

Al usar un solo dispositivo `v4l2loopback` directamente con `scrcpy --v4l2-sink=/dev/video10`, ocurren cuatro fallos encadenados:

1. **Detección fallida en WirePlumber con `exclusive_caps=1` (`target not found`):**
   - Con `exclusive_caps=1`, `/dev/video10` reporta únicamente `V4L2_CAP_VIDEO_OUTPUT` mientras ningún productor está escribiendo.
   - Cuando `v4l2loopback` se carga, `udev` dispara un evento `add` una sola vez. WirePlumber (`spa-v4l2`) inspecciona el dispositivo en ese instante, ve 0 capacidades de captura y **no crea ningún nodo `Video/Source`**.
   - Cuando `scrcpy` comienza a transmitir después, `v4l2loopback` cambia internamente a `V4L2_CAP_VIDEO_CAPTURE` pero no emite evento `udev`, por lo que `org.freedesktop.portal.Camera` reporta `IsCameraPresent = false` y apps como **Cámara de GNOME (`Snapshot`)**, **Firefox** y **Chrome Flatpak** no encuentran ninguna cámara.

2. **Bloqueo exclusivo `EBUSY` (`not-negotiated (-4)`):**
   - Si WirePlumber sí logra crear un nodo `api.v4l2.source` (`node.pause-on-idle = false`), PipeWire abre la cola V4L2 de captura de `/dev/video10`.
   - Con el valor por defecto `max_buffers=2` de `v4l2loopback`, `spa-v4l2` se bloquea por falta de buffers y además cualquier otra app V4L2 (Zoom, Chromium, Brave) recibe `EBUSY` (`Dispositivo o recurso ocupado`) al invocar `VIDIOC_S_FMT`.

3. **Incompatibilidad del formato de píxel `YU12`:**
   - El sink V4L2 interno de `scrcpy` (`app/src/v4l2_sink.c`) escribe siempre `AV_PIX_FMT_YUV420P` (`YU12`).
   - Clientes como **Zoom en Linux** y varios pipelines WebRTC esperan `YUYV` (`YUY2`, 4:2:2 empaquetado), mostrando pantalla negra o rechazando el dispositivo con `YU12`.

4. **Latencia si se intenta pasar por grabación MKV (`--record`):**
   - El grabador de `scrcpy` (`app/src/recorder.c`) usa el muxer Matroska de `libavformat` sin `cluster_time_limit` de baja latencia, lo que introduce retardos de 0.5 a 5 segundos sobre un FIFO antes de vaciar cada clúster.

---

## La solución en AndroidCam v1.1.0

AndroidCam divide el flujo en dos etapas sin latencia de contenedor ni re-decodificación H.264:

```mermaid
sequenceDiagram
    participant Phone as Android (USB)
    participant Scrcpy as scrcpy 4.1
    participant V11 as /dev/video11 (Interno)
    participant App as AndroidCam (ioctl poll)
    participant Gst as GStreamer tee
    participant V10 as /dev/video10 (YUYV)
    participant PW as PipeWire Camera

    Phone->>Scrcpy: H.264/H.265 cámara en vivo
    Scrcpy->>V11: Frames crudos YU12 (0 ms buffer)
    App->>V11: VIDIOC_QUERYCAP hasta VIDEO_CAPTURE
    App->>Gst: Lanza gst-launch-1.0 v4l2src device=/dev/video11
    Gst->>V10: videoconvert -> YUY2 -> v4l2sink (libre de WirePlumber)
    Gst->>PW: I420 -> pipewiresink mode=provide (Video/Source, Camera)
```

### Piezas clave

1. **Dos nodos `v4l2loopback` con `max_buffers=8`:**
   ```ini
   # /etc/modprobe.d/androidcam.conf
   options v4l2loopback devices=2 video_nr=10,11 card_label="AndroidCam,AndroidCam-Interno" exclusive_caps=1,1 max_buffers=8
   ```
   - `/dev/video11` recibe el stream crudo `YU12` de `scrcpy` a 0 ms de latencia.
   - `/dev/video10` queda dedicado exclusivamente como cámara pública **`AndroidCam`** en **`YUYV 4:2:2`**.

2. **Regla de WirePlumber (`50-androidcam.conf`):**
   - Desactiva el monitor `api.v4l2` de WirePlumber sobre `/dev/video10` y `/dev/video11` (`device.disabled = true`).
   - Esto evita que WirePlumber genere nodos rotos o mantenga un bloqueo `EBUSY` sobre `/dev/video10`.

3. **Detección sin condición de carrera (`v4l2_has_capture`):**
   - `androidcam.py` consulta `VIDIOC_QUERYCAP` (`0x80685600`) mediante `fcntl.ioctl` cada 150 ms tras iniciar `scrcpy`, esperando exactamente a que `/dev/video11` active `V4L2_CAP_VIDEO_CAPTURE` antes de arrancar GStreamer.

4. **Publicación nativa en PipeWire (`pipewiresink mode=provide`):**
   - `mode=provide` mantiene el nodo `Video/Source` (`media.role=Camera`) vivo de forma persistente aunque los clientes (Cámara de GNOME, Firefox, Chrome Flatpak) se conecten, desconecten y reconecten repetidamente, o consuman video en paralelo.
   - Ambas ramas del `tee` usan `queue leaky=downstream max-size-buffers=2` y `sync=false` para garantizar mínima latencia y evitar que un cliente lento frene al otro.
