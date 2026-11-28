# Guía de instalación y uso en Windows

**AndroidCam** incluye dos formatos listos para usar en Windows (`x64`) en cada [Release](https://github.com/Lolovonito/androidcam/releases/latest):

- **`AndroidCam-v1.1.0-Windows-portable.zip` (Recomendado):** carpeta portable con arranque instantáneo (incluye `AndroidCam.exe`, `scrcpy 4.1`, `adb.exe` y todas las DLL necesarias).
- **`AndroidCam-v1.1.0-Windows.exe`:** ejecutable único autocontenido (`onefile`).

---

## 1. Preparación en Windows y Android

1. Activa **Depuración por USB** en tu teléfono Android (Android 12+).
2. Conecta el teléfono por USB al PC.
   - Si Windows no reconoce el dispositivo en `adb`, instala el [Google USB Driver](https://developer.android.com/studio/run/win-usb) o el driver USB del fabricante de tu teléfono.
3. Acepta en la pantalla del teléfono el mensaje **"¿Permitir depuración por USB?"**.

---

## 2. Ejecutar AndroidCam

1. Extrae `AndroidCam-v1.1.0-Windows-portable.zip` en cualquier carpeta (por ejemplo `C:\Apps\AndroidCam\`).
2. Ejecuta `AndroidCam.exe`.
3. Selecciona tu dispositivo, cámara (**Trasera** o **Frontal**), resolución (`1280x720@30` con `h264` recomendado) y pulsa **Iniciar**.
4. Se abrirá la ventana de vista previa de `scrcpy` en vivo y baja latencia.

---

## 3. Usar AndroidCam como webcam en Zoom, Meet, Teams y navegadores

En Windows no existe `v4l2loopback` en el kernel; la forma estándar, gratuita y sin marca de agua de exponer la ventana de cámara a Zoom, Google Meet, Discord o navegadores es mediante **OBS Virtual Camera**:

1. Instala [OBS Studio](https://obsproject.com/).
2. Abre OBS Studio y añade una fuente **Captura de ventana** (*Window Capture*).
3. Selecciona la ventana **`AndroidCam Trasera ...`** (o **`AndroidCam Frontal ...`**).
   - Ajusta el encuadre al lienzo (`Ctrl + F`).
   - En el método de captura puedes usar *Windows 10 (1903 y superior)* para evitar capturar bordes.
4. En el panel **Controles** de OBS, pulsa **Iniciar cámara virtual** (*Start Virtual Camera*).
5. En **Zoom**, **Google Meet**, **Microsoft Teams**, **Discord**, **Chrome** o **Firefox**, elige **"OBS Virtual Camera"** como tu cámara.

> **Consejo:** deja marcada la opción **Vista previa** en AndroidCam para que OBS capture la ventana de `scrcpy`. Si quieres minimizar Windows sin congelar la captura, evita minimizar completamente la ventana de `scrcpy` (déjala detrás de otras ventanas o en otro escritorio virtual).

---

## 4. Ejecutar o compilar desde código fuente en Windows

```powershell
git clone https://github.com/Lolovonito/androidcam.git
cd androidcam
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python androidcam.py
```

Para compilar el ejecutable con PyInstaller:
```powershell
pip install pyinstaller
# Copia los archivos de scrcpy-win64 en windows\resources\scrcpy\
cd windows
..\.venv\Scripts\python.exe -m PyInstaller --noconfirm AndroidCam.spec
```
