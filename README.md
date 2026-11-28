<p align="center">
  <img src="assets/androidcam.png" alt="AndroidCam Icon" width="120" />
</p>

<h1 align="center">AndroidCam</h1>

[![Licencia: MIT](https://img.shields.io/badge/Licencia-MIT-8839ef.svg)](LICENSE)
[![Plataformas](https://img.shields.io/badge/Plataformas-Linux%20%7C%20Windows-blue.svg)](#descargas-y-instalación)
[![Android](https://img.shields.io/badge/Android-12%2B-3ddc84.svg)](#requisitos-en-android)
[![Release](https://img.shields.io/badge/Release-v1.1.0-40a02b.svg)](https://github.com/Lolovonito/androidcam/releases/latest)

**AndroidCam** es una aplicación de escritorio ligera y de código abierto que convierte tu teléfono **Android 12+** en una **webcam USB de alta calidad y baja latencia** usando `adb` + `scrcpy`, **sin instalar ninguna app en el teléfono**.

En **Linux**, incluye un puente dual automático que expone la cámara simultáneamente como dispositivo **V4L2 (`YUYV 4:2:2`)** y como **fuente nativa de PipeWire (`Video/Source`, `media.role=Camera`)**, resolviendo los conflictos típicos con **Zoom**, **Cámara de GNOME (`Snapshot`)**, **Firefox**, **Chromium**, **Brave**, **Google Chrome (Flatpak)** y **OBS Studio**.

---

## Características principales

- **Cero apps en Android:** solo requiere activar *Depuración por USB* en tu teléfono (Android 12 o superior).
- **Compatible con todas las apps modernas en Linux:**
  - **V4L2 en formato `YUYV 4:2:2`** (`/dev/video10`) para Zoom (nativo y Flatpak), Chromium, Brave, OBS y VLC.
  - **Fuente nativa PipeWire (`mode=provide`)** visible a través de `xdg-desktop-portal` para Cámara de GNOME (`Snapshot`), Firefox Wayland, Google Chrome Flatpak y aplicaciones sandboxeadas, con soporte **multi-cliente simultáneo**.
- **Cambio rápido de cámara:** alterna entre cámara **Trasera** y **Frontal** con un clic.
- **Rotación instantánea:** botón **Girar 90°** y selector de orientaciones (`0`, `90`, `180`, `270`, `flip90`, `flip270`).
- **Ajustes avanzados:** autodetección de resoluciones soportadas por el sensor, selector de FPS (`15/20/24/30`), codec (`h264`/`h265`), zoom digital (`1.0x`–`3.0x`), linterna (`Torch`), vista previa opcional y ventana siempre encima.
- **Multiplataforma:** binarios listos para usar en **Linux (`x86_64`)** y **Windows (`x64`)**, más código fuente Python + `PKGBUILD` para Arch/CachyOS.

---

## Matriz de compatibilidad

| Aplicación | Backend usado | Linux (v1.1.0) | Windows (v1.1.0) |
| :--- | :--- | :---: | :---: |
| **Zoom** (nativo / Flatpak) | V4L2 (`/dev/video10`, `YUYV`) | ✅ | ✅ *(vía OBS Virtual Camera)* |
| **Cámara de GNOME (`Snapshot`)** | PipeWire (`xdg-desktop-portal`) | ✅ | N/A |
| **Firefox** (Wayland / X11) | PipeWire Portal / V4L2 | ✅ | ✅ *(vía OBS Virtual Camera)* |
| **Chromium / Brave** | V4L2 (`YUYV`) / PipeWire | ✅ | ✅ *(vía OBS Virtual Camera)* |
| **Google Chrome** (Flatpak) | PipeWire Portal | ✅ | ✅ *(vía OBS Virtual Camera)* |
| **OBS Studio / Discord / Vesktop** | V4L2 + PipeWire | ✅ | ✅ |

---

## Cómo funciona (Arquitectura en Linux)

```mermaid
flowchart LR
    Phone["Android 12+ (USB / ADB)"] --> Scrcpy["scrcpy --video-source=camera<br/>(YU12 sin latencia + vista previa SDL)"]
    Scrcpy --> V11["/dev/video11<br/>(v4l2loopback interno)"]
    V11 --> Gst["Puente GStreamer (tee)<br/>videoconvert + queues leaky"]
    Gst -->|"YUYV 4:2:2"| V10["/dev/video10 (AndroidCam)<br/>Zoom, Chromium, Brave, OBS"]
    Gst -->|"I420 · mode=provide"| PW["PipeWire Video/Source (AndroidCam)<br/>Cámara GNOME, Firefox, Chrome Flatpak"]
```

> ¿Por qué no enviar `scrcpy` directo a `/dev/video10`? Consulta la explicación técnica detallada en [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

---

## Requisitos en Android

1. Teléfono con **Android 12 o superior** (requisito de `scrcpy --video-source=camera`).
2. Activa **Opciones de desarrollador** (*Ajustes → Acerca del teléfono → toca 7 veces Número de compilación*).
3. Activa **Depuración por USB** (*Opciones de desarrollador → Depuración por USB*).
4. Conecta el teléfono por cable USB y acepta el diálogo **"¿Permitir depuración por USB?"** (marca *Permitir siempre desde esta computadora*).

---

## Descargas e instalación

Descarga los binarios precompilados desde la página de [Releases](https://github.com/Lolovonito/androidcam/releases/latest):

| Plataforma | Archivo | Descripción |
| :--- | :--- | :--- |
| **Linux (`x86_64`)** | `AndroidCam-v1.1.0-Linux-x86_64.tar.gz` | Bundle portable con `AndroidCam`, `scrcpy 4.1`, `adb` y script `setup-linux-camera.sh`. |
| **Windows (`x64` portable)** | `AndroidCam-v1.1.0-Windows-portable.zip` | Carpeta portable (arranque rápido) con `AndroidCam.exe`, `scrcpy 4.1` y `adb`. |
| **Windows (`x64` ejecutable único)** | `AndroidCam-v1.1.0-Windows.exe` | Ejecutable autocontenido (`onefile`). |

### Linux — Instalación rápida (desde Release)

1. Instala GStreamer y `v4l2loopback` (si tu kernel no lo incluye integrado como CachyOS):
   - **Arch / CachyOS:**
     ```bash
     sudo pacman -S gstreamer gst-plugins-base gst-plugins-good gst-plugin-pipewire v4l-utils
     # Solo si tu kernel no incluye v4l2loopback integrado:
     sudo pacman -S v4l2loopback-dkms
     ```
   - **Ubuntu / Debian / Mint:**
     ```bash
     sudo apt install v4l2loopback-dkms v4l-utils gstreamer1.0-tools \
       gstreamer1.0-plugins-base gstreamer1.0-plugins-good gstreamer1.0-pipewire
     ```
   - **Fedora:**
     ```bash
     sudo dnf install v4l2loopback v4l-utils gstreamer1-plugins-base \
       gstreamer1-plugins-good gstreamer1-plugin-pipewire
     ```
2. Descomprime la release y ejecuta **una sola vez** el configurador persistente de cámara virtual y WirePlumber:
   ```bash
   tar -xzf AndroidCam-v1.1.0-Linux-x86_64.tar.gz
   cd AndroidCam
   ./setup-linux-camera.sh
   ```
3. Inicia la aplicación:
   ```bash
   ./AndroidCam
   ```

> Guía detallada para distribuciones, `PKGBUILD` (Arch/CachyOS) y diagnósticos en [docs/LINUX_SETUP.md](docs/LINUX_SETUP.md).

### Windows — Instalación rápida (desde Release)

1. Descarga **`AndroidCam-v1.1.0-Windows-portable.zip`** (recomendado por inicio instantáneo) y extráelo, o descarga el ejecutable único **`AndroidCam-v1.1.0-Windows.exe`**.
2. Conecta tu teléfono Android por USB con *Depuración por USB* activa y abre `AndroidCam.exe`.
3. En Windows, `scrcpy` abre la ventana de cámara en vivo; para exponerla como webcam en Zoom, Meet o Teams usa **OBS Studio → Captura de ventana (`AndroidCam`) → Iniciar cámara virtual**.

> Guía paso a paso con OBS Virtual Camera y drivers USB en [docs/WINDOWS_SETUP.md](docs/WINDOWS_SETUP.md).

### Ejecutar desde código fuente (Linux o Windows)

```bash
git clone https://github.com/Lolovonito/androidcam.git
cd androidcam
python3 -m venv .venv
source .venv/bin/activate   # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
python androidcam.py
```

En Linux, ejecuta `./linux/setup-linux-camera.sh` la primera vez para dejar configurados `/dev/video10`, `/dev/video11` y WirePlumber de forma persistente.

---

## Uso

1. Conecta el teléfono por USB y abre **AndroidCam**.
2. Verifica que tu teléfono aparezca en **Dispositivo** (o pulsa **Refrescar**).
3. En **Salida**, confirma que muestre `V4L2 + PipeWire OK` (en Linux).
4. Elige **Trasera** o **Frontal**, y opcionalmente ajusta resolución, FPS, codec (`h264` recomendado para `1280x720@30`), zoom o linterna en **Ajustes avanzados**.
5. Pulsa **Iniciar**. En el panel **Registro** verás:
   ```text
   ✓ Salida activa: V4L2 YUYV (/dev/video10) + PipeWire Camera (AndroidCam)
   ```
6. Abre **Zoom**, **Google Meet**, **Firefox**, **Chromium**, **Brave**, **OBS** o **Cámara de GNOME** y selecciona **"AndroidCam"**.

### Atajos útiles durante la transmisión (ventana de vista previa `scrcpy`)

- `MOD + ←` / `MOD + →` (`Alt` o `Super`): rotar vista previa.
- `MOD + ↑` / `MOD + ↓`: acercar / alejar zoom de la cámara.
- `MOD + Shift + T`: encender / apagar linterna (cámara trasera).

---

## Compilar tus propios binarios (PyInstaller)

### Linux
```bash
# Coloca scrcpy + adb en linux/resources/scrcpy/
cd linux
../.venv/bin/python -m PyInstaller --noconfirm AndroidCam.spec
```

### Windows
```powershell
# Coloca scrcpy.exe, adb.exe y sus DLL en windows\resources\scrcpy\
cd windows
..\.venv\Scripts\python.exe -m PyInstaller --noconfirm AndroidCam.spec
```

---

## Solución de problemas rápida

| Síntoma | Causa probable | Solución |
| :--- | :--- | :--- |
| **"No hay dispositivos adb"** | Cable solo carga o depuración sin autorizar. | Usa cable de datos USB, activa *Depuración por USB* y acepta el aviso en la pantalla del teléfono. |
| **Zoom / Cámara GNOME no muestran AndroidCam** | `v4l2loopback` no tiene ambos nodos (`/dev/video10` y `/dev/video11`) o WirePlumber bloquea `/dev/video10`. | Ejecuta `./linux/setup-linux-camera.sh` y reinicia AndroidCam. |
| **Cámara se ve en negro en Zoom** | Estás usando `/dev/video10` directo en formato `YU12` sin el puente GStreamer. | Asegúrate de tener instalado `gstreamer`, `gst-plugins-good`, `gst-plugin-pipewire` y ambos nodos `/dev/video10` y `/dev/video11`. |
| **Error de captura en Android** | Resolución o FPS no soportado por el sensor en modo `h265`. | En **Ajustes avanzados**, usa `1280x720`, `30 FPS` y codec `h264`. |

---

## Documentación adicional

- [Arquitectura técnica (V4L2 + PipeWire)](docs/ARCHITECTURE.md)
- [Guía detallada de instalación en Linux](docs/LINUX_SETUP.md)
- [Guía detallada de instalación en Windows](docs/WINDOWS_SETUP.md)
- [Registro de cambios (CHANGELOG)](CHANGELOG.md)
- [Guía de contribución](CONTRIBUTING.md)
- [Licencias de terceros](THIRD_PARTY_LICENSES.md)

## Licencia

Distribuido bajo licencia **MIT**. Consulta [LICENSE](LICENSE) para más detalles.
