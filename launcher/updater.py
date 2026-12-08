import os
import subprocess
import sys
import threading
import urllib.request
from tkinter import messagebox

# Llave de identidad y configuración del repositorio
APP_LLAVE = "JLAUNCHER-PRO-KEY-2026"
GITHUB_REPO = "jhostinrafael04-beep/Jlauncher"
RELEASE_TAG = "ultima-compilacion"
EXE_NOMBRE = "JLauncher.exe"

def verificar_llave():
    """Valida que la llave de integridad del launcher coincida."""
    return APP_LLAVE == "JLAUNCHER-PRO-KEY-2026"

def iniciar_actualizacion(app):
    """Lanza la descarga y reemplazo del .exe en segundo plano."""
    if not verificar_llave():
        messagebox.showerror("Llave inválida", "La llave del ejecutable no coincide.")
        return

    app.actualizar_estado("Conectando con GitHub Releases...")
    threading.Thread(target=_ejecutar_actualizacion, args=(app,), daemon=True).start()

def _ejecutar_actualizacion(app):
    if not getattr(sys, "frozen", False):
        app.root.after(0, lambda: messagebox.showinfo(
            "Modo desarrollo",
            "Estás ejecutando el código .py.\nLa actualización automática funciona dentro de JLauncher.exe."
        ))
        app.actualizar_estado("Listo para jugar")
        return

    url_descarga = f"https://github.com/{GITHUB_REPO}/releases/download/{RELEASE_TAG}/{EXE_NOMBRE}"

    try:
        app.actualizar_estado("Descargando nueva versión...")
        ruta_actual = sys.executable
        ruta_nueva = ruta_actual + ".new"

        req = urllib.request.Request(url_descarga, headers={"User-Agent": APP_LLAVE})
        with urllib.request.urlopen(req, timeout=20) as resp, open(ruta_nueva, "wb") as salida:
            salida.write(resp.read())

        ruta_bat = os.path.join(os.path.dirname(ruta_actual), "actualizar_launcher.bat")
        with open(ruta_bat, "w", encoding="utf-8") as bat:
            bat.write(
                f'@echo off\n'
                f'timeout /t 2 /nobreak >nul\n'
                f'move /y "{ruta_nueva}" "{ruta_actual}"\n'
                f'start "" "{ruta_actual}"\n'
                f'del "%~f0"\n'
            )

        subprocess.Popen(["cmd", "/c", ruta_bat], creationflags=subprocess.CREATE_NO_WINDOW)
        app.root.after(0, app.root.destroy)

    except Exception as e:
        app.root.after(0, lambda: messagebox.showerror(
            "Error al actualizar",
            f"No se pudo descargar desde:\n{url_descarga}\n\nDetalle: {e}"
        ))
        app.actualizar_estado("Listo para jugar")
