# Maintainer: Lolovonito <134027945+Lolovonito@users.noreply.github.com>
# PKGBUILD para Arch Linux / CachyOS - AndroidCam GUI
pkgname=androidcam-gui
pkgver=1.1.0
pkgrel=1
pkgdesc="Usa tu teléfono Android como webcam USB en Linux con soporte simultáneo V4L2 (YUYV) y PipeWire"
arch=('any')
url="https://github.com/Lolovonito/androidcam"
license=('MIT')
depends=(
  'python'
  'tk'
  'scrcpy'
  'android-tools'
  'gstreamer'
  'gst-plugins-base'
  'gst-plugins-good'
  'gst-plugins-ugly'
  'gst-plugin-pipewire'
)
optdepends=(
  'v4l2loopback-dkms: módulo virtual V4L2 si tu kernel no lo incluye integrado'
  'python-ttkbootstrap: tema moderno Catppuccin para la interfaz gráfica'
  'v4l-utils: utilidades de diagnóstico v4l2-ctl'
)
source=(
  'androidcam.py'
  'androidcam.desktop'
  'assets/androidcam.png'
  'assets/androidcam.svg'
  'linux/wireplumber/50-androidcam.conf'
  'linux/setup-linux-camera.sh'
  'LICENSE'
)
sha256sums=('SKIP' 'SKIP' 'SKIP' 'SKIP' 'SKIP' 'SKIP' 'SKIP')

package() {
  install -Dm755 androidcam.py "$pkgdir/usr/bin/androidcam-gui"
  install -Dm644 androidcam.desktop "$pkgdir/usr/share/applications/androidcam-gui.desktop"
  install -Dm644 assets/androidcam.png "$pkgdir/usr/share/icons/hicolor/512x512/apps/androidcam.png"
  install -Dm644 assets/androidcam.svg "$pkgdir/usr/share/icons/hicolor/scalable/apps/androidcam.svg"
  install -Dm644 linux/wireplumber/50-androidcam.conf "$pkgdir/usr/share/wireplumber/wireplumber.conf.d/50-androidcam.conf"
  install -Dm755 linux/setup-linux-camera.sh "$pkgdir/usr/share/androidcam/setup-linux-camera.sh"
  install -Dm644 LICENSE "$pkgdir/usr/share/licenses/$pkgname/LICENSE"
}
