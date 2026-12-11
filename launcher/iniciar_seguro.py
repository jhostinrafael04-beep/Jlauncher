import sys
import tkinter as tk
from tkinter import messagebox

import seguridad
import updater
import launcher_java


def _mostrar_error_fatal(mensaje: str):
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror("Acceso bloqueado", mensaje)
    root.destroy()
    sys.exit(1)


def main():
    # 1. Validar que el .exe no haya sido alterado localmente
    try:
        seguridad.verificar_integridad_exe()
    except seguridad.SecurityError as e:
        _mostrar_error_fatal(f"Integridad comprometida:\n{e}")

    # 2. Validar estado remoto firmado en GitHub (bloqueo desde otro PC)
    token = updater.obtener_token() if hasattr(updater, "obtener_token") else None
    try:
        seguridad.verificar_estado_remoto(token=token)
    except seguridad.SecurityError as e:
        _mostrar_error_fatal(str(e))

    # 3. Reemplazar el actualizador en memoria sin editar updater.py
    updater.iniciar_actualizacion = lambda app: seguridad.ejecutar_actualizacion_segura(app, updater)

    # 4. Revalidar estado remoto cada vez que se presione JUGAR (sin editar launcher_java.py)
    jugar_original = launcher_java.MiMinecraftLauncherJava.iniciar_proceso_juego

    def iniciar_proceso_seguro(self):
        try:
            seguridad.verificar_integridad_exe()
            seguridad.verificar_estado_remoto(token=token)
        except seguridad.SecurityError as e:
            self.boton_jugar.config(state=tk.DISABLED)
            messagebox.showerror("Launcher bloqueado", str(e), parent=self.root)
            return
        return jugar_original(self)

    launcher_java.MiMinecraftLauncherJava.iniciar_proceso_juego = iniciar_proceso_seguro

    # 5. Iniciar tu interfaz exactamente igual que antes
    ventana = tk.Tk()
    launcher_java.MiMinecraftLauncherJava(ventana)
    ventana.mainloop()


if __name__ == "__main__":
    main()
