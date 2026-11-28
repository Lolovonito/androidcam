# Licencias de terceros / Third-Party Notices

AndroidCam se distribuye bajo licencia **MIT** ([LICENSE](LICENSE)), e integra o interactúa con las siguientes herramientas de código abierto:

| Componente | Licencia | Uso en AndroidCam | Proyecto |
| :--- | :--- | :--- | :--- |
| **scrcpy** | Apache-2.0 | Captura de cámara de Android 12+ sobre USB/ADB (incluido en los paquetes de Release). | https://github.com/Genymobile/scrcpy |
| **Android Platform Tools (`adb`)** | Apache-2.0 | Detección y transporte USB hacia el teléfono Android (incluido en los paquetes de Release). | https://developer.android.com/tools/releases/platform-tools |
| **v4l2loopback** | GPL-2.0 | Módulo del kernel de Linux para crear cámaras virtuales V4L2 (`/dev/video10`, `/dev/video11`). | https://github.com/umlaeute/v4l2loopback |
| **GStreamer & `gst-plugin-pipewire`** | LGPL-2.1 / MIT | Conversión `YU12 → YUYV` y publicación nativa `Video/Source` (`mode=provide`) en PipeWire. | https://gstreamer.freedesktop.org / https://pipewire.org |
| **ttkbootstrap** | MIT | Tema moderno para la interfaz Tkinter. | https://github.com/israel-dryer/ttkbootstrap |
| **Pillow** | MIT-CMU | Soporte de imágenes/iconos requerido por `ttkbootstrap`. | https://python-pillow.org |
