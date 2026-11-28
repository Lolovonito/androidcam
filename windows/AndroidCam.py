#!/usr/bin/env python3
"""AndroidCam - Usa tu Android como webcam USB en Linux (Arch)
Base: adb + scrcpy --video-source=camera --v4l2-sink
Probado con: nubia Z2575 Android 16, scrcpy 4.1
"""
import os
import re
import shutil
import struct
import subprocess
import threading
import time
import sys
import tkinter as tk
from pathlib import Path
if os.name != "nt":
    import fcntl
try:
    import ttkbootstrap as ttk
    from ttkbootstrap.constants import *  # noqa
    HAVE_TB=True
except Exception:
    from tkinter import ttk
    HAVE_TB=False
from tkinter import messagebox, scrolledtext

APP_NAME = "AndroidCam"
DEFAULT_SIZE = "1280x720"
DEFAULT_FPS = "30"
DEFAULT_V4L2 = "/dev/video10" if os.name != "nt" else ""
FALLBACK_SIZES = ["1920x1080", "1280x720", "960x720", "640x480"]
FALLBACK_FPS = ["15", "20", "24", "30"]

def resource_base():
    # PyInstaller intenta extraer en sys._MEIPASS (onedir: carpeta _internal)
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent


def tool_candidates(names):
    base = resource_base()
    rels = []
    for dirname in ("resources", "", "bin", "scrcpy"):
        for name in names:
            rels.append(Path(base) / dirname / name if dirname else Path(base) / name)
    rels += [
        Path(base) / 'resources' / 'scrcpy' / ('scrcpy.exe' if os.name == 'nt' else 'scrcpy'),
        Path(base) / 'resources' / 'platform-tools' / ('adb.exe' if os.name == 'nt' else 'adb'),
        Path(base) / 'resources' / 'scrcpy' / ('scrcpy' if os.name != 'nt' else 'scrcpy.exe'),
        Path(base) / 'resources' / 'scrcpy' / ('adb.exe' if os.name == 'nt' else 'adb'),
        Path(base) / 'resources' / 'platform-tools' / ('adb' if os.name != 'nt' else 'adb.exe'),
    ]
    seen=[]
    for p in rels:
        try:
            if str(p) not in seen and p.exists():
                seen.append(str(p))
        except Exception: pass
    return seen

# --- Tema moderno sobrio ---
BG = "#eff1f5"
CARD = "#ffffff"
TEXT = "#4c4f69"
MUTED = "#8c8fa1"
BORDER = "#dce0e8"
ACCENT = "#8839ef"
ACCENT_ACTIVE = "#6d2bd0"
SUCCESS_BG = "#e7f6ee"
SUCCESS_FG = "#40a02b"
DANGER_BG = "#fdeaea"
DANGER_FG = "#d20f39"
LOG_BG = "#313244"
LOG_FG = "#cdd6f4"


def find_scrcpy():
    # 1. Variable de entorno / PATH
    p = shutil.which("scrcpy")
    if p:
        return p
    # 2. Recursos incluidos en la app
    cands = []
    if os.environ.get('ANDROIDCAM_SCRCPY'):
        cands.append(os.environ['ANDROIDCAM_SCRCPY'])
    cands += tool_candidates(['scrcpy.exe', 'scrcpy'])
    cands += [
        os.path.expanduser("~/scrcpy/scrcpy-linux-x86_64-v4.1/scrcpy"),
        "/usr/bin/scrcpy",
        r"C:\Program Files\scrcpy\scrcpy.exe",
    ]
    for c in cands:
        if c and os.path.isfile(c):
            return c
    return "scrcpy.exe" if os.name == "nt" else "scrcpy"


def find_adb():
    p = shutil.which("adb")
    if p:
        return p
    cands = []
    if os.environ.get('ANDROIDCAM_ADB'):
        cands.append(os.environ['ANDROIDCAM_ADB'])
    cands += tool_candidates(['adb.exe', 'adb'])
    cands += [
        os.path.expanduser("~/scrcpy/scrcpy-linux-x86_64-v4.1/adb"),
        os.path.expanduser("~/platform-tools/platform-tools/adb"),
        os.path.expanduser("~/platform-tools/adb"),
        "/usr/bin/adb",
        r"C:\Program Files\platform-tools\adb.exe",
        os.path.expanduser(r"~\AppData\Local\Android\Sdk\platform-tools\adb.exe"),
    ]
    for c in cands:
        if c and os.path.isfile(c):
            return c
    return "adb.exe" if os.name == "nt" else "adb"


SCRCPY = find_scrcpy()
ADB = find_adb()
GST_LAUNCH = shutil.which("gst-launch-1.0") or "/usr/bin/gst-launch-1.0"
VIDIOC_QUERYCAP = 0x80685600
V4L2_CAP_VIDEO_CAPTURE = 0x00000001
V4L2_CAP_DEVICE_CAPS = 0x80000000


def v4l2_has_capture(dev_path):
    """Returns True when a v4l2loopback node is actively advertising VIDEO_CAPTURE."""
    if os.name == "nt" or not dev_path or not os.path.exists(dev_path):
        return False
    try:
        fd = os.open(dev_path, os.O_RDWR | os.O_NONBLOCK)
        try:
            buf = bytearray(104)
            fcntl.ioctl(fd, VIDIOC_QUERYCAP, buf, True)
            caps, dev_caps = struct.unpack_from("<II", buf, 84)
            effective = dev_caps if (caps & V4L2_CAP_DEVICE_CAPS) else caps
            return bool(effective & V4L2_CAP_VIDEO_CAPTURE)
        finally:
            os.close(fd)
    except Exception:
        return False


def internal_v4l2_for(pub_dev):
    """Companion internal loopback device (e.g. /dev/video10 -> /dev/video11) for scrcpy input."""
    m = re.search(r"^(.*video)(\d+)$", pub_dev.strip())
    if not m:
        return None
    cand = f"{m.group(1)}{int(m.group(2)) + 1}"
    if os.path.exists(cand):
        try:
            sys_name = Path(f"/sys/class/video4linux/video{int(m.group(2)) + 1}/name")
            if not sys_name.exists() or "androidcam" in sys_name.read_text(errors="ignore").lower():
                return cand
        except Exception:
            return cand
    return None


def run_cmd(cmd, timeout=20):
    try:
        kwargs = {}
        if os.name == 'nt':
            kwargs['creationflags'] = subprocess.CREATE_NO_WINDOW
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, **kwargs)
        return r.stdout + r.stderr, r.returncode
    except Exception as e:
        return f"Error: {e}", 1


def parse_adb_devices(output):
    devices = []
    for line in output.splitlines():
        line = line.strip()
        if not line or line.startswith("List") or line.startswith("*"):
            continue
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            devices.append(parts[0])
    return devices


def parse_camera_ids(output):
    # Busca --camera-id=0  (back, ...) / --camera-id=1 (front, ...)
    cams = []
    for m in re.finditer(r"--camera-id=(\d+)\s+\((\w+)", output):
        cid, facing = m.group(1), m.group(2)
        label = f"{'Trasera' if facing=='back' else 'Frontal' if facing=='front' else facing} (id={cid})"
        cams.append((cid, label, facing))
    if not cams:
        # fallback conocido: nubia Z2575
        cams = [("0", "Trasera (id=0)", "back"), ("1", "Frontal (id=1)", "front")]
    return cams


def parse_camera_sizes(output):
    sizes = []
    for m in re.finditer(r"(\d{3,5}x\d{3,5})", output):
        s = m.group(1)
        if s not in sizes:
            sizes.append(s)
    # Ordenar de mayor a menor área
    def area(s):
        try:
            w, h = map(int, s.split("x"))
            return w*h
        except Exception:
            return 0
    sizes = sorted(set(sizes), key=area, reverse=True)
    # Filtrar tamaños absurdos, quedarnos con los útiles
    useful = [s for s in sizes if area(s) <= 4080*3072 and area(s) >= 640*480]
    return useful if useful else FALLBACK_SIZES


def find_asset(filename):
    base = resource_base()
    for cand in (
        base / "assets" / filename,
        base.parent / "assets" / filename,
        base / filename,
        Path("/usr/share/icons/hicolor/256x256/apps") / filename,
    ):
        try:
            if cand.is_file():
                return str(cand)
        except Exception:
            pass
    return None


class AndroidCamApp(ttk.Window if HAVE_TB else tk.Tk):
    def __init__(self):
        if HAVE_TB:
            super().__init__(themename="catppuccin-light", className="AndroidCam")
        else:
            super().__init__(className="AndroidCam")
        self.title(f"{APP_NAME} - Android como webcam USB")
        self._icon_img = None
        self._apply_window_icon()
        self.geometry("680x640")
        self.minsize(620, 560)
        self.configure(bg=BG)
        self.proc = None
        self.bridge_proc = None
        self._stop_event = threading.Event()
        self.cams = [("0", "Trasera (id=0)", "back"), ("1", "Frontal (id=1)", "front")]
        self.advanced = None

        self._build_ui()
        self.log(f"scrcpy: {SCRCPY}\nadb: {ADB}\n")
        self.after(200, lambda: self.refresh_devices_async())
        self.after(300, lambda: self.check_v4l2())

    def _apply_window_icon(self):
        try:
            if os.name == "nt":
                ico = find_asset("androidcam.ico")
                if ico:
                    self.iconbitmap(default=ico)
            png = find_asset("androidcam.png")
            if png:
                self._icon_img = tk.PhotoImage(file=png)
                self.iconphoto(True, self._icon_img)
        except Exception:
            pass

    def _card(self, parent, title):
        outer = tk.Frame(parent, bg=CARD, highlightbackground=BORDER,
                         highlightthickness=1, bd=0)
        outer.pack(fill="x", pady=6)
        inner = tk.Frame(outer, bg=CARD)
        inner.pack(fill="x", padx=14, pady=12)
        tk.Label(inner, text=title.upper(), bg=CARD, fg=MUTED,
                 font=("", 9, "bold")).pack(anchor="w", pady=(0, 8))
        return inner

    # ---------- UI ----------
    def _build_ui(self):
        main = tk.Frame(self, bg=BG)
        main.pack(fill="both", expand=True, padx=16, pady=14)

        # Header
        header = tk.Frame(main, bg=BG)
        header.pack(fill="x", pady=(0, 6))
        left = tk.Frame(header, bg=BG)
        left.pack(side="left")
        tk.Label(left, text="AndroidCam", bg=BG, fg=TEXT,
                 font=("", 15, "bold")).pack(anchor="w")
        tk.Label(left, text="Android como webcam USB",
                 bg=BG, fg=MUTED, font=("", 9)).pack(anchor="w")
        self.lbl_status = tk.Label(header, text="● Detenido", bg=DANGER_BG,
                                   fg=DANGER_FG, font=("", 9, "bold"),
                                   padx=12, pady=6)
        self.lbl_status.pack(side="right", anchor="e")
        ttk.Button(header, text="Ajustes avanzados", command=self.open_advanced).pack(side="right", padx=(0, 10))

        # Dispositivo
        f_dev = self._card(main, "Dispositivo")
        row = tk.Frame(f_dev, bg=CARD)
        row.pack(fill="x")
        self.var_device = tk.StringVar()
        self.cb_device = ttk.Combobox(row, textvariable=self.var_device,
                                      state="readonly", width=32)
        self.cb_device.pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(row, text="Refrescar", command=self.refresh_devices_async,
                   bootstyle="secondary").pack(side="left")

        # Cámara simple
        f_cam = self._card(main, "Cámara")
        self.var_cam = tk.StringVar(value="0")
        switch = tk.Frame(f_cam, bg=CARD)
        switch.pack(fill="x")
        self.btn_back = ttk.Button(switch, text="Trasera",
                                   command=lambda: self.quick_switch("0"), bootstyle="primary")
        self.btn_back.pack(side="left", fill="x", expand=True, padx=(0, 4))
        self.btn_front = ttk.Button(switch, text="Frontal",
                                    command=lambda: self.quick_switch("1"))
        self.btn_front.pack(side="left", fill="x", expand=True, padx=(4, 0))
        self._update_cam_buttons()

        # Variables (avanzadas accesibles por ventana aparte)
        self.var_size = tk.StringVar(value=DEFAULT_SIZE)
        self.var_fps = tk.StringVar(value=DEFAULT_FPS)
        self.var_codec = tk.StringVar(value="h264")
        self.var_zoom = tk.DoubleVar(value=1.0)
        self.var_torch = tk.BooleanVar(value=False)
        self.var_v4l2 = tk.StringVar(value=DEFAULT_V4L2)
        self.var_preview = tk.BooleanVar(value=True)
        self.var_noaudio = tk.BooleanVar(value=True)
        self.var_ontop = tk.BooleanVar(value=False)
        self.var_rotation = tk.StringVar(value="0")
        self.lbl_v4l2 = None
        self.cb_cam = None
        self.cb_size = None
        self.scale_zoom = None
        self.cb_rotation = None

        f_opt = self._card(main, "Opciones")
        opts = tk.Frame(f_opt, bg=CARD)
        opts.pack(fill="x")
        ttk.Checkbutton(opts, text="Vista previa", variable=self.var_preview).pack(side="left")
        ttk.Checkbutton(opts, text="Sin audio", variable=self.var_noaudio).pack(side="left", padx=(14, 0))
        rot_row = tk.Frame(f_opt, bg=CARD)
        rot_row.pack(fill="x", pady=(8, 0))
        ttk.Button(rot_row, text="Girar 90°", command=self.rotate_90).pack(side="left")
        self.lbl_rotation = tk.Label(rot_row, text="Rotación: 0°", bg=CARD, fg=MUTED, font=("", 9))
        self.lbl_rotation.pack(side="left", padx=10)
        tk.Label(rot_row, text="(mientras transmite: enfoca scrcpy y MOD+←/→)",
                 bg=CARD, fg=MUTED, font=("", 9)).pack(side="right")

        f_out = self._card(main, "Salida")
        outrow = tk.Frame(f_out, bg=CARD)
        outrow.pack(fill="x")
        self.lbl_out = tk.Label(outrow, text=f"Cámara virtual: {self.var_v4l2.get()}",
                                bg=CARD, fg=TEXT, font=("", 10))
        self.lbl_out.pack(side="left", fill="x", expand=True)
        ttk.Button(outrow, text="Probar", command=self.check_v4l2).pack(side="right")
        tk.Label(f_out, text="En Zoom/Meet/Chrome/Firefox/Cámara elige “AndroidCam”.",
                 bg=CARD, fg=MUTED, font=("", 9)).pack(anchor="w", pady=(6, 0))

        ctl = tk.Frame(main, bg=BG)
        ctl.pack(fill="x", pady=(10, 6))
        self.btn_start = ttk.Button(ctl, text="Iniciar", command=self.start_async,
                                    bootstyle="primary")
        self.btn_start.pack(side="left", fill="x", expand=True, padx=(0, 4), ipady=6)
        self.btn_stop = ttk.Button(ctl, text="Detener", command=self.stop, state="disabled")
        self.btn_stop.pack(side="left", fill="x", expand=True, padx=(4, 0), ipady=6)

        tk.Label(main, text="Registro", bg=BG, fg=MUTED, font=("", 9, "bold")).pack(anchor="w")
        self.txt_log = scrolledtext.ScrolledText(main, height=8, wrap="word",
                                                 bg=LOG_BG, fg=LOG_FG, relief="flat",
                                                 insertbackground="white",
                                                 font=("monospace", 9), bd=0,
                                                 highlightthickness=1,
                                                 highlightbackground=BORDER)
        self.txt_log.pack(fill="both", expand=True, pady=(4, 0))
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def _build_advanced(self):
        win = tk.Toplevel(self)
        win.title("Ajustes avanzados")
        win.geometry("560x580")
        win.configure(bg=BG)
        win.transient(self)
        win.protocol("WM_DELETE_WINDOW", self._close_advanced)
        self.advanced = win

        inner = tk.Frame(win, bg=BG)
        inner.pack(fill="both", expand=True, padx=16, pady=14)

        c1 = self._card(inner, "Cámara")
        ttk.Label(c1, text="Cámara manual:", foreground=TEXT, background=CARD).pack(anchor="w")
        self.cb_cam = ttk.Combobox(c1, textvariable=self.var_cam, state="readonly",
                                   values=[f"{cid} - {label}" for cid, label, _ in self.cams])
        self.cb_cam.pack(fill="x", pady=(2, 0))
        # mantener selección actual
        cur = self.var_cam.get()
        if cur:
            vals = list(self.cb_cam["values"])
            keep = [v for v in vals if v.startswith(cur.split(' ')[0] + ' ') or v.startswith(cur.split(' ')[0] + ' -')]
            if keep:
                self.cb_cam.set(keep[0])
                self.var_cam.set(keep[0])
        self.cb_cam.bind("<<ComboboxSelected>>", lambda e: self.on_cam_combo())
        ttk.Button(c1, text="Detectar cámaras", command=self.refresh_cameras_async).pack(anchor="e", pady=(8, 0))

        c2 = self._card(inner, "Calidad")
        grid = tk.Frame(c2, bg=CARD)
        grid.pack(fill="x")
        for i in range(3):
            grid.columnconfigure(i, weight=1)
        tk.Label(grid, text="Resolución", bg=CARD, fg=MUTED, font=("", 9)).grid(row=0, column=0, sticky="w")
        tk.Label(grid, text="FPS", bg=CARD, fg=MUTED, font=("", 9)).grid(row=0, column=1, sticky="w", padx=(8, 0))
        tk.Label(grid, text="Codec", bg=CARD, fg=MUTED, font=("", 9)).grid(row=0, column=2, sticky="w", padx=(8, 0))
        self.cb_size = ttk.Combobox(grid, textvariable=self.var_size, values=FALLBACK_SIZES)
        self.cb_size.grid(row=1, column=0, sticky="ew", pady=(2, 0))
        sub = tk.Frame(grid, bg=CARD)
        sub.grid(row=1, column=1, sticky="ew", padx=(8, 0), pady=(2, 0))
        ttk.Combobox(sub, textvariable=self.var_fps, values=FALLBACK_FPS, width=6).pack(side="left", fill="x", expand=True)
        ttk.Button(sub, text="Auto", width=5, command=self.refresh_sizes_async).pack(side="left", padx=(6, 0))
        ttk.Combobox(grid, textvariable=self.var_codec, values=["h264", "h265"],
                     state="readonly").grid(row=1, column=2, sticky="ew", padx=(8, 0), pady=(2, 0))

        c3 = self._card(inner, "Lentes")
        zrow = tk.Frame(c3, bg=CARD)
        zrow.pack(fill="x")
        tk.Label(zrow, text="Zoom", bg=CARD, fg=MUTED, font=("", 9)).pack(side="left")
        self.scale_zoom = ttk.Scale(zrow, from_=1.0, to=3.0, variable=self.var_zoom,
                                    length=220, bootstyle="info")
        self.scale_zoom.pack(side="left", padx=10)
        self.lbl_zoom = tk.Label(zrow, text="1.0x", bg=CARD, fg=TEXT, font=("", 10, "bold"), width=5)
        self.lbl_zoom.pack(side="left")
        self.var_zoom.trace_add("write", lambda *a: self.lbl_zoom.config(text=f"{self.var_zoom.get():.1f}x"))
        ttk.Checkbutton(zrow, text="Torch", variable=self.var_torch).pack(side="right")

        c4 = self._card(inner, "Cámara virtual")
        vrow = tk.Frame(c4, bg=CARD)
        vrow.pack(fill="x")
        ttk.Entry(vrow, textvariable=self.var_v4l2, width=18).pack(side="left")
        ttk.Button(vrow, text="Crear", command=self.ensure_v4l2_async).pack(side="left", padx=(8, 0))
        ttk.Button(vrow, text="Verificar", command=self.check_v4l2).pack(side="left", padx=(6, 0))
        self.lbl_v4l2 = tk.Label(c4, text="sin comprobar", bg=CARD, fg=MUTED, font=("", 9))
        self.lbl_v4l2.pack(anchor="w", pady=(6, 0))
        ttk.Checkbutton(c4, text="Siempre encima (ventana scrcpy)", variable=self.var_ontop).pack(anchor="w", pady=(6, 0))
        orow = tk.Frame(c4, bg=CARD)
        orow.pack(fill="x", pady=(8, 0))
        tk.Label(orow, text="Orientación:", bg=CARD, fg=MUTED, font=("", 9)).pack(side="left")
        self.cb_rotation = ttk.Combobox(orow, textvariable=self.var_rotation, width=8,
                     values=["0", "90", "180", "270", "flip90", "flip270"], state="readonly")
        self.cb_rotation.pack(side="left", padx=8)
        self.cb_rotation.bind("<<ComboboxSelected>>", lambda e: self.set_rotation_label())
        ttk.Button(orow, text="Aplicar (reinicia scrcpy)", command=self.apply_rotation).pack(side="left", padx=(6, 0))

        tk.Label(inner, text="Consejo: para 1280x720@30 usa h264.",
                 bg=BG, fg=MUTED, font=("", 9)).pack(anchor="w", pady=(8, 0))
        win.withdraw()

    def _close_advanced(self):
        try:
            if self.advanced and tk.Toplevel.winfo_exists(self.advanced):
                self.advanced.destroy()
        finally:
            self.advanced = None
            self.cb_cam = None
            self.cb_size = None
            self.scale_zoom = None
            self.cb_rotation = None
            self.lbl_v4l2 = None

    def open_advanced(self):
        if self.advanced and tk.Toplevel.winfo_exists(self.advanced):
            if self.advanced.state() == "withdrawn":
                self.advanced.deiconify()
            self.advanced.lift()
            self.advanced.focus_force()
            return
        self._build_advanced()
        self.advanced.deiconify()
        self.advanced.lift()
        self.advanced.focus_force()


    # ---------- helpers ----------
    def log(self, msg):
        self.txt_log.insert("end", msg + ("\n" if not msg.endswith("\n") else ""))
        self.txt_log.see("end")

    def get_cam_id(self):
        v = self.var_cam.get().strip()
        m = re.search(r"(\d+)", v)
        return m.group(1) if m else "0"

    def _update_cam_buttons(self):
        cid = self.get_cam_id()
        try:
            if cid == "0":
                self.btn_back.configure(bootstyle="primary")  # Accent.TButton
                self.btn_front.configure(bootstyle="secondary")
            else:
                self.btn_front.configure(bootstyle="primary")  # Accent.TButton
                self.btn_back.configure(bootstyle="secondary")
        except Exception:
            pass

    def set_status(self, running):
        if running:
            self.lbl_status.config(text="● Transmitiendo", bg=SUCCESS_BG, fg=SUCCESS_FG)
            self.btn_start.config(state="disabled")
            self.btn_stop.config(state="normal")
        else:
            self.lbl_status.config(text="● Detenido", bg=DANGER_BG, fg=DANGER_FG)
            self.btn_start.config(state="normal")
            self.btn_stop.config(state="disabled")

    def set_rotation_label(self):
        try:
            self.lbl_rotation.config(text=f"Rotación: {self.var_rotation.get()}°")
        except Exception:
            pass

    def rotate_90(self):
        order = ["0", "90", "180", "270"]
        cur = self.var_rotation.get().strip()
        try:
            idx = order.index(cur)
        except ValueError:
            idx = 0
        self.var_rotation.set(order[(idx + 1) % len(order)])
        self.set_rotation_label()
        self.log(f"Rotación a {self.var_rotation.get()}°")
        if self.proc and self.proc.poll() is None:
            self.log("Aplicando giro: reiniciando scrcpy...")
            self.stop()
            self.after(600, self.start_async)

    def apply_rotation(self):
        self.set_rotation_label()
        if self.proc and self.proc.poll() is None:
            self.log(f"Aplicando orientación {self.var_rotation.get()}°: reiniciando scrcpy...")
            self.stop()
            self.after(600, self.start_async)
        else:
            self.log(f"Orientación {self.var_rotation.get()}° lista para el próximo inicio.")

    # ---------- adb / cámaras ----------
    def refresh_devices_async(self):
        def work():
            out, _ = run_cmd([ADB, "devices", "-l"])
            devs = parse_adb_devices(out)
            self.after(0, lambda: self._update_devices(devs, out))
        threading.Thread(target=work, daemon=True).start()

    def _update_devices(self, devs, raw):
        if devs:
            self.cb_device["values"] = devs
            self.cb_device.current(0)
            self.log(f"Dispositivos: {devs}")
            self.refresh_cameras_async()
        else:
            self.log("No se encontró ningún dispositivo. Conecta por USB y acepta depuración.\n" + raw)
            messagebox.showwarning("Sin dispositivo", "No hay dispositivos adb.\nConecta el móvil por USB y acepta la depuración.")

    def refresh_cameras_async(self):
        def work():
            out, _ = run_cmd([SCRCPY, "--list-cameras"])
            cams = parse_camera_ids(out)
            self.after(0, lambda: self._update_cams(cams, out))
        threading.Thread(target=work, daemon=True).start()

    def _update_cams(self, cams, raw):
        if cams:
            self.cams = cams
            vals = [f"{cid} - {label}" for cid, label, _ in cams]
            cur = self.get_cam_id()
            if self.cb_cam is not None:
                self.cb_cam["values"] = vals
                keep = [v for v in vals if v.startswith(cur + " ") or v.startswith(cur + " -")]
                self.var_cam.set(keep[0] if keep else vals[0])
            self._update_cam_buttons()
            self.log("Cámaras detectadas:\n" + "\n".join(vals))
            self.refresh_sizes_async()
        else:
            self.log("No se pudieron listar cámaras:\n" + raw)

    def refresh_sizes_async(self):
        cid = self.get_cam_id()
        def work():
            out, _ = run_cmd([SCRCPY, "--video-source=camera", f"--camera-id={cid}", "--list-camera-sizes"])
            sizes = parse_camera_sizes(out)
            self.after(0, lambda: self._update_sizes(sizes))
        threading.Thread(target=work, daemon=True).start()

    def _update_sizes(self, sizes):
        if self.cb_size is not None:
            self.cb_size["values"] = sizes
        if DEFAULT_SIZE in sizes:
            self.var_size.set(DEFAULT_SIZE)
        elif "1280x720" in sizes:
            self.var_size.set("1280x720")
        elif sizes:
            # Preferir 1280x720 o el primero razonable <=1920
            self.var_size.set(sizes[0])
        self.log(f"Resoluciones cámara {self.get_cam_id()}: {', '.join(sizes[:12])}...")

    def on_cam_combo(self):
        self._update_cam_buttons()
        # Si está transmitiendo, reiniciar con la nueva cámara
        if self.proc and self.proc.poll() is None:
            cid = self.get_cam_id()
            self.log(f"Cambiando a cámara {cid}...")
            self.stop()
            self.after(600, self.start_async)
        else:
            self.refresh_sizes_async()

    def quick_switch(self, cid):
        vals = []
        if self.cb_cam is not None:
            try:
                vals = list(self.cb_cam["values"])
            except Exception:
                vals = []
        match = [v for v in vals if v.startswith(cid + " ") or v.startswith(cid + " -")]
        if match:
            self.var_cam.set(match[0])
        else:
            self.var_cam.set(cid)
        self._update_cam_buttons()
        if self.proc and self.proc.poll() is None:
            self.log(f"Cambio rápido a cámara {cid}...")
            self.stop()
            self.after(600, self.start_async)
        else:
            self.refresh_sizes_async()

    # ---------- v4l2 ----------
    def check_v4l2(self):
        dev = self.var_v4l2.get().strip()
        ok = os.path.exists(dev) if os.name != "nt" else False
        if os.name == "nt":
            if self.lbl_v4l2 is not None:
                self.lbl_v4l2.config(text="Windows: no usa v4l2loopback", fg=MUTED, bg=CARD)
            if hasattr(self, "lbl_out"):
                self.lbl_out.config(text="Cámara virtual nativa (Windows): usa driver virtual externo", fg=MUTED)
            self.log("En Windows scrcpy muestra la cámara; para exponerla como webcam instala OBS Virtual Camera.")
            return False
        internal = internal_v4l2_for(dev) if ok else None
        has_gst = os.path.isfile(GST_LAUNCH)
        dual_ok = ok and bool(internal) and has_gst
        status_txt = "V4L2 + PipeWire OK" if dual_ok else ("solo V4L2 (pulsa Crear para PipeWire)" if ok else "no existe")
        if self.lbl_v4l2 is not None:
            self.lbl_v4l2.config(text=status_txt,
                                 fg=SUCCESS_FG if dual_ok else (ACCENT if ok else DANGER_FG),
                                 bg=SUCCESS_BG if dual_ok else (BG if ok else DANGER_BG))
        if hasattr(self, "lbl_out"):
            self.lbl_out.config(text=f"Cámara virtual: {dev} · {status_txt}",
                                fg=SUCCESS_FG if ok else DANGER_FG)
        if dual_ok:
            self.log(f"{dev} + {internal} + PipeWire: listo para Zoom, Cámara GNOME y navegadores.")
        elif ok:
            self.log(f"{dev}: existe (falta nodo auxiliar para PipeWire/YUYV; abre Ajustes avanzados > Crear).")
        else:
            self.log(f"{dev}: NO existe, abre Ajustes avanzados > Crear")
        return ok

    def ensure_v4l2_async(self):
        if os.name == "nt":
            self.log("Windows: v4l2loopback no aplica. Para usarlo como cámara en Windows instala OBS Virtual Camera o drivers equivalentes.")
            return
        def work():
            dev = self.var_v4l2.get().strip()
            m = re.search(r"video(\d+)", dev)
            num = int(m.group(1)) if m else 10
            aux = num + 1
            if os.path.exists(dev) and os.path.exists(f"/dev/video{aux}"):
                self.after(0, lambda: (self.check_v4l2(), self.log(f"{dev} y /dev/video{aux} ya existen")))
                return
            self.after(0, lambda: self.log(f"Configurando {dev} + /dev/video{aux} con pkexec (te pedirá contraseña)..."))
            shell_cmd = (
                f"modprobe -r v4l2loopback 2>/dev/null || true; "
                f"modprobe v4l2loopback devices=2 video_nr={num},{aux} "
                f"card_label='AndroidCam,AndroidCam-Interno' exclusive_caps=1,1 max_buffers=8"
            )
            out, code = run_cmd(["pkexec", "sh", "-c", shell_cmd], timeout=60)
            self.after(0, lambda: (self.log(out), self.check_v4l2()))
            if code != 0:
                self.after(0, lambda: messagebox.showerror(
                    "v4l2loopback",
                    f"No se pudo crear {dev}.\nInstala: sudo pacman -S v4l2loopback-dkms\n\n{out}"))
        threading.Thread(target=work, daemon=True).start()

    # ---------- start / stop ----------
    def build_cmd(self, sink_dev=None):
        cid = self.get_cam_id()
        size = self.var_size.get().strip() or DEFAULT_SIZE
        fps = self.var_fps.get().strip() or DEFAULT_FPS
        codec = self.var_codec.get().strip() or "h264"
        v4l2 = sink_dev if sink_dev is not None else (self.var_v4l2.get().strip() or DEFAULT_V4L2)
        zoom = self.var_zoom.get()

        rot = self.var_rotation.get().strip() or "0"
        cmd = [SCRCPY, "--video-source=camera", f"--camera-id={cid}",
               f"--camera-size={size}", f"--camera-fps={fps}",
               f"--video-codec={codec}",
               f"--camera-zoom={zoom:.1f}",
               f"--capture-orientation={rot}",
               f"--window-title=AndroidCam {'Frontal' if cid=='1' else 'Trasera'} {rot}deg {size}"]
        if os.name != "nt" and v4l2:
            cmd.insert(6, f"--v4l2-sink={v4l2}")
        if self.var_torch.get():
            cmd.append("--camera-torch")
        if self.var_noaudio.get():
            cmd.append("--no-audio")
        if not self.var_preview.get():
            cmd.append("--no-window")
        if self.var_ontop.get():
            cmd.append("--always-on-top")
        return cmd

    def _stop_bridge(self):
        bp = self.bridge_proc
        self.bridge_proc = None
        if bp and bp.poll() is None:
            bp.terminate()
            try:
                bp.wait(timeout=3)
            except Exception:
                bp.kill()

    def _run_dual_bridge(self, scrcpy_proc, internal_dev, pub_dev):
        """Waits for scrcpy to push frames to internal_dev, then fans out via GStreamer to:
        1) pub_dev (/dev/video10) in YUY2 format for Zoom / Chromium / Brave / OBS
        2) PipeWire Camera source (mode=provide) for GNOME Camera / Firefox / Chrome Flatpak.
        """
        deadline = time.monotonic() + 20.0
        while not self._stop_event.is_set() and scrcpy_proc.poll() is None:
            if v4l2_has_capture(internal_dev):
                break
            if time.monotonic() > deadline:
                self.after(0, lambda: self.log(f"⚠ Tiempo de espera agotado esperando frames en {internal_dev}"))
                return
            time.sleep(0.15)
        if self._stop_event.is_set() or scrcpy_proc.poll() is not None:
            return

        # Small settle delay so scrcpy finishes negotiating S_FMT on internal_dev
        time.sleep(0.25)
        if self._stop_event.is_set() or scrcpy_proc.poll() is not None:
            return

        pw_props = (
            "props,media.class=Video/Source,media.role=Camera,"
            "node.name=androidcam_camera,node.description=AndroidCam,node.nick=AndroidCam"
        )
        gst_cmd = [
            GST_LAUNCH, "-q",
            "v4l2src", f"device={internal_dev}", "!",
            "tee", "name=t",
        ]
        if pub_dev and os.path.exists(pub_dev):
            gst_cmd += [
                "t.", "!", "queue", "leaky=downstream", "max-size-buffers=2", "!",
                "videoconvert", "!", "video/x-raw,format=YUY2", "!",
                "v4l2sink", f"device={pub_dev}", "sync=false",
            ]
        gst_cmd += [
            "t.", "!", "queue", "leaky=downstream", "max-size-buffers=2", "!",
            "videoconvert", "!", "video/x-raw,format=I420", "!",
            "pipewiresink", "mode=provide", "client-name=AndroidCam",
            f"stream-properties={pw_props}", "sync=false",
        ]
        try:
            bp = subprocess.Popen(gst_cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            self.bridge_proc = bp
            self.after(0, lambda: self.log(
                f"✓ Salida activa: V4L2 YUYV ({pub_dev}) + PipeWire Camera (AndroidCam)"
            ))
            assert bp.stdout is not None
            for line in bp.stdout:
                txt = line.rstrip()
                if txt and ("ERROR" in txt or "WARN" in txt or "failed" in txt.lower()):
                    self.after(0, lambda l=txt: self.log(f"[bridge] {l}"))
        except Exception as e:
            self.after(0, lambda err=e: self.log(f"⚠ Error en puente V4L2/PipeWire: {err}"))

    def start_async(self):
        self._stop_event.clear()
        def work():
            self._stop_bridge()
            self.after(0, lambda: self.log("Iniciando..."))
            # 1. verificar dispositivo
            out, _ = run_cmd([ADB, "devices"])
            if "device" not in out or parse_adb_devices(out) == []:
                self.after(0, lambda: messagebox.showwarning("ADB", "No hay móvil conectado."))
                return
            # 2. verificar v4l2 solo en Linux
            pub_dev = self.var_v4l2.get().strip() or DEFAULT_V4L2
            internal_dev = None
            sink_dev = pub_dev
            if os.name != "nt":
                if not os.path.exists(pub_dev):
                    self.after(0, lambda: self.log(f"{pub_dev} no existe, créalo con Ajustes avanzados > Crear. Continuando con vista previa..."))
                    sink_dev = ""
                else:
                    cand = internal_v4l2_for(pub_dev)
                    if cand and os.path.isfile(GST_LAUNCH):
                        internal_dev = cand
                        sink_dev = internal_dev
                    else:
                        self.after(0, lambda: self.log(
                            f"Aviso: usando {pub_dev} directo (sin puente PipeWire/YUYV; pulsa Ajustes avanzados > Crear para habilitarlo)."
                        ))
            cmd = self.build_cmd(sink_dev=sink_dev)
            self.after(0, lambda: self.log("$ " + " ".join(cmd)))
            try:
                popen_kwargs = {}
                if os.name == 'nt':
                    popen_kwargs['creationflags'] = subprocess.CREATE_NO_WINDOW
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, **popen_kwargs)
                self.proc = proc
                self.after(0, lambda: self.set_status(True))
                if internal_dev:
                    threading.Thread(
                        target=self._run_dual_bridge,
                        args=(proc, internal_dev, pub_dev),
                        daemon=True,
                    ).start()
                # Leer salida para detectar errores
                assert proc.stdout is not None
                for line in proc.stdout:
                    self.after(0, lambda l=line: self.log(l.rstrip()))
                    if "ERROR" in line and "Capture" in line:
                        self.after(0, lambda: self.log("⚠ Error de captura: prueba con 1280x720@30 h264"))
                self._stop_bridge()
                self.after(0, lambda: self._on_proc_exit())
            except Exception as e:
                self._stop_bridge()
                self.after(0, lambda: messagebox.showerror("scrcpy", str(e)))
                self.after(0, lambda: self.set_status(False))
        threading.Thread(target=work, daemon=True).start()

    def _on_proc_exit(self):
        self._stop_bridge()
        self.set_status(False)
        self.proc = None
        self.log("Proceso terminado.")

    def stop(self):
        self._stop_event.set()
        self._stop_bridge()
        p = self.proc
        if p and p.poll() is None:
            self.log("Deteniendo...")
            p.terminate()
            try:
                p.wait(timeout=5)
            except Exception:
                p.kill()
        self.proc = None
        self.set_status(False)

    def on_close(self):
        try:
            self.stop()
        finally:
            self.destroy()


if __name__ == "__main__":
    app = AndroidCamApp()
    app.mainloop()
