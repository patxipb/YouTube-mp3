# -*- coding: utf-8 -*-
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import os
import re
import subprocess
import sys
import shutil
import platform

# ── UTF-8 en Windows ──────────────────────────────────────────────────────────
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

# ── Dependency check ──────────────────────────────────────────────────────────
def check_dependencies():
    """Comprueba yt-dlp ANTES de crear la ventana principal."""
    missing = []
    try:
        import yt_dlp  # noqa: F401
    except ImportError:
        missing.append("yt-dlp")

    if not missing:
        return  # todo OK

    # Necesitamos una ventana Tk temporal para mostrar el dialogo
    root = tk.Tk()
    root.withdraw()

    answer = messagebox.askyesno(
        "Dependencias faltantes",
        f"Falta instalar: {', '.join(missing)}\n\n"
        "Quieres instalarlas ahora automaticamente?",
        parent=root,
    )
    if answer:
        try:
            kwargs = {}
            if sys.platform == "win32":
                kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install"] + missing,
                **kwargs,
            )
            messagebox.showinfo(
                "Listo",
                "Dependencias instaladas correctamente.\n\nReinicia la aplicacion.",
                parent=root,
            )
        except subprocess.CalledProcessError as e:
            messagebox.showerror(
                "Error al instalar",
                f"No se pudo instalar automaticamente:\n{e}\n\n"
                "Instala manualmente con:\n  pip install yt-dlp",
                parent=root,
            )
    root.destroy()
    sys.exit(0)


def find_ffmpeg():
    """Devuelve la ruta a ffmpeg si esta disponible, o None."""
    return shutil.which("ffmpeg")


# ── Main App ───────────────────────────────────────────────────────────────────
class YouTubeToMP3(tk.Tk):
    ACCENT  = "#E53935"
    BG      = "#0F0F0F"
    SURFACE = "#1A1A1A"
    BORDER  = "#2E2E2E"
    TEXT    = "#F0F0F0"
    SUBTEXT = "#888888"
    SUCCESS = "#4CAF50"
    WARNING = "#FF9800"

    def __init__(self):
        super().__init__()
        self.title("YouTube -> MP3")
        self.resizable(False, False)
        self.configure(bg=self.BG)
        self._center(520, 420)
        self._ffmpeg_path = find_ffmpeg()
        self._build_ui()
        if not self._ffmpeg_path:
            self.after(300, self._warn_ffmpeg)

    # ── Layout ─────────────────────────────────────────────────────────────────
    def _build_ui(self):
        # ---- Header -----------------------------------------------------------
        header = tk.Frame(self, bg=self.BG)
        header.pack(fill="x", padx=28, pady=(28, 20))

        tk.Label(
            header, text="YouTube -> MP3",
            font=("Georgia", 20, "bold"),
            fg=self.ACCENT, bg=self.BG,
        ).pack(anchor="w")
        tk.Label(
            header, text="Extrae el audio de cualquier video de YouTube",
            font=("Georgia", 10),
            fg=self.SUBTEXT, bg=self.BG,
        ).pack(anchor="w", pady=(2, 0))

        self._divider()

        # ---- URL field --------------------------------------------------------
        url_frame = tk.Frame(self, bg=self.BG)
        url_frame.pack(fill="x", padx=28, pady=(18, 0))

        tk.Label(
            url_frame, text="URL del video",
            font=("Courier New", 9, "bold"),
            fg=self.SUBTEXT, bg=self.BG,
        ).pack(anchor="w")

        entry_wrap = tk.Frame(url_frame, bg=self.BORDER, bd=0)
        entry_wrap.pack(fill="x", pady=(5, 0), ipady=1)

        self.url_var = tk.StringVar()
        self.url_entry = tk.Entry(
            entry_wrap,
            textvariable=self.url_var,
            font=("Courier New", 11),
            bg=self.SURFACE, fg=self.TEXT,
            insertbackground=self.ACCENT,
            relief="flat", bd=10,
        )
        self.url_entry.pack(fill="x")
        self.url_entry.bind("<Return>", lambda e: self._start())

        self._set_placeholder()
        self.url_entry.bind("<FocusIn>",  self._clear_placeholder)
        self.url_entry.bind("<FocusOut>", self._restore_placeholder)

        # ---- Status label -----------------------------------------------------
        self.status_var = tk.StringVar(value="")
        self.status_lbl = tk.Label(
            self, textvariable=self.status_var,
            font=("Courier New", 9),
            fg=self.SUBTEXT, bg=self.BG,
            wraplength=460, justify="left",
        )
        self.status_lbl.pack(fill="x", padx=28, pady=(10, 0))

        # ---- Progress bar -----------------------------------------------------
        style = ttk.Style(self)
        available = style.theme_names()
        if "clam" in available:
            style.theme_use("clam")
        style.configure(
            "Red.Horizontal.TProgressbar",
            troughcolor=self.SURFACE,
            background=self.ACCENT,
            bordercolor=self.BG,
            lightcolor=self.ACCENT,
            darkcolor=self.ACCENT,
        )
        self.progress = ttk.Progressbar(
            self, style="Red.Horizontal.TProgressbar",
            mode="indeterminate", length=464,
        )
        self.progress.pack(padx=28, pady=(6, 0))

        # ---- Buttons ----------------------------------------------------------
        btn_frame = tk.Frame(self, bg=self.BG)
        btn_frame.pack(fill="x", padx=28, pady=(22, 0))

        self.btn = tk.Button(
            btn_frame, text="  Convertir  ",
            font=("Georgia", 13, "bold"),
            bg=self.ACCENT, fg="white",
            activebackground="#C62828", activeforeground="white",
            relief="flat", bd=0, padx=20, pady=10,
            cursor="hand2",
            command=self._start,
        )
        self.btn.pack(side="left")

        self.clear_btn = tk.Button(
            btn_frame, text="Limpiar",
            font=("Courier New", 9),
            bg=self.SURFACE, fg=self.SUBTEXT,
            activebackground=self.BORDER, activeforeground=self.TEXT,
            relief="flat", bd=0, padx=14, pady=10,
            cursor="hand2",
            command=self._clear,
        )
        self.clear_btn.pack(side="left", padx=(10, 0))

        self._divider(top=22, bottom=0)

        tk.Label(
            self,
            text="Solo para uso personal de contenido libre de derechos.",
            font=("Courier New", 8),
            fg="#444444", bg=self.BG,
        ).pack(pady=(8, 16))

    def _divider(self, top=0, bottom=0):
        tk.Frame(self, bg=self.BORDER, height=1).pack(
            fill="x", padx=28, pady=(top, bottom)
        )

    # ── Placeholder ────────────────────────────────────────────────────────────
    def _set_placeholder(self):
        self.url_entry.insert(0, "https://www.youtube.com/watch?v=...")
        self.url_entry.config(fg=self.SUBTEXT)
        self._placeholder_active = True

    def _clear_placeholder(self, _=None):
        if self._placeholder_active:
            self.url_entry.delete(0, "end")
            self.url_entry.config(fg=self.TEXT)
            self._placeholder_active = False

    def _restore_placeholder(self, _=None):
        if not self.url_var.get().strip():
            self._set_placeholder()

    # ── FFmpeg warning ─────────────────────────────────────────────────────────
    def _warn_ffmpeg(self):
        system = platform.system()
        if system == "Windows":
            instrucciones = (
                "1. Descarga FFmpeg desde https://ffmpeg.org/download.html\n"
                "2. Extrae el ZIP y copia 'ffmpeg.exe' a una carpeta (p.ej. C:\\ffmpeg\\bin)\n"
                "3. Aniade esa carpeta al PATH del sistema\n"
                "4. Reinicia la aplicacion"
            )
        elif system == "Darwin":
            instrucciones = "Ejecuta en Terminal:\n  brew install ffmpeg"
        else:
            instrucciones = (
                "Ejecuta en Terminal:\n"
                "  sudo apt install ffmpeg       (Debian/Ubuntu)\n"
                "  sudo dnf install ffmpeg       (Fedora)\n"
                "  sudo pacman -S ffmpeg         (Arch)"
            )

        messagebox.showwarning(
            "FFmpeg no encontrado",
            "FFmpeg es necesario para convertir el audio a MP3 y no esta instalado.\n\n"
            f"{instrucciones}",
        )

    # ── Actions ────────────────────────────────────────────────────────────────
    def _clear(self):
        self.url_entry.delete(0, "end")
        self._set_placeholder()
        self._set_status("")

    def _start(self):
        url = self.url_var.get().strip()
        if self._placeholder_active or not url:
            messagebox.showwarning("URL vacia", "Por favor introduce la URL del video.")
            return
        if not re.match(r"https?://", url):
            messagebox.showwarning("URL invalida", "La URL no parece valida.")
            return
        if not self._ffmpeg_path:
            self._warn_ffmpeg()
            return

        save_path = filedialog.asksaveasfilename(
            title="Guardar audio como...",
            defaultextension=".mp3",
            filetypes=[("Archivo MP3", "*.mp3"), ("Todos los archivos", "*.*")],
        )
        if not save_path:
            return

        self._set_busy(True)
        self._set_status("Iniciando descarga...", self.SUBTEXT)
        threading.Thread(
            target=self._convert,
            args=(url, save_path),
            daemon=True,
        ).start()

    def _convert(self, url: str, out_path: str):
        import yt_dlp

        base_path = re.sub(r"\.mp3$", "", out_path, flags=re.IGNORECASE)

        ydl_opts = {
            "format": "bestaudio/best",
            "outtmpl": base_path + ".%(ext)s",
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }],
            "ffmpeg_location": os.path.dirname(self._ffmpeg_path),
            "quiet": True,
            "no_warnings": True,
            "nocheckcertificate": True,
            "progress_hooks": [self._progress_hook],
        }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                title = info.get("title", "video")
                title_safe = title.encode("ascii", errors="replace").decode("ascii")
                self.after(0, lambda t=title_safe: self._set_status(
                    f"Descargando: {t[:55]}...", self.SUBTEXT
                ))
                ydl.download([url])

            final = base_path + ".mp3"
            if os.path.exists(final):
                self._on_success(final)
            else:
                dir_part  = os.path.dirname(base_path) or "."
                base_name = os.path.basename(base_path)
                try:
                    possible = [
                        os.path.join(dir_part, f)
                        for f in os.listdir(dir_part)
                        if f.startswith(base_name)
                    ]
                    self._on_success(possible[0] if possible else final)
                except OSError:
                    self._on_success(final)

        except yt_dlp.utils.DownloadError as e:
            msg = str(e)
            if any(k in msg.lower() for k in (
                "private", "age-restricted", "members only",
                "copyright", "blocked", "not available",
                "drm", "unavailable", "sign in",
            )):
                self._on_protected()
            else:
                self._on_error(msg)
        except Exception as e:
            self._on_error(str(e))
        finally:
            self.after(0, lambda: self._set_busy(False))

    def _progress_hook(self, d):
        if d["status"] == "downloading":
            pct   = d.get("_percent_str", "").strip()
            speed = d.get("_speed_str", "").strip()
            self.after(0, lambda p=pct, s=speed: self._set_status(
                f"Descargando...  {p}  {s}", self.SUBTEXT
            ))

    # ── Result handlers ────────────────────────────────────────────────────────
    def _on_success(self, path: str):
        name = os.path.basename(path)
        self.after(0, lambda: self._set_status(f"[OK]  Guardado: {name}", self.SUCCESS))
        self.after(0, lambda: messagebox.showinfo(
            "Listo",
            f"Audio guardado correctamente:\n\n{path}",
        ))

    def _on_protected(self):
        self.after(0, lambda: self._set_status(
            "[!]  Video protegido o no disponible.", self.WARNING
        ))
        self.after(0, lambda: messagebox.showwarning(
            "Video protegido",
            "Este video no se puede descargar.\n\n"
            "Posibles causas:\n"
            "  - Esta protegido por derechos de autor\n"
            "  - Es privado o solo para miembros\n"
            "  - Tiene restriccion de edad\n"
            "  - No esta disponible en tu region\n\n"
            "Prueba con otro video de acceso libre.",
        ))

    def _on_error(self, msg: str):
        # Eliminar secuencias de color ANSI que yt-dlp incluye en los mensajes
        clean = re.sub(r"\x1b\[[0-9;]*m", "", msg)[:250]
        self.after(0, lambda: self._set_status(f"[X]  Error: {clean}", self.ACCENT))
        self.after(0, lambda: messagebox.showerror(
            "Error",
            f"No se pudo completar la conversion:\n\n{clean}",
        ))

    # ── Helpers ────────────────────────────────────────────────────────────────
    def _set_status(self, text: str, color: str = None):
        self.status_var.set(text)
        if color:
            self.status_lbl.config(fg=color)

    def _set_busy(self, busy: bool):
        if busy:
            self.btn.config(state="disabled", text="  Convirtiendo...  ")
            self.progress.start(12)
        else:
            self.btn.config(state="normal", text="  Convertir  ")
            self.progress.stop()

    def _center(self, w: int, h: int):
        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")


# ── Entry point ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    check_dependencies()
    app = YouTubeToMP3()
    app.mainloop()
