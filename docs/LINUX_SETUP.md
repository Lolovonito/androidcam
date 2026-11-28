# Guía de instalación y verificación en Linux

Esta guía cubre la configuración completa de **AndroidCam** en Linux (Wayland y X11, con PipeWire + WirePlumber).

---

## 1. Requisitos del sistema

### Arch Linux / CachyOS / Manjaro
```bash
sudo pacman -S --needed \
  python tk gstreamer gst-plugins-base gst-plugins-good gst-plugin-pipewire \
  v4l-utils android-tools scrcpy
```
- **Nota sobre `v4l2loopback`:** kernels como `linux-cachyos` ya incluyen `v4l2loopback` integrado (`intree`). Si usas `linux`, `linux-zen` o `linux-lts` estándar, instala además:
  ```bash
  sudo pacman -S --needed linux-headers v4l2loopback-dkms
  ```
- Tema moderno opcional (si ejecutas desde código fuente):
  ```bash
  pip install -r requirements.txt
  ```

### Ubuntu / Debian / Linux Mint / Pop!_OS
```bash
sudo apt update
sudo apt install -y \
  python3 python3-tk python3-venv v4l2loopback-dkms v4l-utils \
  gstreamer1.0-tools gstreamer1.0-plugins-base gstreamer1.0-plugins-good \
  gstreamer1.0-pipewire adb
```
> Si instalas el paquete portable de Release (`AndroidCam-v1.1.0-Linux-x86_64.tar.gz`), `scrcpy 4.1` y `adb` ya vienen incluidos.

### Fedora
```bash
sudo dnf install -y \
  python3 python3-tkinter v4l2loopback v4l-utils \
  gstreamer1 gstreamer1-plugins-base gstreamer1-plugins-good \
  gstreamer1-plugin-pipewire android-tools
```

---

## 2. Configuración persistente de cámara virtual y WirePlumber (1 comando)

Ejecuta el script incluido en el repositorio o dentro del archivo `.tar.gz` de la release:

```bash
./linux/setup-linux-camera.sh   # o ./setup-linux-camera.sh dentro del tar.gz
```

El script realiza tres pasos:
1. Crea `/etc/modules-load.d/androidcam.conf` para cargar `v4l2loopback` automáticamente en cada arranque.
2. Crea `/etc/modprobe.d/androidcam.conf` con:
   ```ini
   options v4l2loopback devices=2 video_nr=10,11 card_label="AndroidCam,AndroidCam-Interno" exclusive_caps=1,1 max_buffers=8
   ```
3. Instala `~/.config/wireplumber/wireplumber.conf.d/50-androidcam.conf` y reinicia `wireplumber` para evitar bloqueos `EBUSY` sobre `/dev/video10`.

> **Permisos de usuario:** asegúrate de pertenecer al grupo `video` (en la mayoría de sistemas `systemd-logind` ya otorga ACL automática `+` vía `uaccess`, pero si hiciera falta: `sudo usermod -aG video "$USER"` y reinicia sesión).

---

## 3. Instalación con `PKGBUILD` (Arch / CachyOS)

```bash
git clone https://github.com/Lolovonito/androidcam.git
cd androidcam
makepkg -si
./linux/setup-linux-camera.sh
```

---

## 4. Cómo verificar que todo funciona

Con **AndroidCam** transmitiendo (tras pulsar **Iniciar**):

1. **Comprobar salida V4L2 (`YUYV` para Zoom, Chromium, Brave, OBS):**
   ```bash
   v4l2-ctl -d /dev/video10 --all | grep -E "Card type|Capabilities|Video Capture|Width/Height|Pixel Format"
   ```
   Salida esperada:
   ```text
   Card type        : AndroidCam
   Capabilities     : 0x85200001
       Video Capture
   Width/Height     : 1280/720
   Pixel Format     : 'YUYV' (YUYV 4:2:2)
   ```

2. **Comprobar nodo nativo PipeWire (`Cámara GNOME`, `Firefox`, `Chrome Flatpak`):**
   ```bash
   wpctl status | sed -n '/Video/,/Settings/p'
   ```
   Debe aparecer `AndroidCam` bajo `Sources:`.

3. **Comprobar visibilidad en el Portal de Cámara (`xdg-desktop-portal`):**
   ```bash
   gdbus call --session --dest org.freedesktop.portal.Desktop \
     --object-path /org/freedesktop/portal/desktop \
     --method org.freedesktop.DBus.Properties.Get org.freedesktop.portal.Camera IsCameraPresent
   ```
   Salida esperada: `(<true>,)`.

---

## 5. Notas sobre apps Flatpak

- **Zoom (`us.zoom.Zoom`):** trae permiso `devices=all` por defecto y toma `/dev/video10` (`AndroidCam`) automáticamente.
- **Google Chrome / Brave / Firefox Flatpak:** usan `org.freedesktop.portal.Camera`, que detecta automáticamente el nodo PipeWire `AndroidCam`.
- En el selector de cámara de Zoom o Chromium/Brave elige siempre **"AndroidCam"** (evita elegir *"AndroidCam-Interno"*, que es la entrada cruda de `scrcpy`).
