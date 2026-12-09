import json
import math
import os
import re
import shutil
import socket
import subprocess
import threading
import urllib.request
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

MINERALES_RADAR = [
    "Diamante",
    "Escombros (Netherite)",
    "Hierro",
    "Oro",
    "Cobre",
    "Redstone",
    "Lapislázuli",
    "Carbón",
    "Esmeralda",
    "Cuarzo",
    "Bloques Crudos",
    "Spawners",
    "Obsidiana",
    "Cofres / Barriles",
    "Todos"
]

MINERALES_POR_DIMENSION = {
    "Overworld": {
        "Diamante", "Hierro", "Oro", "Cobre", "Redstone", "Lapislázuli",
        "Carbón", "Esmeralda", "Bloques Crudos", "Spawners", "Obsidiana",
        "Cofres / Barriles", "Todos"
    },
    "Nether": {
        "Escombros (Netherite)", "Oro", "Cuarzo", "Obsidiana",
        "Spawners", "Cofres / Barriles", "Todos"
    },
    "End": {
        "Obsidiana", "Cofres / Barriles", "Todos"
    }
}

SEEDCRACKERX_API = "https://api.github.com/repos/19MisterX98/SeedcrackerX/releases?per_page=20"


class MiMinecraftLauncherJava:
    def __init__(self, root):
        self.root = root
        self.root.title("Mi Launcher - Minecraft Java")
        self.root.geometry("515x555")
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
        self.ultima_pos = None          # (px, py, pz, dim_raw, bioma)
        self.minerales_en_vivo = {}     # {"Diamante": [(x, y, z, exp), ...], ...}
        self.ultima_dimension = None
        self.preferencia_mineral_dim = {
            "Overworld": "Diamante",
            "Nether": "Escombros (Netherite)",
            "End": "Obsidiana"
        }

        self.config = self.cargar_config()
        pref_inicial = self.config.get("mineral_radar", "Diamante")
        if pref_inicial in MINERALES_POR_DIMENSION["Overworld"]:
            self.preferencia_mineral_dim["Overworld"] = pref_inicial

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
            "puerto": "25599",
            "mineral_radar": "Diamante",
            "solo_capa": False,
            "anti_xray": False
        }

    def guardar_config(self):
        datos = {
            "usuario": self.entrada_usuario.get().strip(),
            "version": self.combo_version.get().strip(),
            "ram": self.combo_ram.get().strip(),
            "usar_fabric": self.usar_fabric.get(),
            "puerto": self.entrada_puerto.get().strip(),
            "mineral_radar": self.combo_mineral_radar.get(),
            "solo_capa": self.var_solo_capa.get(),
            "anti_xray": self.var_anti_xray.get()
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
        tab_radar = ttk.Frame(notebook, padding="15")

        notebook.add(tab_jugar, text="  Lanzador Java  ")
        notebook.add(tab_calc, text="  Calculadora  ")
        notebook.add(tab_radar, text="  Radar en Vivo  ")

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
            text="Usar Fabric (necesario para activar tus mods)",
            variable=self.usar_fabric
        ).pack(anchor=tk.W, pady=(5, 12))

        self.etiqueta_estado = ttk.Label(tab_jugar, text="Listo para jugar", foreground="gray")
        self.etiqueta_estado.pack(anchor=tk.W)

        self.barra_progreso = ttk.Progressbar(tab_jugar, orient=tk.HORIZONTAL, mode="determinate")
        self.barra_progreso.pack(fill=tk.X, pady=(5, 12))

        marco_botones = ttk.Frame(tab_jugar)
        marco_botones.pack(fill=tk.X, pady=(0, 8))

        self.boton_jugar = ttk.Button(marco_botones, text="JUGAR", command=self.iniciar_proceso_juego)
        self.boton_jugar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))

        ttk.Button(marco_botones, text="Carpeta Mods (versión)", command=self.abrir_carpeta_mods).pack(side=tk.RIGHT)

        self.boton_seedcracker = ttk.Button(
            tab_jugar,
            text="Buscar SeedCrackerX oficial para esta versión",
            command=self.iniciar_busqueda_seedcrackerx
        )
        self.boton_seedcracker.pack(fill=tk.X)

        # --- PESTAÑA 2: CALCULADORA DE MINERALES ---
        ttk.Label(tab_calc, text="1. Consultar altura por mineral:", font=("Segoe UI", 10, "bold")).pack(anchor=tk.W)

        self.combo_mineral = ttk.Combobox(tab_calc, values=list(MINERALES_DATA.keys()), state="readonly")
        self.combo_mineral.set("Diamante")
        self.combo_mineral.pack(fill=tk.X, pady=(3, 6))
        self.combo_mineral.bind("<<ComboboxSelected>>", self.mostrar_info_mineral)

        self.lbl_info_mineral = ttk.Label(tab_calc, text="", wraplength=445, justify=tk.LEFT, foreground="#1a4d2e")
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

        self.lbl_resultado_y = ttk.Label(tab_calc, text="", wraplength=445, justify=tk.LEFT)
        self.lbl_resultado_y.pack(fill=tk.X, pady=(4, 8))
        self.calcular_por_altura()

        ttk.Separator(tab_calc, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=4)

        fila_sync = ttk.Frame(tab_calc)
        fila_sync.pack(fill=tk.X, pady=(4, 0))

        ttk.Label(fila_sync, text="Puerto UDP:").pack(side=tk.LEFT)
        self.entrada_puerto = ttk.Entry(fila_sync, width=7)
        self.entrada_puerto.insert(0, self.config.get("puerto", "25599"))
        self.entrada_puerto.pack(side=tk.LEFT, padx=(4, 8))
        self.entrada_puerto.bind("<Return>", lambda e: self.reiniciar_receptor_udp())

        self.var_sync = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            fila_sync,
            text="Sincronizar datos en tiempo real",
            variable=self.var_sync,
            command=self.reiniciar_receptor_udp
        ).pack(side=tk.LEFT)

        # --- PESTAÑA 3: RADAR EN VIVO (UN JUGADOR Y SERVIDORES) ---
        ttk.Label(tab_radar, text="Radar en Vivo (Radio ±18 bloques | Auto-dimensión)", font=("Segoe UI", 10, "bold")).pack(anchor=tk.W, pady=(0, 8))

        fila_filtros = ttk.Frame(tab_radar)
        fila_filtros.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(fila_filtros, text="Rastrear:").pack(side=tk.LEFT)

        self.combo_mineral_radar = ttk.Combobox(fila_filtros, values=MINERALES_RADAR, state="readonly", width=22)
        mineral_guardado = self.config.get("mineral_radar", "Diamante")
        self.combo_mineral_radar.set(mineral_guardado if mineral_guardado in MINERALES_RADAR else "Diamante")
        self.combo_mineral_radar.pack(side=tk.LEFT, padx=(6, 12))
        self.combo_mineral_radar.bind("<<ComboboxSelected>>", self.al_cambiar_mineral_radar)

        self.var_solo_capa = tk.BooleanVar(value=self.config.get("solo_capa", False))
        ttk.Checkbutton(
            fila_filtros,
            text="Solo mi Y (±6)",
            variable=self.var_solo_capa,
            command=self.actualizar_radar
        ).pack(side=tk.LEFT)

        self.var_anti_xray = tk.BooleanVar(value=self.config.get("anti_xray", False))
        ttk.Checkbutton(
            tab_radar,
            text="Modo Anti-Xray (mostrar solo vetas expuestas en cuevas)",
            variable=self.var_anti_xray,
            command=self.actualizar_radar
        ).pack(anchor=tk.W, pady=(0, 6))

        self.lbl_pos_radar = ttk.Label(
            tab_radar,
            text="Posición: Esperando datos en vivo desde Minecraft...",
            foreground="gray",
            wraplength=460
        )
        self.lbl_pos_radar.pack(fill=tk.X, pady=(2, 8))

        ttk.Separator(tab_radar, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=4)

        self.lbl_resultado_radar = ttk.Label(
            tab_radar,
            text="Entra a un mundo o servidor para detectar minerales, spawners u obsidiana reales.",
            wraplength=465,
            justify=tk.LEFT,
            font=("Consolas", 9)
        )
        self.lbl_resultado_radar.pack(fill=tk.BOTH, expand=True, pady=(6, 0))

    def al_cambiar_mineral_radar(self, event=None):
        if self.ultima_dimension:
            self.preferencia_mineral_dim[self.ultima_dimension] = self.combo_mineral_radar.get()
        self.actualizar_radar()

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
                datos, _ = self.sock_udp.recvfrom(16384)
                mensaje = datos.decode("utf-8").strip()

                if mensaje.startswith("POS|"):
                    lineas = mensaje.splitlines()
                    cabecera = lineas[0].split("|")
                    if len(cabecera) >= 5:
                        px = int(float(cabecera[1]))
                        py = int(float(cabecera[2]))
                        pz = int(float(cabecera[3]))
                        dim_raw = cabecera[4].strip()
                        bioma = cabecera[5].strip() if len(cabecera) > 5 else "minecraft:plains"
                        dim_calc = "Nether" if "nether" in dim_raw.lower() else "Overworld"

                        minerales_scan = {}
                        for linea in lineas[1:]:
                            if linea.startswith("ORE|"):
                                partes_ore = linea.split("|", 2)
                                if len(partes_ore) == 3 and partes_ore[2]:
                                    cat = partes_ore[1]
                                    coords = []
                                    for item in partes_ore[2].split(";"):
                                        xyz = item.split(",")
                                        if len(xyz) >= 3:
                                            expuesto = (len(xyz) >= 4 and xyz[3] == "E")
                                            coords.append((int(xyz[0]), int(xyz[1]), int(xyz[2]), expuesto))
                                    if coords:
                                        minerales_scan[cat] = coords

                        self.root.after(0, lambda y=str(py), d=dim_calc: self.actualizar_desde_juego(y, d))
                        self.root.after(
                            0,
                            lambda x=px, y=py, z=pz, dr=dim_raw, b=bioma, ms=minerales_scan:
                            self.actualizar_radar_en_vivo(x, y, z, dr, b, ms)
                        )

                elif "|" in mensaje:
                    y_str, dim_raw = mensaje.split("|", 1)
                    dim_calc = "Nether" if "nether" in dim_raw.lower() else "Overworld"
                    self.root.after(0, lambda y=y_str.strip(), d=dim_calc: self.actualizar_desde_juego(y, d))

            except OSError:
                break
            except Exception:
                continue

    def actualizar_desde_juego(self, y_str, dim):
        self.entrada_y.delete(0, tk.END)
        self.entrada_y.insert(0, y_str)
        self.combo_dim.set(dim)
        self.calcular_por_altura()

    @staticmethod
    def _normalizar_dimension(dim_raw):
        d = dim_raw.lower()
        if "nether" in d:
            return "Nether"
        if "end" in d:
            return "End"
        return "Overworld"

    def actualizar_radar_en_vivo(self, px, py, pz, dim_raw, bioma, minerales_scan):
        dim_actual = self._normalizar_dimension(dim_raw)

        # Cambio automático de mineral al cambiar de dimensión
        if dim_actual != self.ultima_dimension:
            if self.ultima_dimension is not None:
                self.preferencia_mineral_dim[self.ultima_dimension] = self.combo_mineral_radar.get()

            mineral_actual = self.combo_mineral_radar.get()
            validos = MINERALES_POR_DIMENSION.get(dim_actual, set(MINERALES_RADAR))

            if self.ultima_dimension is not None or mineral_actual not in validos:
                nuevo_mineral = self.preferencia_mineral_dim.get(dim_actual)
                if nuevo_mineral not in validos:
                    nuevo_mineral = "Escombros (Netherite)" if dim_actual == "Nether" else ("Obsidiana" if dim_actual == "End" else "Diamante")
                self.combo_mineral_radar.set(nuevo_mineral)

            self.ultima_dimension = dim_actual

        self.ultima_pos = (px, py, pz, dim_raw, bioma)
        self.minerales_en_vivo = minerales_scan
        self.lbl_pos_radar.config(
            text=f"Posición ({dim_actual}): X:{px} Y:{py} Z:{pz} | {bioma}",
            foreground="#1a4d2e"
        )
        self.actualizar_radar()

    @staticmethod
    def _direccion_completa(px, py, pz, vx, vy, vz):
        dx = vx - px
        dy = vy - py
        dz = vz - pz

        dir_z = "Sur(+Z)" if dz > 1 else ("Norte(-Z)" if dz < -1 else "")
        dir_x = "Este(+X)" if dx > 1 else ("Oeste(-X)" if dx < -1 else "")
        horiz = "-".join([p for p in (dir_z, dir_x) if p]) or "Aquí"

        if dy > 1:
            vert = f"Sube {dy}"
        elif dy < -1:
            vert = f"Baja {abs(dy)}"
        else:
            vert = "Misma Y"

        return f"{horiz} | {vert}"

    def actualizar_radar(self):
        if not self.ultima_pos:
            return

        px, py, pz, _, _ = self.ultima_pos
        filtro = self.combo_mineral_radar.get()
        solo_capa = self.var_solo_capa.get()
        solo_expuestos = self.var_anti_xray.get()

        candidatos = []
        if filtro == "Todos":
            for cat, coords in self.minerales_en_vivo.items():
                for vx, vy, vz, exp in coords:
                    if solo_capa and abs(vy - py) > 6:
                        continue
                    if solo_expuestos and not exp:
                        continue
                    dist = round(math.dist((px, py, pz), (vx, vy, vz)), 1)
                    candidatos.append((dist, cat, vx, vy, vz, exp))
        else:
            for vx, vy, vz, exp in self.minerales_en_vivo.get(filtro, []):
                if solo_capa and abs(vy - py) > 6:
                    continue
                if solo_expuestos and not exp:
                    continue
                dist = round(math.dist((px, py, pz), (vx, vy, vz)), 1)
                candidatos.append((dist, filtro, vx, vy, vz, exp))

        candidatos.sort(key=lambda item: item[0])

        if not candidatos:
            msg_extra = " expuestas en cuevas" if solo_expuestos else ""
            self.lbl_resultado_radar.config(
                text=f"No hay vetas reales{msg_extra} de '{filtro}' en un radio de ±18 bloques.",
                foreground="gray"
            )
            return

        lineas = [f"Objetivos reales más cercanos ({filtro}):\n"]
        for i, (dist, cat, vx, vy, vz, exp) in enumerate(candidatos[:6], 1):
            dir_txt = self._direccion_completa(px, py, pz, vx, vy, vz)
            etiqueta = f"[{cat[:4]}] " if filtro == "Todos" else ""
            marca = " [Cueva]" if exp else ""
            lineas.append(f"{i}. {etiqueta}X:{vx:>4} Y:{vy:>3} Z:{vz:>4} | {dist:>4}m | {dir_txt}{marca}")

        self.lbl_resultado_radar.config(text="\n".join(lineas), foreground="black")

    def abrir_carpeta_mods(self):
        version = self.combo_version.get().strip() or self.config.get("version", "26.3")
        ruta_mods_ver = os.path.join(self.directorio_juego, "mods", version)
        os.makedirs(ruta_mods_ver, exist_ok=True)
        if os.name == 'nt':
            os.startfile(ruta_mods_ver)
        else:
            subprocess.Popen(["xdg-open", ruta_mods_ver])

    def sincronizar_mods_version(self, version_base):
        ruta_mods_raiz = os.path.join(self.directorio_juego, "mods")
        ruta_mods_ver = os.path.join(ruta_mods_raiz, version_base)
        os.makedirs(ruta_mods_ver, exist_ok=True)

        hay_jars_en_subcarpetas = False
        for nombre in os.listdir(ruta_mods_raiz):
            sub = os.path.join(ruta_mods_raiz, nombre)
            if os.path.isdir(sub):
                if any(f.lower().endswith(".jar") for f in os.listdir(sub)):
                    hay_jars_en_subcarpetas = True
                    break

        jars_version = [f for f in os.listdir(ruta_mods_ver) if f.lower().endswith(".jar")]

        # Si el usuario aún no usa subcarpetas, no tocamos los .jar sueltos de mods/
        if not jars_version and not hay_jars_en_subcarpetas:
            return

        # Limpia únicamente los .jar de la raíz de mods/ (deja intactas las subcarpetas)
        for archivo in os.listdir(ruta_mods_raiz):
            ruta_f = os.path.join(ruta_mods_raiz, archivo)
            if os.path.isfile(ruta_f) and archivo.lower().endswith(".jar"):
                try:
                    os.remove(ruta_f)
                except Exception:
                    pass

        for jar in jars_version:
            shutil.copy2(os.path.join(ruta_mods_ver, jar), os.path.join(ruta_mods_raiz, jar))

    def _peticion_http_texto(self, url):
        if os.name == "nt":
            res = subprocess.run(
                [
                    "curl.exe", "-sL",
                    "-H", "User-Agent: JLauncher-SeedCrackerCheck",
                    "-H", "Accept: application/vnd.github+json",
                    url
                ],
                capture_output=True,
                text=True,
                timeout=20,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            if res.returncode != 0 or not res.stdout.strip():
                raise Exception(res.stderr or "Sin respuesta desde GitHub.")
            return res.stdout
        req = urllib.request.Request(url, headers={"User-Agent": "JLauncher-SeedCrackerCheck"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.read().decode("utf-8")

    def _descargar_archivo(self, url, ruta_destino):
        if os.name == "nt":
            res = subprocess.run(
                ["curl.exe", "-sL", "-o", ruta_destino, url],
                capture_output=True,
                text=True,
                timeout=60,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            if res.returncode != 0 or not os.path.exists(ruta_destino) or os.path.getsize(ruta_destino) < 50_000:
                if os.path.exists(ruta_destino):
                    os.remove(ruta_destino)
                raise Exception("La descarga de SeedCrackerX quedó incompleta.")
        else:
            req = urllib.request.Request(url, headers={"User-Agent": "JLauncher-SeedCrackerCheck"})
            with urllib.request.urlopen(req, timeout=60) as resp, open(ruta_destino, "wb") as f:
                f.write(resp.read())

    def iniciar_busqueda_seedcrackerx(self):
        version_mc = self.combo_version.get().strip()
        if not version_mc:
            messagebox.showwarning("Versión requerida", "Selecciona primero una versión de Minecraft.")
            return
        self.boton_seedcracker.config(state=tk.DISABLED)
        self.actualizar_estado(f"Consultando SeedCrackerX para {version_mc}...")
        threading.Thread(target=self._buscar_seedcrackerx_worker, args=(version_mc,), daemon=True).start()

    def _buscar_seedcrackerx_worker(self, version_mc):
        try:
            texto = self._peticion_http_texto(SEEDCRACKERX_API)
            releases = json.loads(texto)
            if not isinstance(releases, list):
                raise Exception("Respuesta inesperada de la API de GitHub.")

            patron = re.compile(rf"(?<!\d){re.escape(version_mc)}(?!\d)")
            asset_encontrado = None
            ultimas_versiones = []

            for rel in releases:
                tag = rel.get("tag_name", "")
                nombre_rel = rel.get("name", "")
                cuerpo = rel.get("body", "") or ""
                if tag and len(ultimas_versiones) < 6:
                    ultimas_versiones.append(tag)

                for asset in rel.get("assets", []):
                    aname = asset.get("name", "")
                    if not aname.lower().endswith(".jar"):
                        continue
                    if "sources" in aname.lower() or "dev" in aname.lower():
                        continue
                    texto_busqueda = f"{aname} {tag} {nombre_rel} {cuerpo}"
                    if patron.search(texto_busqueda):
                        asset_encontrado = (aname, asset.get("browser_download_url"), tag)
                        break
                if asset_encontrado:
                    break

            if asset_encontrado:
                aname, url_jar, tag = asset_encontrado

                def preguntar_descarga():
                    ok = messagebox.askyesno(
                        "SeedCrackerX disponible",
                        f"Se encontró una versión compatible para Minecraft {version_mc}:\n\n"
                        f"• Archivo: {aname}\n• Release: {tag}\n\n"
                        f"¿Quieres descargarlo automáticamente en mi_minecraft/mods/{version_mc}/?"
                    )
                    if ok:
                        self.actualizar_estado(f"Descargando {aname}...")
                        threading.Thread(
                            target=self._descargar_seedcrackerx_worker,
                            args=(version_mc, aname, url_jar),
                            daemon=True
                        ).start()
                    else:
                        self.actualizar_estado("Listo para jugar")
                        self.boton_seedcracker.config(state=tk.NORMAL)

                self.root.after(0, preguntar_descarga)
            else:
                lista_tags = "\n".join(f"• {t}" for t in ultimas_versiones) or "(No disponibles)"
                self.root.after(0, lambda: messagebox.showinfo(
                    "SeedCrackerX no disponible aún",
                    f"El repositorio oficial (19MisterX98/SeedcrackerX) aún no tiene un .jar para Minecraft {version_mc}.\n\n"
                    f"Últimas releases publicadas:\n{lista_tags}"
                ))
                self.actualizar_estado("Listo para jugar")
                self.root.after(0, lambda: self.boton_seedcracker.config(state=tk.NORMAL))

        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror(
                "Error al consultar SeedCrackerX",
                f"No se pudo consultar GitHub:\n{e}"
            ))
            self.actualizar_estado("Listo para jugar")
            self.root.after(0, lambda: self.boton_seedcracker.config(state=tk.NORMAL))

    def _descargar_seedcrackerx_worker(self, version_mc, nombre_jar, url_jar):
        try:
            carpeta_ver = os.path.join(self.directorio_juego, "mods", version_mc)
            os.makedirs(carpeta_ver, exist_ok=True)
            destino = os.path.join(carpeta_ver, nombre_jar)
            self._descargar_archivo(url_jar, destino)
            self.root.after(0, lambda: messagebox.showinfo(
                "Descarga completada",
                f"{nombre_jar} se guardó en:\n{carpeta_ver}"
            ))
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error al descargar", str(e)))
        finally:
            self.actualizar_estado("Listo para jugar")
            self.root.after(0, lambda: self.boton_seedcracker.config(state=tk.NORMAL))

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
        puerto_txt = self.entrada_puerto.get().strip()
        puerto = puerto_txt if puerto_txt.isdigit() else "25599"

        if not usuario or not version:
            messagebox.showwarning("Datos incompletos", "Ingresa un nombre de usuario y una versión.")
            return

        self.guardar_config()
        self.boton_jugar.config(state=tk.DISABLED)
        hilo = threading.Thread(target=self.instalar_y_lanzar, args=(usuario, version, ram, puerto), daemon=True)
        hilo.start()

    def instalar_y_lanzar(self, usuario, version_base, ram, puerto):
        callback = {
            "setStatus": self.actualizar_estado,
            "setProgress": self.actualizar_progreso,
            "setMax": self.establecer_maximo_progreso
        }

        try:
            version_a_lanzar = version_base

            if self.usar_fabric.get():
                self.actualizar_estado(f"Sincronizando mods de {version_base}...")
                self.sincronizar_mods_version(version_base)

                version_a_lanzar = None
                versiones_instaladas = minecraft_launcher_lib.utils.get_installed_versions(self.directorio_juego)
                for v in versiones_instaladas:
                    if "fabric-loader" in v["id"] and v["id"].endswith(f"-{version_base}"):
                        version_a_lanzar = v["id"]
                        break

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
                "jvmArguments": [f"-Xmx{ram}", "-Xms1G", f"-Dradar.port={puerto}"],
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
