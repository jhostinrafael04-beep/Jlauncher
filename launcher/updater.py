import json
import os
import subprocess
import sys
import threading
import urllib.request
from tkinter import messagebox

# Llave de identidad y configuración del repositorio privado
APP_LLAVE = "JLAUNCHER-PRO-KEY-2026"
GITHUB_REPO = "jhostinrafael04-beep/Jlauncher"
RELEASE_TAG = "ultima-compilacion"
EXE_NOMBRE = "JLauncher.exe"

try:
    import secret_key
    TOKEN_EMPAQUETADO = secret_key.TOKEN
except ImportError:
    TOKEN_EMPAQUETADO = ""

def verificar_llave():
    return APP_LLAVE == "JLAUNCHER-PRO-KEY-2026"

def obtener_token():
    if TOKEN_EMPAQUETADO:
        return TOKEN_EMPAQUETADO.strip()
    ruta_token = os.path.abspath(os.path.join("./mi_minecraft", "github_token.txt"))
    if os.path.exists(ruta_token):
        with open(ruta_token, "r", encoding="utf-8") as f:
            return f.read().strip()
    return None

def iniciar_actualizacion(app):
    if not verificar_llave():
        messagebox.showerror("Llave inválida", "La llave del ejecutable no coincide.")
        return

    token = obtener_token()
    if not token:
        messagebox.showwarning(
            "Token no encontrado",
            "No se encontró el secreto compilado ni el archivo mi_minecraft/github_token.txt."
        )
        return

    app.actualizar_estado("Conectando con repositorio privado...")
    threading.Thread(target=_ejecutar_actualizacion, args=(app, token), daemon=True).start()

def _ejecutar_actualizacion(app, token):
    if not getattr(sys, "frozen", False):
        app.root.after(0, lambda: messagebox.showinfo(
            "Modo desarrollo",
            "La actualización automática funciona dentro de JLauncher.exe."
        ))
        app.actualizar_estado("Listo para jugar")
        return

    try:
        url_api = f"https://github.com{GITHUB_REPO}/releases/tags/{RELEASE_TAG}"
        req_api = urllib.request.Request(
            url_api,
            headers={
                "User-Agent": APP_LLAVE,
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json"
            }
        )
        with urllib.request.urlopen(req_api, timeout=15) as resp:
            datos = json.loads(resp.read().decode("utf-8"))

        url_asset = None
        for asset in datos.get("assets", []):
            if asset["name"] == EXE_NOMBRE:
                url_asset = asset["url"]
                break

        if not url_asset:
            raise Exception(f"No se encontró {EXE_NOMBRE} en el Release '{RELEASE_TAG}'.")

        app.actualizar_estado("Descargando actualización privada...")
        ruta_actual = sys.executable
        ruta_nueva = ruta_actual + ".new"

        req_descarga = urllib.request.Request(
            url_asset,
            headers={
                "User-Agent": APP_LLAVE,
                "Authorization": f"Bearer {token}",
                "Accept": "application/octet-stream"
            }
        )
        with urllib.request.urlopen(req_descarga, timeout=25) as resp, open(ruta_nueva, "wb") as salida:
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
            f"No se pudo actualizar desde el repositorio privado:\n{e}"
        ))
        app.actualizar_estado("Listo para jugar")
