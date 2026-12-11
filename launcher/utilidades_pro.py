import os
import shutil
import tkinter as tk
from tkinter import ttk, messagebox
import minecraft_launcher_lib

def reparar_archivos_juego(launcher_self):
    version = launcher_self.combo_version.get().strip()
    if not version:
        messagebox.showwarning("Versión requerida", "Selecciona una versión para verificar e integrar la reparación.")
        return
    
    if not messagebox.askyesno(
        "Auto-Reparación de Archivos",
        f"Esto verificará y descargará de nuevo los archivos base corruptos de la versión {version}.\n"
        f"Tus mundos en 'saves' y tus 'mods' NO se borrarán.\n¿Deseas continuar?"
    ):
        return

    launcher_self.actualizar_estado(f"Reparando archivos de Minecraft {version}...")

    def _worker():
        try:
            ruta_version_dir = os.path.join(launcher_self.directorio_juego, "versions", version)
            if os.path.isdir(ruta_version_dir):
                for arch in os.listdir(ruta_version_dir):
                    if arch.endswith(".json"):
                        os.remove(os.path.join(ruta_version_dir, arch))
            
            minecraft_launcher_lib.install.install_minecraft_version(
                version,
                launcher_self.directorio_juego,
                callback={
                    "setStatus": launcher_self.actualizar_estado,
                    "setProgress": launcher_self.actualizar_progreso,
                    "setMax": launcher_self.establecer_maximo_progreso
                }
            )
            launcher_self.root.after(0, lambda: messagebox.showinfo(
                "Reparación exitosa",
                f"Los archivos base de Minecraft {version} han sido reparados correctamente."
            ))
        except Exception as e:
            launcher_self.root.after(0, lambda: messagebox.showerror("Error de reparación", f"No se pudo completar:\n{e}"))
        finally:
            launcher_self.actualizar_estado("Listo para jugar")

    import threading
    threading.Thread(target=_worker, daemon=True).start()

def cambiar_tema_visual(launcher_self, evento_o_nombre=None):
    tema = evento_o_nombre if isinstance(evento_o_nombre, str) else launcher_self.combo_temas.get()
    
    paletas = {
        "Esmeralda Pro": {"main": "#161920", "card": "#1f242d", "input": "#2a303c", "accent": "#10b981", "hover": "#059669"},
        "Ciberpunk Neón": {"main": "#120f18", "card": "#1a1528", "input": "#241d38", "accent": "#f43f5e", "hover": "#e11d48"},
        "Azul Diamante": {"main": "#0f172a", "card": "#1e293b", "input": "#334155", "accent": "#38bdf8", "hover": "#0ea5e9"},
        "Ámbar Oscuro": {"main": "#18140f", "card": "#26201a", "input": "#382f26", "accent": "#fbbf24", "hover": "#f59e0b"}
    }
    
    p = paletas.get(tema, paletas["Esmeralda Pro"])
    
    global BG_MAIN, BG_CARD, BG_INPUT, ACCENT, ACCENT_HOVER
    import __main__
    __main__.BG_MAIN = p["main"]
    __main__.BG_CARD = p["card"]
    __main__.BG_INPUT = p["input"]
    __main__.ACCENT = p["accent"]
    __main__.ACCENT_HOVER = p["hover"]
    
    launcher_self.config["tema_visual"] = tema
    launcher_self.guardar_config()
    messagebox.showinfo("Tema Aplicado", f"El tema '{tema}' se guardó. Reinicia el launcher para aplicarlo por completo.")
