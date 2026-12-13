import base64
from datetime import datetime
import json
import os
import re
import shutil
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
import pestana_mods
import pestana_waypoints
import pestana_calculadora
import pestana_radar
try:
    import pestanas_extra
except ImportError:
    pestanas_extra = None

try:
    import utilidades_pro
except ImportError:
    utilidades_pro = None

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
        pantalla_h = self.root.winfo_screenheight()
        alto_calc = min(635, max(540, pantalla_h - 110))
        self.geom_normal = f"595x{alto_calc}"
        self.root.geometry(self.geom_normal)
        self.root.resizable(False, False)

        # Constantes accesibles para las pestañas modulares
        self.ES_PRIVADA = ES_PRIVADA
        self.BG_MAIN = BG_MAIN
        self.BG_CARD = BG_CARD
        self.BG_INPUT = BG_INPUT
        self.ACCENT = ACCENT
        self.FG_TEXT = FG_TEXT
        self.FG_MUTED = FG_MUTED
        self.FG_OK = FG_OK
        self.FG_ERR = FG_ERR
        self.BORDER = BORDER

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

        self.ultima_pos = None
        self.preview_skin_img = None
        self.skin_vista_espalda = False
        self.resultados_modrinth = []
        self.waypoints_actuales = []
        self.modo_mini = False

        self.config = self.cargar_config()
        self.instancia_actual = self.config.get("instancia_activa", "Por defecto")

        self.crear_interfaz()
        self.cargar_datos_instancia(self.instancia_actual)
        self.registrar_en_menu_inicio()

        if ES_PRIVADA:
            self.reiniciar_receptor_udp()
            if pestanas_extra and hasattr(pestanas_extra, "agregar_pestanas"):
             pestanas_extra.agregar_pestanas(self.root, self)

    def registrar_en_menu_inicio(self):
        if os.name != "nt":
            return
        try:
            if not getattr(sys, "frozen", False):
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
                creationflags=subprocess.CREATE_NO_WINDOW,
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
        style.configure("TNotebook.Tab", background=BG_INPUT, foreground=FG_MUTED, padding=(8, 5), borderwidth=0)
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

    # --- INSTANCIAS Y CONFIGURACIÓN ---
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
        if ES_PRIVADA and hasattr(self, "panel_calc") and hasattr(self, "panel_radar"):
            datos_globales["puerto"] = str(self.panel_calc.obtener_puerto())
            datos_globales.update(self.panel_radar.obtener_config())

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
        if self.var_transparente.get():
            self.var_topmost.set(True)
            self.root.attributes("-topmost", True)
            self.root.attributes("-alpha", 0.78)
        else:
            self.root.attributes("-alpha", 1.0)
            self.root.attributes("-topmost", self.var_topmost.get())

    # --- INTERFAZ PRINCIPAL ---
    def crear_interfaz(self):
        self.barra_sup = ttk.Frame(self.root, style="Main.TFrame", padding=(10, 6, 10, 2))
        self.barra_sup.pack(fill=tk.X)

        frame_izq_sup = ttk.Frame(self.barra_sup, style="Main.TFrame")
        frame_izq_sup.pack(side=tk.LEFT)
        ttk.Button(frame_izq_sup, text="Actualizar Launcher", command=lambda: updater.iniciar_actualizacion(self)).pack(side=tk.LEFT)
        ttk.Label(frame_izq_sup, text=" v4.1 ", background=BG_INPUT, foreground=FG_OK, font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT, padx=(6, 0))
        if utilidades_pro and hasattr(utilidades_pro, "reparar_archivos_juego"):
            ttk.Button(frame_izq_sup, text="Reparar MC", command=lambda: utilidades_pro.reparar_archivos_juego(self)).pack(side=tk.LEFT, padx=(6, 0))

        self.var_topmost = tk.BooleanVar(value=False)
        self.var_transparente = tk.BooleanVar(value=False)
        ttk.Checkbutton(self.barra_sup, text="Siempre encima", style="Top.TCheckbutton", variable=self.var_topmost, command=self.alternar_siempre_encima).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Checkbutton(self.barra_sup, text="Transparente (HUD)", style="Top.TCheckbutton", variable=self.var_transparente, command=self.alternar_transparencia).pack(side=tk.RIGHT)

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=8, pady=(2, 6))

        tab_jugar = ttk.Frame(self.notebook, padding="10")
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

        # Mini-Radar flotante
        self.frame_mini = ttk.Frame(self.root, style="Main.TFrame", padding="8")
        fila_mini_top = ttk.Frame(self.frame_mini, style="Main.TFrame")
        fila_mini_top.pack(fill=tk.X, pady=(0, 4))
        self.lbl_mini_pos = ttk.Label(fila_mini_top, text="Esperando coordenadas...", background=BG_MAIN, foreground=FG_OK, font=("Consolas", 9, "bold"))
        self.lbl_mini_pos.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(fila_mini_top, text="Restaurar", command=self.alternar_mini_radar).pack(side=tk.RIGHT)
        self.lbl_mini_ores = ttk.Label(self.frame_mini, text="Radar en espera...", background=BG_CARD, foreground=FG_TEXT, font=("Consolas", 9), justify=tk.LEFT, padding=6)
        self.lbl_mini_ores.pack(fill=tk.BOTH, expand=True)

        # Pestaña 1: Lanzador Java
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
            ttk.Checkbutton(fila_xray_opt, text="Auto-actualizar MiXray (Fabric/Forge)", variable=self.var_auto_mixray).pack(side=tk.LEFT)
            ttk.Button(fila_xray_opt, text="Configurar X-Ray", command=self.abrir_config_xray).pack(side=tk.RIGHT)
            ttk.Checkbutton(tab_jugar, text="Activar Radar en Vanilla (sin Fabric/Forge)", variable=self.var_radar_vanilla).pack(anchor=tk.W, pady=(0, 4))

        self.skin_activa = False
        self.skin_nombre = ""
        marco_skin = ttk.LabelFrame(tab_jugar, text="Apariencia / Skin (.png 64x64 o Nick)", padding=(8, 4))
        marco_skin.pack(fill=tk.X, pady=(2, 6))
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

        self.canvas_skin = tk.Canvas(marco_skin, width=62, height=98, bg=BG_INPUT, highlightthickness=1, highlightbackground=BORDER)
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
            self.boton_seedcracker = ttk.Button(tab_jugar, text="Buscar SeedCrackerX oficial para esta versión", command=self.iniciar_busqueda_seedcrackerx)
            self.boton_seedcracker.pack(fill=tk.X, pady=(2, 0))

        # Pestañas modulares
        self.panel_mods = pestana_mods.PanelMods(tab_mods, self)
        self.panel_wp = pestana_waypoints.PanelWaypoints(tab_wp, self)

        if ES_PRIVADA:
            self.panel_calc = pestana_calculadora.PanelCalculadora(tab_calc, self)
            self.panel_radar = pestana_radar.PanelRadar(tab_radar, self)
            self.panel_granjas = granjas.PanelGranjas(
                tab_granjas,
                obtener_version_cb=lambda: self.combo_version.get().strip(),
                puerto_holograma=25600
            )
            self.combo_version.bind("<<ComboboxSelected>>", lambda e: self.panel_granjas.actualizar_por_version(), add="+")

    # --- PUENTES CON MÓDULOS DE PESTAÑAS ---
    def alternar_mini_radar(self):
        if not ES_PRIVADA:
            return
        self.modo_mini = not self.modo_mini
        if self.modo_mini:
            self.barra_sup.pack_forget()
            self.notebook.pack_forget()
            self.frame_mini.pack(fill=tk.BOTH, expand=True)
            self.root.geometry("340x165")
            self.root.attributes("-topmost", True)
            self.root.attributes("-alpha", 0.84)
        else:
            self.frame_mini.pack_forget()
            self.barra_sup.pack(fill=tk.X)
            self.notebook.pack(fill=tk.BOTH, expand=True, padx=8, pady=(2, 6))
            self.root.geometry(self.geom_normal)
            self.root.attributes("-alpha", 0.78 if self.var_transparente.get() else 1.0)
            self.root.attributes("-topmost", self.var_topmost.get())

    def refrescar_lista_mods(self):
        if hasattr(self, "panel_mods"):
            self.panel_mods.refrescar_lista_mods()

    def refrescar_lista_mundos(self):
        if hasattr(self, "panel_mods"):
            self.panel_mods.refrescar_lista_mundos()

    def cargar_waypoints(self):
        if hasattr(self, "panel_wp"):
            self.panel_wp.cargar_waypoints()

    def reiniciar_receptor_udp(self):
        if ES_PRIVADA and hasattr(self, "panel_radar"):
            self.panel_radar.reiniciar_receptor_udp()

    @staticmethod
    def _normalizar_dimension(dim_raw):
        return pestana_radar.PanelRadar.normalizar_dimension(dim_raw)

    @staticmethod
    def _direccion_completa(px, py, pz, vx, vy, vz):
        return pestana_radar.PanelRadar.direccion_completa(px, py, pz, vx, vy, vz)
        # --- CONFIGURACIÓN DE X-RAY ---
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
        win.geometry("360x420")
        win.resizable(False, False)
        win.transient(self.root)
        win.grab_set()

        frame = ttk.Frame(win, padding=14)
        frame.pack(fill=tk.BOTH, expand=True)
        var_nv = tk.BooleanVar(value=cfg.get("vision_nocturna", True))
        ttk.Checkbutton(frame, text="Visión Nocturna permanente", variable=var_nv).pack(anchor=tk.W, pady=(0, 8))
        ttk.Separator(frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=(0, 8))
        ttk.Label(frame, text="Bloques visibles al presionar X:", font=("Segoe UI", 9, "bold")).pack(anchor=tk.W, pady=(0, 6))

        grid = ttk.Frame(frame)
        grid.pack(fill=tk.BOTH, expand=True)
        vars_bloques = {}
        for i, (clave, nombre) in enumerate(XRAY_BLOQUES_KEYS):
            v = tk.BooleanVar(value=cfg.get(clave, True))
            vars_bloques[clave] = v
            ttk.Checkbutton(grid, text=nombre, variable=v).grid(row=i // 2, column=i % 2, sticky="w", padx=(0, 10), pady=2)

        def _guardar():
            nuevo = {"vision_nocturna": var_nv.get()}
            for k, v in vars_bloques.items():
                nuevo[k] = v.get()
            os.makedirs(dir_inst, exist_ok=True)
            with open(os.path.join(dir_inst, "xray_config.json"), "w", encoding="utf-8") as f:
                json.dump(nuevo, f, indent=2)
            win.destroy()
            messagebox.showinfo("X-Ray", "Configuración guardada.")

        ttk.Button(frame, text="Guardar configuración", style="Accent.TButton", command=_guardar).pack(fill=tk.X, pady=(10, 0))

    # --- BACKUPS DE MUNDOS ---
    def crear_backup_mundo(self):
        if not hasattr(self, "panel_mods"):
            return
        mundo = self.panel_mods.combo_mundos.get().strip()
        if not mundo:
            messagebox.showinfo("Sin mundos", "No hay mundos en esta instancia para respaldar.")
            return
        ruta_mundo = os.path.join(self.obtener_dir_instancia(), "saves", mundo)
        if not os.path.isdir(ruta_mundo):
            return
        sello = datetime.now().strftime("%Y%m%d_%H%M%S")
        destino_base = os.path.join(self.dir_backups, f"{mundo}_{sello}")
        self.actualizar_estado(f"Creando backup de {mundo}...")

        def _worker():
            try:
                archivo_zip = shutil.make_archive(destino_base, "zip", ruta_mundo)
                self.root.after(0, lambda: messagebox.showinfo("Backup creado", f"Respaldo guardado en:\n{archivo_zip}"))
            except Exception as e:
                self.root.after(0, lambda err=e: messagebox.showerror("Error", f"No se pudo crear el backup:\n{err}"))
            finally:
                self.actualizar_estado("Listo para jugar")

        threading.Thread(target=_worker, daemon=True).start()

    def abrir_carpeta_backups(self):
        os.makedirs(self.dir_backups, exist_ok=True)
        if os.name == "nt":
            os.startfile(self.dir_backups)
        else:
            subprocess.Popen(["xdg-open", self.dir_backups])

    # --- HTTP, MODRINTH Y PACKS ---
    def _peticion_http_texto(self, url, headers_extra=None):
        headers = {"User-Agent": "JLauncher/4.1"}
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
        if os.name == "nt":
            subprocess.run(
                ["curl.exe", "-sL", "-A", "JLauncher/4.1", "-o", tmp, url],
                capture_output=True,
                timeout=60,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
        else:
            req = urllib.request.Request(url, headers={"User-Agent": "JLauncher/4.1"})
            with urllib.request.urlopen(req, timeout=60) as resp, open(tmp, "wb") as f:
                f.write(resp.read())

        if not os.path.exists(tmp) or os.path.getsize(tmp) == 0:
            raise Exception("El archivo descargado está vacío.")
        if verificar_zip and not zipfile.is_zipfile(tmp):
            os.remove(tmp)
            raise Exception("El archivo descargado no es un .jar/.zip válido.")
        os.replace(tmp, ruta_destino)

    def _instalar_proyecto_modrinth(self, project_id, nombre_mostrar, version_mc, cargador, carpeta_dest, visitados=None):
        if visitados is None:
            visitados = set()
        if project_id in visitados:
            return []
        visitados.add(project_id)

        loader_str = cargador.lower() if cargador in ("Fabric", "Forge") else "fabric"
        params = urllib.parse.urlencode({
            "game_versions": json.dumps([version_mc]),
            "loaders": json.dumps([loader_str])
        })
        url_v = f"{MODRINTH_API}/project/{project_id}/version?{params}"
        lista_v = json.loads(self._peticion_http_texto(url_v))

        if not lista_v:
            url_v = f"{MODRINTH_API}/project/{project_id}/version?game_versions={urllib.parse.quote(json.dumps([version_mc]))}"
            lista_v = json.loads(self._peticion_http_texto(url_v))

        if not lista_v:
            return []

        ver_elegida = lista_v[0]
        instalados = []
        archivo_info = ver_elegida["files"][0]
        destino = os.path.join(carpeta_dest, archivo_info["filename"])
        self._descargar_archivo(archivo_info["url"], destino, verificar_zip=True)
        instalados.append(archivo_info["filename"])

        for dep in ver_elegida.get("dependencies", []):
            if dep.get("dependency_type") == "required" and dep.get("project_id"):
                instalados.extend(
                    self._instalar_proyecto_modrinth(
                        dep["project_id"], "Dependencia", version_mc, cargador, carpeta_dest, visitados
                    )
                )
        return instalados

    def buscar_en_modrinth(self):
        if not hasattr(self, "panel_mods"):
            return
        query = self.panel_mods.entrada_modrinth.get().strip()
        if not query:
            return

        tipo_sel = self.panel_mods.combo_tipo_modrinth.get()
        facet_tipo = {"Mod": "mod", "Shader": "shader", "Resource Pack": "resourcepack"}.get(tipo_sel, "mod")

        self.panel_mods.lista_modrinth_box.delete(0, tk.END)
        self.panel_mods.lista_modrinth_box.insert(tk.END, "Buscando en Modrinth...")
        self.panel_mods.btn_buscar_modrinth.config(state=tk.DISABLED)

        def _worker():
            try:
                facets = json.dumps([[f"project_type:{facet_tipo}"]])
                url = f"{MODRINTH_API}/search?query={urllib.parse.quote(query)}&facets={urllib.parse.quote(facets)}&limit=15"
                data = json.loads(self._peticion_http_texto(url))
                hits = data.get("hits", [])
                self.resultados_modrinth = hits
                self.root.after(0, lambda: self.panel_mods.lista_modrinth_box.delete(0, tk.END))
                if not hits:
                    self.root.after(0, lambda: self.panel_mods.lista_modrinth_box.insert(tk.END, "Sin resultados."))
                for h in hits:
                    titulo = f"{h.get('title', '')}  ({h.get('author', '')})"
                    self.root.after(0, lambda t=titulo: self.panel_mods.lista_modrinth_box.insert(tk.END, t))
            except Exception as e:
                self.root.after(0, lambda err=e: messagebox.showerror("Modrinth", f"Error al buscar:\n{err}"))
            finally:
                self.root.after(0, lambda: self.panel_mods.btn_buscar_modrinth.config(state=tk.NORMAL))

        threading.Thread(target=_worker, daemon=True).start()

    def instalar_resultado_modrinth(self):
        if not hasattr(self, "panel_mods"):
            return
        sel = self.panel_mods.lista_modrinth_box.curselection()
        if not sel or sel[0] >= len(self.resultados_modrinth):
            return

        item = self.resultados_modrinth[sel[0]]
        pid = item["project_id"]
        titulo = item.get("title", pid)
        tipo_sel = self.panel_mods.combo_tipo_modrinth.get()
        version_mc = self.combo_version.get().strip() or "26.3"
        cargador = self.combo_cargador.get()
        dir_inst = self.obtener_dir_instancia()

        if tipo_sel == "Shader":
            carpeta_dest = os.path.join(dir_inst, "shaderpacks")
        elif tipo_sel == "Resource Pack":
            carpeta_dest = os.path.join(dir_inst, "resourcepacks")
        else:
            carpeta_dest = os.path.join(dir_inst, "mods", version_mc)

        self.panel_mods.btn_instalar_modrinth.config(state=tk.DISABLED)
        self.actualizar_estado(f"Instalando {titulo} para {version_mc}...")

        def _worker():
            try:
                if tipo_sel == "Mod":
                    instalados = self._instalar_proyecto_modrinth(pid, titulo, version_mc, cargador, carpeta_dest)
                else:
                    url_v = f"{MODRINTH_API}/project/{pid}/version?game_versions={urllib.parse.quote(json.dumps([version_mc]))}"
                    lista_v = json.loads(self._peticion_http_texto(url_v))
                    if not lista_v:
                        lista_v = json.loads(self._peticion_http_texto(f"{MODRINTH_API}/project/{pid}/version"))
                    instalados = []
                    if lista_v:
                        finfo = lista_v[0]["files"][0]
                        self._descargar_archivo(finfo["url"], os.path.join(carpeta_dest, finfo["filename"]), verificar_zip=True)
                        instalados.append(finfo["filename"])

                self.root.after(0, self.refrescar_lista_mods)
                if instalados:
                    lista_txt = "\n• ".join(instalados)
                    self.root.after(0, lambda: messagebox.showinfo("Instalación completada", f"Archivos instalados:\n• {lista_txt}"))
                else:
                    self.root.after(0, lambda: messagebox.showwarning("Sin versión compatible", f"No hay versión de '{titulo}' para Minecraft {version_mc}."))
            except Exception as e:
                self.root.after(0, lambda err=e: messagebox.showerror("Error", f"No se pudo instalar:\n{err}"))
            finally:
                self.actualizar_estado("Listo para jugar")
                self.root.after(0, lambda: self.panel_mods.btn_instalar_modrinth.config(state=tk.NORMAL))

        threading.Thread(target=_worker, daemon=True).start()

    def instalar_fabric_api(self):
        version_mc = self.combo_version.get().strip() or "26.3"
        carpeta = os.path.join(self.obtener_dir_instancia(), "mods", version_mc)
        self.actualizar_estado(f"Descargando Fabric API para {version_mc}...")

        def _worker():
            try:
                res = self._instalar_proyecto_modrinth("P7dR8mSH", "Fabric API", version_mc, "Fabric", carpeta)
                self.root.after(0, self.refrescar_lista_mods)
                if res:
                    self.root.after(0, lambda: messagebox.showinfo("Fabric API", f"Instalado:\n{res[0]}"))
                else:
                    self.root.after(0, lambda: messagebox.showwarning("No disponible", f"No hay Fabric API publicada para {version_mc}."))
            except Exception as e:
                self.root.after(0, lambda err=e: messagebox.showerror("Error", str(err)))
            finally:
                self.actualizar_estado("Listo para jugar")

        threading.Thread(target=_worker, daemon=True).start()

    def instalar_pack_fps(self):
        cargador = self.combo_cargador.get()
        if cargador not in PACK_FPS_MODS:
            messagebox.showwarning("Cargador no compatible", "Selecciona Fabric o Forge para instalar el Pack FPS.")
            return
        version_mc = self.combo_version.get().strip() or "26.3"
        carpeta = os.path.join(self.obtener_dir_instancia(), "mods", version_mc)
        self.actualizar_estado(f"Instalando Pack FPS ({cargador} {version_mc})...")

        def _worker():
            instalados = []
            omitidos = []
            visitados = set()
            for pid, nombre in PACK_FPS_MODS[cargador]:
                try:
                    res = self._instalar_proyecto_modrinth(pid, nombre, version_mc, cargador, carpeta, visitados)
                    if res:
                        instalados.extend(res)
                    else:
                        omitidos.append(nombre)
                except Exception:
                    omitidos.append(nombre)
            self.root.after(0, self.refrescar_lista_mods)
            self.actualizar_estado("Listo para jugar")
            msg = f"Mods instalados ({len(instalados)}):\n• " + ("\n• ".join(instalados) if instalados else "Ninguno")
            if omitidos:
                msg += f"\n\nSin versión para {version_mc}:\n• " + "\n• ".join(omitidos)
            self.root.after(0, lambda m=msg: messagebox.showinfo("Pack FPS", m))

        threading.Thread(target=_worker, daemon=True).start()

    def instalar_mrpack(self):
        ruta = filedialog.askopenfilename(title="Selecciona un Modpack (.mrpack)", filetypes=[("Modrinth Modpack", "*.mrpack")])
        if not ruta:
            return
        dir_inst = self.obtener_dir_instancia()
        self.actualizar_estado("Instalando modpack .mrpack...")

        def _worker():
            try:
                with zipfile.ZipFile(ruta, "r") as zf:
                    if "modrinth.index.json" not in zf.namelist():
                        raise Exception("El archivo .mrpack no contiene modrinth.index.json.")
                    indice = json.loads(zf.read("modrinth.index.json").decode("utf-8"))
                    archivos = indice.get("files", [])
                    total = len(archivos)
                    self.establecer_maximo_progreso(max(1, total))

                    for i, fentry in enumerate(archivos, 1):
                        self.actualizar_progreso(i)
                        rel_path = fentry.get("path", "").lstrip("/\\")
                        downloads = fentry.get("downloads", [])
                        if rel_path and downloads:
                            destino = os.path.join(dir_inst, rel_path)
                            self._descargar_archivo(downloads[0], destino)

                    for miembro in zf.namelist():
                        if miembro.startswith("overrides/") and not miembro.endswith("/"):
                            rel = miembro[len("overrides/"):]
                            dest = os.path.join(dir_inst, rel)
                            os.makedirs(os.path.dirname(dest), exist_ok=True)
                            with zf.open(miembro) as src, open(dest, "wb") as dst:
                                shutil.copyfileobj(src, dst)

                self.root.after(0, self.refrescar_lista_mods)
                self.root.after(0, lambda: messagebox.showinfo("Modpack instalado", f"Se instaló '{indice.get('name', 'Modpack')}' correctamente."))
            except Exception as e:
                self.root.after(0, lambda err=e: messagebox.showerror("Error en .mrpack", str(err)))
            finally:
                self.actualizar_progreso(0)
                self.actualizar_estado("Listo para jugar")

        threading.Thread(target=_worker, daemon=True).start()

    # --- SKINS ---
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
            messagebox.showinfo("Nick vacío", "Escribe el nombre de un jugador.")
            return
        self.btn_bajar_skin.config(state=tk.DISABLED)
        self.actualizar_estado(f"Buscando skin de {nick}...")

        def _worker():
            try:
                perf = json.loads(self._peticion_http_texto(f"https://api.mojang.com/users/profiles/minecraft/{urllib.parse.quote(nick)}"))
                uuid_mc = perf.get("id")
                if not uuid_mc:
                    raise Exception(f"No existe el jugador '{nick}'.")
                sess = json.loads(self._peticion_http_texto(f"https://sessionserver.mojang.com/session/minecraft/profile/{uuid_mc}"))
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
                self._descargar_archivo(url_skin, ruta_gal)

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
                self.root.after(0, lambda err=e: messagebox.showerror("Error", f"No se pudo descargar la skin:\n{err}"))
            finally:
                self.actualizar_estado("Listo para jugar")
                self.root.after(0, lambda: self.btn_bajar_skin.config(state=tk.NORMAL))

        threading.Thread(target=_worker, daemon=True).start()

    def actualizar_texto_skin(self):
        if self.skin_activa and self.skin_nombre:
            nombre = self.skin_nombre if len(self.skin_nombre) <= 24 else self.skin_nombre[:21] + "..."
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
            self.canvas_skin.create_text(31, 49, text="Sin\nskin", fill=FG_MUTED, font=("Segoe UI", 8), justify=tk.CENTER)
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
            self.canvas_skin.create_image(31, 49, image=self.preview_skin_img, anchor=tk.CENTER)
        except Exception:
            self.preview_skin_img = None
            self.canvas_skin.create_text(31, 49, text="Error\nvista", fill=FG_ERR, font=("Segoe UI", 8), justify=tk.CENTER)

    def elegir_skin_png(self):
        ruta = filedialog.askopenfilename(title="Selecciona tu Skin (.png)", filetypes=[("Imagen PNG de Skin", "*.png")])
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
                messagebox.showwarning("Dimensiones no válidas", f"La imagen mide {ancho}x{alto}.\nUsa una textura estándar 64x64 o 64x32.")
                return

            nombre_arch = os.path.basename(ruta)
            shutil.copy2(ruta, os.path.join(self.dir_galeria_skins, nombre_arch))
            destino = self._ruta_skin_instancia()
            os.makedirs(os.path.dirname(destino), exist_ok=True)
            shutil.copy2(ruta, destino)
            self.skin_activa = True
            self.skin_nombre = nombre_arch
            self.actualizar_preview_skin()
            self.refrescar_galeria_skins()
            self.guardar_config()
            messagebox.showinfo("Skin Aplicada", f"Se cargó la skin '{nombre_arch}'.")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo cargar la skin:\n{e}")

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
        rp_nombre = "JLauncher_Skin"
        rp_dir = os.path.join(dir_instancia, "resourcepacks", rp_nombre)
        ruta_skin = self._ruta_skin_instancia()
        options_txt = os.path.join(dir_instancia, "options.txt")

        if not activa or not os.path.exists(ruta_skin):
            if os.path.isdir(rp_dir):
                shutil.rmtree(rp_dir, ignore_errors=True)
            return

        os.makedirs(rp_dir, exist_ok=True)
        with open(os.path.join(rp_dir, "pack.mcmeta"), "w", encoding="utf-8") as f:
            json.dump({"pack": {"pack_format": 34, "supported_formats": [15, 99], "description": "Skin Local JLauncher"}}, f, indent=2)

        rutas_tex = [
            "assets/minecraft/textures/entity/steve.png",
            "assets/minecraft/textures/entity/alex.png",
            "assets/minecraft/textures/entity/player/wide/steve.png",
            "assets/minecraft/textures/entity/player/slim/steve.png",
            "assets/minecraft/textures/entity/player/wide/alex.png",
            "assets/minecraft/textures/entity/player/slim/alex.png",
        ]
        for rel in rutas_tex:
            dest = os.path.join(rp_dir, rel)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copy2(ruta_skin, dest)

        pack_entry = f"file/{rp_nombre}"
        lineas = []
        encontrado = False
        if os.path.exists(options_txt):
            with open(options_txt, "r", encoding="utf-8", errors="ignore") as f:
                lineas = f.read().splitlines()
        nuevas = []
        for l in lineas:
            if l.startswith("resourcePacks:"):
                encontrado = True
                try:
                    actual = json.loads(l.split(":", 1)[1])
                except Exception:
                    actual = ["vanilla"]
                if pack_entry not in actual:
                    actual.append(pack_entry)
                nuevas.append("resourcePacks:" + json.dumps(actual))
            else:
                nuevas.append(l)
        if not encontrado:
            nuevas.append(f'resourcePacks:["vanilla","{pack_entry}"]')
        with open(options_txt, "w", encoding="utf-8") as f:
            f.write("\n".join(nuevas) + "\n")

    # --- JAVA, MODS, RELEASES Y LANZAMIENTO ---
    def _peticion_privada_release(self, token):
        url = f"https://api.github.com/repos/{updater.GITHUB_REPO}/releases/tags/{updater.RELEASE_TAG}"
        headers = {
            "User-Agent": getattr(updater, "APP_LLAVE", "JLauncher/4.1"),
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json"
        }
        return json.loads(self._peticion_http_texto(url, headers))

    def _leer_java_major_version(self, version_base):
        ruta_json = os.path.join(self.directorio_juego, "versions", version_base, f"{version_base}.json")
        if os.path.exists(ruta_json):
            try:
                with open(ruta_json, "r", encoding="utf-8") as f:
                    data = json.load(f)
                major = data.get("javaVersion", {}).get("majorVersion")
                if major:
                    return int(major)
            except Exception:
                pass
        partes = version_base.split(".")
        if partes[0].isdigit():
            p0 = int(partes[0])
            if p0 >= 26:
                return 25
            if p0 == 1 and len(partes) > 1 and partes[1].isdigit():
                p1 = int(partes[1])
                if p1 >= 21:
                    return 21
                if p1 >= 18:
                    return 17
        return 17

    def _buscar_java_local(self, major_req):
        if os.name != "nt":
            return None
        runtime_dir = os.path.join(self.directorio_juego, "runtime")
        candidatos = []
        if os.path.isdir(runtime_dir):
            for root_dir, _, files in os.walk(runtime_dir):
                if "javaw.exe" in files:
                    candidatos.append(os.path.join(root_dir, "javaw.exe"))
        for env_var in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
            base = os.environ.get(env_var, "")
            if not base:
                continue
            for sub in ("Java", "Eclipse Adoptium", "Microsoft", "Zulu", "BellSoft"):
                ruta_sub = os.path.join(base, sub)
                if os.path.isdir(ruta_sub):
                    for root_dir, _, files in os.walk(ruta_sub):
                        if "javaw.exe" in files:
                            candidatos.append(os.path.join(root_dir, "javaw.exe"))
        for exe in candidatos:
            if f"-{major_req}" in exe or f"jdk-{major_req}" in exe or f"jre-{major_req}" in exe:
                return exe
        return None

    def sincronizar_agente_vanilla(self):
        token = updater.obtener_token() if hasattr(updater, "obtener_token") else None
        if not token:
            return None
        ruta_agente = os.path.join(self.directorio_juego, "vanilla-radar-agent.jar")
        try:
            datos = self._peticion_privada_release(token)
            for asset in datos.get("assets", []):
                if asset.get("name") == "vanilla-radar-agent.jar":
                    if not os.path.exists(ruta_agente):
                        self._descargar_archivo(asset["browser_download_url"], ruta_agente, verificar_zip=True)
                    return ruta_agente
        except Exception:
            pass
        return ruta_agente if os.path.exists(ruta_agente) else None

    def obtener_mappings_vanilla(self, version_base):
        destino = os.path.join(self.dir_mappings, f"{version_base}.txt")
        if os.path.exists(destino):
            return destino
        ruta_json = os.path.join(self.directorio_juego, "versions", version_base, f"{version_base}.json")
        if os.path.exists(ruta_json):
            try:
                with open(ruta_json, "r", encoding="utf-8") as f:
                    data = json.load(f)
                url_map = data.get("downloads", {}).get("client_mappings", {}).get("url")
                if url_map:
                    self._descargar_archivo(url_map, destino)
                    return destino
            except Exception:
                pass
        return None

    def _diagnosticar_crash(self, dir_inst, stdout, stderr):
        texto = (stdout or "") + "\n" + (stderr or "")
        if "UnsupportedClassVersionError" in texto:
            return "Versión de Java incompatible con uno de los mods o con Minecraft."
        if "OutOfMemoryError" in texto:
            return "Falta memoria RAM. Aumenta la RAM asignada en el perfil."
        if "ModResolutionException" in texto or "Incompatible mods found" in texto:
            return "Hay mods incompatibles o falta una dependencia (como Fabric API)."
        return "Minecraft se cerró inesperadamente. Revisa el registro generado."

    def abrir_carpeta_mods(self):
        version = self.combo_version.get().strip() or "26.3"
        dir_inst = self.obtener_dir_instancia()
        ruta_mods_ver = os.path.join(dir_inst, "mods", version)
        os.makedirs(ruta_mods_ver, exist_ok=True)
        if os.name == "nt":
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
            try:
                with zipfile.ZipFile(os.path.join(carpeta, archivo), "r") as zf:
                    nombres = set(zf.namelist())
                    es_fabric = "fabric.mod.json" in nombres
                    es_neoforge = "META-INF/neoforge.mods.toml" in nombres
                    es_forge = "META-INF/mods.toml" in nombres or "mcmod.info" in nombres
                    if cargador == "Fabric" and not es_fabric and (es_forge or es_neoforge):
                        incompatibles.append(f"• {archivo} (es de {'NeoForge' if es_neoforge else 'Forge'})")
                    elif cargador == "Forge" and not es_forge and (es_fabric or es_neoforge):
                        incompatibles.append(f"• {archivo} (es de {'NeoForge' if es_neoforge else 'Fabric'})")
            except Exception:
                pass
        if incompatibles:
            return messagebox.askyesno(
                "Mods incompatibles",
                f"Cargador: {cargador}, pero hay mods de otro cargador:\n\n" + "\n".join(incompatibles[:5]) + "\n\n¿Continuar?"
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
                assets_jar = [a for a in datos["assets"] if a.get("name", "").startswith("mixray-forge-") and a.get("name", "").endswith(".jar") and "sources" not in a.get("name", "")]
            else:
                assets_jar = [a for a in datos["assets"] if a.get("name", "").startswith("mixray-") and not a.get("name", "").startswith("mixray-forge-") and a.get("name", "").endswith(".jar") and "sources" not in a.get("name", "")]

            elegido = next((a for a in assets_jar if f"-mc{version_base}.jar" in a["name"]), None)
            if not elegido and cargador == "Fabric" and version_base.split(".")[0].isdigit() and int(version_base.split(".")[0]) >= 26:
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
            if os.path.exists(ruta_jar) and meta_actual.get("name") == elegido["name"] and meta_actual.get("updated_at") == elegido.get("updated_at"):
                return

            self.actualizar_estado(f"Descargando {elegido['name']}...")
            ruta_tmp = ruta_jar + ".tmp"
            if os.name == "nt":
                subprocess.run(
                    ["curl.exe", "-sL", "-H", f"Authorization: Bearer {token}", "-H", "Accept: application/octet-stream", "-o", ruta_tmp, elegido["url"]],
                    capture_output=True, timeout=30, creationflags=subprocess.CREATE_NO_WINDOW
                )
            else:
                req = urllib.request.Request(elegido["url"], headers={"User-Agent": updater.APP_LLAVE, "Authorization": f"Bearer {token}", "Accept": "application/octet-stream"})
                with urllib.request.urlopen(req, timeout=30) as resp, open(ruta_tmp, "wb") as f:
                    f.write(resp.read())

            if os.path.exists(ruta_tmp) and os.path.getsize(ruta_tmp) > 5000:
                for viejo in os.listdir(carpeta_ver):
                    es_f = viejo.startswith("mixray-forge-") and viejo.endswith(".jar")
                    es_fab = viejo.startswith("mixray-") and not viejo.startswith("mixray-forge-") and viejo.endswith(".jar")
                    if (cargador == "Forge" and es_f) or (cargador == "Fabric" and es_fab):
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
        hay_jars = any(
            os.path.isdir(os.path.join(ruta_mods_raiz, n)) and
            any(f.lower().endswith((".jar", ".jar.disabled")) for f in os.listdir(os.path.join(ruta_mods_raiz, n)))
            for n in os.listdir(ruta_mods_raiz)
        )
        jars_version = [f for f in os.listdir(ruta_mods_ver) if f.lower().endswith(".jar")]
        if not jars_version and not hay_jars:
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
            releases = json.loads(self._peticion_http_texto(SEEDCRACKERX_API, {"Accept": "application/vnd.github+json"}))
            if not isinstance(releases, list):
                raise Exception("Respuesta inesperada de GitHub.")
            patron = re.compile(rf"(?<!\d){re.escape(version_mc)}(?!\d)")
            asset_encontrado = None
            ultimas = []
            for rel in releases:
                tag = rel.get("tag_name", "")
                if tag and len(ultimas) < 6:
                    ultimas.append(tag)
                for asset in rel.get("assets", []):
                    aname = asset.get("name", "")
                    if not aname.lower().endswith(".jar") or "sources" in aname.lower() or "dev" in aname.lower():
                        continue
                    if patron.search(f"{aname} {tag} {rel.get('name', '')} {rel.get('body', '') or ''}"):
                        asset_encontrado = (aname, asset.get("browser_download_url"), tag)
                        break
                if asset_encontrado:
                    break

            if asset_encontrado:
                aname, url_jar, tag = asset_encontrado
                def preguntar():
                    if messagebox.askyesno("SeedCrackerX disponible", f"Compatible con {version_mc}:\n• {aname} ({tag})\n\n¿Descargar en mods/{version_mc}/?"):
                        self.actualizar_estado(f"Descargando {aname}...")
                        threading.Thread(target=self._descargar_seedcrackerx_worker, args=(dir_inst, version_mc, aname, url_jar), daemon=True).start()
                    else:
                        self.actualizar_estado("Listo para jugar")
                        self.boton_seedcracker.config(state=tk.NORMAL)
                self.root.after(0, preguntar)
            else:
                self.root.after(0, lambda: messagebox.showinfo("No disponible", f"No hay .jar oficial para {version_mc}.\nÚltimos releases:\n" + "\n".join(ultimas)))
                self.actualizar_estado("Listo para jugar")
                self.root.after(0, lambda: self.boton_seedcracker.config(state=tk.NORMAL))
        except Exception as e:
            self.root.after(0, lambda err=e: messagebox.showerror("Error", str(err)))
            self.actualizar_estado("Listo para jugar")
            self.root.after(0, lambda: self.boton_seedcracker.config(state=tk.NORMAL))

    def _descargar_seedcrackerx_worker(self, dir_inst, version_mc, nombre_jar, url_jar):
        try:
            carpeta_ver = os.path.join(dir_inst, "mods", version_mc)
            os.makedirs(carpeta_ver, exist_ok=True)
            self._descargar_archivo(url_jar, os.path.join(carpeta_ver, nombre_jar), verificar_zip=True)
            self.root.after(0, self.refrescar_lista_mods)
            self.root.after(0, lambda: messagebox.showinfo("Descarga completada", f"{nombre_jar} guardado."))
        except Exception as e:
            self.root.after(0, lambda err=e: messagebox.showerror("Error", str(err)))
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
        puerto = str(self.panel_calc.obtener_puerto()) if (ES_PRIVADA and hasattr(self, "panel_calc")) else "25599"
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
        threading.Thread(
            target=self.instalar_y_lanzar,
            args=(usuario, version, ram, cargador, dir_inst, puerto, auto_mixray, radar_vanilla, skin_activa),
            daemon=True
        ).start()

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
                    self.actualizar_estado(f"Buscando MiXray para {version_base}...")
                    self.sincronizar_mixray_desde_release(dir_inst, version_base, "Fabric")
                self.actualizar_estado(f"Sincronizando mods de {version_base}...")
                self.sincronizar_mods_version(dir_inst, version_base)

                version_a_lanzar = None
                for v in minecraft_launcher_lib.utils.get_installed_versions(self.directorio_juego):
                    if "fabric-loader" in v["id"] and v["id"].endswith(f"-{version_base}"):
                        version_a_lanzar = v["id"]
                        break
                if not version_a_lanzar:
                    self.actualizar_estado(f"Instalando Minecraft {version_base} + Fabric...")
                    minecraft_launcher_lib.fabric.install_fabric(version_base, self.directorio_juego, callback=callback)
                    for v in minecraft_launcher_lib.utils.get_installed_versions(self.directorio_juego):
                        if "fabric-loader" in v["id"] and v["id"].endswith(version_base):
                            version_a_lanzar = v["id"]
                            break
                if not version_a_lanzar:
                    raise Exception(f"No se encontró perfil Fabric para {version_base}.")

            elif cargador == "Forge":
                if ES_PRIVADA and auto_mixray:
                    self.actualizar_estado(f"Buscando MiXray Forge para {version_base}...")
                    self.sincronizar_mixray_desde_release(dir_inst, version_base, "Forge")
                self.actualizar_estado(f"Sincronizando mods Forge de {version_base}...")
                self.sincronizar_mods_version(dir_inst, version_base)

                version_a_lanzar = None
                for v in minecraft_launcher_lib.utils.get_installed_versions(self.directorio_juego):
                    if "forge" in v["id"].lower() and v["id"].startswith(version_base):
                        version_a_lanzar = v["id"]
                        break
                if not version_a_lanzar:
                    forge_ver = minecraft_launcher_lib.forge.find_forge_version(version_base)
                    if not forge_ver or not minecraft_launcher_lib.forge.supports_automatic_install(forge_ver):
                        raise Exception(f"Forge no soporta instalación automática para {version_base}.")
                    self.actualizar_estado(f"Instalando Forge {forge_ver}...")
                    minecraft_launcher_lib.forge.install_forge_version(forge_ver, self.directorio_juego, callback=callback)
                    for v in minecraft_launcher_lib.utils.get_installed_versions(self.directorio_juego):
                        if "forge" in v["id"].lower() and v["id"].startswith(version_base):
                            version_a_lanzar = v["id"]
                            break
                    if not version_a_lanzar:
                        version_a_lanzar = forge_ver

            else:
                self.actualizar_estado(f"Verificando Minecraft Vanilla {version_base}...")
                minecraft_launcher_lib.install.install_minecraft_version(version_base, self.directorio_juego, callback=callback)
                if ES_PRIVADA and radar_vanilla:
                    self.actualizar_estado("Preparando Agente Radar Vanilla...")
                    ruta_agente = self.sincronizar_agente_vanilla()
                    ruta_mappings = self.obtener_mappings_vanilla(version_base)

            major_java = self._leer_java_major_version(version_base)
            ruta_java = self._buscar_java_local(major_java)
            if major_java and not ruta_java:
                self.actualizar_estado(f"Verificando runtime Java {major_java}...")
                minecraft_launcher_lib.install.install_minecraft_version(version_base, self.directorio_juego, callback=callback)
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

            comando = minecraft_launcher_lib.command.get_minecraft_command(version_a_lanzar, self.directorio_juego, opciones)
            self.actualizar_estado("Juego en ejecución")
            self.root.after(0, lambda: self.boton_jugar.config(state=tk.NORMAL))

            inicio = time.time()
            creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            resultado = subprocess.run(comando, cwd=dir_inst, creationflags=creationflags, capture_output=True, text=True)
            duracion = time.time() - inicio

            if duracion < 4 or resultado.returncode != 0:
                ruta_log = os.path.join(dir_inst, "ultimo_log_java.txt")
                diagnostico = self._diagnosticar_crash(dir_inst, resultado.stdout, resultado.stderr)
                with open(ruta_log, "w", encoding="utf-8") as f:
                    f.write("DIAGNÓSTICO:\n" + diagnostico + "\n\nCOMANDO:\n" + " ".join(comando) + "\n\nSALIDA:\n" + resultado.stdout + "\n\nERRORES:\n" + resultado.stderr)
                self.root.after(0, lambda d=diagnostico, r=ruta_log: messagebox.showerror("Minecraft se cerró con error", f"{d}\n\nLog:\n{r}"))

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
