import math
import socket
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox

try:
    import cloud_seed
except ImportError:
    cloud_seed = None

try:
    import udp_hub
except ImportError:
    udp_hub = None

try:
    import winsound
except ImportError:
    winsound = None

FG_TEXT = "#f3f4f6"
FG_MUTED = "#9ca3af"
FG_OK = "#34d399"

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


class PanelRadar:
    def __init__(self, parent, launcher_app):
        self.parent = parent
        self.app = launcher_app

        self.sock_udp = None
        self.minerales_en_vivo = {}
        self.ultima_dimension = None
        self.ultimo_beep = 0.0
        self.preferencia_mineral_dim = {
            "Overworld": "Diamante",
            "Nether": "Escombros (Netherite)",
            "End": "Obsidiana"
        }

        cfg = getattr(self.app, "config", {})
        pref_inicial = cfg.get("mineral_radar", "Diamante")
        if pref_inicial in MINERALES_POR_DIMENSION["Overworld"]:
            self.preferencia_mineral_dim["Overworld"] = pref_inicial

        self._construir_ui(cfg)

    def _construir_ui(self, cfg):
        fila_rad_head = ttk.Frame(self.parent)
        fila_rad_head.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(fila_rad_head, text="Radar en Vivo (±18 bloques)", font=("Segoe UI", 10, "bold")).pack(side=tk.LEFT)
        ttk.Button(fila_rad_head, text="Mini-Radar", command=self.app.alternar_mini_radar).pack(side=tk.RIGHT)

        fila_filtros = ttk.Frame(self.parent)
        fila_filtros.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(fila_filtros, text="Rastrear:").pack(side=tk.LEFT)

        self.combo_mineral_radar = ttk.Combobox(fila_filtros, values=MINERALES_RADAR, state="readonly", width=22)
        mineral_guardado = cfg.get("mineral_radar", "Diamante")
        self.combo_mineral_radar.set(mineral_guardado if mineral_guardado in MINERALES_RADAR else "Diamante")
        self.combo_mineral_radar.pack(side=tk.LEFT, padx=(6, 12))
        self.combo_mineral_radar.bind("<<ComboboxSelected>>", self.al_cambiar_mineral_radar)

        self.var_solo_capa = tk.BooleanVar(value=cfg.get("solo_capa", False))
        ttk.Checkbutton(fila_filtros, text="Solo mi Y (±6)", variable=self.var_solo_capa, command=self.actualizar_radar).pack(side=tk.LEFT)

        fila_opts_rad = ttk.Frame(self.parent)
        fila_opts_rad.pack(fill=tk.X, pady=(0, 6))
        self.var_anti_xray = tk.BooleanVar(value=cfg.get("anti_xray", False))
        ttk.Checkbutton(fila_opts_rad, text="Modo Anti-Xray (cuevas)", variable=self.var_anti_xray, command=self.actualizar_radar).pack(side=tk.LEFT)

        self.var_alerta_sonora = tk.BooleanVar(value=cfg.get("alerta_sonora", False))
        ttk.Checkbutton(fila_opts_rad, text="Alerta sonora", variable=self.var_alerta_sonora).pack(side=tk.RIGHT)

        self.lbl_pos_radar = ttk.Label(self.parent, text="Posición: Esperando datos de Minecraft...", foreground=FG_MUTED, wraplength=510)
        self.lbl_pos_radar.pack(fill=tk.X, pady=(2, 8))

        ttk.Separator(self.parent, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=4)

        self.lbl_resultado_radar = ttk.Label(
            self.parent,
            text="Entra a un mundo para detectar minerales.",
            wraplength=510,
            justify=tk.LEFT,
            font=("Consolas", 9),
            foreground=FG_MUTED
        )
        self.lbl_resultado_radar.pack(fill=tk.BOTH, expand=True, pady=(6, 0))

    def obtener_config(self):
        return {
            "mineral_radar": self.combo_mineral_radar.get(),
            "solo_capa": self.var_solo_capa.get(),
            "anti_xray": self.var_anti_xray.get(),
            "alerta_sonora": self.var_alerta_sonora.get(),
        }

    def al_cambiar_mineral_radar(self, event=None):
        if self.ultima_dimension:
            self.preferencia_mineral_dim[self.ultima_dimension] = self.combo_mineral_radar.get()
        self.actualizar_radar()

    def _sync_habilitado(self):
        if hasattr(self.app, "panel_calc"):
            return self.app.panel_calc.sync_activo()
        if hasattr(self.app, "var_sync"):
            return bool(self.app.var_sync.get())
        return True

    def _puerto_actual(self):
        if hasattr(self.app, "panel_calc"):
            return self.app.panel_calc.obtener_puerto()
        if hasattr(self.app, "entrada_puerto"):
            txt = self.app.entrada_puerto.get().strip()
            return int(txt) if txt.isdigit() else 25599
        return int(getattr(self.app, "config", {}).get("puerto", 25599))

    def reiniciar_receptor_udp(self):
        if self.sock_udp:
            try:
                self.sock_udp.close()
            except Exception:
                pass
            self.sock_udp = None

        if not self._sync_habilitado():
            return

        try:
            puerto = self._puerto_actual()
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.bind(("127.0.0.1", puerto))
            self.sock_udp = sock
            threading.Thread(target=self.escuchar_coordenadas, args=(sock,), daemon=True).start()
        except Exception as e:
            messagebox.showerror("Error de puerto", f"No se pudo abrir el puerto UDP:\n{e}")

    def escuchar_coordenadas(self, sock=None):
        if sock is None:
            sock = self.sock_udp
        while self._sync_habilitado() and sock is not None and sock is self.sock_udp:
            try:
                datos, _ = sock.recvfrom(16384)
                mensaje = datos.decode("utf-8").strip()

                if udp_hub and udp_hub.procesar_mensaje_entrante(mensaje):
                    continue

                if mensaje.startswith("SEED_CLUE|"):
                    partes = mensaje.split("|")
                    if len(partes) >= 4 and cloud_seed and hasattr(cloud_seed, "registrar_pista_auto"):
                        cloud_seed.registrar_pista_auto(partes[1], int(partes[2]), int(partes[3]))

                elif mensaje.startswith("SEED_BIOME|"):
                    partes = mensaje.split("|")
                    if len(partes) >= 4 and cloud_seed and hasattr(cloud_seed, "registrar_bioma_auto"):
                        cloud_seed.registrar_bioma_auto(partes[1], int(partes[2]), int(partes[3]))

                elif mensaje.startswith("POS|"):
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

                        self.app.root.after(0, lambda y=str(py), d=dim_calc: self._actualizar_calc(y, d))
                        self.app.root.after(
                            0,
                            lambda x=px, y=py, z=pz, dr=dim_raw, b=bioma, ms=minerales_scan:
                            self.actualizar_radar_en_vivo(x, y, z, dr, b, ms)
                        )

                elif "|" in mensaje:
                    y_str, dim_raw = mensaje.split("|", 1)
                    dim_calc = "Nether" if "nether" in dim_raw.lower() else "Overworld"
                    self.app.root.after(0, lambda y=y_str.strip(), d=dim_calc: self._actualizar_calc(y, d))

            except OSError:
                break
            except Exception:
                continue

    def _actualizar_calc(self, y_str, dim):
        if hasattr(self.app, "panel_calc"):
            self.app.panel_calc.actualizar_desde_juego(y_str, dim)
        elif hasattr(self.app, "actualizar_desde_juego"):
            self.app.actualizar_desde_juego(y_str, dim)

    @staticmethod
    def normalizar_dimension(dim_raw):
        d = dim_raw.lower()
        if "nether" in d:
            return "Nether"
        if "end" in d:
            return "End"
        return "Overworld"

    @staticmethod
    def direccion_completa(px, py, pz, vx, vy, vz):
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

    def actualizar_radar_en_vivo(self, px, py, pz, dim_raw, bioma, minerales_scan):
        dim_actual = self.normalizar_dimension(dim_raw)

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

        self.app.ultima_pos = (px, py, pz, dim_raw, bioma)
        self.minerales_en_vivo = minerales_scan

        self.lbl_pos_radar.config(
            text=f"Pos ({dim_actual}): X:{px} Y:{py} Z:{pz} | {bioma}",
            foreground=FG_OK
        )
        if hasattr(self.app, "lbl_mini_pos"):
            self.app.lbl_mini_pos.config(text=f"{dim_actual} | X:{px} Y:{py} Z:{pz}")

        if hasattr(self.app, "panel_granjas"):
            self.app.panel_granjas.actualizar_posicion_jugador(px, py, pz)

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

        if hasattr(self.app, "panel_wp"):
            self.app.panel_wp.actualizar_info_waypoint()
        elif hasattr(self.app, "actualizar_info_waypoint"):
            self.app.actualizar_info_waypoint()

    def actualizar_radar(self):
        ultima_pos = getattr(self.app, "ultima_pos", None)
        if not ultima_pos:
            return

        px, py, pz, _, _ = ultima_pos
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
            if hasattr(self.app, "lbl_mini_ores"):
                self.app.lbl_mini_ores.config(text=msg, foreground=FG_MUTED)
            return

        lineas = [f"Objetivos más cercanos ({filtro}):\n"]
        lineas_mini = [f"Filtro: {filtro}"]
        for i, (dist, cat, vx, vy, vz, exp) in enumerate(candidatos[:5], 1):
            dir_txt = self.direccion_completa(px, py, pz, vx, vy, vz)
            etiqueta = f"[{cat[:4]}] " if filtro == "Todos" else ""
            marca = " [Cueva]" if exp else ""
            texto_l = f"{i}. {etiqueta}X:{vx:>4} Y:{vy:>3} Z:{vz:>4} | {dist:>3}m | {dir_txt}{marca}"
            lineas.append(texto_l)
            if i <= 3:
                lineas_mini.append(f"{i}. {vx},{vy},{vz} ({dist}m) {dir_txt}")

        self.lbl_resultado_radar.config(text="\n".join(lineas), foreground=FG_TEXT)
        if hasattr(self.app, "lbl_mini_ores"):
            self.app.lbl_mini_ores.config(text="\n".join(lineas_mini), foreground=FG_TEXT)
