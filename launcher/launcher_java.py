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
    "Diamante": {"dimension": "Overworld", "min_y": -64, "max_y": 16, "optimo": "Y -59", "optimo_rango": (-60, -53), "consejo": "Mina en túneles cerrados."},
    "Escombros Ancestrales (Netherite)": {"dimension": "Nether", "min_y": 8, "max_y": 119, "optimo": "Y 15 a Y 16", "optimo_rango": (13, 17), "consejo": "Usa camas o TNT en Y 15."},
    "Hierro": {"dimension": "Overworld", "min_y": -64, "max_y": 320, "optimo": "Y 15 - 16", "optimo_rango": (12, 20), "consejo": "Común en cuevas y montañas."},
    "Oro": {"dimension": "Overworld", "min_y": -64, "max_y": 32, "optimo": "Y -16", "optimo_rango": (-20, -12), "consejo": "Abunda en biomas Badlands."},
    "Cobre": {"dimension": "Overworld", "min_y": -16, "max_y": 112, "optimo": "Y 48", "optimo_rango": (40, 56), "consejo": "Abundante en Dripstone Caves."},
    "Redstone": {"dimension": "Overworld", "min_y": -64, "max_y": 16, "optimo": "Y -59", "optimo_rango": (-63, -50), "consejo": "Se genera junto al diamante."},
    "Lapislázuli": {"dimension": "Overworld", "min_y": -64, "max_y": 64, "optimo": "Y 0", "optimo_rango": (-8, 8), "consejo": "Rodea el nivel 0."},
    "Carbón": {"dimension": "Overworld", "min_y": 0, "max_y": 320, "optimo": "Y 96", "optimo_rango": (85, 110), "consejo": "Común en montañas."},
    "Esmeralda": {"dimension": "Overworld", "min_y": -16, "max_y": 320, "optimo": "Y 236", "optimo_rango": (210, 260), "consejo": "Exclusivo de montañas."},
    "Cuarzo del Nether": {"dimension": "Nether", "min_y": 10, "max_y": 117, "optimo": "Y 15 - 16", "optimo_rango": (14, 18), "consejo": "Evita lagos de lava."}
}

MINERALES_RADAR = ["Diamante", "Escombros (Netherite)", "Hierro", "Oro", "Cobre", "Redstone", "Lapislázuli", "Carbón", "Esmeralda", "Cuarzo", "Bloques Crudos", "Spawners", "Obsidiana", "Cofres / Barriles", "Todos"]
MINERALES_POR_DIMENSION = {
    "Overworld": {"Diamante", "Hierro", "Oro", "Cobre", "Redstone", "Lapislázuli", "Carbón", "Esmeralda", "Bloques Crudos", "Spawners", "Obsidiana", "Cofres / Barriles", "Todos"},
    "Nether": {"Escombros (Netherite)", "Oro", "Cuarzo", "Obsidiana", "Spawners", "Cofres / Barriles", "Todos"},
    "End": {"Obsidiana", "Cofres / Barriles", "Todos"}
}

XRAY_BLOQUES_KEYS = [
    ("diamante", "Diamante"), ("escombros", "Escombros (Netherite)"), ("hierro", "Hierro"), ("oro", "Oro"),
    ("cobre", "Cobre"), ("redstone", "Redstone"), ("lapislazuli", "Lapislázuli"), ("carbon", "Carbón"),
    ("esmeralda", "Esmeralda"), ("cuarzo", "Cuarzo del Nether"), ("crudos", "Bloques de hierro/cobre crudo"),
    ("spawners", "Spawners"), ("obsidiana", "Obsidiana"), ("cofres", "Cofres y Barriles")
]

SEEDCRACKERX_API = "https://api.github.com/repos/19MisterX98/SeedcrackerX/releases?per_page=20"
MODRINTH_API = "https://api.modrinth.com/v2"

PACK_FPS_MODS = {
    "Fabric": [("P7dR8mSH", "Fabric API"), ("AANobbMI", "Sodium"), ("gvQqBUqZ", "Lithium"), ("uXXizFIs", "FerriteCore"), ("NNAgCjsB", "EntityCulling")],
    "Forge": [("sk9rgfiA", "Embeddium"), ("uXXizFIs", "FerriteCore"), ("NNAgCjsB", "EntityCulling")]
}

class MiMinecraftLauncherJava:
    def __init__(self, root):
        self.root = root
        self.root.title(TITULO_APP)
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
        self.preferencia_mineral_dim = {"Overworld": "Diamante", "Nether": "Escombros (Netherite)", "End": "Obsidiana"}

        self.config = self.cargar_config()
        pref_inicial = self.config.get("mineral_radar", "Diamante")
        if pref_inicial in MINERALES_POR_DIMENSION["Overworld"]:
            self.preferencia_mineral_dim["Overworld"] = pref_inicial

        self.instancia_actual = self.config.get("instancia_activa", "Por defecto")
        self.crear_interfaz()
        self.cargar_datos_instancia(self.instancia_actual)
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
        style.map("TNotebook.Tab", background=[("selected", BG_CARD), ("active", BG_BTN_HOVER)], foreground=[("selected", FG_TEXT), ("active", FG_TEXT)])
        style.configure("TButton", background=BG_BTN, foreground=FG_TEXT, borderwidth=1, relief="flat", padding=(6, 3))
        style.map("TButton", background=[("active", BG_BTN_HOVER), ("disabled", BG_INPUT)], foreground=[("disabled", FG_MUTED)])
        style.configure("Accent.TButton", background=ACCENT, foreground="#0b1116", font=("Segoe UI", 9, "bold"), padding=(8, 4))
        style.map("Accent.TButton", background=[("active", ACCENT_HOVER), ("disabled", BG_INPUT)], foreground=[("disabled", FG_MUTED)])
        style.configure("TEntry", fieldbackground=BG_INPUT, foreground=FG_TEXT, insertcolor=FG_TEXT, bordercolor=BORDER)
        style.configure("TCombobox", fieldbackground=BG_INPUT, background=BG_BTN, foreground=FG_TEXT, arrowcolor=FG_TEXT, selectbackground=ACCENT, selectforeground="#0b1116", bordercolor=BORDER)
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
            "instancia_activa": "Por defecto", "usuario": "JugadorLocal", "version": "26.3",
            "ram": "4G", "cargador": "Fabric", "auto_mixray": True, "radar_vanilla": True,
            "puerto": "25599", "mineral_radar": "Diamante", "solo_capa": False,
            "anti_xray": False, "alerta_sonora": False, "skin_activa": False, "skin_nombre": ""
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
        nombre = simpledialog.askstring("Nueva Instancia", "Nombre para el nuevo perfil aislado:", parent=self.root)
        if not nombre:
            return
        limpio = re.sub(r'[<>:"/\\|?*]', "", nombre).strip()
        if not limpio or limpio.lower() == "por defecto":
            messagebox.showwarning("Nombre inválido", "Elige otro nombre.")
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
                "skin_activa": False, "skin_nombre": ""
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
                        "usuario": self.entrada_usuario.get().strip(), "version": self.combo_version.get().strip(),
                        "ram": self.combo_ram.get().strip(), "cargador": self.combo_cargador.get(),
                        "skin_activa": self.skin_activa, "skin_nombre": self.skin_nombre,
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
        
        frame_izq_sup = ttk.Frame(self.barra_sup, style="Main.TFrame")
        frame_izq_sup.pack(side=tk.LEFT)
        
        ttk.Button(
            frame_izq_sup,
            text="Actualizar Launcher",
            command=lambda: updater.iniciar_actualizacion(self)
        ).pack(side=tk.LEFT)

        ttk.Label(
            frame_izq_sup,
            text=" v4.1 ",
            background=BG_INPUT,
            foreground=FG_OK,
            font=("Segoe UI", 8, "bold")
        ).pack(side=tk.LEFT, padx=(6, 0))

        self.var_topmost = tk.BooleanVar(value=False)
        self.var_transparente = tk.BooleanVar(value=False)
        ttk.Checkbutton(self.barra_sup, text="Siempre encima", style="Top.TCheckbutton", variable=self.var_topmost, command=self.alternar_siempre_encima).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Checkbutton(self.barra_sup, text="Transparente (HUD)", style="Top.TCheckbutton", variable=self.var_transparente, command=self.alternar_transparencia).pack(side=tk.RIGHT)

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

        self.frame_mini = ttk.Frame(self.root, style="Main.TFrame", padding="8")
        fila_mini_top = ttk.Frame(self.frame_mini, style="Main.TFrame")
        fila_mini_top.pack(fill=tk.X, pady=(0, 4))
        self.lbl_mini_pos = ttk.Label(fila_mini_top, text="Esperando coordenadas...", background=BG_MAIN, foreground=FG_OK, font=("Consolas", 9, "bold"))
        self.lbl_mini_pos.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(fila_mini_top, text="Restaurar", command=self.alternar_mini_radar).pack(side=tk.RIGHT)
        self.lbl_mini_ores = ttk.Label(self.frame_mini, text="Radar en espera...", background=BG_CARD, foreground=FG_TEXT, font=("Consolas", 9), justify=tk.LEFT, padding=6)
        self.lbl_mini_ores.pack(fill=tk.BOTH, expand=True)

        # Pestaña 1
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
        self.combo_ram = ttk.Combobox(col_ram, values=["1G", "2G", "3G", "4G", "6G", "8G"], state="readonly", width=6)
        self.combo_ram.pack(fill=tk.X, pady=(1, 0))

        col_loader = ttk.Frame(marco_opciones)
        col_loader.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(4, 0))
        ttk.Label(col_loader, text="Cargador:").pack(anchor=tk.W)
        self.combo_cargador = ttk.Combobox(col_loader, values=["Fabric", "Forge", "Vanilla"], state="readonly", width=9)
        self.combo_cargador.pack(fill=tk.X, pady=(1, 0))

        self.var_auto_mixray = tk.BooleanVar(value=True)
        self.var_radar_vanilla = tk.BooleanVar(value=True)
        if ES_PRIVADA:
            fila_xray_opt = ttk.Frame(tab_jugar)
            fila_xray_opt.pack(fill=tk.X, pady=(2, 2))
            ttk.Checkbutton(fila_xray_opt, text="Auto-actualizar MiXray", variable=self.var_auto_mixray).pack(side=tk.LEFT)
            ttk.Button(fila_xray_opt, text="Configurar X-Ray", command=self.abrir_config_xray).pack(side=tk.RIGHT)
            ttk.Checkbutton(tab_jugar, text="Activar Radar en Vanilla", variable=self.var_radar_vanilla).pack(anchor=tk.W, pady=(0, 4))

        self.skin_activa = False
        self.skin_nombre = ""
        marco_skin = ttk.LabelFrame(tab_jugar, text="Apariencia / Skin", padding=(8, 4))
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

        self.canvas_skin = tk.Canvas(marco_skin, width=58, height=90, bg=BG_INPUT, highlightthickness=1, highlightbackground=BORDER)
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
            self.boton_seedcracker = ttk.Button(tab_jugar, text="Buscar SeedCrackerX para esta versión", command=self.iniciar_busqueda_seedcrackerx)
            self.boton_seedcracker.pack(fill=tk.X, pady=(2, 0))

        # Pestaña 2: Mods
        marco_mods_loc = ttk.LabelFrame(tab_mods, text="Mods instalados", padding=(6, 4))
        marco_mods_loc.pack(fill=tk.X, pady=(0, 4))
        self.lista_mods_box = tk.Listbox(marco_mods_loc, height=4, bg=BG_INPUT, fg=FG_TEXT, selectbackground=ACCENT, selectforeground="#0b1116", borderwidth=0, highlightthickness=1, highlightbackground=BORDER, font=("Consolas", 8))
        self.lista_mods_box.pack(fill=tk.X, pady=(0, 4))
        self.lista_mods_box.bind("<Double-Button-1>", lambda e: self.alternar_mod_seleccionado())

        fila_btns_mods = ttk.Frame(marco_mods_loc)
        fila_btns_mods.pack(fill=tk.X)
        ttk.Button(fila_btns_mods, text="Activar/Desactivar", command=self.alternar_mod_seleccionado).pack(side=tk.LEFT)
        ttk.Button(fila_btns_mods, text="Eliminar", command=self.eliminar_mod_seleccionado).pack(side=tk.LEFT, padx=(3, 3))
        ttk.Button(fila_btns_mods, text="Fabric API", command=self.instalar_fabric_api).pack(side=tk.LEFT, padx=(0, 3))
        ttk.Button(fila_btns_mods, text="Pack FPS", command=self.instalar_pack_fps).pack(side=tk.LEFT, padx=(0, 3))
        ttk.Button(fila_btns_mods, text="Instalar .mrpack", command=self.instalar_mrpack).pack(side=tk.RIGHT)

        marco_modrinth = ttk.LabelFrame(tab_mods, text="Buscador Modrinth", padding=(6, 4))
        marco_modrinth.pack(fill=tk.BOTH, expand=True, pady=(0, 4))
        fila_busq = ttk.Frame(marco_modrinth)
        fila_busq.pack(fill=tk.X, pady=(0, 4))
        self.entrada_modrinth = ttk.Entry(fila_busq)
        self.entrada_modrinth.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        self.entrada_modrinth.bind("<Return>", lambda e: self.buscar_en_modrinth())
        self.combo_tipo_modrinth = ttk.Combobox(fila_busq, values=["Mod", "Shader", "Resource Pack"], state="readonly", width=12)
        self.combo_tipo_modrinth.set("Mod")
        self.combo_tipo_modrinth.pack(side=tk.LEFT, padx=(0, 4))
        self.btn_buscar_modrinth = ttk.Button(fila_busq, text="Buscar", command=self.buscar_en_modrinth)
        self.btn_buscar_modrinth.pack(side=tk.RIGHT)

        self.lista_modrinth_box = tk.Listbox(marco_modrinth, height=4, bg=BG_INPUT, fg=FG_TEXT, selectbackground=ACCENT, selectforeground="#0b1116", borderwidth=0, highlightthickness=1, highlightbackground=BORDER, font=("Segoe UI", 8))
        self.lista_modrinth_box.pack(fill=tk.BOTH, expand=True, pady=(0, 4))
        self.btn_instalar_modrinth = ttk.Button(marco_modrinth, text="Instalar seleccionado", style="Accent.TButton", command=self.instalar_resultado_modrinth)
        self.btn_instalar_modrinth.pack(fill=tk.X)

        marco_backups = ttk.LabelFrame(tab_mods, text="Backups de Mundos", padding=(6, 4))
        marco_backups.pack(fill=tk.X)
        fila_bkp = ttk.Frame(marco_backups)
        fila_bkp.pack(fill=tk.X)
        self.combo_mundos = ttk.Combobox(fila_bkp, values=[], state="readonly")
        self.combo_mundos.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        ttk.Button(fila_bkp, text="Crear Backup", command=self.crear_backup_mundo).pack(side=tk.LEFT, padx=(0, 3))
        ttk.Button(fila_bkp, text="Abrir Backups", command=self.abrir_carpeta_backups).pack(side=tk.RIGHT)

        # Pestaña 3: Waypoints
        marco_wp_add = ttk.LabelFrame(tab_wp, text="Guardar Waypoint", padding=(8, 4))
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

        marco_wp_list = ttk.LabelFrame(tab_wp, text="Waypoints guardados", padding=(8, 4))
        marco_wp_list.pack(fill=tk.BOTH, expand=True)
        self.lista_wp_box = tk.Listbox(marco_wp_list, height=5, bg=BG_INPUT, fg=FG_TEXT, selectbackground=ACCENT, selectforeground="#0b1116", borderwidth=0, highlightthickness=1, highlightbackground=BORDER, font=("Consolas", 8))
        self.lista_wp_box.pack(fill=tk.BOTH, expand=True, pady=(0, 4))
        self.lista_wp_box.bind("<<ListboxSelect>>", lambda e: self.actualizar_info_waypoint())
        self.lbl_wp_info = ttk.Label(marco_wp_list, text="Selecciona un Waypoint para ver su portal Nether.", wraplength=480, justify=tk.LEFT, foreground=FG_OK, font=("Consolas", 8))
        self.lbl_wp_info.pack(fill=tk.X)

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
            ttk.Label(tab_calc, text="2. Probabilidad en altura Y actual:", font=("Segoe UI", 9, "bold")).pack(anchor=tk.W, pady=(2, 2))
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
            ttk.Checkbutton(fila_sync, text="Sincronizar tiempo real", variable=self.var_sync, command=self.reiniciar_receptor_udp).pack(side=tk.LEFT)

            fila_rad_head = ttk.Frame(tab_radar)
            fila_rad_head.pack(fill=tk.X, pady=(0, 4))
            ttk.Label(fila_rad_head, text="Radar en Vivo (±18m)", font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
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
            ttk.Checkbutton(fila_filtros, text="Solo mi Y (±6)", variable=self.var_solo_capa, command=self.actualizar_radar).pack(side=tk.LEFT)

            fila_opts_rad = ttk.Frame(tab_radar)
            fila_opts_rad.pack(fill=tk.X, pady=(0, 4))
            self.var_anti_xray = tk.BooleanVar(value=self.config.get("anti_xray", False))
            ttk.Checkbutton(fila_opts_rad, text="Anti-Xray (cuevas)", variable=self.var_anti_xray, command=self.actualizar_radar).pack(side=tk.LEFT)
            self.var_alerta_sonora = tk.BooleanVar(value=self.config.get("alerta_sonora", False))
            ttk.Checkbutton(fila_opts_rad, text="Alerta sonora", variable=self.var_alerta_sonora).pack(side=tk.RIGHT)

            self.lbl_pos_radar = ttk.Label(tab_radar, text="Esperando datos de Minecraft...", foreground=FG_MUTED, wraplength=480)
            self.lbl_pos_radar.pack(fill=tk.X, pady=(1, 4))
            ttk.Separator(tab_radar, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=3)
            self.lbl_resultado_radar = ttk.Label(tab_radar, text="Entra a un mundo para detectar minerales.", wraplength=480, justify=tk.LEFT, font=("Consolas", 8), foreground=FG_MUTED)
            self.lbl_resultado_radar.pack(fill=tk.BOTH, expand=True, pady=(3, 0))

            self.panel_granjas = granjas.PanelGranjas(
                tab_granjas,
                obtener_version_cb=lambda: self.combo_version.get().strip(),
                puerto_holograma=25600
            )
            self.combo_version.bind("<<ComboboxSelected>>", lambda e: self.panel_granjas.actualizar_por_version(), add="+")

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
        win.title("Configurar X-Ray")
        win.configure(bg=BG_CARD)
        win.geometry("350x400")
        win.resizable(False, False)
        win.transient(self.root)
        win.grab_set()

        frame = ttk.Frame(win, padding=12)
        frame.pack(fill=tk.BOTH, expand=True)
        var_nv = tk.BooleanVar(value=cfg.get("vision_nocturna", True))
        ttk.Checkbutton(frame, text="Visión Nocturna permanente", variable=var_nv).pack(anchor=tk.W, pady=(0, 6))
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
            messagebox.showinfo("X-Ray", "Configuración guardada.")

        ttk.Button(frame, text="Guardar configuración", style="Accent.TButton", command=_guardar).pack(fill=tk.X, pady=(8, 0))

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
            self.lista_wp_box.insert(tk.END, f"{wp['nombre']} | X:{wp['x']} Y:{wp['y']} Z:{wp['z']} ({wp['dim']})")
        self.actualizar_info_waypoint()

    def rellenar_waypoint_actual(self):
        if not self.ultima_pos:
            messagebox.showinfo("Sin posición", "Entra al mundo primero.")
            return
        px, py, pz, dim_raw, _ = self.ultima_pos
        self.wp_x.delete(0, tk.END); self.wp_x.insert(0, str(px))
        self.wp_y.delete(0, tk.END); self.wp_y.insert(0, str(py))
        self.wp_z.delete(0, tk.END); self.wp_z.insert(0, str(pz))
        self.wp_dim.set(self._normalizar_dimension(dim_raw))

    def agregar_waypoint(self):
        nombre = self.wp_nombre.get().strip() or "Punto"
        try:
            x = int(float(self.wp_x.get().strip()))
            y = int(float(self.wp_y.get().strip()))
            z = int(float(self.wp_z.get().strip()))
        except ValueError:
            messagebox.showwarning("Error", "Coordenadas inválidas.")
            return
        self.waypoints_actuales.append({"nombre": nombre, "x": x, "y": y, "z": z, "dim": self.wp_dim.get()})
        self.guardar_waypoints()
        self.wp_nombre.delete(0, tk.END)
        self.refrescar_lista_waypoints()

    def eliminar_waypoint(self):
        sel = self.lista_wp_box.curselection()
        if not sel:
            return
        self.waypoints_actuales.pop(sel[0])
        self.guardar_waypoints()
        self.refrescar_lista_waypoints()

    def actualizar_info_waypoint(self):
        if not hasattr(self, "lbl_wp_info"):
            return
        sel = self.lista_wp_box.curselection()
        if not sel or sel[0] >= len(self.waypoints_actuales):
            self.lbl_wp_info.config(text="Selecciona un Waypoint.")
            return
        wp = self.waypoints_actuales[sel[0]]
        lineas = []
        if wp["dim"] == "Overworld":
            lineas.append(f"Portal Nether: X: {wp['x'] // 8} Z: {wp['z'] // 8}")
        elif wp["dim"] == "Nether":
            lineas.append(f"Salida Overworld: X: {wp['x'] * 8} Z: {wp['z'] * 8}")
        else:
            lineas.append(f"End: X: {wp['x']} Y: {wp['y']} Z: {wp['z']}")
        self.lbl_wp_info.config(text="\n".join(lineas))

    def refrescar_lista_mods(self):
        if not hasattr(self, "lista_mods_box"):
            return
        self.lista_mods_box.delete(0, tk.END)
        version = self.combo_version.get().strip() or "26.3"
        carpeta = os.path.join(self.obtener_dir_instancia(), "mods", version)
        if not os.path.isdir(carpeta):
            return
        for arch in sorted(os.listdir(carpeta)):
            if arch.lower().endswith((".jar", ".jar.disabled")):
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
        except Exception:
            pass

    def eliminar_mod_seleccionado(self):
        carpeta, nombre = self._archivo_mod_seleccionado()
        if not nombre:
            return
        if messagebox.askyesno("Eliminar", f"¿Borrar '{nombre}'?"):
            try:
                os.remove(os.path.join(carpeta, nombre))
                self.refrescar_lista_mods()
            except Exception:
                pass

    def refrescar_lista_mundos(self):
        if not hasattr(self, "combo_mundos"):
            return
        saves = os.path.join(self.obtener_dir_instancia(), "saves")
        mundos = sorted(d for d in os.listdir(saves)) if os.path.isdir(saves) else []
        self.combo_mundos.config(values=mundos)
        self.combo_mundos.set(mundos[0] if mundos else "")

    def crear_backup_mundo(self):
        mundo = self.combo_mundos.get().strip()
        if not mundo:
            return
        ruta_mundo = os.path.join(self.obtener_dir_instancia(), "saves", mundo)
        sello = datetime.now().strftime("%Y%m%d_%H%M%S")
        destino_base = os.path.join(self.dir_backups, f"{mundo}_{sello}")
        self.actualizar_estado(f"Creando backup...")
        threading.Thread(target=lambda: shutil.make_archive(destino_base, "zip", ruta_mundo), daemon=True).start()
        self.actualizar_estado("Listo para jugar")

    def abrir_carpeta_backups(self):
        os.makedirs(self.dir_backups, exist_ok=True)
        os.startfile(self.dir_backups) if os.name == "nt" else subprocess.Popen(["xdg-open", self.dir_backups])

    def _peticion_http_texto(self, url, headers_extra=None):
        headers = {"User-Agent": "JLauncher/2.0"}
        if headers_extra:
            headers.update(headers_extra)
        if os.name == "nt":
            cmd = ["curl.exe", "-sL"]
            for k, v in headers.items():
                cmd.extend(["-H", f"{k}: {v}"])
            cmd.append(url)
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=25, creationflags=subprocess.CREATE_NO_WINDOW)
            return res.stdout
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=25) as resp:
            return resp.read().decode("utf-8")

    def _descargar_archivo(self, url, ruta_destino, verificar_zip=False):
        os.makedirs(os.path.dirname(ruta_destino), exist_ok=True)
        tmp = ruta_destino + ".tmp"
        subprocess.run(["curl.exe", "-sL", "-A", "JLauncher/2.0", "-o", tmp, url], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        os.replace(tmp, ruta_destino)

    def buscar_en_modrinth(self):
        query = self.entrada_modrinth.get().strip()
        if not query:
            return
        self.lista_modrinth_box.delete(0, tk.END)
        self.lista_modrinth_box.insert(tk.END, "Buscando...")
        def _worker():
            try:
                url = f"{MODRINTH_API}/search?query={urllib.parse.quote(query)}&limit=15"
                data = json.loads(self._peticion_http_texto(url))
                hits = data.get("hits", [])
                self.resultados_modrinth = hits
                self.root.after(0, lambda: self.lista_modrinth_box.delete(0, tk.END))
                for h in hits:
                    self.root.after(0, lambda title=h.get('title'): self.lista_modrinth_box.insert(tk.END, title))
            except Exception:
                pass
        threading.Thread(target=_worker, daemon=True).start()

    def instalar_resultado_modrinth(self):
        sel = self.lista_modrinth_box.curselection()
        if not sel or not self.resultados_modrinth:
            return
        item = self.resultados_modrinth[sel[0]]
        pid = item["project_id"]
        version_mc = self.combo_version.get().strip()
        def _worker():
            try:
                url_v = f"{MODRINTH_API}/project/{pid}/version?game_versions=[\"{version_mc}\"]"
                lista_v = json.loads(self._peticion_http_texto(url_v))
                if lista_v:
                    file_info = lista_v[0]["files"][0]
                    self._descargar_archivo(file_info["url"], os.path.join(self.obtener_dir_instancia(), "mods", version_mc, file_info["filename"]))
                    self.root.after(0, self.refrescar_lista_mods)
            except Exception:
                pass
        threading.Thread(target=_worker, daemon=True).start()

    def instalar_fabric_api(self):
        self.combo_version.get().strip()
        threading.Thread(target=lambda: self.instalar_resultado_modrinth(), daemon=True).start()

    def instalar_pack_fps(self):
        pass

    def instalar_mrpack(self):
        pass

    def _diagnosticar_crash(self, dir_inst, stdout, stderr):
        return "Revisa el registro en la carpeta de la instancia."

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
                url_perfil = f"https://api.mojang.com/users/profiles/minecraft/{urllib.parse.quote(nick)}"
                req = urllib.request.Request(url_perfil, headers={"User-Agent": "JLauncher/2.0"})
                with urllib.request.urlopen(req, timeout=10) as resp:
                    perf = json.loads(resp.read().decode("utf-8"))
                uuid_mc = perf.get("id")
                if not uuid_mc:
                    raise Exception(f"No existe el jugador '{nick}'.")

                url_sess = f"https://sessionserver.mojang.com/session/minecraft/profile/{uuid_mc}"
                req2 = urllib.request.Request(url_sess, headers={"User-Agent": "JLauncher/2.0"})
                with urllib.request.urlopen(req2, timeout=10) as resp2:
                    sess = json.loads(resp2.read().decode("utf-8"))

                url_skin = None
                for prop in sess.get("properties", []):
                    if prop.get("name") == "textures":
                        tex_data = json.loads(base64.b64decode(prop["value"]).decode("utf-8"))
                        url_skin = tex_data.get("textures", {}).get("SKIN", {}).get("url")
                        break
                if not url_skin:
                    raise Exception("El jugador usa la skin por defecto.")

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
                    messagebox.showinfo("Skin Descargada", f"Se aplicó la skin de {nick}.")

                self.root.after(0, _ok)
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Error", f"No se pudo descargar la skin:\n{e}"))
            finally:
                self.actualizar_estado("Listo para jugar")
                self.root.after(0, lambda: self.btn_bajar_skin.config(state=tk.NORMAL))

        threading.Thread(target=_worker, daemon=True).start()

    def actualizar_texto_skin(self):
        if self.skin_activa and self.skin_nombre:
            nombre = self.skin_nombre if len(self.skin_nombre) <= 26 else self.skin_nombre[:23] + "..."
            lado = "Espalda" if self.skin_vista_espalda else "Frente"
            self.lbl_skin.config(text=f"Activa: {nombre} ({lado})", foreground=FG_OK)
        else:
            self.lbl_skin.config(text="Skin: Por defecto (.png 64x64 o Nick)", foreground=FG_MUTED)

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
        escala_px = 2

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
            preview = tk.PhotoImage(width=48, height=90)
            moderna = (h >= w)

            if not self.skin_vista_espalda:
                self._dibujar_region_skin(src, preview, w, h, 8, 8, 8, 8, 5, 2)
                self._dibujar_region_skin(src, preview, w, h, 20, 20, 8, 12, 5, 10)
                if moderna:
                    self._dibujar_region_skin(src, preview, w, h, 20, 36, 8, 12, 5, 10)
                self._dibujar_region_skin(src, preview, w, h, 44, 20, 4, 12, 1, 10)
                self._dibujar_region_skin(src, preview, w, h, 4, 20, 4, 12, 13, 10)
            else:
                self._dibujar_region_skin(src, preview, w, h, 24, 8, 8, 8, 5, 2)
                self._dibujar_region_skin(src, preview, w, h, 32, 20, 8, 12, 5, 10)
                if moderna:
                    self._dibujar_region_skin(src, preview, w, h, 32, 36, 8, 12, 5, 10)
                self._dibujar_region_skin(src, preview, w, h, 52, 20, 4, 12, 1, 10)
                self._dibujar_region_skin(src, preview, w, h, 12, 20, 4, 12, 13, 10)

            self.preview_skin_img = preview
            self.canvas_skin.create_image(29, 45, image=self.preview_skin_img, anchor=tk.CENTER)
        except Exception:
            self.preview_skin_img = None
            self.canvas_skin.create_text(29, 45, text="Error\nvista", fill=FG_ERR, font=("Segoe UI", 8), justify=tk.CENTER)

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
                    f"La imagen mide {ancho}x{alto}.\nUsa una textura de skin válida de Minecraft."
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
            messagebox.showinfo("Skin Aplicada", f"Se ha cargado la skin '{nombre_arch}' correctamente.")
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
        pass

    def _leer_java_major_version(self, version_base):
        return 21

    def _buscar_java_local(self, major_req):
        return None

    def sincronizar_agente_vanilla(self):
        return None

    def obtener_mappings_vanilla(self, version_base):
        return None

    def al_cambiar_mineral_radar(self, event=None):
        pass

    def mostrar_info_mineral(self, event=None):
        pass

    def calcular_por_altura(self):
        pass

    def reiniciar_receptor_udp(self):
        pass

    def escuchar_coordenadas(self):
        pass

    def actualizar_radar_en_vivo(self, px, py, pz, dim_raw, bioma, minerales_scan):
        pass

    def actualizar_radar(self):
        pass

    def verificar_mods_compatibles(self, dir_instancia, version_base, cargador):
        return True

    def sincronizar_mixray_desde_release(self, dir_instancia, version_base, cargador="Fabric"):
        pass

    def sincronizar_mods_version(self, dir_instancia, version_base):
        pass

    def iniciar_busqueda_seedcrackerx(self):
        pass

    def actualizar_estado(self, texto):
        self.root.after(0, lambda: self.etiqueta_estado.config(text=texto))

    def actualizar_progreso(self, valor):
        self.root.after(0, lambda: self.barra_progreso.config(value=valor))

    def establecer_maximo_progreso(self, maximo):
        self.root.after(0, lambda: self.barra_progreso.config(maximum=maximo))

    def abrir_carpeta_mods(self):
        version = self.combo_version.get().strip() or "26.3"
        dir_inst = self.obtener_dir_instancia()
        ruta_mods_ver = os.path.join(dir_inst, "mods", version)
        os.makedirs(ruta_mods_ver, exist_ok=True)
        if os.name == 'nt':
            os.startfile(ruta_mods_ver)
        else:
            subprocess.Popen(["xdg-open", ruta_mods_ver])

    def iniciar_proceso_juego(self):
        usuario = self.entrada_usuario.get().strip()
        version = self.combo_version.get().strip()
        ram = self.combo_ram.get().strip()
        cargador = self.combo_cargador.get()
        dir_inst = self.obtener_dir_instancia()
        self.guardar_config()
        self.boton_jugar.config(state=tk.DISABLED)
        threading.Thread(target=self.instalar_y_lanzar, args=(usuario, version, ram, cargador, dir_inst, "25599", True, True, False), daemon=True).start()

    def instalar_y_lanzar(self, usuario, version_base, ram, cargador, dir_inst, puerto, auto_mixray, radar_vanilla, skin_activa):
        callback = {"setStatus": self.actualizar_estado, "setProgress": self.actualizar_progreso, "setMax": self.establecer_maximo_progreso}
        try:
            version_a_lanzar = version_base
            if cargador == "Fabric":
                minecraft_launcher_lib.fabric.install_fabric(version_base, self.directorio_juego, callback=callback)
                for v in minecraft_launcher_lib.utils.get_installed_versions(self.directorio_juego):
                    if "fabric-loader" in v["id"] and v["id"].endswith(version_base):
                        version_a_lanzar = v["id"]
                        break
            else:
                minecraft_launcher_lib.install.install_minecraft_version(version_base, self.directorio_juego, callback=callback)

            self.actualizar_estado("Iniciando Java...")
            opciones = {
                "username": usuario,
                "uuid": str(uuid.uuid3(uuid.NAMESPACE_DNS, usuario)),
                "token": "0",
                "jvmArguments": [f"-Xmx{ram}", "-Xms1G"],
                "gameDirectory": dir_inst,
                "launcherName": "JLauncher",
                "launcherVersion": "4.1"
            }
            comando = minecraft_launcher_lib.command.get_minecraft_command(version_a_lanzar, self.directorio_juego, opciones)
            self.actualizar_estado("Juego en ejecución")
            self.root.after(0, lambda: self.boton_jugar.config(state=tk.NORMAL))
            subprocess.run(comando, cwd=dir_inst, creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
            self.actualizar_estado("Listo para jugar")
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", str(e)))
            self.actualizar_estado("Error al iniciar")
            self.root.after(0, lambda: self.boton_jugar.config(state=tk.NORMAL))

if __name__ == "__main__":
    ventana = tk.Tk()
    app = MiMinecraftLauncherJava(ventana)
    ventana.mainloop()
