import os
import sys
import tkinter as tk
from tkinter import messagebox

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
    try:
        seguridad.verificar_integridad_exe()
    except seguridad.SecurityError as e:
        _error_fatal(f"Integridad del ejecutable comprometida:\n{e}")

    token = updater.obtener_token() if hasattr(updater, "obtener_token") else None
    try:
        seguridad.verificar_estado_remoto(token=token)
    except seguridad.SecurityError as e:
        _error_fatal(str(e))

    # Reemplazar actualizador y validar JUGAR + JARs descargados sin tocar updater.py ni launcher_java.py
    updater.iniciar_actualizacion = lambda app: seguridad.ejecutar_actualizacion_segura(app, updater)

    jugar_orig = launcher_java.MiMinecraftLauncherJava.iniciar_proceso_juego
    def iniciar_proceso_seguro(self):
        try:
            seguridad.verificar_integridad_exe()
            seguridad.verificar_estado_remoto(token=token)
        except seguridad.SecurityError as e:
            self.boton_jugar.config(state=tk.DISABLED)
            messagebox.showerror("Launcher bloqueado", str(e), parent=self.root)
            return
        return jugar_orig(self)
    launcher_java.MiMinecraftLauncherJava.iniciar_proceso_juego = iniciar_proceso_seguro

    # Validar mixray-*.jar descargado contra manifest.sig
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
    launcher_java.MiMinecraftLauncherJava(ventana)
    ventana.mainloop()


if __name__ == "__main__":
    main()
