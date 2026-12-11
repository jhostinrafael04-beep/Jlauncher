import base64
import hashlib
import json
import os
import subprocess
import sys
import urllib.request
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature

# ==============================================================================
# CONFIGURACIÓN DE SEGURIDAD (rellena estos datos tras generar tus claves)
# ==============================================================================
GITHUB_REPO = "jhostinrafael04-beep/Jlauncher"
RELEASE_TAG = "ultima-compilacion"
BUILD_ID = "v4.1-001"
BUILD_NUM = 1

# Clave PÚBLICA Ed25519 en Base64 (32 bytes). La clave PRIVADA solo va en GitHub Secrets.
CLAVE_PUBLICA_ED25519_B64 = ""

# Thumbprint SHA-1 de tu certificado Code Signing (opcional hasta que firmes el .exe).
CERT_THUMBPRINT_ESPERADO = ""

# Si es True, sin internet o sin respuesta válida de GitHub no deja iniciar el launcher.
MODO_ESTRICTO_ONLINE = False

URL_BASE_REPO = f"https://api.github.com/repos/{GITHUB_REPO}/"
URL_RAW_BASE = f"https://raw.githubusercontent.com/{GITHUB_REPO}/"


def _validar_url_oficial(url: str):
    if not url.startswith("https://"):
        raise SecurityError("Solo se permiten conexiones HTTPS.")
    permitidas = (
        URL_BASE_REPO,
        URL_RAW_BASE,
        f"https://github.com/{GITHUB_REPO}/",
        "https://objects.githubusercontent.com/",
        "https://release-assets.githubusercontent.com/",
    )
    if not url.startswith(permitidas):
        raise SecurityError(f"Origen bloqueado (no pertenece al repositorio oficial): {url}")


class SecurityError(Exception):
    pass


def _descargar_bytes(url: str, headers_extra=None, timeout=15) -> bytes:
    _validar_url_oficial(url)
    headers = {"User-Agent": "JLauncher-Security/1.0"}
    if headers_extra:
        headers.update(headers_extra)
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        _validar_url_oficial(resp.geturl())  # Verifica también tras redirecciones
        return resp.read()


def sha256_archivo(ruta: str) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(65536), b""):
            h.update(bloque)
    return h.hexdigest().lower()


def verificar_firma_ed25519(datos_bytes: bytes, firma_b64: str) -> dict:
    if not CLAVE_PUBLICA_ED25519_B64:
        return json.loads(datos_bytes.decode("utf-8"))
    try:
        pub = Ed25519PublicKey.from_public_bytes(base64.b64decode(CLAVE_PUBLICA_ED25519_B64))
        pub.verify(base64.b64decode(firma_b64.strip()), datos_bytes)
    except (InvalidSignature, Exception) as e:
        raise SecurityError("Firma criptográfica inválida. Archivo alterado o no oficial.") from e
    return json.loads(datos_bytes.decode("utf-8"))


def verificar_integridad_exe():
    """Comprueba que el .exe compilado no haya sido alterado tras firmarse en GitHub."""
    if not getattr(sys, "frozen", False) or os.name != "nt":
        return

    env = os.environ.copy()
    env["TARGET_EXE"] = sys.executable
    ps = (
        "$s = Get-AuthenticodeSignature -LiteralPath $env:TARGET_EXE; "
        "$tp = if ($s.SignerCertificate) { $s.SignerCertificate.Thumbprint } else { '' }; "
        "Write-Output \"$($s.Status)|$tp\""
    )
    res = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
        capture_output=True,
        text=True,
        env=env,
        timeout=10,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    salida = (res.stdout or "").strip()
    if "|" not in salida:
        raise SecurityError("No se pudo verificar la firma del ejecutable.")

    status, thumbprint = salida.split("|", 1)
    if status == "HashMismatch":
        raise SecurityError("El ejecutable fue modificado después de compilarse.")
    if CERT_THUMBPRINT_ESPERADO:
        if status == "NotSigned":
            raise SecurityError("El ejecutable no tiene firma digital.")
        if thumbprint.strip().upper() != CERT_THUMBPRINT_ESPERADO.strip().upper():
            raise SecurityError("El certificado del ejecutable no coincide con el oficial.")


def verificar_estado_remoto(token=None):
    """Consulta estado.json y estado.sig en el release/repo oficial para bloqueo remoto."""
    if not CLAVE_PUBLICA_ED25519_B64:
        return  # Sin clave configurada aún, no bloquea en desarrollo

    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        url_json = f"{URL_RAW_BASE}main/estado.json"
        url_sig = f"{URL_RAW_BASE}main/estado.sig"
        estado_bytes = _descargar_bytes(url_json, headers_extra=headers)
        firma_b64 = _descargar_bytes(url_sig, headers_extra=headers).decode("utf-8")
        estado = verificar_firma_ed25519(estado_bytes, firma_b64)
    except SecurityError:
        raise
    except Exception as e:
        if MODO_ESTRICTO_ONLINE:
            raise SecurityError(f"Se requiere conexión oficial para validar el launcher.\n({e})") from e
        return

    if not estado.get("activo", True):
        raise SecurityError(estado.get("mensaje", "Launcher deshabilitado remotamente por el autor."))
    if BUILD_ID in estado.get("builds_bloqueados", []):
        raise SecurityError(estado.get("mensaje", f"La compilación {BUILD_ID} fue revocada."))
    if BUILD_NUM < int(estado.get("min_build", 0)):
        raise SecurityError(estado.get("mensaje", "Versión obsoleta. Descarga la última versión desde GitHub."))


def ejecutar_actualizacion_segura(app, updater_mod):
    """Reemplaza la lógica de actualización validando origen, firma Ed25519 y SHA-256."""
    import threading
    from tkinter import messagebox

    if not getattr(sys, "frozen", False):
        messagebox.showinfo("Modo desarrollo", "La actualización segura funciona dentro del .exe compilado.")
        return

    app.actualizar_estado("Verificando actualización oficial en GitHub...")

    def _worker():
        try:
            token = updater_mod.obtener_token() if hasattr(updater_mod, "obtener_token") else None
            headers_api = {"Accept": "application/vnd.github+json"}
            if token:
                headers_api["Authorization"] = f"Bearer {token}"

            url_release = f"{URL_BASE_REPO}releases/tags/{updater_mod.RELEASE_TAG}"
            datos = json.loads(_descargar_bytes(url_release, headers_extra=headers_api).decode("utf-8"))
            assets = {a["name"]: a for a in datos.get("assets", [])}

            if "manifest.json" not in assets or "manifest.sig" not in assets:
                raise SecurityError("El release oficial no contiene manifest.json / manifest.sig.")

            headers_bin = {"Accept": "application/octet-stream"}
            if token:
                headers_bin["Authorization"] = f"Bearer {token}"

            man_bytes = _descargar_bytes(assets["manifest.json"]["url"], headers_extra=headers_bin)
            man_sig = _descargar_bytes(assets["manifest.sig"]["url"], headers_extra=headers_bin).decode("utf-8")
            manifest = verificar_firma_ed25519(man_bytes, man_sig)

            exe_nombre = updater_mod.EXE_NOMBRE
            info_exe = manifest.get("archivos", {}).get(exe_nombre)
            if not info_exe or exe_nombre not in assets:
                raise SecurityError(f"{exe_nombre} no está registrado en el manifiesto firmado.")

            dir_juego = updater_mod._directorio_juego()
            os.makedirs(dir_juego, exist_ok=True)
            marca = os.path.join(dir_juego, f"sha256_{updater_mod.EDICION.lower()}.txt")
            hash_actual = sha256_archivo(sys.executable)
            if hash_actual == info_exe["sha256"].lower():
                app.actualizar_estado("Listo para jugar")
                app.root.after(0, lambda: messagebox.showinfo("Actualizado", "Ya tienes la última versión oficial verificada."))
                return

            app.actualizar_estado("Descargando y verificando nueva versión...")
            ruta_actual = sys.executable
            ruta_nueva = ruta_actual + ".new"
            binario = _descargar_bytes(assets[exe_nombre]["url"], headers_extra=headers_bin, timeout=90)

            with open(ruta_nueva, "wb") as f:
                f.write(binario)

            if sha256_archivo(ruta_nueva) != info_exe["sha256"].lower():
                os.remove(ruta_nueva)
                raise SecurityError("El archivo descargado no coincide con el SHA-256 firmado.")

            with open(marca, "w", encoding="utf-8") as f:
                f.write(info_exe["sha256"].lower())

            carpeta_exe = os.path.dirname(ruta_actual)
            ruta_bat = os.path.join(carpeta_exe, "actualizar_launcher.bat")
            with open(ruta_bat, "w", encoding="utf-8") as bat:
                bat.write(
                    f"@echo off\n"
                    f"chcp 65001 >nul\n"
                    f'cd /d "{carpeta_exe}"\n'
                    f"for /L %%i in (1,1,15) do (\n"
                    f"    timeout /t 1 /nobreak >nul\n"
                    f'    move /y "{ruta_nueva}" "{ruta_actual}" >nul 2>&1\n'
                    f"    if not errorlevel 1 goto listo\n"
                    f")\n"
                    f":listo\n"
                    f"timeout /t 1 /nobreak >nul\n"
                    f'explorer.exe "{ruta_actual}"\n'
                    f'del "%~f0"\n'
                )

            creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            subprocess.Popen(["cmd", "/c", ruta_bat], env=updater_mod._entorno_limpio(), creationflags=creationflags)
            app.root.after(150, lambda: os._exit(0))
        except Exception as e:
            app.root.after(0, lambda err=e: messagebox.showerror("Seguridad / Actualización", str(err)))
            app.actualizar_estado("Listo para jugar")

    threading.Thread(target=_worker, daemon=True).start()
