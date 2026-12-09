import json
import math
import os
import re
import shutil
import socket
import struct
import subprocess
import threading
import urllib.request
import uuid
import zipfile
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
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
        self.root.geometry("520x635")
        self.root.resizable(False, False)

        import sys
        if getattr(sys, "frozen", False):
            base_dir = os.path.dirname(sys.executable)
        else:
            base_dir = os.path.dirname(os.path.abspath(__file__))

        self.directorio_juego = os.path.join(base_dir, "mi_minecraft")
        self.archivo_config = os.path.join(self.directorio_juego, "launcher_config.json")
        self.ruta_skin_local = os.path.join(self.directorio_juego, "skin_personalizada.png")
        os.makedirs(self.directorio_juego, exist_ok=True)
        os.makedirs(os.path.join(self.directorio_juego, "mods"), exist_ok=True)

        self.sock_udp = None
        self.ultima_pos = None
        self.minerales_en_vivo = {}
        self.ultima_dimension = None
        self.preview_skin_img = None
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
            "cargador": "Fabric",
            "auto_mixray": True,
            "puerto": "25599",
            "mineral_radar": "Diamante",
            "solo_capa": False,
            "anti_xray": False,
            "skin_activa": False,
            "skin_nombre": ""
        }

    def guardar_config(self):
        datos = {
            "usuario": self.entrada_usuario.get().strip(),
            "version": self.combo_version.get().strip(),
            "ram": self.combo_ram.get().strip(),
            "cargador": self.combo_cargador.get(),
            "auto_mixray": self.var_auto_mixray.get(),
            "puerto": self.entrada_puerto.get().strip(),
            "mineral_radar": self.combo_mineral_radar.get(),
            "solo_capa": self.var_solo_capa.get(),
            "anti_xray": self.var_anti_xray.get(),
            "skin_activa": self.skin_activa,
            "skin_nombre": self.skin_nombre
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

        tab_jugar = ttk.Frame(notebook, padding="14")
        tab_calc = ttk.Frame(notebook, padding="14")
        tab_radar = ttk.Frame(notebook, padding="14")

        notebook.add(tab_jugar, text="  Lanzador Java  ")
        notebook.add(tab_calc, text="  Calculadora  ")
        notebook.add(tab_radar, text="  Radar en Vivo  ")

        # --- PESTAÑA 1: LANZADOR ---
        ttk.Label(tab_jugar, text="Configuración del Perfil", font=("Segoe UI", 12, "bold")).pack(pady=(0, 8))

        ttk.Label(tab_jugar, text="Nombre de usuario:").pack(anchor=tk.W)
        self.entrada_usuario = ttk.Entry(tab_jugar, width=35)
        self.entrada_usuario.insert(0, self.config.get("usuario", "JugadorLocal"))
        self.entrada_usuario.pack(fill=tk.X, pady=(2, 8))

        marco_opciones = ttk.Frame(tab_jugar)
        marco_opciones.pack(fill=tk.X, pady=(0, 8))

        col_ver = ttk.Frame(marco_opciones)
        col_ver.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        ttk.Label(col_ver, text="Versión:").pack(anchor=tk.W)
        versiones_respaldo = ["26.4", "26.3", "26.2", "26.1", "1.21.11", "1.21.4", "1.20.1"]
        self.combo_version = ttk.Combobox(col_ver, values=versiones_respaldo, state="normal")
        threading.Thread(target=self.cargar_versiones_mojang, daemon=True).start()
        self.combo_version.set(self.config.get("version", "1.20.1"))
        self.combo_version.pack(fill=tk.X, pady=(2, 0))

        col_ram = ttk.Frame(marco_opciones)
        col_ram.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 6))
        ttk.Label(col_ram, text="RAM:").pack(anchor=tk.W)
        opciones_ram = ["1G", "2G", "3G", "4G", "6G", "8G"]
        self.combo_ram = ttk.Combobox(col_ram, values=opciones_ram, state="readonly", width=7)
        self.combo_ram.set(self.config.get("ram", "2G"))
        self.combo_ram.pack(fill=tk.X, pady=(2, 0))

        col_loader = ttk.Frame(marco_opciones)
        col_loader.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(4, 0))
        ttk.Label(col_loader, text="Cargador (Mods):").pack(anchor=tk.W)
        cargador_def = "Fabric" if self.config.get("usar_fabric", True) else "Vanilla"
        cargador_ini = self.config.get("cargador", cargador_def)
        self.combo_cargador = ttk.Combobox(col_loader, values=["Fabric", "Forge", "Vanilla"], state="readonly", width=10)
        self.combo_cargador.set(cargador_ini if cargador_ini in ("Fabric", "Forge", "Vanilla") else "Fabric")
        self.combo_cargador.pack(fill=tk.X, pady=(2, 0))

        self.var_auto_mixray = tk.BooleanVar(value=self.config.get("auto_mixray", True))
        ttk.Checkbutton(
            tab_jugar,
            text="Auto-descargar / actualizar MiXray compatible al jugar (Fabric/Forge)",
            variable=self.var_auto_mixray
        ).pack(anchor=tk.W, pady=(2, 8))

        # --- BLOQUE DE SKIN + VISTA PREVIA ---
        self.skin_activa = bool(self.config.get("skin_activa", False)) and os.path.exists(self.ruta_skin_local)
        self.skin_nombre = self.config.get("skin_nombre", "") if self.skin_activa else ""

        marco_skin = ttk.LabelFrame(tab_jugar, text="Apariencia / Skin (.png de 64x64)", padding=(10, 6))
        marco_skin.pack(fill=tk.X, pady=(0, 10))

        col_skin_izq = ttk.Frame(marco_skin)
        col_skin_izq.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        fila_btns_skin = ttk.Frame(col_skin_izq)
        fila_btns_skin.pack(anchor=tk.W, pady=(4, 6))
        ttk.Button(fila_btns_skin, text="Elegir Skin (.png)", command=self.elegir_skin_png).pack(side=tk.LEFT)
        ttk.Button(fila_btns_skin, text="Quitar Skin", command=self.quitar_skin).pack(side=tk.LEFT, padx=(6, 0))

        self.lbl_skin = ttk.Label(col_skin_izq, text="", wraplength=320, justify=tk.LEFT)
        self.lbl_skin.pack(anchor=tk.W, pady=(2, 0))
        self.actualizar_texto_skin()

        self.canvas_skin = tk.Canvas(
            marco_skin,
            width=66,
            height=104,
            bg="#e9edf2",
            highlightthickness=1,
            highlightbackground="#b8c0cc"
        )
        self.canvas_skin.pack(side=tk.RIGHT, padx=(10, 2))
        self.actualizar_preview_skin()

        self.etiqueta_estado = ttk.Label(tab_jugar, text="Listo para jugar", foreground="gray")
        self.etiqueta_estado.pack(anchor=tk.W)

        self.barra_progreso = ttk.Progressbar(tab_jugar, orient=tk.HORIZONTAL, mode="determinate")
        self.barra_progreso.pack(fill=tk.X, pady=(4, 10))

        marco_botones = ttk.Frame(tab_jugar)
        marco_botones.pack(fill=tk.X, pady=(0, 6))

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

    # --- GESTOR Y VISTA PREVIA DE SKIN (.PNG) ---
    def actualizar_texto_skin(self):
        if self.skin_activa and self.skin_nombre:
            nombre = self.skin_nombre if len(self.skin_nombre) <= 28 else self.skin_nombre[:25] + "..."
            self.lbl_skin.config(
                text=f"Activa: {nombre}\nSe aplicará automáticamente al iniciar.",
                foreground="#1a4d2e"
            )
        else:
            self.lbl_skin.config(
                text="Skin: Por defecto.\nDescarga una textura plana de 64x64 para previsualizarla.",
                foreground="gray"
            )

    def _leer_pixel_hex(self, src, sx, sy):
        try:
            if src.transparency_get(sx, sy):
                return None
            val = src.get(sx, sy)
            if isinstance(val, str):
                partes = val.split()
                r, g, b = int(partes[0]), int(partes[1]), int(partes[2])
            else:
                r, g, b = int(val[0]), int(val[1]), int(val[2])
            return f"#{r:02x}{g:02x}{b:02x}"
        except Exception:
            return None

    def _dibujar_region_skin(self, src, preview, w, h, u0, v0, ancho, alto, dx0, dy0, espejo=False):
        escala_u = w / 64.0
        escala_v = h / (64.0 if h >= w else 32.0)
        escala_px = 3

        for dy in range(alto):
            for dx in range(ancho):
                u = u0 + ((ancho - 1 - dx) if espejo else dx)
                v = v0 + dy
                sx = min(w - 1, int(u * escala_u))
                sy = min(h - 1, int(v * escala_v))
                color = self._leer_pixel_hex(src, sx, sy)
                if color:
                    px = (dx0 + dx) * escala_px
                    py = (dy0 + dy) * escala_px
                    preview.put(color, to=(px, py, px + escala_px, py + escala_px))

    def actualizar_preview_skin(self):
        self.canvas_skin.delete("all")
        if not self.skin_activa or not os.path.exists(self.ruta_skin_local):
            self.preview_skin_img = None
            self.canvas_skin.create_text(33, 52, text="Sin\nskin", fill="#6c757d", font=("Segoe UI", 9), justify=tk.CENTER)
            return

        try:
            src = tk.PhotoImage(file=self.ruta_skin_local)
            w, h = src.width(), src.height()
            preview = tk.PhotoImage(width=48, height=96)
            moderna = (h >= w)

            # Cabeza (8x8)
            self._dibujar_region_skin(src, preview, w, h, 8, 8, 8, 8, 4, 0)
            self._dibujar_region_skin(src, preview, w, h, 40, 8, 8, 8, 4, 0)

            # Torso (8x12)
            self._dibujar_region_skin(src, preview, w, h, 20, 20, 8, 12, 4, 8)
            if moderna:
                self._dibujar_region_skin(src, preview, w, h, 20, 36, 8, 12, 4, 8)

            # Brazo derecho (izquierda en pantalla)
            self._dibujar_region_skin(src, preview, w, h, 44, 20, 4, 12, 0, 8)
            if moderna:
                self._dibujar_region_skin(src, preview, w, h, 44, 36, 4, 12, 0, 8)

            # Brazo izquierdo (derecha en pantalla)
            if moderna:
                self._dibujar_region_skin(src, preview, w, h, 36, 52, 4, 12, 12, 8)
                self._dibujar_region_skin(src, preview, w, h, 52, 52, 4, 12, 12, 8)
            else:
                self._dibujar_region_skin(src, preview, w, h, 44, 20, 4, 12, 12, 8, espejo=True)

            # Pierna derecha (izquierda en pantalla)
            self._dibujar_region_skin(src, preview, w, h, 4, 20, 4, 12, 4, 20)
            if moderna:
                self._dibujar_region_skin(src, preview, w, h, 4, 36, 4, 12, 4, 20)

            # Pierna izquierda (derecha en pantalla)
            if moderna:
                self._dibujar_region_skin(src, preview, w, h, 20, 52, 4, 12, 8, 20)
                self._dibujar_region_skin(src, preview, w, h, 4, 52, 4, 12, 8, 20)
            else:
                self._dibujar_region_skin(src, preview, w, h, 4, 20, 4, 12, 8, 20, espejo=True)

            self.preview_skin_img = preview
            self.canvas_skin.create_image(33, 52, image=self.preview_skin_img, anchor=tk.CENTER)
        except Exception:
            self.preview_skin_img = None
            self.canvas_skin.create_text(33, 52, text="Vista\nerror", fill="red", font=("Segoe UI", 8), justify=tk.CENTER)

    def elegir_skin_png(self):
        ruta = filedialog.askopenfilename(
            title="Selecciona tu Skin de Minecraft (.png)",
            filetypes=[("Imagen PNG de Skin", "*.png")]
        )
        if not ruta:
            return
        try:
            with open(ruta, "rb") as f:
                cabecera = f.read(24)
            if len(cabecera) < 24 or cabecera[:8] != b"\x89PNG\r\n\x1a\n":
                messagebox.showerror("Archivo inválido", "El archivo seleccionado no es un PNG válido.")
                return
            ancho, alto = struct.unpack(">II", cabecera[16:24])
            if ancho < 64 or (ancho != alto and ancho != alto * 2):
                messagebox.showwarning(
                    "Dimensiones no válidas",
                    f"La imagen mide {ancho}x{alto}.\n"
                    f"Eso parece una imagen normal/foto y no una textura desplegada de Minecraft.\n"
                    f"Usa el botón Descargar de NameMC/Skindex para obtener un .png de 64x64 (o 64x32 / HD 128x128)."
                )
                return

            shutil.copy2(ruta, self.ruta_skin_local)
            self.skin_activa = True
            self.skin_nombre = os.path.basename(ruta)
            self.actualizar_texto_skin()
            self.actualizar_preview_skin()
            self.guardar_config()
        except Exception as e:
            messagebox.showerror("Error al cargar Skin", f"No se pudo leer la imagen:\n{e}")

    def quitar_skin(self):
        self.skin_activa = False
        self.skin_nombre = ""
        if os.path.exists(self.ruta_skin_local):
            try:
                os.remove(self.ruta_skin_local)
            except Exception:
                pass
        self.actualizar_texto_skin()
        self.actualizar_preview_skin()
        self.guardar_config()

    def aplicar_skin_resource_pack(self, version_base, activa):
        ruta_packs = os.path.join(self.directorio_juego, "resourcepacks")
        os.makedirs(ruta_packs, exist_ok=True)
        pack_nombre = "MiSkinPersonalizada"
        ruta_pack = os.path.join(ruta_packs, pack_nombre)
        id_pack = f"file/{pack_nombre}"

        if not activa or not os.path.exists(self.ruta_skin_local):
            self._actualizar_options_txt_pack(id_pack, habilitar=False)
            return

        mcmeta = {"pack": {"pack_format": 34, "description": "Skin Personalizada"}}
        rutas_texturas = []
        ruta_jar = os.path.join(self.directorio_juego, "versions", version_base, f"{version_base}.jar")

        if os.path.exists(ruta_jar):
            try:
                with zipfile.ZipFile(ruta_jar, "r") as zf:
                    if "version.json" in zf.namelist():
                        vdata = json.loads(zf.read("version.json").decode("utf-8"))
                        pv = vdata.get("pack_version", {})
                        if "resource" in pv:
                            mcmeta = {"pack": {"pack_format": pv["resource"], "description": "Skin Personalizada"}}
                        elif "resource_major" in pv:
                            maj = pv["resource_major"]
                            min_v = pv.get("resource_minor", 0)
                            mcmeta = {
                                "pack": {
                                    "min_format": [maj, 0],
                                    "max_format": [maj, min_v],
                                    "description": "Skin Personalizada"
                                }
                            }

                    for nombre in zf.namelist():
                        if nombre.startswith("assets/minecraft/textures/entity/player/") and nombre.endswith(".png"):
                            rutas_texturas.append(nombre)
                        elif nombre in (
                            "assets/minecraft/textures/entity/steve.png",
                            "assets/minecraft/textures/entity/alex.png"
                        ):
                            rutas_texturas.append(nombre)
            except Exception:
                pass

        if not rutas_texturas:
            nombres_def = ["steve", "alex", "ari", "efe", "kai", "makena", "noor", "sunny", "zuri"]
            for tipo in ("wide", "slim"):
                for n in nombres_def:
                    rutas_texturas.append(f"assets/minecraft/textures/entity/player/{tipo}/{n}.png")
            rutas_texturas.extend([
                "assets/minecraft/textures/entity/steve.png",
                "assets/minecraft/textures/entity/alex.png"
            ])

        os.makedirs(ruta_pack, exist_ok=True)
        with open(os.path.join(ruta_pack, "pack.mcmeta"), "w", encoding="utf-8") as f:
            json.dump(mcmeta, f, indent=2)

        for rel in rutas_texturas:
            destino = os.path.join(ruta_pack, *rel.split("/"))
            os.makedirs(os.path.dirname(destino), exist_ok=True)
            shutil.copy2(self.ruta_skin_local, destino)

        self._actualizar_options_txt_pack(id_pack, habilitar=True)

    def _actualizar_options_txt_pack(self, id_pack, habilitar):
        ruta_opt = os.path.join(self.directorio_juego, "options.txt")
        lineas = []
        encontrado = False

        if os.path.exists(ruta_opt):
            with open(ruta_opt, "r", encoding="utf-8", errors="ignore") as f:
                lineas = f.readlines()

        nuevas = []
        for linea in lineas:
            if linea.startswith("resourcePacks:"):
                encontrado = True
                valor = linea.split(":", 1)[1].strip()
                try:
                    lista = json.loads(valor)
                    if not isinstance(lista, list):
                        lista = ["vanilla"]
                except Exception:
                    lista = ["vanilla"]

                if habilitar:
                    if id_pack not in lista:
                        lista.append(id_pack)
                else:
                    lista = [p for p in lista if p != id_pack]

                nuevas.append(f"resourcePacks:{json.dumps(lista)}\n")
            else:
                nuevas.append(linea)

        if not encontrado and habilitar:
            nuevas.append(f'resourcePacks:{json.dumps(["vanilla", id_pack])}\n')

        if nuevas or os.path.exists(ruta_opt):
            with open(ruta_opt, "w", encoding="utf-8") as f:
                f.writelines(nuevas)

    # --- RESTO DE LÓGICA ---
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

    def verificar_mods_compatibles(self, version_base, cargador):
        if cargador == "Vanilla":
            return True
        carpeta = os.path.join(self.directorio_juego, "mods", version_base)
        if not os.path.isdir(carpeta):
            return True

        incompatibles = []
        for archivo in os.listdir(carpeta):
            if not archivo.lower().endswith(".jar"):
                continue
            ruta_jar = os.path.join(carpeta, archivo)
            try:
                with zipfile.ZipFile(ruta_jar, "r") as zf:
                    nombres = set(zf.namelist())
                    es_fabric = "fabric.mod.json" in nombres
                    es_neoforge = "META-INF/neoforge.mods.toml" in nombres
                    es_forge = "META-INF/mods.toml" in nombres or "mcmod.info" in nombres

                    if cargador == "Fabric" and not es_fabric and (es_forge or es_neoforge):
                        tipo = "NeoForge" if es_neoforge else "Forge"
                        incompatibles.append(f"• {archivo} (es de {tipo})")
                    elif cargador == "Forge" and not es_forge and (es_fabric or es_neoforge):
                        tipo = "NeoForge" if es_neoforge else "Fabric"
                        incompatibles.append(f"• {archivo} (es de {tipo})")
            except Exception:
                pass

        if incompatibles:
            lista = "\n".join(incompatibles[:6])
            return messagebox.askyesno(
                "Mods incompatibles detectados",
                f"Tienes seleccionado el cargador {cargador}, pero en mods/{version_base}/ hay archivos de otro cargador:\n\n"
                f"{lista}\n\n"
                f"Si cambias el selector 'Cargador' a Forge/Fabric según corresponda, funcionarán.\n"
                f"¿Deseas continuar de todos modos?"
            )
        return True

    def _peticion_privada_release(self, token):
        url_api = (
            "https://" + "api." + "github.com/repos/"
            + updater.GITHUB_REPO + "/releases/tags/" + updater.RELEASE_TAG
        )
        if os.name == "nt":
            res = subprocess.run(
                [
                    "curl.exe", "-sL",
                    "-H", f"User-Agent: {updater.APP_LLAVE}",
                    "-H", f"Authorization: Bearer {token}",
                    "-H", "Accept: application/vnd.github+json",
                    url_api
                ],
                capture_output=True,
                text=True,
                timeout=10,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            if res.returncode == 0 and res.stdout.strip():
                return json.loads(res.stdout)
        else:
            req = urllib.request.Request(
                url_api,
                headers={
                    "User-Agent": updater.APP_LLAVE,
                    "Authorization": f"Bearer {token}",
                    "Accept": "application/vnd.github+json"
                }
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                return json.loads(resp.read().decode("utf-8"))
        return None

    def sincronizar_mixray_desde_release(self, version_base, cargador="Fabric"):
        token = updater.obtener_token() if hasattr(updater, "obtener_token") else None
        if not token:
            return
        try:
            datos = self._peticion_privada_release(token)
            if not datos or "assets" not in datos:
                return

            if cargador == "Forge":
                assets_jar = [
                    a for a in datos.get("assets", [])
                    if a.get("name", "").startswith("mixray-forge-") and a.get("name", "").endswith(".jar")
                    and "sources" not in a.get("name", "")
                ]
            else:
                assets_jar = [
                    a for a in datos.get("assets", [])
                    if a.get("name", "").startswith("mixray-")
                    and not a.get("name", "").startswith("mixray-forge-")
                    and a.get("name", "").endswith(".jar")
                    and "sources" not in a.get("name", "")
                ]

            elegido = None
            for a in assets_jar:
                if f"-mc{version_base}.jar" in a["name"]:
                    elegido = a
                    break

            if (
                not elegido
                and cargador == "Fabric"
                and version_base.split(".")[0].isdigit()
                and int(version_base.split(".")[0]) >= 26
            ):
                modernos = [a for a in assets_jar if "-mc2" in a["name"] or "-mc3" in a["name"]]
                if modernos:
                    modernos.sort(key=lambda a: a.get("updated_at", ""), reverse=True)
                    elegido = modernos[0]

            if not elegido:
                return

            carpeta_ver = os.path.join(self.directorio_juego, "mods", version_base)
            os.makedirs(carpeta_ver, exist_ok=True)
            ruta_meta = os.path.join(carpeta_ver, f".mixray_{cargador.lower()}_meta.json")
            ruta_jar = os.path.join(carpeta_ver, elegido["name"])

            meta_actual = {}
            if os.path.exists(ruta_meta):
                try:
                    with open(ruta_meta, "r", encoding="utf-8") as f:
                        meta_actual = json.load(f)
                except Exception:
                    pass

            if (
                os.path.exists(ruta_jar)
                and meta_actual.get("name") == elegido["name"]
                and meta_actual.get("updated_at") == elegido.get("updated_at")
            ):
                return

            self.actualizar_estado(f"Descargando {elegido['name']}...")
            ruta_tmp = ruta_jar + ".tmp"
            if os.name == "nt":
                subprocess.run(
                    [
                        "curl.exe", "-sL",
                        "-H", f"Authorization: Bearer {token}",
                        "-H", "Accept: application/octet-stream",
                        "-o", ruta_tmp,
                        elegido["url"]
                    ],
                    capture_output=True,
                    timeout=30,
                    creationflags=subprocess.CREATE_NO_WINDOW
                )
            else:
                req = urllib.request.Request(
                    elegido["url"],
                    headers={
                        "User-Agent": updater.APP_LLAVE,
                        "Authorization": f"Bearer {token}",
                        "Accept": "application/octet-stream"
                    }
                )
                with urllib.request.urlopen(req, timeout=30) as resp, open(ruta_tmp, "wb") as f:
                    f.write(resp.read())

            if os.path.exists(ruta_tmp) and os.path.getsize(ruta_tmp) > 5000:
                for viejo in os.listdir(carpeta_ver):
                    es_forge_jar = viejo.startswith("mixray-forge-") and viejo.endswith(".jar")
                    es_fabric_jar = viejo.startswith("mixray-") and not viejo.startswith("mixray-forge-") and viejo.endswith(".jar")
                    if (cargador == "Forge" and es_forge_jar) or (cargador == "Fabric" and es_fabric_jar):
                        try:
                            os.remove(os.path.join(carpeta_ver, viejo))
                        except Exception:
                            pass
                os.replace(ruta_tmp, ruta_jar)
                with open(ruta_meta, "w", encoding="utf-8") as f:
                    json.dump({"name": elegido["name"], "updated_at": elegido.get("updated_at")}, f)
            elif os.path.exists(ruta_tmp):
                os.remove(ruta_tmp)
        except Exception:
            pass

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

        if not jars_version and not hay_jars_en_subcarpetas:
            return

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
        cargador = self.combo_cargador.get()
        puerto_txt = self.entrada_puerto.get().strip()
        puerto = puerto_txt if puerto_txt.isdigit() else "25599"
        auto_mixray = self.var_auto_mixray.get()
        skin_activa = self.skin_activa

        if not usuario or not version:
            messagebox.showwarning("Datos incompletos", "Ingresa un nombre de usuario y una versión.")
            return

        if not self.verificar_mods_compatibles(version, cargador):
            return

        self.guardar_config()
        self.boton_jugar.config(state=tk.DISABLED)
        hilo = threading.Thread(
            target=self.instalar_y_lanzar,
            args=(usuario, version, ram, cargador, puerto, auto_mixray, skin_activa),
            daemon=True
        )
        hilo.start()

    def instalar_y_lanzar(self, usuario, version_base, ram, cargador, puerto, auto_mixray, skin_activa):
        callback = {
            "setStatus": self.actualizar_estado,
            "setProgress": self.actualizar_progreso,
            "setMax": self.establecer_maximo_progreso
        }

        try:
            version_a_lanzar = version_base

            if cargador == "Fabric":
                if auto_mixray:
                    self.actualizar_estado(f"Buscando actualización de MiXray para {version_base}...")
                    self.sincronizar_mixray_desde_release(version_base, "Fabric")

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

            elif cargador == "Forge":
                if auto_mixray:
                    self.actualizar_estado(f"Buscando MiXray Forge para {version_base}...")
                    self.sincronizar_mixray_desde_release(version_base, "Forge")

                self.actualizar_estado(f"Sincronizando mods Forge de {version_base}...")
                self.sincronizar_mods_version(version_base)

                version_a_lanzar = None
                versiones_instaladas = minecraft_launcher_lib.utils.get_installed_versions(self.directorio_juego)
                for v in versiones_instaladas:
                    if "forge" in v["id"].lower() and v["id"].startswith(version_base):
                        version_a_lanzar = v["id"]
                        break

                if not version_a_lanzar:
                    self.actualizar_estado(f"Buscando Forge para {version_base}...")
                    forge_ver = minecraft_launcher_lib.forge.find_forge_version(version_base)
                    if not forge_ver:
                        raise Exception(
                            f"No hay una versión oficial de Forge para Minecraft {version_base}.\n"
                            f"Para esa versión usa Fabric o prueba con una versión compatible con Forge (ej. 1.20.1)."
                        )
                    if not minecraft_launcher_lib.forge.supports_automatic_install(forge_ver):
                        raise Exception(f"Forge {forge_ver} no soporta instalación automática en este sistema.")
                    self.actualizar_estado(f"Instalando Forge {forge_ver}...")
                    minecraft_launcher_lib.forge.install_forge_version(
                        forge_ver,
                        self.directorio_juego,
                        callback=callback
                    )
                    versiones_instaladas = minecraft_launcher_lib.utils.get_installed_versions(self.directorio_juego)
                    for v in versiones_instaladas:
                        if "forge" in v["id"].lower() and v["id"].startswith(version_base):
                            version_a_lanzar = v["id"]
                            break
                    if not version_a_lanzar:
                        version_a_lanzar = forge_ver

            else:
                self.actualizar_estado(f"Verificando Minecraft Vanilla {version_base}...")
                minecraft_launcher_lib.install.install_minecraft_version(
                    version_base,
                    self.directorio_juego,
                    callback=callback
                )

            self.actualizar_estado("Aplicando configuración de Skin...")
            self.aplicar_skin_resource_pack(version_base, skin_activa)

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
