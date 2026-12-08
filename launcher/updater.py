import json
import os
import subprocess
import sys
import threading
from tkinter import messagebox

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

    app.actualizar_estado("Verificando actualizaciones en GitHub...")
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
        creationflags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        url_api = f"https://api.github.com/repos/{GITHUB_REPO}/releases/tags/{RELEASE_TAG}"

        res_api = subprocess.run(
            [
                "curl.exe", "-sL",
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
            if asset["name"] == EXE_NOMBRE:
                url_asset = asset["url"]
                fecha_remota = asset.get("updated_at", "")
                break

        if not url_asset:
            raise Exception(f"No se encontró {EXE_NOMBRE} en el Release '{RELEASE_TAG}'.")

        # Comprueba si ya tienes esta misma compilación instalada
        archivo_marca = os.path.abspath(os.path.join("./mi_minecraft", "version_exe.txt"))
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

        # Descarga completa esperando hasta 60 segundos
        app.actualizar_estado("Descargando nueva versión (espera unos segundos)...")
        ruta_actual = sys.executable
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
            timeout=60,
            creationflags=creationflags
        )

        # Verifica que el ejecutable completo pese más de 5 MB antes de reemplazar
        if not os.path.exists(ruta_nueva) or os.path.getsize(ruta_nueva) < 5_000_000:
            if os.path.exists(ruta_nueva):
                os.remove(ruta_nueva)
            raise Exception("La descarga no se completó correctamente.")

        with open(archivo_marca, "w", encoding="utf-8") as f:
            f.write(fecha_remota)

        ruta_bat = os.path.join(os.path.dirname(ruta_actual), "actualizar_launcher.bat")
        with open(ruta_bat, "w", encoding="utf-8") as bat:
            bat.write(
                f'@echo off\n'
                f'set "_MEIPASS2="\n'
                f'set "PYTHONPATH="\n'
                f'cd /d "{os.path.dirname(ruta_actual)}"\n'
                f'timeout /t 5 /nobreak >nul\n'
                f'move /y "{ruta_nueva}" "{ruta_actual}"\n'
                f'start "" "{ruta_actual}"\n'
                f'del "%~f0"\n'
            )

        subprocess.Popen(["cmd", "/c", ruta_bat], creationflags=creationflags)
        app.root.after(0, app.root.destroy)

    except Exception as e:
        app.root.after(0, lambda: messagebox.showerror(
            "Error al actualizar",
            f"No se pudo actualizar:\n{e}"
        ))
        app.actualizar_estado("Listo para jugar")
