import json
import os
import socket
import subprocess
import threading
import uuid
import tkinter as tk
from tkinter import ttk, messagebox
import minecraft_launcher_lib
import updater

MINERALES_DATA = {
    "Diamante": {
        "dimension": "Overworld",
        "min_y": -64,
        "max_y": 16,
        "optimo": "Y -59",
        "optimo_rango": (-60, -53),
        "consejo": "Mina en túneles cerrados; pierde probabilidad si toca aire de cuevas."
    },
    "Escombros Ancestrales (Netherite)": {
        "dimension": "Nether",
        "min_y": 8,
        "max_y": 119,
        "optimo": "Y 15 a Y 16",
        "optimo_rango": (13, 17),
        "consejo": "Nunca aparece expuesto al aire; ideal usar camas o TNT en Y 15."
    },
    "Hierro": {
        "dimension": "Overworld",
        "min_y": -64,
        "max_y": 320,
        "optimo": "Y 15 - 16 (subterráneo) / Y 232 (montañas)",
        "optimo_rango": (12, 20),
        "consejo": "También forma mega-vetas de hierro entre Y -60 y Y -8."
    },
    "Oro": {
        "dimension": "Overworld",
        "min_y": -64,
        "max_y": 32,
        "optimo": "Y -16 (hasta Y 256 en bioma Badlands/Mesa)",
        "optimo_rango": (-20, -12),
        "consejo": "En biomas Badlands (Mesa) abunda cerca de la superficie."
    },
    "Cobre": {
        "dimension": "Overworld",
        "min_y": -16,
        "max_y": 112,
        "optimo": "Y 48",
        "optimo_rango": (40, 56),
        "consejo": "Mucho más abundante en Cuevas de Estalactitas (Dripstone Caves)."
    },
    "Redstone": {
        "dimension": "Overworld",
        "min_y": -64,
        "max_y": 16,
        "optimo": "Y -59",
        "optimo_rango": (-63, -50),
        "consejo": "Se genera junto al diamante en las capas más profundas."
    },
    "Lapislázuli": {
        "dimension": "Overworld",
        "min_y": -64,
        "max_y": 64,
        "optimo": "Y 0",
        "optimo_rango": (-8, 8),
        "consejo": "Las vetas grandes en Y 0 no se generan expuestas al aire."
    },
    "Carbón": {
        "dimension": "Overworld",
        "min_y": 0,
        "max_y": 320,
        "optimo": "Y 96",
        "optimo_rango": (85, 110),
        "consejo": "No aparece por debajo de Y 0; muy común en montañas."
    },
    "Esmeralda": {
        "dimension": "Overworld",
        "min_y": -16,
        "max_y": 320,
        "optimo": "Y 236",
        "optimo_rango": (210, 260),
        "consejo": "Exclusivo de biomas montañosos (picos nevados y colinas altas)."
    },
    "Cuarzo del Nether": {
        "dimension": "Nether",
        "min_y": 10,
        "max_y": 117,
        "optimo": "Y 15 - 16 (poca lava)",
        "optimo_rango": (14, 18),
        "consejo": "Se genera en todo el Nether; Y 16 evita lagos de lava."
    }
}


class MiMinecraftLauncherJava:
    def __init__(self, root):
        self.root = root
        self.root.title("Mi Launcher - Minecraft Java")
        self.root.geometry("475x490")
        self.root.resizable(False, False)

        import sys
        if getattr(sys, "frozen", False):
            base_dir = os.path.dirname(sys.executable)
        else:
            base_dir = os.path.dirname(os.path.abspath(__file__))

        self.directorio_juego = os.path.join(base_dir, "mi_minecraft")
        self.archivo_config = os.path.join(self.directorio_juego, "launcher_config.json")
        os.makedirs(self.directorio_juego, exist_ok=True)
        os.makedirs(os.path.join(self.directorio_juego, "mods"), exist_ok=True)

        self.sock_udp = None
        self.config = self.cargar_config()
        self.crear_interfaz()
        self.reiniciar_receptor_udp()

    def cargar_config(self):
        if os.path.exists(self.archivo_config):
            try:
                with open(self.archivo_config, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {
            "usuario": "JugadorLocal",
            "version": "1.20.1",
            "ram": "2G",
            "usar_fabric": True,
            "puerto": "25599"
        }

    def guardar_config(self):
        datos = {
            "usuario": self.entrada_usuario.get().strip(),
            "version": self.combo_version.get().strip(),
            "ram": self.combo_ram.get().strip(),
            "usar_fabric": self.usar_fabric.get(),
            "puerto": self.entrada_puerto.get().strip()
        }
        with open(self.archivo_config, "w", encoding="utf-8") as f:
            json.dump(datos, f, indent=4)

    def cargar_versiones_mojang(self):
        try:
            lista = minecraft_launcher_lib.utils.get_version_list()
            releases = [v["id"] for v in lista if v["type"] == "release"]
            if releases:
                self.root.after(0, lambda: self.combo_version.config(values=releases))
        except Exception:
            pass
            
    def alternar_siempre_encima(self):
        self.root.attributes("-topmost", self.var_topmost.get())

    def crear_interfaz(self):
        barra_sup = ttk.Frame(self.root, padding=(10, 6, 10, 0))
        barra_sup.pack(fill=tk.X)
        ttk.Button(
            barra_sup,
            text="Actualizar Launcher",
            command=lambda: updater.iniciar_actualizacion(self)
        ).pack(side=tk.LEFT)

        self.var_topmost = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            barra_sup,
            text="Mantener ventana siempre encima del juego",
            variable=self.var_topmost,
            command=self.alternar_siempre_encima
        ).pack(side=tk.RIGHT)

        notebook = ttk.Notebook(self.root)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=(4, 10))

        tab_jugar = ttk.Frame(notebook, padding="15")
        tab_calc = ttk.Frame(notebook, padding="15")

        notebook.add(tab_jugar, text="  Lanzador Java  ")
        notebook.add(tab_calc, text="  Calculadora de Minerales  ")

        # --- PESTAÑA 1: LANZADOR ---
        ttk.Label(tab_jugar, text="Configuración del Perfil", font=("Segoe UI", 12, "bold")).pack(pady=(0, 12))

        ttk.Label(tab_jugar, text="Nombre de usuario:").pack(anchor=tk.W)
        self.entrada_usuario = ttk.Entry(tab_jugar, width=35)
        self.entrada_usuario.insert(0, self.config.get("usuario", "JugadorLocal"))
        self.entrada_usuario.pack(fill=tk.X, pady=(2, 10))

        marco_opciones = ttk.Frame(tab_jugar)
        marco_opciones.pack(fill=tk.X, pady=(0, 10))

        col_ver = ttk.Frame(marco_opciones)
        col_ver.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        ttk.Label(col_ver, text="Versión:").pack(anchor=tk.W)
        versiones_respaldo = ["26.4", "26.3", "26.2", "26.1", "1.21.11", "1.21.4", "1.20.1"]
        self.combo_version = ttk.Combobox(col_ver, values=versiones_respaldo, state="normal")
        threading.Thread(target=self.cargar_versiones_mojang, daemon=True).start()
        self.combo_version.set(self.config.get("version", "1.20.1"))
        self.combo_version.pack(fill=tk.X, pady=(2, 0))

        col_ram = ttk.Frame(marco_opciones)
        col_ram.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(8, 0))
        ttk.Label(col_ram, text="Memoria RAM:").pack(anchor=tk.W)
        opciones_ram = ["1G", "2G", "3G", "4G", "6G", "8G"]
        self.combo_ram = ttk.Combobox(col_ram, values=opciones_ram, state="readonly")
        self.combo_ram.set(self.config.get("ram", "2G"))
        self.combo_ram.pack(fill=tk.X, pady=(2, 0))

        self.usar_fabric = tk.BooleanVar(value=self.config.get("usar_fabric", True))
        ttk.Checkbutton(
            tab_jugar,
            text="Usar Fabric (necesario para activar tu mod X-Ray)",
            variable=self.usar_fabric
        ).pack(anchor=tk.W, pady=(5, 15))

        self.etiqueta_estado = ttk.Label(tab_jugar, text="Listo para jugar", foreground="gray")
        self.etiqueta_estado.pack(anchor=tk.W)

        self.barra_progreso = ttk.Progressbar(tab_jugar, orient=tk.HORIZONTAL, mode="determinate")
        self.barra_progreso.pack(fill=tk.X, pady=(5, 15))

        marco_botones = ttk.Frame(tab_jugar)
        marco_botones.pack(fill=tk.X)

        self.boton_jugar = ttk.Button(marco_botones, text="JUGAR", command=self.iniciar_proceso_juego)
        self.boton_jugar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))

        ttk.Button(marco_botones, text="Abrir carpeta Mods", command=self.abrir_carpeta_mods).pack(side=tk.RIGHT)

        # --- PESTAÑA 2: CALCULADORA DE MINERALES ---
        ttk.Label(tab_calc, text="1. Consultar altura por mineral:", font=("Segoe UI", 10, "bold")).pack(anchor=tk.W)

        self.combo_mineral = ttk.Combobox(tab_calc, values=list(MINERALES_DATA.keys()), state="readonly")
        self.combo_mineral.set("Diamante")
        self.combo_mineral.pack(fill=tk.X, pady=(3, 6))
        self.combo_mineral.bind("<<ComboboxSelected>>", self.mostrar_info_mineral)

        self.lbl_info_mineral = ttk.Label(tab_calc, text="", wraplength=415, justify=tk.LEFT, foreground="#1a4d2e")
        self.lbl_info_mineral.pack(fill=tk.X, pady=(0, 10))
        self.mostrar_info_mineral()

        ttk.Separator(tab_calc, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=4)

        ttk.Label(tab_calc, text="2. Probabilidad en tu altura Y actual:", font=("Segoe UI", 10, "bold")).pack(anchor=tk.W, pady=(4, 3))

        fila_y = ttk.Frame(tab_calc)
        fila_y.pack(fill=tk.X, pady=(2, 6))

        ttk.Label(fila_y, text="Capa Y:").pack(side=tk.LEFT)
        self.entrada_y = ttk.Entry(fila_y, width=8)
        self.entrada_y.insert(0, "-59")
        self.entrada_y.pack(side=tk.LEFT, padx=(5, 10))

        self.combo_dim = ttk.Combobox(fila_y, values=["Overworld", "Nether"], state="readonly", width=11)
        self.combo_dim.set("Overworld")
        self.combo_dim.pack(side=tk.LEFT, padx=(0, 10))

        ttk.Button(fila_y, text="Calcular", command=self.calcular_por_altura).pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.lbl_resultado_y = ttk.Label(tab_calc, text="", wraplength=415, justify=tk.LEFT)
        self.lbl_resultado_y.pack(fill=tk.X, pady=(4, 8))
        self.calcular_por_altura()

        ttk.Separator(tab_calc, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=4)

        fila_sync = ttk.Frame(tab_calc)
        fila_sync.pack(fill=tk.X, pady=(4, 0))

        ttk.Label(fila_sync, text="Puerto UDP:").pack(side=tk.LEFT)
        self.entrada_puerto = ttk.Entry(fila_sync, width=7)
        self.entrada_puerto.insert(0, self.config.get("puerto", "25599"))
        self.entrada_puerto.pack(side=tk.LEFT, padx=(4, 8))

        self.var_sync = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            fila_sync,
            text="Sincronizar capa Y en tiempo real",
            variable=self.var_sync,
            command=self.reiniciar_receptor_udp
        ).pack(side=tk.LEFT)

    def mostrar_info_mineral(self, event=None):
        nombre = self.combo_mineral.get()
        datos = MINERALES_DATA.get(nombre)
        if datos:
            texto = (
                f"• Dimensión: {datos['dimension']}  |  Rango total: Y {datos['min_y']} a Y {datos['max_y']}\n"
                f"• Mejor altura: {datos['optimo']}\n"
                f"• Dato: {datos['consejo']}"
            )
            self.lbl_info_mineral.config(text=texto)

    def calcular_por_altura(self):
        try:
            y = int(self.entrada_y.get().strip())
        except ValueError:
            self.lbl_resultado_y.config(text="Ingresa un número entero válido para la capa Y.", foreground="red")
            return

        dim = self.combo_dim.get()
        optimos = []
        posibles = []

        for nombre, datos in MINERALES_DATA.items():
            if datos["dimension"] != dim:
                continue
            if datos["min_y"] <= y <= datos["max_y"]:
                r_min, r_max = datos["optimo_rango"]
                if r_min <= y <= r_max:
                    optimos.append(nombre)
                else:
                    posibles.append(nombre)

        if not optimos and not posibles:
            self.lbl_resultado_y.config(
                text=f"En Y {y} ({dim}) no se generan minerales estándar.",
                foreground="gray"
            )
            return

        lineas = []
        if optimos:
            lineas.append(f"★ Probabilidad MÁXIMA: {', '.join(optimos)}")
        if posibles:
            lineas.append(f"• También aparecen: {', '.join(posibles)}")

        self.lbl_resultado_y.config(text="\n".join(lineas), foreground="black")

    def reiniciar_receptor_udp(self):
        if self.sock_udp:
            try:
                self.sock_udp.close()
            except Exception:
                pass
            self.sock_udp = None

        if not self.var_sync.get():
            return

        try:
            puerto = int(self.entrada_puerto.get().strip())
            self.sock_udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.sock_udp.bind(("127.0.0.1", puerto))
            threading.Thread(target=self.escuchar_coordenadas, daemon=True).start()
        except Exception as e:
            messagebox.showerror("Error de puerto", f"No se pudo abrir el puerto UDP:\n{e}")

    def escuchar_coordenadas(self):
        while self.var_sync.get() and self.sock_udp:
            try:
                datos, _ = self.sock_udp.recvfrom(1024)
                y_str, dim = datos.decode("utf-8").split("|")
                self.root.after(0, lambda y=y_str, d=dim: self.actualizar_desde_juego(y, d))
            except Exception:
                break

    def actualizar_desde_juego(self, y_str, dim):
        self.entrada_y.delete(0, tk.END)
        self.entrada_y.insert(0, y_str)
        self.combo_dim.set(dim)
        self.calcular_por_altura()

    def abrir_carpeta_mods(self):
        ruta_mods = os.path.join(self.directorio_juego, "mods")
        if os.name == 'nt':
            os.startfile(ruta_mods)
        else:
            subprocess.Popen(["xdg-open", ruta_mods])

    def actualizar_estado(self, texto):
        self.root.after(0, lambda: self.etiqueta_estado.config(text=texto))

    def actualizar_progreso(self, valor):
        self.root.after(0, lambda: self.barra_progreso.config(value=valor))

    def establecer_maximo_progreso(self, maximo):
        self.root.after(0, lambda: self.barra_progreso.config(maximum=maximo))

    def iniciar_proceso_juego(self):
        usuario = self.entrada_usuario.get().strip()
        version = self.combo_version.get().strip()
        ram = self.combo_ram.get().strip()

        if not usuario or not version:
            messagebox.showwarning("Datos incompletos", "Ingresa un nombre de usuario y una versión.")
            return

        self.guardar_config()
        self.boton_jugar.config(state=tk.DISABLED)
        hilo = threading.Thread(target=self.instalar_y_lanzar, args=(usuario, version, ram), daemon=True)
        hilo.start()

    def instalar_y_lanzar(self, usuario, version_base, ram):
        callback = {
            "setStatus": self.actualizar_estado,
            "setProgress": self.actualizar_progreso,
            "setMax": self.establecer_maximo_progreso
        }

        try:
            version_a_lanzar = version_base

            if self.usar_fabric.get():
                # 1. Comprueba si Fabric para esa versión ya está instalado
                version_a_lanzar = None
                versiones_instaladas = minecraft_launcher_lib.utils.get_installed_versions(self.directorio_juego)
                for v in versiones_instaladas:
                    if "fabric-loader" in v["id"] and v["id"].endswith(f"-{version_base}"):
                        version_a_lanzar = v["id"]
                        break

                # 2. Solo lo instala si no existía previamente
                if not version_a_lanzar:
                    self.actualizar_estado(f"Instalando Minecraft {version_base} + Fabric...")
                    minecraft_launcher_lib.fabric.install_fabric(
                        version_base,
                        self.directorio_juego,
                        callback=callback
                    )
                    versiones_instaladas = minecraft_launcher_lib.utils.get_installed_versions(self.directorio_juego)
                    for v in versiones_instaladas:
                        if "fabric-loader" in v["id"] and v["id"].endswith(version_base):
                            version_a_lanzar = v["id"]
                            break
            else:
                self.actualizar_estado(f"Verificando Minecraft Vanilla {version_base}...")
                minecraft_launcher_lib.install.install_minecraft_version(
                    version_base,
                    self.directorio_juego,
                    callback=callback
                )

            self.actualizar_estado("Iniciando Java...")
            opciones = {
                "username": usuario,
                "uuid": str(uuid.uuid3(uuid.NAMESPACE_DNS, usuario)),
                "token": "0",
                "jvmArguments": [f"-Xmx{ram}", "-Xms1G"],
                "launcherName": "MiLauncherJava",
                "launcherVersion": "1.2"
            }

            comando = minecraft_launcher_lib.command.get_minecraft_command(
                version_a_lanzar,
                self.directorio_juego,
                opciones
            )

            self.actualizar_estado("Juego en ejecución")
            self.root.after(0, lambda: self.boton_jugar.config(state=tk.NORMAL))

            import time
            inicio = time.time()
            creationflags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            resultado = subprocess.run(
                comando,
                creationflags=creationflags,
                capture_output=True,
                text=True
            )
            duracion = time.time() - inicio

            if duracion < 4:
                ruta_log = os.path.join(self.directorio_juego, "ultimo_log_java.txt")
                with open(ruta_log, "w", encoding="utf-8") as f:
                    f.write("COMANDO EJECUTADO:\n" + " ".join(comando) + "\n\n")
                    f.write("SALIDA:\n" + resultado.stdout + "\n\n")
                    f.write("ERRORES:\n" + resultado.stderr)
                self.root.after(0, lambda: messagebox.showerror(
                    "Minecraft se cerró rápido",
                    f"El juego se cerró en {duracion:.1f}s.\nRevisa el archivo:\n{ruta_log}"
                ))
            self.actualizar_estado("Listo para jugar")

        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", f"Ocurrió un problema:\n{e}"))
            self.actualizar_estado("Error al iniciar")
            self.root.after(0, lambda: self.boton_jugar.config(state=tk.NORMAL))


if __name__ == "__main__":
    ventana = tk.Tk()
    app = MiMinecraftLauncherJava(ventana)
    ventana.mainloop()
