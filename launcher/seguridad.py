import base64
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature

try:
    import edicion
    GITHUB_REPO = getattr(edicion, "GITHUB_REPO", "jhostinrafael04-beep/Jlauncher")
    RELEASE_TAG = getattr(edicion, "RELEASE_TAG", "ultima-compilacion")
    EXE_NOMBRE = getattr(edicion, "EXE_NOMBRE", "JLauncher.exe")
except ImportError:
    GITHUB_REPO = "jhostinrafael04-beep/Jlauncher"
    RELEASE_TAG = "ultima-compilacion"
    EXE_NOMBRE = "JLauncher.exe"

try:
    import build_info
    BUILD_ID = getattr(build_info, "BUILD_ID", "dev")
    BUILD_NUM = int(getattr(build_info, "BUILD_NUM", 0))
    CLAVE_PUBLICA_ED25519_B64 = getattr(build_info, "CLAVE_PUBLICA_ED25519_B64", "")
    CERT_THUMBPRINT_ESPERADO = getattr(build_info, "CERT_THUMBPRINT_ESPERADO", "")
    EXIGIR_INTERNET_SIEMPRE = bool(getattr(build_info, "MODO_ESTRICTO_ONLINE", False))
except ImportError:
    BUILD_ID = "dev"
    BUILD_NUM = 0
    CLAVE_PUBLICA_ED25519_B64 = ""
    CERT_THUMBPRINT_ESPERADO = ""
    EXIGIR_INTERNET_SIEMPRE = False

URL_BASE_REPO = f"https://api.github.com/repos/{GITHUB_REPO}/"
ENTROPIA_DPAPI = b"JLauncher-Sello-v1"


class SecurityError(Exception):
    pass


# --- Cifrado local ligado al equipo con Windows DPAPI ---
class _DATA_BLOB(ctypes.Structure):
    _fields_ = [
        ("cbData", wintypes.DWORD),
        ("pbData", ctypes.POINTER(ctypes.c_ubyte)),
    ]


def _dpapi_proteger(datos: bytes) -> bytes:
    if os.name != "nt":
        return datos
    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    kernel32.LocalFree.argtypes = [wintypes.HLOCAL]
    kernel32.LocalFree.restype = wintypes.HLOCAL
    crypt32.CryptProtectData.argtypes = [
        ctypes.POINTER(_DATA_BLOB), wintypes.LPCWSTR, ctypes.POINTER(_DATA_BLOB),
        ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(_DATA_BLOB)
    ]
    crypt32.CryptProtectData.restype = wintypes.BOOL

    buf_in = ctypes.create_string_buffer(datos, len(datos))
    buf_ent = ctypes.create_string_buffer(ENTROPIA_DPAPI, len(ENTROPIA_DPAPI))
    blob_in = _DATA_BLOB(len(datos), ctypes.cast(buf_in, ctypes.POINTER(ctypes.c_ubyte)))
    blob_ent = _DATA_BLOB(len(ENTROPIA_DPAPI), ctypes.cast(buf_ent, ctypes.POINTER(ctypes.c_ubyte)))
    blob_out = _DATA_BLOB()

    if not crypt32.CryptProtectData(ctypes.byref(blob_in), None, ctypes.byref(blob_ent), None, None, 0x1, ctypes.byref(blob_out)):
        raise SecurityError("No se pudo crear el sello de activación local.")
    try:
        return ctypes.string_at(blob_out.pbData, blob_out.cbData)
    finally:
        kernel32.LocalFree(blob_out.pbData)


def _dpapi_desproteger(datos: bytes) -> bytes:
    if os.name != "nt":
        return datos
    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    kernel32.LocalFree.argtypes = [wintypes.HLOCAL]
    kernel32.LocalFree.restype = wintypes.HLOCAL
    crypt32.CryptUnprotectData.argtypes = [
        ctypes.POINTER(_DATA_BLOB), ctypes.POINTER(wintypes.LPWSTR), ctypes.POINTER(_DATA_BLOB),
        ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(_DATA_BLOB)
    ]
    crypt32.CryptUnprotectData.restype = wintypes.BOOL

    buf_in = ctypes.create_string_buffer(datos, len(datos))
    buf_ent = ctypes.create_string_buffer(ENTROPIA_DPAPI, len(ENTROPIA_DPAPI))
    blob_in = _DATA_BLOB(len(datos), ctypes.cast(buf_in, ctypes.POINTER(ctypes.c_ubyte)))
    blob_ent = _DATA_BLOB(len(ENTROPIA_DPAPI), ctypes.cast(buf_ent, ctypes.POINTER(ctypes.c_ubyte)))
    blob_out = _DATA_BLOB()

    if not crypt32.CryptUnprotectData(ctypes.byref(blob_in), None, ctypes.byref(blob_ent), None, None, 0x1, ctypes.byref(blob_out)):
        raise SecurityError("Sello de activación inválido o de otro equipo.")
    try:
        return ctypes.string_at(blob_out.pbData, blob_out.cbData)
    finally:
        kernel32.LocalFree(blob_out.pbData)


def _ruta_sello(updater_mod) -> str:
    dir_juego = updater_mod._directorio_juego()
    os.makedirs(dir_juego, exist_ok=True)
    return os.path.join(dir_juego, "activacion.dat")


def _guardar_sello_local(updater_mod):
    if not getattr(sys, "frozen", False):
        return
    datos = json.dumps({
        "build_id": BUILD_ID,
        "exe_sha256": sha256_archivo(sys.executable),
        "activo": True,
    }).encode("utf-8")
    with open(_ruta_sello(updater_mod), "wb") as f:
        f.write(_dpapi_proteger(datos))


def _borrar_sello_local(updater_mod):
    ruta = _ruta_sello(updater_mod)
    if os.path.exists(ruta):
        try:
            os.remove(ruta)
        except Exception:
            pass


def _validar_sello_local(updater_mod):
    if not getattr(sys, "frozen", False):
        return
    ruta = _ruta_sello(updater_mod)
    if not os.path.exists(ruta):
        raise SecurityError("Primera verificación requerida.\nConéctate a internet para validar el launcher.")
    try:
        with open(ruta, "rb") as f:
            raw = f.read()
        info = json.loads(_dpapi_desproteger(raw).decode("utf-8"))
    except SecurityError:
        raise
    except Exception as e:
        raise SecurityError("Sello local dañado. Conéctate a internet para reactivar.") from e

    if not info.get("activo") or info.get("build_id") != BUILD_ID:
        raise SecurityError("Esta compilación requiere verificación por internet.")
    if info.get("exe_sha256") != sha256_archivo(sys.executable):
        raise SecurityError("El ejecutable fue modificado. No coinciden las firmas.")


# --- Validaciones de red, firma e integridad ---
def _validar_url_oficial(url: str):
    if not url.startswith("https://"):
        raise SecurityError("Solo se permiten conexiones HTTPS.")
    url_low = url.lower()
    repo_low = GITHUB_REPO.lower()
    permitidas = (
        f"https://api.github.com/repos/{repo_low}/",
        f"https://github.com/{repo_low}/",
        f"https://raw.githubusercontent.com/{repo_low}/",
        "https://objects.githubusercontent.com/",
        "https://release-assets.githubusercontent.com/",
        "https://github-releases.githubusercontent.com/",
    )
    if not url_low.startswith(permitidas):
        raise SecurityError(f"Origen bloqueado (fuera de tu repositorio):\n{url}")


def _descargar_bytes(url: str, headers_extra=None, timeout=12) -> bytes:
    _validar_url_oficial(url)
    headers = {"User-Agent": "JLauncher-Security/1.0"}
    if headers_extra:
        headers.update(headers_extra)
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        _validar_url_oficial(resp.geturl())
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
        raise SecurityError("Firma Ed25519 inválida. El archivo fue alterado o no es oficial.") from e
    return json.loads(datos_bytes.decode("utf-8"))


def verificar_integridad_exe():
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
        capture_output=True, text=True, env=env, timeout=10,
        creationflags=subprocess.CREATE_NO_WINDOW
    )
    salida = (res.stdout or "").strip()
    if "|" not in salida:
        raise SecurityError("No se pudo verificar la firma del ejecutable.")
    status, thumbprint = salida.split("|", 1)
    if status == "HashMismatch":
        raise SecurityError("El ejecutable fue modificado después de compilarse.")
    if CERT_THUMBPRINT_ESPERADO:
        if status == "NotSigned":
            raise SecurityError("El ejecutable no tiene firma digital oficial.")
        if thumbprint.strip().upper() != CERT_THUMBPRINT_ESPERADO.strip().upper():
            raise SecurityError("El certificado del ejecutable no coincide con el oficial.")


def _obtener_assets_release(token=None):
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    datos = json.loads(_descargar_bytes(f"{URL_BASE_REPO}releases/tags/{RELEASE_TAG}", headers).decode("utf-8"))
    return {a["name"]: a for a in datos.get("assets", [])}


def verificar_clave_o_offline(updater_mod, token=None) -> bool:
    """
    Devuelve True si verificó online con éxito.
    Devuelve False si no hay internet pero tiene sello DPAPI válido de una activación previa.
    Lanza SecurityError si fue revocado, alterado o nunca se activó online.
    """
    if not CLAVE_PUBLICA_ED25519_B64:
        return True

    try:
        assets = _obtener_assets_release(token)
        if "estado.json" not in assets or "estado.sig" not in assets:
            raise SecurityError("Falta estado.json / estado.sig en el release oficial.")
        headers_bin = {"Accept": "application/octet-stream"}
        if token:
            headers_bin["Authorization"] = f"Bearer {token}"
        estado_bytes = _descargar_bytes(assets["estado.json"]["url"], headers_bin)
        firma_b64 = _descargar_bytes(assets["estado.sig"]["url"], headers_bin).decode("utf-8")
        estado = verificar_firma_ed25519(estado_bytes, firma_b64)

        if not estado.get("activo", True):
            _borrar_sello_local(updater_mod)
            raise SecurityError(estado.get("mensaje", "Launcher bloqueado remotamente."))
        if BUILD_ID in estado.get("builds_bloqueados", []):
            _borrar_sello_local(updater_mod)
            raise SecurityError(estado.get("mensaje", f"Compilación {BUILD_ID} revocada."))
        if BUILD_NUM < int(estado.get("min_build", 0)):
            _borrar_sello_local(updater_mod)
            raise SecurityError(estado.get("mensaje", "Versión obsoleta. Actualiza el launcher."))

        _guardar_sello_local(updater_mod)
        return True

    except SecurityError:
        raise
    except (urllib.error.URLError, OSError, TimeoutError):
        if EXIGIR_INTERNET_SIEMPRE:
            raise SecurityError("Se requiere conexión a internet para validar el launcher.")
        _validar_sello_local(updater_mod)
        return False


def verificar_manifest_y_sha256(ruta_archivo: str, nombre_asset: str, token=None):
    if not CLAVE_PUBLICA_ED25519_B64:
        return
    assets = _obtener_assets_release(token)
    if "manifest.json" not in assets or "manifest.sig" not in assets:
        raise SecurityError("El release no contiene manifest.json / manifest.sig.")
    headers_bin = {"Accept": "application/octet-stream"}
    if token:
        headers_bin["Authorization"] = f"Bearer {token}"
    man_bytes = _descargar_bytes(assets["manifest.json"]["url"], headers_bin)
    man_sig = _descargar_bytes(assets["manifest.sig"]["url"], headers_bin).decode("utf-8")
    manifest = verificar_firma_ed25519(man_bytes, man_sig)

    esperado = manifest.get("archivos", {}).get(nombre_asset, {}).get("sha256", "").lower()
    if not esperado:
        raise SecurityError(f"'{nombre_asset}' no figura en manifest.json firmado.")
    if sha256_archivo(ruta_archivo) != esperado:
        raise SecurityError(f"El archivo '{nombre_asset}' fue alterado (SHA-256 inválido).")


def ejecutar_actualizacion_segura(app, updater_mod):
    import threading
    from tkinter import messagebox

    if not getattr(sys, "frozen", False):
        messagebox.showinfo("Modo desarrollo", f"La actualización funciona dentro de {EXE_NOMBRE}.")
        return

    app.actualizar_estado("Verificando actualización oficial en GitHub...")

    def _worker():
        try:
            token = updater_mod.obtener_token() if hasattr(updater_mod, "obtener_token") else None
            assets = _obtener_assets_release(token)
            if "manifest.json" not in assets or "manifest.sig" not in assets or EXE_NOMBRE not in assets:
                raise SecurityError("Faltan archivos firmados en el release oficial.")

            headers_bin = {"Accept": "application/octet-stream"}
            if token:
                headers_bin["Authorization"] = f"Bearer {token}"

            man_bytes = _descargar_bytes(assets["manifest.json"]["url"], headers_bin)
            man_sig = _descargar_bytes(assets["manifest.sig"]["url"], headers_bin).decode("utf-8")
            manifest = verificar_firma_ed25519(man_bytes, man_sig)

            sha_remoto = manifest.get("archivos", {}).get(EXE_NOMBRE, {}).get("sha256", "").lower()
            if not sha_remoto:
                raise SecurityError(f"{EXE_NOMBRE} no aparece en el manifiesto firmado.")

            if sha256_archivo(sys.executable) == sha_remoto:
                app.actualizar_estado("Listo para jugar")
                app.root.after(0, lambda: messagebox.showinfo("Actualizado", "Ya tienes la última versión verificada."))
                return

            app.actualizar_estado("Descargando y verificando nueva versión...")
            ruta_actual = sys.executable
            ruta_nueva = ruta_actual + ".new"
            binario = _descargar_bytes(assets[EXE_NOMBRE]["url"], headers_bin, timeout=90)
            with open(ruta_nueva, "wb") as f:
                f.write(binario)

            if sha256_archivo(ruta_nueva) != sha_remoto:
                os.remove(ruta_nueva)
                raise SecurityError("El .exe descargado no coincide con el SHA-256 firmado.")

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
            app.root.after(0, lambda err=e: messagebox.showerror("Error de Seguridad", str(err)))
            app.actualizar_estado("Listo para jugar")

    threading.Thread(target=_worker, daemon=True).start()
