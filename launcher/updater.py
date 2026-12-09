import json
import os
import subprocess
import sys
import threading
import urllib.request
from tkinter import messagebox

APP_LLAVE = "JLAUNCHER-PRO-KEY-2026"

try:
    import edicion
    EDICION = getattr(edicion, "EDICION", "PRIVADA")
    GITHUB_REPO = getattr(edicion, "GITHUB_REPO", "jhostinrafael04-beep/Jlauncher")
    RELEASE_TAG = getattr(edicion, "RELEASE_TAG", "ultima-compilacion")
    EXE_NOMBRE = getattr(edicion, "EXE_NOMBRE", "JLauncher.exe")
    TITULO = getattr(edicion, "TITULO", "JLauncher Pro - Minecraft Java")
except ImportError:
    EDICION = "PRIVADA"
    GITHUB_REPO = "jhostinrafael04-beep/Jlauncher"
    RELEASE_TAG = "ultima-compilacion"
    EXE_NOMBRE = "JLauncher.exe"
    TITULO = "JLauncher Pro - Minecraft Java"

try:
    import secret_key
    TOKEN_EMPAQUETADO = secret_key.TOKEN
except ImportError:
    TOKEN_EMPAQUETADO = ""


def verificar_llave():
    return APP_LLAVE == "JLAUNCHER-PRO-KEY-2026"


def _directorio_juego():
    if getattr(sys, "frozen", False):
        base = os.path.dirname(sys.executable)
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "mi_minecraft")


def obtener_token():
    if TOKEN_EMPAQUETADO:
        return TOKEN_EMPAQUETADO.strip()
    ruta_token = os.path.join(_directorio_juego(), "github_token.txt")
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
            "No se encontró el secreto compilado ni el archivo mi_minecraft/github_token.txt"
        )
        return

    app.actualizar_estado("Verificando actualizaciones en GitHub...")
    threading.Thread(target=_ejecutar_actualizacion, args=(app, token), daemon=True).start()


def _entorno_limpio():
    env = os.environ.copy()
    for k in list(env.keys()):
        if k.startswith("_MEI") or k.startswith("_PYI") or k in ("PYTHONPATH", "PYTHONHOME", "TCL_LIBRARY", "TK_LIBRARY"):
            env.pop(k, None)
    if "PATH" in env:
        env["PATH"] = os.pathsep.join(p for p in env["PATH"].split(os.pathsep) if "_MEI" not in p)
    return env


def _ejecutar_actualizacion(app, token):
    if not getattr(sys, "frozen", False):
        app.root.after(0, lambda: messagebox.showinfo(
            "Modo desarrollo",
            f"La actualización automática funciona dentro de {EXE_NOMBRE}."
        ))
        app.actualizar_estado("Listo para jugar")
        return

    try:
        creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        url_api = f"https://api.github.com/repos/{GITHUB_REPO}/releases/tags/{RELEASE_TAG}"

        res_api = subprocess.run(
            [
                "curl.exe", "-sL",
                "-H", f"User-Agent: {APP_LLAVE}",
                "-H", f"Authorization: Bearer {token}",
                "-H", "Accept: application/vnd.github+json",
                url_api
            ],
            capture_output=True,
            text=True,
            timeout=20,
            creationflags=creationflags
        )

        if res_api.returncode != 0 or not res_api.stdout.strip():
            raise Exception(f"Sin respuesta de GitHub: {res_api.stderr}")

        datos = json.loads(res_api.stdout)
        if "assets" not in datos:
            raise Exception(f"Respuesta de GitHub: {datos.get('message', 'Token inválido o Release no encontrado')}")

        url_asset = None
        fecha_remota = None
        for asset in datos.get("assets", []):
            if asset.get("name") == EXE_NOMBRE:
                url_asset = asset.get("url")
                fecha_remota = asset.get("updated_at", "")
                break

        if not url_asset:
            raise Exception(f"No se encontró {EXE_NOMBRE} en el Release '{RELEASE_TAG}'.")

        dir_juego = _directorio_juego()
        os.makedirs(dir_juego, exist_ok=True)
        archivo_marca = os.path.join(dir_juego, f"ultima_version_{EDICION.lower()}.txt")

        fecha_local = ""
        if os.path.exists(archivo_marca):
            with open(archivo_marca, "r", encoding="utf-8") as f:
                fecha_local = f.read().strip()

        if fecha_remota and fecha_remota == fecha_local:
            app.actualizar_estado("Listo para jugar")
            app.root.after(0, lambda: messagebox.showinfo(
                "Launcher actualizado",
                "Ya tienes la última versión instalada.\nNo es necesario descargar nada."
            ))
            return

        app.actualizar_estado("Descargando nueva versión (espera unos segundos)...")
        ruta_actual = sys.executable
        carpeta_exe = os.path.dirname(ruta_actual)
        ruta_nueva = ruta_actual + ".new"

        subprocess.run(
            [
                "curl.exe", "-sL",
                "-H", f"Authorization: Bearer {token}",
                "-H", "Accept: application/octet-stream",
                "-o", ruta_nueva,
                url_asset
            ],
            capture_output=True,
            text=True,
            timeout=90,
            creationflags=creationflags
        )

        es_valido = False
        if os.path.exists(ruta_nueva) and os.path.getsize(ruta_nueva) > 5_000_000:
            with open(ruta_nueva, "rb") as f:
                es_valido = (f.read(2) == b"MZ")

        if not es_valido:
            if os.path.exists(ruta_nueva):
                os.remove(ruta_nueva)
            raise Exception("La descarga quedó incompleta o corrupta.")

        with open(archivo_marca, "w", encoding="utf-8") as f:
            f.write(fecha_remota or "")

        ruta_bat = os.path.join(carpeta_exe, "actualizar_launcher.bat")
        with open(ruta_bat, "w", encoding="utf-8") as bat:
            bat.write(
                f'@echo off\n'
                f'set "_MEIPASS2="\n'
                f'set "PYTHONPATH="\n'
                f'set "PYTHONHOME="\n'
                f'cd /d "{carpeta_exe}"\n'
                f'for /L %%i in (1,1,15) do (\n'
                f'    timeout /t 1 /nobreak >nul\n'
                f'    move /y "{ruta_nueva}" "{ruta_actual}" >nul 2>&1\n'
                f'    if not errorlevel 1 goto listo\n'
                f')\n'
                f':listo\n'
                f'timeout /t 1 /nobreak >nul\n'
                f'explorer.exe "{ruta_actual}"\n'
                f'del "%~f0"\n'
            )

        subprocess.Popen(
            ["cmd", "/c", ruta_bat],
            env=_entorno_limpio(),
            creationflags=creationflags
        )
        app.root.after(150, lambda: os._exit(0))

    except Exception as e:
        app.root.after(0, lambda: messagebox.showerror(
            "Error al actualizar",
            f"No se pudo actualizar:\n{e}"
        ))
        app.actualizar_estado("Listo para jugar")
