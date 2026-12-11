import os
import shutil
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox

# Compatibilidad Nuitka --onefile (Nuitka usa __compiled__ en lugar de sys.frozen)
if "__compiled__" in globals() and not getattr(sys, "frozen", False):
    sys.frozen = True
    sys._MEIPASS = os.path.dirname(os.path.abspath(__file__))
    cand = os.environ.get("NUITKA_ONEFILE_BINARY") or sys.argv[0]
    if not os.path.isfile(cand):
        cand = shutil.which(cand) or os.path.abspath(cand)
    cand = os.path.abspath(cand)
    if not os.path.isfile(cand) and os.path.isfile(cand + ".exe"):
        cand += ".exe"
    if os.path.isfile(cand) and cand.lower().endswith(".exe"):
        sys.executable = cand

import seguridad
import updater
import launcher_java


def _error_fatal(mensaje: str):
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror("Acceso bloqueado", mensaje)
    root.destroy()
    sys.exit(1)


def main():
    # 1. Integridad local del .exe (siempre, con o sin internet)
    try:
        seguridad.verificar_integridad_exe()
    except seguridad.SecurityError as e:
        _error_fatal(f"Integridad del ejecutable comprometida:\n{e}")

    token = updater.obtener_token() if hasattr(updater, "obtener_token") else None

    # 2. Primera vez exige internet; siguientes veces permite offline si el sello DPAPI es válido
    try:
        verificado_online = seguridad.verificar_clave_o_offline(updater, token=token)
    except seguridad.SecurityError as e:
        _error_fatal(str(e))

    estado_sesion = {"online": verificado_online}

    # 3. Actualizador seguro sin tocar updater.py
    updater.iniciar_actualizacion = lambda app: seguridad.ejecutar_actualizacion_segura(app, updater)

    # 4. Revalidar antes de pulsar JUGAR
    jugar_orig = launcher_java.MiMinecraftLauncherJava.iniciar_proceso_juego

    def iniciar_proceso_seguro(self):
        try:
            seguridad.verificar_integridad_exe()
            estado_sesion["online"] = seguridad.verificar_clave_o_offline(updater, token=token)
        except seguridad.SecurityError as e:
            self.boton_jugar.config(state=tk.DISABLED)
            messagebox.showerror("Launcher bloqueado", str(e), parent=self.root)
            return
        return jugar_orig(self)

    launcher_java.MiMinecraftLauncherJava.iniciar_proceso_juego = iniciar_proceso_seguro

    # 5. Validar mixray-*.jar descargado contra manifest.sig
    mixray_orig = launcher_java.MiMinecraftLauncherJava.sincronizar_mixray_desde_release

    def mixray_seguro(self, dir_instancia, version_base, cargador="Fabric"):
        mixray_orig(self, dir_instancia, version_base, cargador)
        carpeta = os.path.join(dir_instancia, "mods", version_base)
        if os.path.isdir(carpeta):
            for f in os.listdir(carpeta):
                if f.startswith("mixray-") and f.endswith(".jar"):
                    seguridad.verificar_manifest_y_sha256(os.path.join(carpeta, f), f, token=token)

    launcher_java.MiMinecraftLauncherJava.sincronizar_mixray_desde_release = mixray_seguro

    ventana = tk.Tk()
    app = launcher_java.MiMinecraftLauncherJava(ventana)

    # 6. Si abrió offline, vigilar en segundo plano por si vuelve el internet y verificar con GitHub
    if not estado_sesion["online"]:
        app.actualizar_estado("Modo sin conexión (Solo un jugador)")

        def _vigilar_reconexion():
            while not estado_sesion["online"]:
                time.sleep(20)
                try:
                    if seguridad.verificar_clave_o_offline(updater, token=token):
                        estado_sesion["online"] = True
                        ventana.after(0, lambda: app.actualizar_estado("Licencia verificada en línea"))
                        break
                except seguridad.SecurityError as err:
                    def _bloquear(msg=str(err)):
                        app.boton_jugar.config(state=tk.DISABLED)
                        messagebox.showerror("Launcher bloqueado", msg, parent=ventana)
                        ventana.destroy()
                    ventana.after(0, _bloquear)
                    break

        threading.Thread(target=_vigilar_reconexion, daemon=True).start()

    ventana.mainloop()


if __name__ == "__main__":
    main()
