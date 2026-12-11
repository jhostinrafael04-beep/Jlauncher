import base64
from datetime import datetime
import json
import math
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import uuid
import zipfile
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
import minecraft_launcher_lib
import updater
import granjas

try:
    import winsound
except ImportError:
    winsound = None

ES_PRIVADA = (getattr(updater, "EDICION", "PRIVADA") == "PRIVADA")
TITULO_APP = getattr(updater, "TITULO", "JLauncher Pro - Minecraft Java")

BG_MAIN = "#161920"
BG_CARD = "#1f242d"
BG_INPUT = "#2a303c"
BG_BTN = "#2d3544"
BG_BTN_HOVER = "#3a4457"
ACCENT = "#10b981"
ACCENT_HOVER = "#059669"
FG_TEXT = "#f3f4f6"
FG_MUTED = "#9ca3af"
FG_OK = "#34d399"
FG_ERR = "#f87171"
BORDER = "#374151"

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

XRAY_BLOQUES_KEYS = [
    ("diamante", "Diamante"),
    ("escombros", "Escombros (Netherite)"),
    ("hierro", "Hierro"),
    ("oro", "Oro"),
    ("cobre", "Cobre"),
    ("redstone", "Redstone"),
    ("lapislazuli", "Lapislázuli"),
    ("carbon", "Carbón"),
    ("esmeralda", "Esmeralda"),
    ("cuarzo", "Cuarzo del Nether"),
    ("crudos", "Bloques de hierro/cobre crudo"),
    ("spawners", "Spawners (Generadores)"),
    ("obsidiana", "Obsidiana"),
    ("cofres", "Cofres y Barriles"),
]

SEEDCRACKERX_API = "https://api.github.com/repos/19MisterX98/SeedcrackerX/releases?per_page=20"
MODRINTH_API = "https://api.modrinth.com/v2"

PACK_FPS_MODS = {
    "Fabric": [
        ("P7dR8mSH", "Fabric API"),
        ("AANobbMI", "Sodium"),
        ("gvQqBUqZ", "Lithium"),
        ("uXXizFIs", "FerriteCore"),
        ("NNAgCjsB", "EntityCulling"),
    ],
    "Forge": [
        ("sk9rgfiA", "Embeddium"),
        ("uXXizFIs", "FerriteCore"),
        ("NNAgCjsB", "EntityCulling"),
    ]
}


class MiMinecraftLauncherJava:
    def __init__(self, root):
        self.root = root
        self.root.title(TITULO_APP)

        # Ajuste inteligente: si tu pantalla es de 768p, la ventana medirá 595 px para verse completa
        pantalla_h = self.root.winfo_screenheight()
        alto_calc = min(605, max(520, pantalla_h - 125))
        self.geom_normal = f"580x{alto_calc}"
        self.root.geometry(self.geom_normal)
        self.root.resizable(False, False)

        if getattr(sys, "frozen", False):
            base_dir = os.path.dirname(sys.executable)
        else:
            base_dir = os.path.dirname(os.path.abspath(__file__))

        self.directorio_juego = os.path.join(base_dir, "mi_minecraft")
        self.dir_instancias = os.path.join(self.directorio_juego, "instancias")
        self.dir_backups = os.path.join(self.directorio_juego, "backups")
        self.dir_galeria_skins = os.path.join(self.directorio_juego, "skins_galeria")
        self.dir_mappings = os.path.join(self.directorio_juego, "mappings")
        self.archivo_config = os.path.join(self.directorio_juego, "launcher_config.json")
        os.makedirs(self.directorio_juego, exist_ok=True)
        os.makedirs(self.dir_instancias, exist_ok=True)
        os.makedirs(self.dir_backups, exist_ok=True)
        os.makedirs(self.dir_galeria_skins, exist_ok=True)
        os.makedirs(self.dir_mappings, exist_ok=True)
        os.makedirs(os.path.join(self.directorio_juego, "mods"), exist_ok=True)

        self._configurar_tema_oscuro(base_dir)

        self.sock_udp = None
        self.ultima_pos = None
        self.minerales_en_vivo = {}
        self.ultima_dimension = None
        self.preview_skin_img = None
        self.skin_vista_espalda = False
        self.resultados_modrinth = []
        self.waypoints_actuales = []
        self.modo_mini = False
        self.ultimo_beep = 0.0
        self.preferencia_mineral_dim = {
            "Overworld": "Diamante",
            "Nether": "Escombros (Netherite)",
            "End": "Obsidiana"
        }

        self.config = self.cargar_config()
        pref_inicial = self.config.get("mineral_radar", "Diamante")
        if pref_inicial in MINERALES_POR_DIMENSION["Overworld"]:
            self.preferencia_mineral_dim["Overworld"] = pref_inicial

        self.instancia_actual = self.config.get("instancia_activa", "Por defecto")
        self.crear_interfaz()
        self.cargar_datos_instancia(self.instancia_actual)

        # Registra el acceso directo en el Menú Inicio sin duplicar
        self.registrar_en_menu_inicio()

        if ES_PRIVADA:
            self.reiniciar_receptor_udp()

    def registrar_en_menu_inicio(self):
        if os.name != 'nt':
            return
        try:
            if not getattr(sys, 'frozen', False):
                return
            exe_path = os.path.abspath(sys.executable)
            appdata = os.environ.get("APPDATA", "")
            if not appdata:
                return

            carpeta_inicio = os.path.join(appdata, "Microsoft", "Windows", "Start Menu", "Programs")
            ruta_lnk = os.path.join(carpeta_inicio, "JLauncher.lnk")

            ps_script = (
                f'$ws = New-Object -ComObject WScript.Shell; '
                f'$lnkPath = "{ruta_lnk}"; '
                f'$exePath = "{exe_path}"; '
                f'if (Test-Path $lnkPath) {{ '
                f'  $cur = $ws.CreateShortcut($lnkPath); '
                f'  if ($cur.TargetPath -eq $exePath) {{ exit 0 }} '
                f'}} '
                f'$s = $ws.CreateShortcut($lnkPath); '
                f'$s.TargetPath = $exePath; '
                f'$s.WorkingDirectory = "{os.path.dirname(exe_path)}"; '
                f'$s.Description = "JLauncher - Minecraft Java"; '
                f'$s.Save()'
            )
            subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
                timeout=4
            )
        except Exception:
            pass
    def _configurar_tema_oscuro(self, base_dir):
        self.root.configure(bg=BG_MAIN)
        self.root.option_add("*TCombobox*Listbox.background", BG_INPUT)
        self.root.option_add("*TCombobox*Listbox.foreground", FG_TEXT)
        self.root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
        self.root.option_add("*TCombobox*Listbox.selectForeground", "#0b1116")

        for carpeta in (getattr(sys, "_MEIPASS", base_dir), base_dir):
            ruta_ico = os.path.join(carpeta, "icono.ico")
            if os.path.exists(ruta_ico):
                try:
                    self.root.iconbitmap(ruta_ico)
                except Exception:
                    pass
                break

        style = ttk.Style(self.root)
        style.theme_use("clam")

        style.configure(".", background=BG_CARD, foreground=FG_TEXT, bordercolor=BORDER, font=("Segoe UI", 9))
        style.configure("TFrame", background=BG_CARD)
        style.configure("Main.TFrame", background=BG_MAIN)
        style.configure("TLabel", background=BG_CARD, foreground=FG_TEXT)
        style.configure("Muted.TLabel", background=BG_CARD, foreground=FG_MUTED)
        style.configure("TLabelframe", background=BG_CARD, foreground=FG_TEXT, bordercolor=BORDER)
        style.configure("TLabelframe.Label", background=BG_CARD, foreground=FG_OK, font=("Segoe UI", 9, "bold"))

        style.configure("TNotebook", background=BG_MAIN, borderwidth=0)
        style.configure("TNotebook.Tab", background=BG_INPUT, foreground=FG_MUTED, padding=(8, 4), borderwidth=0)
        style.map(
            "TNotebook.Tab",
            background=[("selected", BG_CARD), ("active", BG_BTN_HOVER)],
            foreground=[("selected", FG_TEXT), ("active", FG_TEXT)]
        )

        style.configure("TButton", background=BG_BTN, foreground=FG_TEXT, borderwidth=1, relief="flat", padding=(6, 3))
        style.map("TButton", background=[("active", BG_BTN_HOVER), ("disabled", BG_INPUT)], foreground=[("disabled", FG_MUTED)])

        style.configure("Accent.TButton", background=ACCENT, foreground="#0b1116", font=("Segoe UI", 9, "bold"), padding=(8, 4))
        style.map("Accent.TButton", background=[("active", ACCENT_HOVER), ("disabled", BG_INPUT)], foreground=[("disabled", FG_MUTED)])

        style.configure("TEntry", fieldbackground=BG_INPUT, foreground=FG_TEXT, insertcolor=FG_TEXT, bordercolor=BORDER)
        style.configure(
            "TCombobox",
            fieldbackground=BG_INPUT,
            background=BG_BTN,
            foreground=FG_TEXT,
            arrowcolor=FG_TEXT,
            selectbackground=ACCENT,
            selectforeground="#0b1116",
            bordercolor=BORDER
        )
        style.map("TCombobox", fieldbackground=[("readonly", BG_INPUT)], foreground=[("readonly", FG_TEXT)])

        style.configure("TCheckbutton", background=BG_CARD, foreground=FG_TEXT)
        style.map("TCheckbutton", background=[("active", BG_CARD)], foreground=[("active", FG_TEXT)])

        style.configure("Top.TCheckbutton", background=BG_MAIN, foreground=FG_TEXT)
        style.map("Top.TCheckbutton", background=[("active", BG_MAIN)], foreground=[("active", FG_TEXT)])

        style.configure("Horizontal.TProgressbar", troughcolor=BG_INPUT, background=ACCENT, bordercolor=BORDER, thickness=10)
        style.configure("TSeparator", background=BORDER)

    def listar_instancias(self):
        nombres = ["Por defecto"]
        if os.path.isdir(self.dir_instancias):
            for item in sorted(os.listdir(self.dir_instancias)):
                if os.path.isdir(os.path.join(self.dir_instancias, item)):
                    nombres.append(item)
        return nombres

    def obtener_dir_instancia(self, nombre=None):
        n = nombre or self.combo_instancia.get()
        if not n or n == "Por defecto":
            return self.directorio_juego
        return os.path.join(self.dir_instancias, n)

    def _ruta_skin_instancia(self, nombre=None):
        return os.path.join(self.obtener_dir_instancia(nombre), "skin_personalizada.png")

    def cargar_config(self):
        if os.path.exists(self.archivo_config):
            try:
                with open(self.archivo_config, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {
            "instancia_activa": "Por defecto",
            "usuario": "JugadorLocal",
            "version": "26.3",
            "ram": "4G",
            "cargador": "Fabric",
            "auto_mixray": True,
            "radar_vanilla": True,
            "puerto": "25599",
            "mineral_radar": "Diamante",
            "solo_capa": False,
            "anti_xray": False,
            "alerta_sonora": False,
            "skin_activa": False,
            "skin_nombre": ""
        }

    def guardar_config(self):
        inst = self.combo_instancia.get() or "Por defecto"
        perfil_inst = {
            "usuario": self.entrada_usuario.get().strip(),
            "version": self.combo_version.get().strip(),
            "ram": self.combo_ram.get().strip(),
            "cargador": self.combo_cargador.get(),
            "skin_activa": self.skin_activa,
            "skin_nombre": self.skin_nombre,
        }
        if ES_PRIVADA:
            perfil_inst["auto_mixray"] = self.var_auto_mixray.get()
            perfil_inst["radar_vanilla"] = self.var_radar_vanilla.get()

        if inst != "Por defecto":
            dir_inst = self.obtener_dir_instancia(inst)
            os.makedirs(dir_inst, exist_ok=True)
            with open(os.path.join(dir_inst, "perfil.json"), "w", encoding="utf-8") as f:
                json.dump(perfil_inst, f, indent=4)

        datos_globales = self.config.copy()
        datos_globales["instancia_activa"] = inst
        if inst == "Por defecto":
            datos_globales.update(perfil_inst)
        if ES_PRIVADA:
            datos_globales.update({
                "puerto": self.entrada_puerto.get().strip(),
                "mineral_radar": self.combo_mineral_radar.get(),
                "solo_capa": self.var_solo_capa.get(),
                "anti_xray": self.var_anti_xray.get(),
                "alerta_sonora": self.var_alerta_sonora.get(),
            })

        self.config = datos_globales
        with open(self.archivo_config, "w", encoding="utf-8") as f:
            json.dump(datos_globales, f, indent=4)

    def cargar_datos_instancia(self, nombre_inst):
        self.instancia_actual = nombre_inst
        datos = {}
        if nombre_inst == "Por defecto":
            datos = self.config
        else:
            ruta_perfil = os.path.join(self.obtener_dir_instancia(nombre_inst), "perfil.json")
            if os.path.exists(ruta_perfil):
                try:
                    with open(ruta_perfil, "r", encoding="utf-8") as f:
                        datos = json.load(f)
                except Exception:
                    pass

        self.entrada_usuario.delete(0, tk.END)
        self.entrada_usuario.insert(0, datos.get("usuario", self.config.get("usuario", "JugadorLocal")))
        self.combo_version.set(datos.get("version", self.config.get("version", "26.3")))
        self.combo_ram.set(datos.get("ram", self.config.get("ram", "4G")))

        cargador_def = "Fabric" if datos.get("usar_fabric", True) else "Vanilla"
        cargador_ini = datos.get("cargador", cargador_def)
        self.combo_cargador.set(cargador_ini if cargador_ini in ("Fabric", "Forge", "Vanilla") else "Fabric")

        if ES_PRIVADA:
            self.var_auto_mixray.set(datos.get("auto_mixray", True))
            self.var_radar_vanilla.set(datos.get("radar_vanilla", True))

        ruta_skin = self._ruta_skin_instancia(nombre_inst)
        self.skin_activa = bool(datos.get("skin_activa", False)) and os.path.exists(ruta_skin)
        self.skin_nombre = datos.get("skin_nombre", "") if self.skin_activa else ""
        self.actualizar_texto_skin()
        self.actualizar_preview_skin()
        self.refrescar_galeria_skins()
        self.refrescar_lista_mods()
        self.refrescar_lista_mundos()
        self.cargar_waypoints()
        if ES_PRIVADA and hasattr(self, "panel_granjas"):
            self.panel_granjas.actualizar_por_version()

    def crear_nueva_instancia(self):
        nombre = simpledialog.askstring(
            "Nueva Instancia",
            "Nombre para el nuevo perfil aislado\n(ej. Survival 26.3, Forge Modpack):",
            parent=self.root
        )
        if not nombre:
            return
        limpio = re.sub(r'[<>:"/\\|?*]', "", nombre).strip()
        if not limpio or limpio.lower() == "por defecto":
            messagebox.showwarning("Nombre inválido", "Elige otro nombre válido para la instancia.")
            return

        ruta = os.path.join(self.dir_instancias, limpio)
        if os.path.exists(ruta):
            messagebox.showinfo("Ya existe", f"La instancia '{limpio}' ya existe.")
        else:
            os.makedirs(os.path.join(ruta, "mods"), exist_ok=True)
            perfil_inicial = {
                "usuario": self.entrada_usuario.get().strip() or "JugadorLocal",
                "version": self.combo_version.get().strip() or "26.3",
                "ram": self.combo_ram.get().strip() or "4G",
                "cargador": self.combo_cargador.get(),
                "auto_mixray": self.var_auto_mixray.get() if ES_PRIVADA else False,
                "radar_vanilla": self.var_radar_vanilla.get() if ES_PRIVADA else False,
                "skin_activa": False,
                "skin_nombre": ""
            }
            with open(os.path.join(ruta, "perfil.json"), "w", encoding="utf-8") as f:
                json.dump(perfil_inicial, f, indent=4)

        self.combo_instancia.config(values=self.listar_instancias())
        self.combo_instancia.set(limpio)
        self.cargar_datos_instancia(limpio)
        self.guardar_config()

    def al_cambiar_instancia(self, event=None):
        nuevo = self.combo_instancia.get()
        if nuevo != self.instancia_actual:
            anterior = self.instancia_actual
            if anterior != "Por defecto":
                dir_ant = self.obtener_dir_instancia(anterior)
                if os.path.isdir(dir_ant):
                    p_ant = {
                        "usuario": self.entrada_usuario.get().strip(),
                        "version": self.combo_version.get().strip(),
                        "ram": self.combo_ram.get().strip(),
                        "cargador": self.combo_cargador.get(),
                        "skin_activa": self.skin_activa,
                        "skin_nombre": self.skin_nombre,
                    }
                    if ES_PRIVADA:
                        p_ant["auto_mixray"] = self.var_auto_mixray.get()
                        p_ant["radar_vanilla"] = self.var_radar_vanilla.get()
                    with open(os.path.join(dir_ant, "perfil.json"), "w", encoding="utf-8") as f:
                        json.dump(p_ant, f, indent=4)
            self.cargar_datos_instancia(nuevo)
            self.guardar_config()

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

    def alternar_transparencia(self):
        # Modo HUD transparente para construir granjas viendo el juego de fondo
        if self.var_transparente.get():
            self.var_topmost.set(True)
            self.root.attributes("-topmost", True)
            self.root.attributes("-alpha", 0.78)
        else:
            self.root.attributes("-alpha", 1.0)
            self.root.attributes("-topmost", self.var_topmost.get())
    def crear_interfaz(self):
        self.barra_sup = ttk.Frame(self.root, style="Main.TFrame", padding=(10, 5, 10, 2))
        self.barra_sup.pack(fill=tk.X)
        ttk.Button(
            self.barra_sup,
            text="Actualizar Launcher",
            command=lambda: updater.iniciar_actualizacion(self)
        ).pack(side=tk.LEFT)

        self.var_topmost = tk.BooleanVar(value=False)
        self.var_transparente = tk.BooleanVar(value=False)

        ttk.Checkbutton(
            self.barra_sup,
            text="Siempre encima",
            style="Top.TCheckbutton",
            variable=self.var_topmost,
            command=self.alternar_siempre_encima
        ).pack(side=tk.RIGHT, padx=(6, 0))

        ttk.Checkbutton(
            self.barra_sup,
            text="Transparente (HUD)",
            style="Top.TCheckbutton",
            variable=self.var_transparente,
            command=self.alternar_transparencia
        ).pack(side=tk.RIGHT)

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=8, pady=(2, 6))

        tab_jugar = ttk.Frame(self.notebook, padding="8")
        tab_mods = ttk.Frame(self.notebook, padding="8")
        tab_wp = ttk.Frame(self.notebook, padding="8")
        self.notebook.add(tab_jugar, text=" Lanzador Java ")
        self.notebook.add(tab_mods, text=" Mods y Recursos ")
        self.notebook.add(tab_wp, text=" Waypoints ")

        if ES_PRIVADA:
            tab_calc = ttk.Frame(self.notebook, padding="10")
            tab_radar = ttk.Frame(self.notebook, padding="10")
            tab_granjas = ttk.Frame(self.notebook, padding="8")
            self.notebook.add(tab_calc, text=" Calculadora ")
            self.notebook.add(tab_radar, text=" Radar en Vivo ")
            self.notebook.add(tab_granjas, text=" Granjas ")

        # --- FRAME MINI-RADAR FLOTANTE ---
        self.frame_mini = ttk.Frame(self.root, style="Main.TFrame", padding="8")
        fila_mini_top = ttk.Frame(self.frame_mini, style="Main.TFrame")
        fila_mini_top.pack(fill=tk.X, pady=(0, 4))
        self.lbl_mini_pos = ttk.Label(fila_mini_top, text="Esperando coordenadas...", background=BG_MAIN, foreground=FG_OK, font=("Consolas", 9, "bold"))
        self.lbl_mini_pos.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(fila_mini_top, text="Restaurar", command=self.alternar_mini_radar).pack(side=tk.RIGHT)
        self.lbl_mini_ores = ttk.Label(
            self.frame_mini,
            text="Radar en espera...",
            background=BG_CARD,
            foreground=FG_TEXT,
            font=("Consolas", 9),
            justify=tk.LEFT,
            padding=6
        )
        self.lbl_mini_ores.pack(fill=tk.BOTH, expand=True)

        # --- PESTAÑA 1: LANZADOR ---
        ttk.Label(tab_jugar, text="Configuración del Perfil", font=("Segoe UI", 11, "bold")).pack(pady=(0, 4))

        fila_inst = ttk.Frame(tab_jugar)
        fila_inst.pack(fill=tk.X, pady=(0, 4))
        ttk.Label(fila_inst, text="Instancia:").pack(side=tk.LEFT)
        instancias = self.listar_instancias()
        self.combo_instancia = ttk.Combobox(fila_inst, values=instancias, state="readonly")
        inst_ini = self.config.get("instancia_activa", "Por defecto")
        self.combo_instancia.set(inst_ini if inst_ini in instancias else "Por defecto")
        self.combo_instancia.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(6, 6))
        self.combo_instancia.bind("<<ComboboxSelected>>", self.al_cambiar_instancia)
        ttk.Button(fila_inst, text="+ Nueva", command=self.crear_nueva_instancia).pack(side=tk.RIGHT)

        ttk.Label(tab_jugar, text="Nombre de usuario:").pack(anchor=tk.W)
        self.entrada_usuario = ttk.Entry(tab_jugar, width=35)
        self.entrada_usuario.pack(fill=tk.X, pady=(1, 4))

        marco_opciones = ttk.Frame(tab_jugar)
        marco_opciones.pack(fill=tk.X, pady=(0, 4))

        col_ver = ttk.Frame(marco_opciones)
        col_ver.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        ttk.Label(col_ver, text="Versión:").pack(anchor=tk.W)
        versiones_respaldo = ["26.4", "26.3", "26.2", "26.1", "1.21.11", "1.21.4", "1.20.1"]
        self.combo_version = ttk.Combobox(col_ver, values=versiones_respaldo, state="normal")
        self.combo_version.bind("<<ComboboxSelected>>", lambda e: self.refrescar_lista_mods())
        threading.Thread(target=self.cargar_versiones_mojang, daemon=True).start()
        self.combo_version.pack(fill=tk.X, pady=(1, 0))

        col_ram = ttk.Frame(marco_opciones)
        col_ram.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 4))
        ttk.Label(col_ram, text="RAM:").pack(anchor=tk.W)
        opciones_ram = ["1G", "2G", "3G", "4G", "6G", "8G"]
        self.combo_ram = ttk.Combobox(col_ram, values=opciones_ram, state="readonly", width=6)
        self.combo_ram.pack(fill=tk.X, pady=(1, 0))

        col_loader = ttk.Frame(marco_opciones)
        col_loader.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(4, 0))
        ttk.Label(col_loader, text="Cargador (Mods):").pack(anchor=tk.W)
        self.combo_cargador = ttk.Combobox(col_loader, values=["Fabric", "Forge", "Vanilla"], state="readonly", width=9)
        self.combo_cargador.pack(fill=tk.X, pady=(1, 0))

        self.var_auto_mixray = tk.BooleanVar(value=True)
        self.var_radar_vanilla = tk.BooleanVar(value=True)
        if ES_PRIVADA:
            fila_xray_opt = ttk.Frame(tab_jugar)
            fila_xray_opt.pack(fill=tk.X, pady=(2, 2))
            ttk.Checkbutton(
                fila_xray_opt,
                text="Auto-actualizar MiXray (Fabric/Forge)",
                variable=self.var_auto_mixray
            ).pack(side=tk.LEFT)
            ttk.Button(fila_xray_opt, text="Configurar X-Ray", command=self.abrir_config_xray).pack(side=tk.RIGHT)

            ttk.Checkbutton(
                tab_jugar,
                text="Activar Radar en Vanilla (sin Fabric/Forge)",
                variable=self.var_radar_vanilla
            ).pack(anchor=tk.W, pady=(0, 4))

        # --- BLOQUE DE SKIN PRO ---
        self.skin_activa = False
        self.skin_nombre = ""

        marco_skin = ttk.LabelFrame(tab_jugar, text="Apariencia / Skin (.png 64x64 o Nick)", padding=(8, 4))
        marco_skin.pack(fill=tk.X, pady=(1, 6))

        col_skin_izq = ttk.Frame(marco_skin)
        col_skin_izq.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        fila_btns_skin = ttk.Frame(col_skin_izq)
        fila_btns_skin.pack(fill=tk.X, pady=(1, 4))
        ttk.Button(fila_btns_skin, text="Elegir .png", command=self.elegir_skin_png).pack(side=tk.LEFT)
        ttk.Button(fila_btns_skin, text="Quitar", command=self.quitar_skin).pack(side=tk.LEFT, padx=(3, 3))
        ttk.Button(fila_btns_skin, text="↻ Girar", command=self.girar_vista_skin).pack(side=tk.LEFT)

        fila_nick_skin = ttk.Frame(col_skin_izq)
        fila_nick_skin.pack(fill=tk.X, pady=(0, 4))
        ttk.Label(fila_nick_skin, text="Nick:").pack(side=tk.LEFT)
        self.entrada_nick_skin = ttk.Entry(fila_nick_skin, width=14)
        self.entrada_nick_skin.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(3, 3))
        self.entrada_nick_skin.bind("<Return>", lambda e: self.descargar_skin_por_nick())
        self.btn_bajar_skin = ttk.Button(fila_nick_skin, text="Bajar Nick", command=self.descargar_skin_por_nick)
        self.btn_bajar_skin.pack(side=tk.RIGHT)

        fila_gal = ttk.Frame(col_skin_izq)
        fila_gal.pack(fill=tk.X, pady=(0, 3))
        ttk.Label(fila_gal, text="Galería:").pack(side=tk.LEFT)
        self.combo_galeria_skins = ttk.Combobox(fila_gal, values=[], state="readonly")
        self.combo_galeria_skins.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(3, 0))
        self.combo_galeria_skins.bind("<<ComboboxSelected>>", self.seleccionar_skin_galeria)

        self.lbl_skin = ttk.Label(col_skin_izq, text="", wraplength=360, justify=tk.LEFT)
        self.lbl_skin.pack(anchor=tk.W, pady=(1, 0))

        self.canvas_skin = tk.Canvas(
            marco_skin,
            width=58,
            height=90,
            bg=BG_INPUT,
            highlightthickness=1,
            highlightbackground=BORDER
        )
        self.canvas_skin.pack(side=tk.RIGHT, padx=(8, 2))

        self.etiqueta_estado = ttk.Label(tab_jugar, text="Listo para jugar", style="Muted.TLabel")
        self.etiqueta_estado.pack(anchor=tk.W)

        self.barra_progreso = ttk.Progressbar(tab_jugar, orient=tk.HORIZONTAL, mode="determinate")
        self.barra_progreso.pack(fill=tk.X, pady=(3, 6))

        marco_botones = ttk.Frame(tab_jugar)
        marco_botones.pack(fill=tk.X, pady=(0, 4))

        self.boton_jugar = ttk.Button(marco_botones, text="JUGAR", style="Accent.TButton", command=self.iniciar_proceso_juego)
        self.boton_jugar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))

        ttk.Button(marco_botones, text="Carpeta Mods", command=self.abrir_carpeta_mods).pack(side=tk.RIGHT)

        if ES_PRIVADA:
            self.boton_seedcracker = ttk.Button(
                tab_jugar,
                text="Buscar SeedCrackerX oficial para esta versión",
                command=self.iniciar_busqueda_seedcrackerx
            )
            self.boton_seedcracker.pack(fill=tk.X, pady=(2, 0))
# --- PESTAÑA 2: MODS, MODRINTH Y BACKUPS ---
        marco_mods_loc = ttk.LabelFrame(tab_mods, text="Mods instalados en tu instancia/versión", padding=(6, 4))
        marco_mods_loc.pack(fill=tk.X, pady=(0, 4))

        self.lista_mods_box = tk.Listbox(
            marco_mods_loc,
            height=4,
            bg=BG_INPUT,
            fg=FG_TEXT,
            selectbackground=ACCENT,
            selectforeground="#0b1116",
            borderwidth=0,
            highlightthickness=1,
            highlightbackground=BORDER,
            font=("Consolas", 8)
        )
        self.lista_mods_box.pack(fill=tk.X, pady=(0, 4))
        self.lista_mods_box.bind("<Double-Button-1>", lambda e: self.alternar_mod_seleccionado())

        fila_btns_mods = ttk.Frame(marco_mods_loc)
        fila_btns_mods.pack(fill=tk.X)
        ttk.Button(fila_btns_mods, text="Activar/Desactivar", command=self.alternar_mod_seleccionado).pack(side=tk.LEFT)
        ttk.Button(fila_btns_mods, text="Eliminar", command=self.eliminar_mod_seleccionado).pack(side=tk.LEFT, padx=(3, 3))
        ttk.Button(fila_btns_mods, text="Fabric API", command=self.instalar_fabric_api).pack(side=tk.LEFT, padx=(0, 3))
        ttk.Button(fila_btns_mods, text="Pack FPS", command=self.instalar_pack_fps).pack(side=tk.LEFT, padx=(0, 3))
        ttk.Button(fila_btns_mods, text="Instalar .mrpack", command=self.instalar_mrpack).pack(side=tk.RIGHT)

        marco_modrinth = ttk.LabelFrame(tab_mods, text="Buscador Modrinth (con dependencias automáticas)", padding=(6, 4))
        marco_modrinth.pack(fill=tk.BOTH, expand=True, pady=(0, 4))

        fila_busq = ttk.Frame(marco_modrinth)
        fila_busq.pack(fill=tk.X, pady=(0, 4))
        self.entrada_modrinth = ttk.Entry(fila_busq)
        self.entrada_modrinth.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        self.entrada_modrinth.bind("<Return>", lambda e: self.buscar_en_modrinth())

        self.combo_tipo_modrinth = ttk.Combobox(
            fila_busq,
            values=["Mod", "Shader", "Resource Pack"],
            state="readonly",
            width=12
        )
        self.combo_tipo_modrinth.set("Mod")
        self.combo_tipo_modrinth.pack(side=tk.LEFT, padx=(0, 4))

        self.btn_buscar_modrinth = ttk.Button(fila_busq, text="Buscar", command=self.buscar_en_modrinth)
        self.btn_buscar_modrinth.pack(side=tk.RIGHT)

        self.lista_modrinth_box = tk.Listbox(
            marco_modrinth,
            height=4,
            bg=BG_INPUT,
            fg=FG_TEXT,
            selectbackground=ACCENT,
            selectforeground="#0b1116",
            borderwidth=0,
            highlightthickness=1,
            highlightbackground=BORDER,
            font=("Segoe UI", 8)
        )
        self.lista_modrinth_box.pack(fill=tk.BOTH, expand=True, pady=(0, 4))

        self.btn_instalar_modrinth = ttk.Button(
            marco_modrinth,
            text="Instalar seleccionado en esta instancia",
            style="Accent.TButton",
            command=self.instalar_resultado_modrinth
        )
        self.btn_instalar_modrinth.pack(fill=tk.X)

        marco_backups = ttk.LabelFrame(tab_mods, text="Backups de Mundos (.zip)", padding=(6, 4))
        marco_backups.pack(fill=tk.X)

        fila_bkp = ttk.Frame(marco_backups)
        fila_bkp.pack(fill=tk.X)
        self.combo_mundos = ttk.Combobox(fila_bkp, values=[], state="readonly")
        self.combo_mundos.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        ttk.Button(fila_bkp, text="Crear Backup", command=self.crear_backup_mundo).pack(side=tk.LEFT, padx=(0, 3))
        ttk.Button(fila_bkp, text="Abrir Backups", command=self.abrir_carpeta_backups).pack(side=tk.RIGHT)

        # --- PESTAÑA 3: WAYPOINTS Y PORTALES NETHER ---
        marco_wp_add = ttk.LabelFrame(tab_wp, text="Guardar Marcador / Waypoint", padding=(8, 4))
        marco_wp_add.pack(fill=tk.X, pady=(0, 4))

        fila_wp1 = ttk.Frame(marco_wp_add)
        fila_wp1.pack(fill=tk.X, pady=(0, 4))
        ttk.Label(fila_wp1, text="Nombre:").pack(side=tk.LEFT)
        self.wp_nombre = ttk.Entry(fila_wp1, width=16)
        self.wp_nombre.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(3, 6))
        ttk.Label(fila_wp1, text="Dim:").pack(side=tk.LEFT)
        self.wp_dim = ttk.Combobox(fila_wp1, values=["Overworld", "Nether", "End"], state="readonly", width=9)
        self.wp_dim.set("Overworld")
        self.wp_dim.pack(side=tk.RIGHT)

        fila_wp2 = ttk.Frame(marco_wp_add)
        fila_wp2.pack(fill=tk.X, pady=(0, 4))
        ttk.Label(fila_wp2, text="X:").pack(side=tk.LEFT)
        self.wp_x = ttk.Entry(fila_wp2, width=7)
        self.wp_x.pack(side=tk.LEFT, padx=(3, 6))
        ttk.Label(fila_wp2, text="Y:").pack(side=tk.LEFT)
        self.wp_y = ttk.Entry(fila_wp2, width=6)
        self.wp_y.pack(side=tk.LEFT, padx=(3, 6))
        ttk.Label(fila_wp2, text="Z:").pack(side=tk.LEFT)
        self.wp_z = ttk.Entry(fila_wp2, width=7)
        self.wp_z.pack(side=tk.LEFT, padx=(3, 6))
        if ES_PRIVADA:
            ttk.Button(fila_wp2, text="Usar pos. actual", command=self.rellenar_waypoint_actual).pack(side=tk.RIGHT)

        fila_wp3 = ttk.Frame(marco_wp_add)
        fila_wp3.pack(fill=tk.X)
        ttk.Button(fila_wp3, text="Guardar Waypoint", style="Accent.TButton", command=self.agregar_waypoint).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        ttk.Button(fila_wp3, text="Eliminar seleccionado", command=self.eliminar_waypoint).pack(side=tk.RIGHT)

        marco_wp_list = ttk.LabelFrame(tab_wp, text="Waypoints guardados (calcula Portal Nether)", padding=(8, 4))
        marco_wp_list.pack(fill=tk.BOTH, expand=True)

        self.lista_wp_box = tk.Listbox(
            marco_wp_list,
            height=5,
            bg=BG_INPUT,
            fg=FG_TEXT,
            selectbackground=ACCENT,
            selectforeground="#0b1116",
            borderwidth=0,
            highlightthickness=1,
            highlightbackground=BORDER,
            font=("Consolas", 8)
        )
        self.lista_wp_box.pack(fill=tk.BOTH, expand=True, pady=(0, 4))
        self.lista_wp_box.bind("<<ListboxSelect>>", lambda e: self.actualizar_info_waypoint())

        self.lbl_wp_info = ttk.Label(
            marco_wp_list,
            text="Selecciona un Waypoint para ver portal Nether/Overworld y distancia.",
            wraplength=480,
            justify=tk.LEFT,
            foreground=FG_OK,
            font=("Consolas", 8)
        )
        self.lbl_wp_info.pack(fill=tk.X)

        # --- PESTAÑAS PRIVADAS ---
        if ES_PRIVADA:
            ttk.Label(tab_calc, text="1. Consultar altura por mineral:", font=("Segoe UI", 9, "bold")).pack(anchor=tk.W)

            self.combo_mineral = ttk.Combobox(tab_calc, values=list(MINERALES_DATA.keys()), state="readonly")
            self.combo_mineral.set("Diamante")
            self.combo_mineral.pack(fill=tk.X, pady=(2, 4))
            self.combo_mineral.bind("<<ComboboxSelected>>", self.mostrar_info_mineral)

            self.lbl_info_mineral = ttk.Label(tab_calc, text="", wraplength=480, justify=tk.LEFT, foreground=FG_OK)
            self.lbl_info_mineral.pack(fill=tk.X, pady=(0, 6))
            self.mostrar_info_mineral()

            ttk.Separator(tab_calc, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=3)

            ttk.Label(tab_calc, text="2. Probabilidad en tu altura Y actual:", font=("Segoe UI", 9, "bold")).pack(anchor=tk.W, pady=(2, 2))

            fila_y = ttk.Frame(tab_calc)
            fila_y.pack(fill=tk.X, pady=(1, 4))

            ttk.Label(fila_y, text="Capa Y:").pack(side=tk.LEFT)
            self.entrada_y = ttk.Entry(fila_y, width=7)
            self.entrada_y.insert(0, "-59")
            self.entrada_y.pack(side=tk.LEFT, padx=(4, 8))

            self.combo_dim = ttk.Combobox(fila_y, values=["Overworld", "Nether"], state="readonly", width=10)
            self.combo_dim.set("Overworld")
            self.combo_dim.pack(side=tk.LEFT, padx=(0, 8))

            ttk.Button(fila_y, text="Calcular", command=self.calcular_por_altura).pack(side=tk.LEFT, fill=tk.X, expand=True)

            self.lbl_resultado_y = ttk.Label(tab_calc, text="", wraplength=480, justify=tk.LEFT)
            self.lbl_resultado_y.pack(fill=tk.X, pady=(2, 4))
            self.calcular_por_altura()

            ttk.Separator(tab_calc, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=3)

            fila_sync = ttk.Frame(tab_calc)
            fila_sync.pack(fill=tk.X, pady=(2, 0))

            ttk.Label(fila_sync, text="Puerto UDP:").pack(side=tk.LEFT)
            self.entrada_puerto = ttk.Entry(fila_sync, width=6)
            self.entrada_puerto.insert(0, self.config.get("puerto", "25599"))
            self.entrada_puerto.pack(side=tk.LEFT, padx=(3, 6))
            self.entrada_puerto.bind("<Return>", lambda e: self.reiniciar_receptor_udp())

            self.var_sync = tk.BooleanVar(value=True)
            ttk.Checkbutton(
                fila_sync,
                text="Sincronizar datos en tiempo real",
                variable=self.var_sync,
                command=self.reiniciar_receptor_udp
            ).pack(side=tk.LEFT)

            fila_rad_head = ttk.Frame(tab_radar)
            fila_rad_head.pack(fill=tk.X, pady=(0, 4))
            ttk.Label(fila_rad_head, text="Radar en Vivo (±18 bloques | Auto-dimensión)", font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
            ttk.Button(fila_rad_head, text="Mini-Radar", command=self.alternar_mini_radar).pack(side=tk.RIGHT)

            fila_filtros = ttk.Frame(tab_radar)
            fila_filtros.pack(fill=tk.X, pady=(0, 4))
            ttk.Label(fila_filtros, text="Rastrear:").pack(side=tk.LEFT)

            self.combo_mineral_radar = ttk.Combobox(fila_filtros, values=MINERALES_RADAR, state="readonly", width=20)
            mineral_guardado = self.config.get("mineral_radar", "Diamante")
            self.combo_mineral_radar.set(mineral_guardado if mineral_guardado in MINERALES_RADAR else "Diamante")
            self.combo_mineral_radar.pack(side=tk.LEFT, padx=(5, 10))
            self.combo_mineral_radar.bind("<<ComboboxSelected>>", self.al_cambiar_mineral_radar)

            self.var_solo_capa = tk.BooleanVar(value=self.config.get("solo_capa", False))
            ttk.Checkbutton(
                fila_filtros,
                text="Solo mi Y (±6)",
                variable=self.var_solo_capa,
                command=self.actualizar_radar
            ).pack(side=tk.LEFT)

            fila_opts_rad = ttk.Frame(tab_radar)
            fila_opts_rad.pack(fill=tk.X, pady=(0, 4))

            self.var_anti_xray = tk.BooleanVar(value=self.config.get("anti_xray", False))
            ttk.Checkbutton(
                fila_opts_rad,
                text="Modo Anti-Xray (solo cuevas)",
                variable=self.var_anti_xray,
                command=self.actualizar_radar
            ).pack(side=tk.LEFT)

            self.var_alerta_sonora = tk.BooleanVar(value=self.config.get("alerta_sonora", False))
            ttk.Checkbutton(
                fila_opts_rad,
                text="Alerta sonora (<10m)",
                variable=self.var_alerta_sonora
            ).pack(side=tk.RIGHT)

            self.lbl_pos_radar = ttk.Label(
                tab_radar,
                text="Posición: Esperando datos en vivo desde Minecraft...",
                foreground=FG_MUTED,
                wraplength=480
            )
            self.lbl_pos_radar.pack(fill=tk.X, pady=(1, 4))

            ttk.Separator(tab_radar, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=3)

            self.lbl_resultado_radar = ttk.Label(
                tab_radar,
                text="Entra a un mundo o servidor para detectar minerales, spawners u obsidiana reales.",
                wraplength=480,
                justify=tk.LEFT,
                font=("Consolas", 8),
                foreground=FG_MUTED
            )
            self.lbl_resultado_radar.pack(fill=tk.BOTH, expand=True, pady=(3, 0))
            # Pestaña Granjas Eficientes
            self.panel_granjas = granjas.PanelGranjas(
                tab_granjas,
                obtener_version_cb=lambda: self.combo_version.get().strip(),
                puerto_holograma=25600
            )
            self.combo_version.bind(
                "<<ComboboxSelected>>",
                lambda e: self.panel_granjas.actualizar_por_version(),
                add="+"
            )
            self.combo_version.bind(
                "<FocusOut>",
                lambda e: self.panel_granjas.actualizar_por_version(),
                add="+"
            )

    # --- MINI-RADAR FLOTANTE ---
    def alternar_mini_radar(self):
        if not ES_PRIVADA:
            return
        self.modo_mini = not self.modo_mini
        if self.modo_mini:
            self.barra_sup.pack_forget()
            self.notebook.pack_forget()
            self.frame_mini.pack(fill=tk.BOTH, expand=True)
            self.root.geometry("340x160")
            self.root.attributes("-topmost", True)
            self.root.attributes("-alpha", 0.82)
        else:
            self.frame_mini.pack_forget()
            self.barra_sup.pack(fill=tk.X)
            self.notebook.pack(fill=tk.BOTH, expand=True, padx=8, pady=(2, 6))
            self.root.geometry(self.geom_normal)
            if self.var_transparente.get():
                self.root.attributes("-alpha", 0.78)
            else:
                self.root.attributes("-alpha", 1.0)
            self.root.attributes("-topmost", self.var_topmost.get())

    # --- CONFIGURADOR EXTERNO DE X-RAY Y VISIÓN NOCTURNA ---
    def _leer_xray_config(self, dir_inst):
        cfg = {"vision_nocturna": True}
        for k, _ in XRAY_BLOQUES_KEYS:
            cfg[k] = True
        ruta = os.path.join(dir_inst, "xray_config.json")
        if os.path.exists(ruta):
            try:
                with open(ruta, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    cfg.update(data)
            except Exception:
                pass
        return cfg

    def abrir_config_xray(self):
        dir_inst = self.obtener_dir_instancia()
        cfg = self._leer_xray_config(dir_inst)

        win = tk.Toplevel(self.root)
        win.title("Configurar X-Ray y Visión Nocturna")
        win.configure(bg=BG_CARD)
        win.geometry("350x400")
        win.resizable(False, False)
        win.transient(self.root)
        win.grab_set()

        frame = ttk.Frame(win, padding=12)
        frame.pack(fill=tk.BOTH, expand=True)

        var_nv = tk.BooleanVar(value=cfg.get("vision_nocturna", True))
        ttk.Checkbutton(
            frame,
            text="Visión Nocturna permanente (1500% brillo)",
            variable=var_nv
        ).pack(anchor=tk.W, pady=(0, 6))

        ttk.Separator(frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=(0, 6))
        ttk.Label(frame, text="Bloques visibles al presionar X:", font=("Segoe UI", 9, "bold")).pack(anchor=tk.W, pady=(0, 4))

        grid = ttk.Frame(frame)
        grid.pack(fill=tk.BOTH, expand=True)
        vars_bloques = {}
        for i, (clave, nombre) in enumerate(XRAY_BLOQUES_KEYS):
            v = tk.BooleanVar(value=cfg.get(clave, True))
            vars_bloques[clave] = v
            ttk.Checkbutton(grid, text=nombre, variable=v).grid(row=i // 2, column=i % 2, sticky="w", padx=(0, 8), pady=1)

        def _guardar():
            nuevo = {"vision_nocturna": var_nv.get()}
            for k, v in vars_bloques.items():
                nuevo[k] = v.get()
            os.makedirs(dir_inst, exist_ok=True)
            with open(os.path.join(dir_inst, "xray_config.json"), "w", encoding="utf-8") as f:
                json.dump(nuevo, f, indent=2)
            win.destroy()
            messagebox.showinfo("X-Ray configurado", "Los cambios se aplicaron en xray_config.json.")

        ttk.Button(frame, text="Guardar configuración", style="Accent.TButton", command=_guardar).pack(fill=tk.X, pady=(8, 0)) 
# --- WAYPOINTS Y PORTALES NETHER ---
    def _ruta_waypoints(self):
        return os.path.join(self.obtener_dir_instancia(), "waypoints.json")

    def cargar_waypoints(self):
        self.waypoints_actuales = []
        ruta = self._ruta_waypoints()
        if os.path.exists(ruta):
            try:
                with open(ruta, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, list):
                    self.waypoints_actuales = data
            except Exception:
                pass
        self.refrescar_lista_waypoints()

    def guardar_waypoints(self):
        dir_inst = self.obtener_dir_instancia()
        os.makedirs(dir_inst, exist_ok=True)
        with open(self._ruta_waypoints(), "w", encoding="utf-8") as f:
            json.dump(self.waypoints_actuales, f, indent=2)

    def refrescar_lista_waypoints(self):
        if not hasattr(self, "lista_wp_box"):
            return
        self.lista_wp_box.delete(0, tk.END)
        for wp in self.waypoints_actuales:
            self.lista_wp_box.insert(
                tk.END,
                f"{wp['nombre']}  |  X:{wp['x']} Y:{wp['y']} Z:{wp['z']} ({wp['dim']})"
            )
        self.actualizar_info_waypoint()

    def rellenar_waypoint_actual(self):
        if not self.ultima_pos:
            messagebox.showinfo("Sin posición", "Entra al mundo primero para capturar tu posición actual.")
            return
        px, py, pz, dim_raw, _ = self.ultima_pos
        self.wp_x.delete(0, tk.END)
        self.wp_x.insert(0, str(px))
        self.wp_y.delete(0, tk.END)
        self.wp_y.insert(0, str(py))
        self.wp_z.delete(0, tk.END)
        self.wp_z.insert(0, str(pz))
        self.wp_dim.set(self._normalizar_dimension(dim_raw))

    def agregar_waypoint(self):
        nombre = self.wp_nombre.get().strip() or "Punto"
        try:
            x = int(float(self.wp_x.get().strip()))
            y = int(float(self.wp_y.get().strip()))
            z = int(float(self.wp_z.get().strip()))
        except ValueError:
            messagebox.showwarning("Coordenadas inválidas", "X, Y y Z deben ser números enteros.")
            return
        dim = self.wp_dim.get()
        self.waypoints_actuales.append({"nombre": nombre, "x": x, "y": y, "z": z, "dim": dim})
        self.guardar_waypoints()
        self.wp_nombre.delete(0, tk.END)
        self.refrescar_lista_waypoints()

    def eliminar_waypoint(self):
        sel = self.lista_wp_box.curselection()
        if not sel:
            return
        idx = sel[0]
        if 0 <= idx < len(self.waypoints_actuales):
            self.waypoints_actuales.pop(idx)
            self.guardar_waypoints()
            self.refrescar_lista_waypoints()

    def actualizar_info_waypoint(self):
        if not hasattr(self, "lbl_wp_info"):
            return
        sel = self.lista_wp_box.curselection()
        if not sel or sel[0] >= len(self.waypoints_actuales):
            self.lbl_wp_info.config(
                text="Selecciona un Waypoint para ver su portal Nether/Overworld y distancia."
            )
            return

        wp = self.waypoints_actuales[sel[0]]
        lineas = []
        if wp["dim"] == "Overworld":
            lineas.append(f"Portal en el Nether: X: {wp['x'] // 8}  Z: {wp['z'] // 8}")
        elif wp["dim"] == "Nether":
            lineas.append(f"Salida en Overworld: X: {wp['x'] * 8}  Z: {wp['z'] * 8}")
        else:
            lineas.append(f"Coordenada en End: X: {wp['x']} Y: {wp['y']} Z: {wp['z']}")

        if ES_PRIVADA and self.ultima_pos:
            px, py, pz, dim_raw, _ = self.ultima_pos
            dim_jug = self._normalizar_dimension(dim_raw)
            if dim_jug == wp["dim"]:
                dist = round(math.dist((px, py, pz), (wp["x"], wp["y"], wp["z"])), 1)
                dir_txt = self._direccion_completa(px, py, pz, wp["x"], wp["y"], wp["z"])
                lineas.append(f"Distancia desde ti: {dist}m | {dir_txt}")
            else:
                lineas.append(f"Estás en {dim_jug} (el waypoint está en {wp['dim']}).")

        self.lbl_wp_info.config(text="\n".join(lineas))

    # --- GESTOR DE MODS INSTALADOS Y BACKUPS ---
    def refrescar_lista_mods(self):
        if not hasattr(self, "lista_mods_box"):
            return
        self.lista_mods_box.delete(0, tk.END)
        version = self.combo_version.get().strip() or "26.3"
        carpeta = os.path.join(self.obtener_dir_instancia(), "mods", version)
        if not os.path.isdir(carpeta):
            return
        archivos = sorted(
            f for f in os.listdir(carpeta)
            if f.lower().endswith(".jar") or f.lower().endswith(".jar.disabled")
        )
        for arch in archivos:
            etiqueta = f"[OFF] {arch[:-9]}" if arch.lower().endswith(".disabled") else f"[ON]  {arch}"
            self.lista_mods_box.insert(tk.END, etiqueta)

    def _archivo_mod_seleccionado(self):
        sel = self.lista_mods_box.curselection()
        if not sel:
            return None, None
        texto = self.lista_mods_box.get(sel[0])
        version = self.combo_version.get().strip() or "26.3"
        carpeta = os.path.join(self.obtener_dir_instancia(), "mods", version)
        nombre = (texto[6:] + ".disabled") if texto.startswith("[OFF] ") else texto[6:]
        return carpeta, nombre

    def alternar_mod_seleccionado(self):
        carpeta, nombre = self._archivo_mod_seleccionado()
        if not nombre:
            return
        ruta = os.path.join(carpeta, nombre)
        if not os.path.exists(ruta):
            return
        nuevo = nombre[:-9] if nombre.lower().endswith(".disabled") else (nombre + ".disabled")
        try:
            os.replace(ruta, os.path.join(carpeta, nuevo))
            self.refrescar_lista_mods()
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo cambiar el estado del mod:\n{e}")

    def eliminar_mod_seleccionado(self):
        carpeta, nombre = self._archivo_mod_seleccionado()
        if not nombre:
            return
        if not messagebox.askyesno("Eliminar mod", f"¿Seguro que quieres borrar '{nombre}'?"):
            return
        try:
            os.remove(os.path.join(carpeta, nombre))
            self.refrescar_lista_mods()
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo eliminar:\n{e}")

    def refrescar_lista_mundos(self):
        if not hasattr(self, "combo_mundos"):
            return
        saves = os.path.join(self.obtener_dir_instancia(), "saves")
        mundos = []
        if os.path.isdir(saves):
            mundos = sorted(d for d in os.listdir(saves) if os.path.isdir(os.path.join(saves, d)))
        self.combo_mundos.config(values=mundos)
        self.combo_mundos.set(mundos[0] if mundos else "")

    def crear_backup_mundo(self):
        mundo = self.combo_mundos.get().strip()
        if not mundo:
            messagebox.showinfo("Sin mundos", "No hay mundos guardados en esta instancia todavía.")
            return
        ruta_mundo = os.path.join(self.obtener_dir_instancia(), "saves", mundo)
        if not os.path.isdir(ruta_mundo):
            return
        sello = datetime.now().strftime("%Y%m%d_%H%M%S")
        nombre_zip = f"{re.sub(r'[^a-zA-Z0-9_-]', '_', mundo)}_{sello}"
        destino_base = os.path.join(self.dir_backups, nombre_zip)

        self.actualizar_estado(f"Creando backup de {mundo}...")

        def _worker():
            try:
                ruta_final = shutil.make_archive(destino_base, "zip", ruta_mundo)
                self.root.after(0, lambda: messagebox.showinfo(
                    "Backup completado",
                    f"Copia de seguridad guardada en:\n{ruta_final}"
                ))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Error en Backup", str(e)))
            finally:
                self.actualizar_estado("Listo para jugar")

        threading.Thread(target=_worker, daemon=True).start()

    def abrir_carpeta_backups(self):
        os.makedirs(self.dir_backups, exist_ok=True)
        if os.name == "nt":
            os.startfile(self.dir_backups)
        else:
            subprocess.Popen(["xdg-open", self.dir_backups])

    # --- MODRINTH, FABRIC API, PACK FPS Y .MRPACK ---
    def _peticion_http_texto(self, url, headers_extra=None):
        headers = {"User-Agent": "jhostinrafael04-beep/JLauncher/2.0"}
        if headers_extra:
            headers.update(headers_extra)
        if os.name == "nt":
            cmd = ["curl.exe", "-sL"]
            for k, v in headers.items():
                cmd.extend(["-H", f"{k}: {v}"])
            cmd.append(url)
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=25, creationflags=subprocess.CREATE_NO_WINDOW)
            if res.returncode != 0 or not res.stdout.strip():
                raise Exception(res.stderr or "Sin respuesta de red.")
            return res.stdout
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=25) as resp:
            return resp.read().decode("utf-8")

    def _descargar_archivo(self, url, ruta_destino, verificar_zip=False):
        os.makedirs(os.path.dirname(ruta_destino), exist_ok=True)
        tmp = ruta_destino + ".tmp"
        if os.name == "nt":
            res = subprocess.run(
                ["curl.exe", "-sL", "-A", "jhostinrafael04-beep/JLauncher/2.0", "-o", tmp, url],
                capture_output=True,
                text=True,
                timeout=90,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            if res.returncode != 0 or not os.path.exists(tmp) or os.path.getsize(tmp) < 500:
                if os.path.exists(tmp):
                    os.remove(tmp)
                raise Exception("La descarga quedó incompleta.")
        else:
            req = urllib.request.Request(url, headers={"User-Agent": "jhostinrafael04-beep/JLauncher/2.0"})
            with urllib.request.urlopen(req, timeout=90) as resp, open(tmp, "wb") as f:
                f.write(resp.read())

        if verificar_zip:
            with open(tmp, "rb") as f:
                if f.read(2) != b"PK":
                    os.remove(tmp)
                    raise Exception("El archivo descargado no es un .jar/.zip válido.")
        os.replace(tmp, ruta_destino)

    def buscar_en_modrinth(self):
        query = self.entrada_modrinth.get().strip()
        tipo = self.combo_tipo_modrinth.get()
        version_mc = self.combo_version.get().strip()
        cargador = self.combo_cargador.get()

        if not query:
            messagebox.showinfo("Búsqueda vacía", "Escribe el nombre de un mod, shader o paquete de texturas.")
            return

        self.btn_buscar_modrinth.config(state=tk.DISABLED)
        self.lista_modrinth_box.delete(0, tk.END)
        self.lista_modrinth_box.insert(tk.END, "Buscando en Modrinth...")

        def _worker():
            try:
                tipo_map = {"Mod": "mod", "Shader": "shader", "Resource Pack": "resourcepack"}
                facets = [[f"project_type:{tipo_map.get(tipo, 'mod')}"]]
                if version_mc:
                    facets.append([f"versions:{version_mc}"])
                if tipo == "Mod" and cargador in ("Fabric", "Forge"):
                    facets.append([f"categories:{cargador.lower()}"])

                url = (
                    f"{MODRINTH_API}/search?query={urllib.parse.quote(query)}"
                    f"&limit=15&facets={urllib.parse.quote(json.dumps(facets))}"
                )
                data = json.loads(self._peticion_http_texto(url))
                hits = data.get("hits", [])

                def _pintar():
                    self.resultados_modrinth = hits
                    self.lista_modrinth_box.delete(0, tk.END)
                    if not hits:
                        self.lista_modrinth_box.insert(tk.END, f"Sin resultados para '{query}' en {version_mc} ({cargador}).")
                    else:
                        for h in hits:
                            desc = (h.get("description", "") or "").replace("\n", " ")[:48]
                            self.lista_modrinth_box.insert(tk.END, f"{h.get('title')} — {desc}")
                    self.btn_buscar_modrinth.config(state=tk.NORMAL)

                self.root.after(0, _pintar)
            except Exception as e:
                def _err():
                    self.lista_modrinth_box.delete(0, tk.END)
                    self.lista_modrinth_box.insert(tk.END, f"Error de red: {e}")
                    self.btn_buscar_modrinth.config(state=tk.NORMAL)
                self.root.after(0, _err)

        threading.Thread(target=_worker, daemon=True).start()

    def _instalar_proyecto_modrinth(self, project_id, nombre_proyecto, tipo, dir_inst, version_mc, cargador, visitados=None, version_id_fija=None):
        if visitados is None:
            visitados = set()
        if project_id in visitados:
            return []
        visitados.add(project_id)

        version_obj = None
        if version_id_fija:
            url_v = f"{MODRINTH_API}/version/{urllib.parse.quote(version_id_fija)}"
            version_obj = json.loads(self._peticion_http_texto(url_v))
        else:
            params = f"?game_versions={urllib.parse.quote(json.dumps([version_mc]))}"
            if tipo == "Mod" and cargador in ("Fabric", "Forge"):
                params += f"&loaders={urllib.parse.quote(json.dumps([cargador.lower()]))}"
            url_v = f"{MODRINTH_API}/project/{urllib.parse.quote(project_id)}/version{params}"
            lista_v = json.loads(self._peticion_http_texto(url_v))
            if lista_v:
                version_obj = lista_v[0]

        if not version_obj or not version_obj.get("files"):
            return []

        archivo = next((f for f in version_obj["files"] if f.get("primary")), version_obj["files"][0])
        fname = archivo["filename"]
        url_dl = archivo["url"]

        if tipo == "Shader":
            carpeta_dest = os.path.join(dir_inst, "shaderpacks")
        elif tipo == "Resource Pack":
            carpeta_dest = os.path.join(dir_inst, "resourcepacks")
        else:
            carpeta_dest = os.path.join(dir_inst, "mods", version_mc)

        os.makedirs(carpeta_dest, exist_ok=True)
        destino = os.path.join(carpeta_dest, fname)
        self.actualizar_estado(f"Descargando {fname}...")
        self._descargar_archivo(url_dl, destino, verificar_zip=True)
        instalados = [fname]

        if tipo == "Mod":
            for dep in version_obj.get("dependencies", []):
                if dep.get("dependency_type") == "required":
                    dep_pid = dep.get("project_id")
                    dep_vid = dep.get("version_id")
                    if dep_pid:
                        instalados.extend(
                            self._instalar_proyecto_modrinth(
                                dep_pid, dep_pid, "Mod", dir_inst, version_mc, cargador, visitados, dep_vid
                            )
                        )
        return instalados

    def instalar_resultado_modrinth(self):
        sel = self.lista_modrinth_box.curselection()
        if not sel or not self.resultados_modrinth:
            messagebox.showinfo("Selecciona un resultado", "Elige un elemento de la lista de Modrinth primero.")
            return
        idx = sel[0]
        if idx >= len(self.resultados_modrinth):
            return
        item = self.resultados_modrinth[idx]
        pid = item["project_id"]
        titulo = item.get("title", pid)
        tipo = self.combo_tipo_modrinth.get()
        version_mc = self.combo_version.get().strip()
        cargador = self.combo_cargador.get()
        dir_inst = self.obtener_dir_instancia()

        if tipo == "Mod" and cargador == "Vanilla":
            messagebox.showwarning("Cargador Vanilla", "Cambia el Cargador a Fabric o Forge para instalar mods.")
            return

        self.btn_instalar_modrinth.config(state=tk.DISABLED)

        def _worker():
            try:
                instalados = self._instalar_proyecto_modrinth(pid, titulo, tipo, dir_inst, version_mc, cargador)
                self.root.after(0, self.refrescar_lista_mods)
                if instalados:
                    lista = "\n".join(f"• {x}" for x in instalados)
                    self.root.after(0, lambda: messagebox.showinfo("Instalación completada", f"Se instaló:\n{lista}"))
                else:
                    self.root.after(0, lambda: messagebox.showwarning(
                        "No compatible",
                        f"No se encontró descarga de '{titulo}' para {version_mc} ({cargador})."
                    ))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Error al instalar", str(e)))
            finally:
                self.actualizar_estado("Listo para jugar")
                self.root.after(0, lambda: self.btn_instalar_modrinth.config(state=tk.NORMAL))

        threading.Thread(target=_worker, daemon=True).start()

    def instalar_fabric_api(self):
        version_mc = self.combo_version.get().strip()
        cargador = self.combo_cargador.get()
        if cargador != "Fabric":
            messagebox.showinfo("Solo Fabric", "Fabric API solo es necesario cuando usas el cargador Fabric.")
            return
        dir_inst = self.obtener_dir_instancia()
        self.actualizar_estado(f"Buscando Fabric API para {version_mc}...")

        def _worker():
            try:
                instalados = self._instalar_proyecto_modrinth("P7dR8mSH", "Fabric API", "Mod", dir_inst, version_mc, "Fabric")
                self.root.after(0, self.refrescar_lista_mods)
                if instalados:
                    self.root.after(0, lambda: messagebox.showinfo("Fabric API listo", f"Instalado:\n• {instalados[0]}"))
                else:
                    self.root.after(0, lambda: messagebox.showwarning(
                        "No disponible aún",
                        f"Modrinth aún no tiene Fabric API publicado para Minecraft {version_mc}."
                    ))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Error", str(e)))
            finally:
                self.actualizar_estado("Listo para jugar")

        threading.Thread(target=_worker, daemon=True).start()

    def instalar_pack_fps(self):
        version_mc = self.combo_version.get().strip()
        cargador = self.combo_cargador.get()
        if cargador not in PACK_FPS_MODS:
            messagebox.showinfo("Cargador Vanilla", "El Pack de FPS necesita seleccionar Fabric o Forge.")
            return
        dir_inst = self.obtener_dir_instancia()
        lista_fps = PACK_FPS_MODS[cargador]
        self.actualizar_estado(f"Instalando Pack de FPS ({cargador} {version_mc})...")

        def _worker():
            ok_list = []
            no_list = []
            visitados = set()
            for pid, nombre in lista_fps:
                try:
                    res = self._instalar_proyecto_modrinth(pid, nombre, "Mod", dir_inst, version_mc, cargador, visitados)
                    if res:
                        ok_list.extend(res)
                    else:
                        no_list.append(nombre)
                except Exception:
                    no_list.append(nombre)
            self.root.after(0, self.refrescar_lista_mods)
            self.actualizar_estado("Listo para jugar")
            msg = ""
            if ok_list:
                msg += "Instalados:\n" + "\n".join(f"• {x}" for x in ok_list)
            if no_list:
                msg += ("\n\nSin versión aún para " + version_mc + ":\n") + "\n".join(f"• {x}" for x in no_list)
            self.root.after(0, lambda m=msg or "No se encontraron mods compatibles.": messagebox.showinfo("Pack de FPS", m))

        threading.Thread(target=_worker, daemon=True).start()

    def instalar_mrpack(self):
        ruta = filedialog.askopenfilename(
            title="Selecciona un Modpack de Modrinth (.mrpack)",
            filetypes=[("Modpack Modrinth", "*.mrpack")]
        )
        if not ruta:
            return
        dir_inst = self.obtener_dir_instancia()
        self.actualizar_estado("Leyendo modpack .mrpack...")

        def _worker():
            try:
                with zipfile.ZipFile(ruta, "r") as zf:
                    if "modrinth.index.json" not in zf.namelist():
                        raise Exception("El archivo .mrpack no contiene modrinth.index.json.")
                    idx = json.loads(zf.read("modrinth.index.json").decode("utf-8"))
                    deps = idx.get("dependencies", {})
                    mc_ver = deps.get("minecraft", self.combo_version.get().strip())
                    cargador = "Forge" if "forge" in deps else ("Fabric" if "fabric-loader" in deps else self.combo_cargador.get())

                    archivos = idx.get("files", [])
                    total = len(archivos)
                    for i, entry in enumerate(archivos, 1):
                        env = entry.get("env", {})
                        if env.get("client") == "unsupported":
                            continue
                        rel_path = entry.get("path", "").replace("\\", "/").lstrip("/")
                        if ".." in rel_path.split("/"):
                            continue
                        urls = entry.get("downloads", [])
                        if not urls:
                            continue

                        if rel_path.startswith("mods/"):
                            dest = os.path.join(dir_inst, "mods", mc_ver, os.path.basename(rel_path))
                        else:
                            dest = os.path.join(dir_inst, *rel_path.split("/"))

                        self.actualizar_estado(f"Descargando modpack ({i}/{total}): {os.path.basename(rel_path)}")
                        self._descargar_archivo(urls[0], dest, verificar_zip=rel_path.endswith((".jar", ".zip")))

                    for prefijo in ("overrides/", "client-overrides/"):
                        for member in zf.namelist():
                            if member.startswith(prefijo) and not member.endswith("/"):
                                sub = member[len(prefijo):]
                                if ".." in sub.split("/"):
                                    continue
                                if sub.startswith("mods/") and sub.lower().endswith(".jar"):
                                    dest = os.path.join(dir_inst, "mods", mc_ver, os.path.basename(sub))
                                else:
                                    dest = os.path.join(dir_inst, *sub.split("/"))
                                os.makedirs(os.path.dirname(dest), exist_ok=True)
                                with zf.open(member) as src, open(dest, "wb") as dst:
                                    shutil.copyfileobj(src, dst)

                def _aplicar_ui():
                    self.combo_version.set(mc_ver)
                    if cargador in ("Fabric", "Forge", "Vanilla"):
                        self.combo_cargador.set(cargador)
                    self.guardar_config()
                    self.refrescar_lista_mods()
                    messagebox.showinfo(
                        "Modpack instalado",
                        f"Modpack '{idx.get('name', 'Modrinth')}' instalado.\nVersión: {mc_ver} | Cargador: {cargador}"
                    )

                self.root.after(0, _aplicar_ui)
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Error al instalar .mrpack", str(e)))
            finally:
                self.actualizar_estado("Listo para jugar")

        threading.Thread(target=_worker, daemon=True).start()

    # --- DIAGNOSTICADOR AUTOMÁTICO DE CRASHES ---
    def _diagnosticar_crash(self, dir_inst, stdout, stderr):
        texto_total = (stderr or "") + "\n" + (stdout or "")
        ruta_latest = os.path.join(dir_inst, "logs", "latest.log")
        if os.path.exists(ruta_latest):
            try:
                with open(ruta_latest, "r", encoding="utf-8", errors="ignore") as f:
                    texto_total += "\n" + "".join(f.readlines()[-120:])
            except Exception:
                pass

        ruta_crashes = os.path.join(dir_inst, "crash-reports")
        if os.path.isdir(ruta_crashes):
            reportes = sorted(
                (os.path.join(ruta_crashes, r) for r in os.listdir(ruta_crashes) if r.endswith(".txt")),
                key=os.path.getmtime,
                reverse=True
            )
            if reportes:
                try:
                    with open(reportes[0], "r", encoding="utf-8", errors="ignore") as f:
                        texto_total += "\n" + "".join(f.readlines()[:50])
                except Exception:
                    pass

        low = texto_total.lower()
        diagnosticos = []

        if "unsupportedclassversionerror" in low:
            diagnosticos.append("• Versión de Java incompatible: esta versión de Minecraft necesita un Java más reciente.")
        if "fabric-api" in low or ("modresolutionexception" in low and "fabric" in low):
            diagnosticos.append("• Falta Fabric API o una dependencia de mod (puedes instalar Fabric API en 1 clic desde 'Mods y Recursos').")
        elif "modresolutionexception" in low or "missing or unsupported mandatory dependencies" in low:
            diagnosticos.append("• Falta una dependencia obligatoria o un mod es para otra versión de Minecraft.")
        if "mixinapplyerror" in low or "invalidinjectionexception" in low or "mixintransformererror" in low:
            diagnosticos.append("• Un mod tiene un Mixin incompatible con esta versión de Minecraft (revisa o desactiva tus mods en 'Mods y Recursos').")
        if "outofmemoryerror" in low:
            diagnosticos.append("• Memoria RAM insuficiente: sube la RAM en el lanzador.")

        if not diagnosticos:
            diagnosticos.append("• Revisa las últimas líneas de error en el registro.")

        lineas_clave = [
            l.strip() for l in texto_total.splitlines()
            if any(p in l.lower() for p in ("caused by:", "error:", "exception", "modresolutionexception", "requires", "incompatible"))
        ][:6]

        resumen = "\n".join(diagnosticos)
        if lineas_clave:
            resumen += "\n\nDetalle técnico:\n" + "\n".join(lineas_clave)
        return resumen
        # --- SKIN PRO ---
    def refrescar_galeria_skins(self):
        if not hasattr(self, "combo_galeria_skins"):
            return
        os.makedirs(self.dir_galeria_skins, exist_ok=True)
        skins = sorted(f for f in os.listdir(self.dir_galeria_skins) if f.lower().endswith(".png"))
        self.combo_galeria_skins.config(values=skins)
        if self.skin_activa and self.skin_nombre in skins:
            self.combo_galeria_skins.set(self.skin_nombre)
        else:
            self.combo_galeria_skins.set("")

    def seleccionar_skin_galeria(self, event=None):
        elegida = self.combo_galeria_skins.get().strip()
        if not elegida:
            return
        origen = os.path.join(self.dir_galeria_skins, elegida)
        if not os.path.exists(origen):
            return
        destino = self._ruta_skin_instancia()
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        shutil.copy2(origen, destino)
        self.skin_activa = True
        self.skin_nombre = elegida
        self.actualizar_preview_skin()
        self.guardar_config()

    def girar_vista_skin(self):
        self.skin_vista_espalda = not self.skin_vista_espalda
        self.actualizar_preview_skin()

    def descargar_skin_por_nick(self):
        nick = self.entrada_nick_skin.get().strip()
        if not nick:
            messagebox.showinfo("Nick vacío", "Escribe el nombre de un jugador oficial de Minecraft.")
            return
        self.btn_bajar_skin.config(state=tk.DISABLED)
        self.actualizar_estado(f"Buscando skin oficial de {nick}...")

        def _worker():
            try:
                perf = json.loads(self._peticion_http_texto(
                    f"https://api.mojang.com/users/profiles/minecraft/{urllib.parse.quote(nick)}"
                ))
                uuid_mc = perf.get("id")
                if not uuid_mc:
                    raise Exception(f"No existe el jugador '{nick}' en Mojang.")
                sess = json.loads(self._peticion_http_texto(
                    f"https://sessionserver.mojang.com/session/minecraft/profile/{uuid_mc}"
                ))
                url_skin = None
                for prop in sess.get("properties", []):
                    if prop.get("name") == "textures":
                        tex_data = json.loads(base64.b64decode(prop["value"]).decode("utf-8"))
                        url_skin = tex_data.get("textures", {}).get("SKIN", {}).get("url")
                        break
                if not url_skin:
                    raise Exception(f"El jugador '{nick}' usa la skin por defecto.")

                nombre_archivo = f"{re.sub(r'[^a-zA-Z0-9_-]', '_', nick)}.png"
                ruta_gal = os.path.join(self.dir_galeria_skins, nombre_archivo)
                self._descargar_archivo(url_skin, ruta_gal, verificar_zip=False)

                destino = self._ruta_skin_instancia()
                os.makedirs(os.path.dirname(destino), exist_ok=True)
                shutil.copy2(ruta_gal, destino)

                def _ok():
                    self.skin_activa = True
                    self.skin_nombre = nombre_archivo
                    self.actualizar_preview_skin()
                    self.refrescar_galeria_skins()
                    self.guardar_config()

                self.root.after(0, _ok)
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Error al bajar skin", str(e)))
            finally:
                self.actualizar_estado("Listo para jugar")
                self.root.after(0, lambda: self.btn_bajar_skin.config(state=tk.NORMAL))

        threading.Thread(target=_worker, daemon=True).start()

    def actualizar_texto_skin(self):
        if self.skin_activa and self.skin_nombre:
            nombre = self.skin_nombre if len(self.skin_nombre) <= 26 else self.skin_nombre[:23] + "..."
            lado = "Espalda" if self.skin_vista_espalda else "Frente"
            self.lbl_skin.config(
                text=f"Activa: {nombre} ({lado})\nSe aplicará automáticamente al iniciar.",
                foreground=FG_OK
            )
        else:
            self.lbl_skin.config(
                text="Skin: Por defecto. Elige .png (64x64) o baja un Nick.",
                foreground=FG_MUTED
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
        self.actualizar_texto_skin()
        ruta_skin = self._ruta_skin_instancia()
        if not self.skin_activa or not os.path.exists(ruta_skin):
            self.preview_skin_img = None
            self.canvas_skin.create_text(29, 45, text="Sin\nskin", fill=FG_MUTED, font=("Segoe UI", 8), justify=tk.CENTER)
            return

        try:
            src = tk.PhotoImage(file=ruta_skin)
            w, h = src.width(), src.height()
            preview = tk.PhotoImage(width=48, height=96)
            moderna = (h >= w)

            if not self.skin_vista_espalda:
                self._dibujar_region_skin(src, preview, w, h, 8, 8, 8, 8, 4, 0)
                self._dibujar_region_skin(src, preview, w, h, 40, 8, 8, 8, 4, 0)
                self._dibujar_region_skin(src, preview, w, h, 20, 20, 8, 12, 4, 8)
                if moderna:
                    self._dibujar_region_skin(src, preview, w, h, 20, 36, 8, 12, 4, 8)
                self._dibujar_region_skin(src, preview, w, h, 44, 20, 4, 12, 0, 8)
                if moderna:
                    self._dibujar_region_skin(src, preview, w, h, 44, 36, 4, 12, 0, 8)
                    self._dibujar_region_skin(src, preview, w, h, 36, 52, 4, 12, 12, 8)
                    self._dibujar_region_skin(src, preview, w, h, 52, 52, 4, 12, 12, 8)
                else:
                    self._dibujar_region_skin(src, preview, w, h, 44, 20, 4, 12, 12, 8, espejo=True)
                self._dibujar_region_skin(src, preview, w, h, 4, 20, 4, 12, 4, 20)
                if moderna:
                    self._dibujar_region_skin(src, preview, w, h, 4, 36, 4, 12, 4, 20)
                    self._dibujar_region_skin(src, preview, w, h, 20, 52, 4, 12, 8, 20)
                    self._dibujar_region_skin(src, preview, w, h, 4, 52, 4, 12, 8, 20)
                else:
                    self._dibujar_region_skin(src, preview, w, h, 4, 20, 4, 12, 8, 20, espejo=True)
            else:
                self._dibujar_region_skin(src, preview, w, h, 24, 8, 8, 8, 4, 0)
                self._dibujar_region_skin(src, preview, w, h, 56, 8, 8, 8, 4, 0)
                self._dibujar_region_skin(src, preview, w, h, 32, 20, 8, 12, 4, 8)
                if moderna:
                    self._dibujar_region_skin(src, preview, w, h, 32, 36, 8, 12, 4, 8)
                    self._dibujar_region_skin(src, preview, w, h, 44, 52, 4, 12, 0, 8)
                    self._dibujar_region_skin(src, preview, w, h, 60, 52, 4, 12, 0, 8)
                else:
                    self._dibujar_region_skin(src, preview, w, h, 52, 20, 4, 12, 0, 8, espejo=True)
                self._dibujar_region_skin(src, preview, w, h, 52, 20, 4, 12, 12, 8)
                if moderna:
                    self._dibujar_region_skin(src, preview, w, h, 52, 36, 4, 12, 12, 8)
                    self._dibujar_region_skin(src, preview, w, h, 28, 52, 4, 12, 4, 20)
                    self._dibujar_region_skin(src, preview, w, h, 12, 52, 4, 12, 4, 20)
                else:
                    self._dibujar_region_skin(src, preview, w, h, 12, 20, 4, 12, 4, 20, espejo=True)
                self._dibujar_region_skin(src, preview, w, h, 12, 20, 4, 12, 8, 20)
                if moderna:
                    self._dibujar_region_skin(src, preview, w, h, 12, 36, 4, 12, 8, 20)

            self.preview_skin_img = preview
            self.canvas_skin.create_image(29, 45, image=self.preview_skin_img, anchor=tk.CENTER)
        except Exception:
            self.preview_skin_img = None
            self.canvas_skin.create_text(29, 45, text="Vista\nerror", fill=FG_ERR, font=("Segoe UI", 8), justify=tk.CENTER)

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
                    f"Eso parece una foto o captura normal y no una textura desplegada de Minecraft.\n"
                    f"Usa el botón Descargar de NameMC/Skindex (o 'Bajar Nick') para obtener un .png de 64x64."
                )
                return

            nombre_arch = os.path.basename(ruta)
            ruta_gal = os.path.join(self.dir_galeria_skins, nombre_arch)
            shutil.copy2(ruta, ruta_gal)

            destino = self._ruta_skin_instancia()
            os.makedirs(os.path.dirname(destino), exist_ok=True)
            shutil.copy2(ruta, destino)
            self.skin_activa = True
            self.skin_nombre = nombre_arch
            self.actualizar_preview_skin()
            self.refrescar_galeria_skins()
            self.guardar_config()
        except Exception as e:
            messagebox.showerror("Error al cargar Skin", f"No se pudo leer la imagen:\n{e}")

    def quitar_skin(self):
        self.skin_activa = False
        self.skin_nombre = ""
        ruta_skin = self._ruta_skin_instancia()
        if os.path.exists(ruta_skin):
            try:
                os.remove(ruta_skin)
            except Exception:
                pass
        self.actualizar_preview_skin()
        self.refrescar_galeria_skins()
        self.guardar_config()

    def aplicar_skin_resource_pack(self, dir_instancia, version_base, activa):
        ruta_packs = os.path.join(dir_instancia, "resourcepacks")
        os.makedirs(ruta_packs, exist_ok=True)
        pack_nombre = "MiSkinPersonalizada"
        ruta_pack = os.path.join(ruta_packs, pack_nombre)
        id_pack = f"file/{pack_nombre}"
        ruta_skin = os.path.join(dir_instancia, "skin_personalizada.png")

        if not activa or not os.path.exists(ruta_skin):
            self._actualizar_options_txt_pack(dir_instancia, id_pack, habilitar=False)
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
            shutil.copy2(ruta_skin, destino)

        self._actualizar_options_txt_pack(dir_instancia, id_pack, habilitar=True)

    def _actualizar_options_txt_pack(self, dir_instancia, id_pack, habilitar):
        ruta_opt = os.path.join(dir_instancia, "options.txt")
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

    # --- DETECCIÓN AUTOMÁTICA DE JAVA (8 / 17 / 21 / 25) ---
    def _leer_java_major_version(self, version_base):
        ruta_json = os.path.join(self.directorio_juego, "versions", version_base, f"{version_base}.json")
        if os.path.exists(ruta_json):
            try:
                with open(ruta_json, "r", encoding="utf-8") as f:
                    data = json.load(f)
                return int(data.get("javaVersion", {}).get("majorVersion", 0))
            except Exception:
                pass
        return 0

    @staticmethod
    def _major_de_carpeta_java(carpeta_jdk):
        ruta_rel = os.path.join(carpeta_jdk, "release")
        if not os.path.exists(ruta_rel):
            return 0
        try:
            with open(ruta_rel, "r", encoding="utf-8", errors="ignore") as f:
                contenido = f.read()
            m = re.search(r'JAVA_VERSION="([^"]+)"', contenido)
            if m:
                ver = m.group(1)
                partes = ver.split(".")
                if partes[0] == "1" and len(partes) > 1 and partes[1].isdigit():
                    return int(partes[1])
                if partes[0].isdigit():
                    return int(partes[0])
        except Exception:
            pass
        return 0

    def _buscar_java_local(self, major_req):
        if not major_req:
            return None
        exe_java = "javaw.exe" if os.name == "nt" else "java"
        candidatos = []

        ruta_runtime = os.path.join(self.directorio_juego, "runtime")
        if os.path.isdir(ruta_runtime):
            candidatos.append(ruta_runtime)

        if os.name == "nt":
            for env_var in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
                base = os.environ.get(env_var, "")
                if not base:
                    continue
                for sub in ("Eclipse Adoptium", "Java", "Microsoft", "Zulu", "BellSoft", "Semeru"):
                    p = os.path.join(base, sub)
                    if os.path.isdir(p):
                        candidatos.append(p)

        for raiz in candidatos:
            for root_dir, _, files in os.walk(raiz):
                if exe_java in files and os.path.basename(root_dir).lower() == "bin":
                    jdk_dir = os.path.dirname(root_dir)
                    if self._major_de_carpeta_java(jdk_dir) == major_req:
                        return os.path.join(root_dir, exe_java)
        return None

    # --- AGENTE Y MAPEADOS VANILLA ---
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

    def sincronizar_agente_vanilla(self):
        if not ES_PRIVADA:
            return None
        ruta_agente = os.path.join(self.directorio_juego, "vanilla-radar-agent.jar")
        ruta_meta = os.path.join(self.directorio_juego, ".vanilla_agent_meta.json")
        token = updater.obtener_token() if hasattr(updater, "obtener_token") else None
        if not token:
            return ruta_agente if os.path.exists(ruta_agente) else None
        try:
            datos = self._peticion_privada_release(token)
            if datos and "assets" in datos:
                elegido = next(
                    (a for a in datos["assets"] if a.get("name") == "vanilla-radar-agent.jar"),
                    None
                )
                if elegido:
                    meta_actual = {}
                    if os.path.exists(ruta_meta):
                        try:
                            with open(ruta_meta, "r", encoding="utf-8") as f:
                                meta_actual = json.load(f)
                        except Exception:
                            pass

                    if not (
                        os.path.exists(ruta_agente)
                        and meta_actual.get("updated_at") == elegido.get("updated_at")
                    ):
                        self.actualizar_estado("Descargando Agente Radar Vanilla...")
                        tmp = ruta_agente + ".tmp"
                        if os.name == "nt":
                            subprocess.run(
                                [
                                    "curl.exe", "-sL",
                                    "-H", f"Authorization: Bearer {token}",
                                    "-H", "Accept: application/octet-stream",
                                    "-o", tmp,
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
                            with urllib.request.urlopen(req, timeout=30) as resp, open(tmp, "wb") as f:
                                f.write(resp.read())

                        if os.path.exists(tmp) and os.path.getsize(tmp) > 5000:
                            with open(tmp, "rb") as f:
                                es_zip = (f.read(2) == b"PK")
                            if es_zip:
                                os.replace(tmp, ruta_agente)
                                with open(ruta_meta, "w", encoding="utf-8") as f:
                                    json.dump({"updated_at": elegido.get("updated_at")}, f)
                            else:
                                os.remove(tmp)
                        elif os.path.exists(tmp):
                            os.remove(tmp)
        except Exception:
            pass
        return ruta_agente if os.path.exists(ruta_agente) else None

    def obtener_mappings_vanilla(self, version_base):
        ruta_json = os.path.join(self.directorio_juego, "versions", version_base, f"{version_base}.json")
        if not os.path.exists(ruta_json):
            return None
        try:
            with open(ruta_json, "r", encoding="utf-8") as f:
                data = json.load(f)
            url_map = data.get("downloads", {}).get("client_mappings", {}).get("url")
            if not url_map:
                return None
            ruta_map = os.path.join(self.dir_mappings, f"{version_base}.txt")
            if not os.path.exists(ruta_map) or os.path.getsize(ruta_map) < 10_000:
                self.actualizar_estado(f"Descargando mappings de {version_base}...")
                self._descargar_archivo(url_map, ruta_map, verificar_zip=False)
            return ruta_map if os.path.exists(ruta_map) else None
        except Exception:
            return None
            # --- CALCULADORA Y RADAR ---
    def al_cambiar_mineral_radar(self, event=None):
        if self.ultima_dimension:
            self.preferencia_mineral_dim[self.ultima_dimension] = self.combo_mineral_radar.get()
        self.actualizar_radar()

    def mostrar_info_mineral(self, event=None):
        nombre = self.combo_mineral.get()
        datos = MINERALES_DATA.get(nombre)
        if datos:
            texto = (
                f"• Dimensión: {datos['dimension']}  |  Rango: Y {datos['min_y']} a Y {datos['max_y']}\n"
                f"• Mejor altura: {datos['optimo']}\n"
                f"• Consejo: {datos['consejo']}"
            )
            self.lbl_info_mineral.config(text=texto)

    def calcular_por_altura(self):
        try:
            y = int(self.entrada_y.get().strip())
        except ValueError:
            self.lbl_resultado_y.config(text="Ingresa un número entero válido para la capa Y.", foreground=FG_ERR)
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
                foreground=FG_MUTED
            )
            return

        lineas = []
        if optimos:
            lineas.append(f"★ Probabilidad MÁXIMA: {', '.join(optimos)}")
        if posibles:
            lineas.append(f"• También aparecen: {', '.join(posibles)}")

        self.lbl_resultado_y.config(text="\n".join(lineas), foreground=FG_TEXT)

    def reiniciar_receptor_udp(self):
        if not ES_PRIVADA:
            return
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
        while ES_PRIVADA and self.var_sync.get() and self.sock_udp:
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
            text=f"Pos ({dim_actual}): X:{px} Y:{py} Z:{pz} | {bioma}",
            foreground=FG_OK
        )
        self.lbl_mini_pos.config(text=f"{dim_actual} | X:{px} Y:{py} Z:{pz}")

        if ES_PRIVADA and hasattr(self, "panel_granjas"):
            self.panel_granjas.actualizar_posicion_jugador(px, py, pz)

        if self.var_alerta_sonora.get() and winsound and (time.time() - self.ultimo_beep > 4.0):
            solo_exp = self.var_anti_xray.get()
            for cat in ("Diamante", "Escombros (Netherite)", "Spawners"):
                for vx, vy, vz, exp in minerales_scan.get(cat, []):
                    if solo_exp and not exp:
                        continue
                    if math.dist((px, py, pz), (vx, vy, vz)) <= 10.0:
                        self.ultimo_beep = time.time()
                        threading.Thread(target=lambda: winsound.Beep(950, 110), daemon=True).start()
                        break
                else:
                    continue
                break

        self.actualizar_radar()
        self.actualizar_info_waypoint()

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
        if not ES_PRIVADA or not self.ultima_pos:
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
            msg_extra = " expuestas" if solo_expuestos else ""
            msg = f"Sin vetas{msg_extra} de '{filtro}' (±18m)."
            self.lbl_resultado_radar.config(text=msg, foreground=FG_MUTED)
            self.lbl_mini_ores.config(text=msg, foreground=FG_MUTED)
            return

        lineas = [f"Objetivos más cercanos ({filtro}):\n"]
        lineas_mini = [f"Filtro: {filtro}"]
        for i, (dist, cat, vx, vy, vz, exp) in enumerate(candidatos[:5], 1):
            dir_txt = self._direccion_completa(px, py, pz, vx, vy, vz)
            etiqueta = f"[{cat[:4]}] " if filtro == "Todos" else ""
            marca = " [Cueva]" if exp else ""
            texto_l = f"{i}. {etiqueta}X:{vx:>4} Y:{vy:>3} Z:{vz:>4} | {dist:>3}m | {dir_txt}{marca}"
            lineas.append(texto_l)
            if i <= 3:
                lineas_mini.append(f"{i}. {vx},{vy},{vz} ({dist}m) {dir_txt}")

        self.lbl_resultado_radar.config(text="\n".join(lineas), foreground=FG_TEXT)
        self.lbl_mini_ores.config(text="\n".join(lineas_mini), foreground=FG_TEXT)

    # --- MODS POR INSTANCIA Y VERSIÓN ---
    def abrir_carpeta_mods(self):
        version = self.combo_version.get().strip() or "26.3"
        dir_inst = self.obtener_dir_instancia()
        ruta_mods_ver = os.path.join(dir_inst, "mods", version)
        os.makedirs(ruta_mods_ver, exist_ok=True)
        if os.name == 'nt':
            os.startfile(ruta_mods_ver)
        else:
            subprocess.Popen(["xdg-open", ruta_mods_ver])

    def verificar_mods_compatibles(self, dir_instancia, version_base, cargador):
        if cargador == "Vanilla":
            return True
        carpeta = os.path.join(dir_instancia, "mods", version_base)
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
            lista = "\n".join(incompatibles[:5])
            return messagebox.askyesno(
                "Mods incompatibles",
                f"Cargador seleccionado: {cargador}, pero hay mods de otro cargador:\n\n{lista}\n\n¿Deseas continuar?"
            )
        return True

    def sincronizar_mixray_desde_release(self, dir_instancia, version_base, cargador="Fabric"):
        if not ES_PRIVADA:
            return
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

            carpeta_ver = os.path.join(dir_instancia, "mods", version_base)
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

    def sincronizar_mods_version(self, dir_instancia, version_base):
        ruta_mods_raiz = os.path.join(dir_instancia, "mods")
        ruta_mods_ver = os.path.join(ruta_mods_raiz, version_base)
        os.makedirs(ruta_mods_ver, exist_ok=True)

        hay_jars_en_subcarpetas = False
        for nombre in os.listdir(ruta_mods_raiz):
            sub = os.path.join(ruta_mods_raiz, nombre)
            if os.path.isdir(sub):
                if any(f.lower().endswith((".jar", ".jar.disabled")) for f in os.listdir(sub)):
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

    # --- SEEDCRACKERX (SOLO EDICIÓN PRIVADA) ---
    def iniciar_busqueda_seedcrackerx(self):
        if not ES_PRIVADA:
            return
        version_mc = self.combo_version.get().strip()
        if not version_mc:
            messagebox.showwarning("Versión requerida", "Selecciona primero una versión de Minecraft.")
            return
        dir_inst = self.obtener_dir_instancia()
        self.boton_seedcracker.config(state=tk.DISABLED)
        self.actualizar_estado(f"Consultando SeedCrackerX para {version_mc}...")
        threading.Thread(target=self._buscar_seedcrackerx_worker, args=(dir_inst, version_mc), daemon=True).start()

    def _buscar_seedcrackerx_worker(self, dir_inst, version_mc):
        try:
            texto = self._peticion_http_texto(SEEDCRACKERX_API, {"Accept": "application/vnd.github+json"})
            releases = json.loads(texto)
            if not isinstance(releases, list):
                raise Exception("Respuesta inesperada de GitHub.")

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
                        f"Se encontró versión compatible para Minecraft {version_mc}:\n\n"
                        f"• Archivo: {aname}\n• Release: {tag}\n\n"
                        f"¿Quieres descargarlo en mods/{version_mc}/?"
                    )
                    if ok:
                        self.actualizar_estado(f"Descargando {aname}...")
                        threading.Thread(
                            target=self._descargar_seedcrackerx_worker,
                            args=(dir_inst, version_mc, aname, url_jar),
                            daemon=True
                        ).start()
                    else:
                        self.actualizar_estado("Listo para jugar")
                        self.boton_seedcracker.config(state=tk.NORMAL)

                self.root.after(0, preguntar_descarga)
            else:
                lista_tags = "\n".join(f"• {t}" for t in ultimas_versiones) or "(No disponibles)"
                self.root.after(0, lambda: messagebox.showinfo(
                    "SeedCrackerX no disponible",
                    f"El repositorio oficial aún no tiene .jar para Minecraft {version_mc}.\n\nReleases:\n{lista_tags}"
                ))
                self.actualizar_estado("Listo para jugar")
                self.root.after(0, lambda: self.boton_seedcracker.config(state=tk.NORMAL))

        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", f"No se pudo consultar GitHub:\n{e}"))
            self.actualizar_estado("Listo para jugar")
            self.root.after(0, lambda: self.boton_seedcracker.config(state=tk.NORMAL))

    def _descargar_seedcrackerx_worker(self, dir_inst, version_mc, nombre_jar, url_jar):
        try:
            carpeta_ver = os.path.join(dir_inst, "mods", version_mc)
            os.makedirs(carpeta_ver, exist_ok=True)
            destino = os.path.join(carpeta_ver, nombre_jar)
            self._descargar_archivo(url_jar, destino, verificar_zip=True)
            self.root.after(0, self.refrescar_lista_mods)
            self.root.after(0, lambda: messagebox.showinfo("Descarga completada", f"{nombre_jar} guardado."))
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", str(e)))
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
        dir_inst = self.obtener_dir_instancia()
        puerto = "25599"
        if ES_PRIVADA:
            puerto_txt = self.entrada_puerto.get().strip()
            puerto = puerto_txt if puerto_txt.isdigit() else "25599"
        auto_mixray = self.var_auto_mixray.get() if ES_PRIVADA else False
        radar_vanilla = self.var_radar_vanilla.get() if ES_PRIVADA else False
        skin_activa = self.skin_activa

        if not usuario or not version:
            messagebox.showwarning("Datos incompletos", "Ingresa un nombre de usuario y una versión.")
            return

        if not self.verificar_mods_compatibles(dir_inst, version, cargador):
            return

        self.guardar_config()
        self.boton_jugar.config(state=tk.DISABLED)
        hilo = threading.Thread(
            target=self.instalar_y_lanzar,
            args=(usuario, version, ram, cargador, dir_inst, puerto, auto_mixray, radar_vanilla, skin_activa),
            daemon=True
        )
        hilo.start()

    def instalar_y_lanzar(self, usuario, version_base, ram, cargador, dir_inst, puerto, auto_mixray, radar_vanilla, skin_activa):
        callback = {
            "setStatus": self.actualizar_estado,
            "setProgress": self.actualizar_progreso,
            "setMax": self.establecer_maximo_progreso
        }

        try:
            version_a_lanzar = version_base
            ruta_agente = None
            ruta_mappings = None

            if cargador == "Fabric":
                if ES_PRIVADA and auto_mixray:
                    self.actualizar_estado(f"Buscando actualización de MiXray para {version_base}...")
                    self.sincronizar_mixray_desde_release(dir_inst, version_base, "Fabric")

                self.actualizar_estado(f"Sincronizando mods de {version_base}...")
                self.sincronizar_mods_version(dir_inst, version_base)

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

                if not version_a_lanzar:
                    raise Exception(f"No se encontró perfil de Fabric instalado para {version_base}.")

            elif cargador == "Forge":
                if ES_PRIVADA and auto_mixray:
                    self.actualizar_estado(f"Buscando MiXray Forge para {version_base}...")
                    self.sincronizar_mixray_desde_release(dir_inst, version_base, "Forge")

                self.actualizar_estado(f"Sincronizando mods Forge de {version_base}...")
                self.sincronizar_mods_version(dir_inst, version_base)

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
                        raise Exception(f"No hay Forge oficial para Minecraft {version_base}. Usa Fabric.")
                    if not minecraft_launcher_lib.forge.supports_automatic_install(forge_ver):
                        raise Exception(f"Forge {forge_ver} no soporta instalación automática.")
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
                if ES_PRIVADA and radar_vanilla:
                    self.actualizar_estado("Preparando Agente Radar Vanilla...")
                    ruta_agente = self.sincronizar_agente_vanilla()
                    ruta_mappings = self.obtener_mappings_vanilla(version_base)

            major_java = self._leer_java_major_version(version_base)
            ruta_java = self._buscar_java_local(major_java)
            if major_java and not ruta_java:
                self.actualizar_estado(f"Descargando Java {major_java}...")
                minecraft_launcher_lib.install.install_minecraft_version(
                    version_base,
                    self.directorio_juego,
                    callback=callback
                )
                ruta_java = self._buscar_java_local(major_java)

            self.actualizar_estado("Aplicando configuración de Skin...")
            os.makedirs(dir_inst, exist_ok=True)
            self.aplicar_skin_resource_pack(dir_inst, version_base, skin_activa)

            self.actualizar_estado("Iniciando Java...")
            jvm_args = [f"-Xmx{ram}", "-Xms1G"]
            if ES_PRIVADA:
                jvm_args.append(f"-Dradar.port={puerto}")
                if cargador == "Vanilla" and radar_vanilla and ruta_agente and os.path.exists(ruta_agente):
                    jvm_args.append(f"-javaagent:{ruta_agente}")
                    if ruta_mappings and os.path.exists(ruta_mappings):
                        jvm_args.append(f"-Dradar.mappings={ruta_mappings}")

            opciones = {
                "username": usuario,
                "uuid": str(uuid.uuid3(uuid.NAMESPACE_DNS, usuario)),
                "token": "0",
                "jvmArguments": jvm_args,
                "gameDirectory": dir_inst,
                "launcherName": "JLauncher",
                "launcherVersion": "4.1"
            }
            if ruta_java:
                opciones["executablePath"] = ruta_java

            comando = minecraft_launcher_lib.command.get_minecraft_command(
                version_a_lanzar,
                self.directorio_juego,
                opciones
            )

            self.actualizar_estado("Juego en ejecución")
            self.root.after(0, lambda: self.boton_jugar.config(state=tk.NORMAL))

            inicio = time.time()
            creationflags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            resultado = subprocess.run(
                comando,
                cwd=dir_inst,
                creationflags=creationflags,
                capture_output=True,
                text=True
            )
            duracion = time.time() - inicio

            if duracion < 4 or resultado.returncode != 0:
                ruta_log = os.path.join(dir_inst, "ultimo_log_java.txt")
                diagnostico = self._diagnosticar_crash(dir_inst, resultado.stdout, resultado.stderr)
                with open(ruta_log, "w", encoding="utf-8") as f:
                    f.write("DIAGNÓSTICO:\n" + diagnostico + "\n\n")
                    f.write("COMANDO:\n" + " ".join(comando) + "\n\n")
                    f.write("SALIDA:\n" + resultado.stdout + "\n\n")
                    f.write("ERRORES:\n" + resultado.stderr)
                self.root.after(0, lambda d=diagnostico, r=ruta_log: messagebox.showerror(
                    "Minecraft se cerró con error",
                    f"Diagnóstico automático:\n{d}\n\nRegistro en:\n{r}"
                ))
            self.root.after(0, self.refrescar_lista_mundos)
            self.actualizar_estado("Listo para jugar")

        except Exception as e:
            self.root.after(0, lambda err=e: messagebox.showerror("Error", f"Ocurrió un problema:\n{err}"))
            self.actualizar_estado("Error al iniciar")
            self.root.after(0, lambda: self.boton_jugar.config(state=tk.NORMAL))


if __name__ == "__main__":
    ventana = tk.Tk()
    app = MiMinecraftLauncherJava(ventana)
    ventana.mainloop()
