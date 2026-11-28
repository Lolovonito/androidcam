#!/usr/bin/env bash
# Configura de forma persistente v4l2loopback (/dev/video10 + /dev/video11)
# y la regla de WirePlumber para que AndroidCam funcione simultáneamente en
# Zoom, Cámara de GNOME (Snapshot), Firefox, Chromium, Brave, Chrome y OBS.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WP_SRC=""
for cand in \
  "${SCRIPT_DIR}/wireplumber/50-androidcam.conf" \
  "${SCRIPT_DIR}/50-androidcam.conf" \
  "/usr/share/wireplumber/wireplumber.conf.d/50-androidcam.conf"; do
  if [ -f "$cand" ]; then
    WP_SRC="$cand"
    break
  fi
done

echo "=== 1/3 Configurando módulo v4l2loopback persistente (requiere sudo/pkexec) ==="
ROOT_SCRIPT="$(mktemp)"
trap 'rm -f "$ROOT_SCRIPT"' EXIT
cat <<'EOF' > "$ROOT_SCRIPT"
#!/usr/bin/env bash
set -euo pipefail
install -d /etc/modules-load.d /etc/modprobe.d
cat <<'MODLOAD' > /etc/modules-load.d/androidcam.conf
v4l2loopback
MODLOAD
cat <<'MODOPT' > /etc/modprobe.d/androidcam.conf
options v4l2loopback devices=2 video_nr=10,11 card_label="AndroidCam,AndroidCam-Interno" exclusive_caps=1,1 max_buffers=8
MODOPT
modprobe -r v4l2loopback 2>/dev/null || true
modprobe v4l2loopback
EOF
chmod +x "$ROOT_SCRIPT"

if [ "${EUID:-$(id -u)}" -eq 0 ]; then
  "$ROOT_SCRIPT"
elif command -v sudo >/dev/null 2>&1 && [ -t 0 ]; then
  sudo "$ROOT_SCRIPT"
elif command -v pkexec >/dev/null 2>&1; then
  pkexec "$ROOT_SCRIPT"
else
  sudo "$ROOT_SCRIPT"
fi

echo "=== 2/3 Instalando regla de WirePlumber para evitar bloqueos EBUSY ==="
WP_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/wireplumber/wireplumber.conf.d"
mkdir -p "$WP_DIR"
if [ -n "$WP_SRC" ]; then
  cp "$WP_SRC" "${WP_DIR}/50-androidcam.conf"
else
  cat <<'EOF' > "${WP_DIR}/50-androidcam.conf"
monitor.v4l2.rules = [
  {
    matches = [
      { api.v4l2.path = "~^/dev/video1[01]$" }
      { api.v4l2.cap.card = "~^AndroidCam.*" }
    ]
    actions = {
      update-props = { device.disabled = true }
    }
  }
]
EOF
fi

echo "=== 3/3 Instalando icono y reiniciando WirePlumber ==="
for icon_cand in "${SCRIPT_DIR}/_internal/assets/androidcam.png" "${SCRIPT_DIR}/../assets/androidcam.png" "${SCRIPT_DIR}/androidcam.png"; do
  if [ -f "$icon_cand" ]; then
    ICON_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/512x512/apps"
    mkdir -p "$ICON_DIR"
    cp "$icon_cand" "${ICON_DIR}/androidcam.png"
    break
  fi
done
if command -v systemctl >/dev/null 2>&1; then
  systemctl --user restart wireplumber 2>/dev/null || true
fi

echo
echo "Listo. Dispositivos creados:"
ls -la /dev/video10 /dev/video11 2>/dev/null || true
echo "Abre AndroidCam, conecta tu teléfono por USB y pulsa 'Iniciar'."
